import tempfile,unittest,zipfile
from pathlib import Path
from muse_studio import *
class TestStudio(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.src=self.root/"cours.txt";self.src.write_text("Leçon 1");self.p=create(ATELIERS[0],"Capsule de philosophie",[self.src],self.root/"missions")
 def tearDown(self):self.tmp.cleanup()
 def plan(self):
    z=self.root/"plan.zip"
    with zipfile.ZipFile(z,"w") as f:
       for n in PLANS[ATELIERS[0]]:f.writestr(n+".md","Document complet pour validation humaine.")
    return z
 def test_export(self):
    p,_=export(self.p,"preparer")
    with zipfile.ZipFile(p) as z:self.assertIn("sources/001-cours.txt",z.namelist());self.assertIn("MISSION.txt",z.namelist())
 def test_validation_required(self):
    with self.assertRaises(ValueError):export(self.p,"produire")
 def test_plan(self):
    self.assertEqual(import_files(self.p,[self.plan()],"preparer"),3);approve(self.p);self.assertTrue(validated(self.p))
    path,_=export(self.p,"produire")
    with zipfile.ZipFile(path) as z:self.assertIn("validation/scenario.md",z.namelist())
 def test_correction(self):
    import_files(self.p,[self.plan()],"preparer");approve(self.p);correct(self.p,"Réduire la dictée","preparer");self.assertFalse(validated(self.p));self.assertIn("Réduire",prompt(self.p,"preparer"))
 def test_production(self):
    import_files(self.p,[self.plan()],"preparer");approve(self.p)
    f=self.root/"film.mp4";f.write_bytes(b"simulation")
    import_files(self.p,[f],"produire");accept(self.p);self.assertEqual(load(self.p)["phase"],"termine")
    correct(self.p,"Changer le plan 4","produire");self.assertTrue(validated(self.p))
    with self.assertRaises(ValueError):accept(self.p)
    p,_=export(self.p,"produire")
    with zipfile.ZipFile(p) as z:self.assertIn("resultats_precedents/film.mp4",z.namelist())
 def test_missing_document(self):
    f=self.root/"scenario.md";f.write_text("Texte suffisamment long.")
    with self.assertRaises(ValueError):import_files(self.p,[f],"preparer")
 def test_archive_path(self):
    z=self.root/"bad.zip"
    with zipfile.ZipFile(z,"w") as f:f.writestr("../scenario.md","x"*22)
    with self.assertRaises(ValueError):import_files(self.p,[z],"preparer")
 def test_digest(self):
    import_files(self.p,[self.plan()],"preparer");approve(self.p);docs(self.p)[0].write_text("modification");self.assertFalse(validated(self.p))
 def test_queue_round_trip(self):
    shared=self.root/"shared";job=enqueue(self.p,"preparer",shared);req=json.loads((job/"request.json").read_text())
    msg,changed=pending_status(self.p,shared);self.assertFalse(changed)
    shutil.copy2(self.plan(),job/"livrables.zip")
    write_json(job/"status.json",{"id":req["id"],"state":"completed","sha256":digest(job/"livrables.zip")})
    msg,changed=pending_status(self.p,shared);self.assertTrue(changed);self.assertEqual(load(self.p)["phase"],"a_valider")
 def test_wrong_queue_hash(self):
    shared=self.root/"shared";job=enqueue(self.p,"preparer",shared)
    shutil.copy2(self.plan(),job/"livrables.zip");write_json(job/"status.json",{"id":job.name,"state":"completed","sha256":"bad"})
    self.assertFalse(pending_status(self.p,shared)[1])
if __name__=="__main__":unittest.main()

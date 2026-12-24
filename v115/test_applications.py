import tempfile,unittest,zipfile,io
from pathlib import Path
from muse_studio import *
from paperclip_bridge import snapshot

class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.p=create(APP,"Actualiser Philo Citations Challenge : Windows et Android",root=self.root/"missions")
    def tearDown(self):self.tmp.cleanup()
    def plan(self):
        z=self.root/"plan.zip"
        with zipfile.ZipFile(z,"w") as f:
            for n in PLANS[APP]:f.writestr(n+".md","Document complet pour validation humaine.")
        import_files(self.p,[z],"preparer");approve(self.p)
    def result(self,unsafe=False,missing=False):
        source=io.BytesIO()
        with zipfile.ZipFile(source,"w") as z:z.writestr("../escape.py" if unsafe else "src/main.py","print('test')")
        outer=self.root/"livraison.zip"
        with zipfile.ZipFile(outer,"w") as z:
            z.writestr("resultats/sources_application.zip",source.getvalue())
            z.writestr("resultats/rapport_tests.md","Tests simulés pour vérifier le protocole.")
            if not missing:z.writestr("resultats/guide_utilisation.md","Guide de vérification du livrable source.")
        return outer
    def test_preparation_without_film_instructions(self):
        _,instruction=export(self.p,"preparer")
        self.assertIn("cahier_des_charges",instruction);self.assertNotIn("40 élèves",instruction)
        with self.assertRaises(ValueError):export(self.p,"produire")
    def test_full_lifecycle_source_delivery_and_correction(self):
        self.plan();self.assertIn("licence",prompt(self.p,"produire"))
        self.assertEqual(import_files(self.p,[self.result()],"produire"),3)
        self.assertTrue((self.p/"resultats/sources_application.zip").is_file())
        accept(self.p);self.assertEqual(snapshot(self.p)["status"],"done")
        correct(self.p,"Corriger les licences", "produire")
        z,_=export(self.p,"produire")
        with zipfile.ZipFile(z) as f:self.assertIn("resultats_precedents/sources_application.zip",f.namelist())
    def test_missing_guide(self):
        self.plan()
        with self.assertRaises(ValueError):import_files(self.p,[self.result(missing=True)],"produire")
        self.assertEqual(load(self.p)["phase"],"valide")
    def test_no_unsafe_nested_archive(self):
        self.plan()
        with self.assertRaises(ValueError):import_files(self.p,[self.result(unsafe=True)],"produire")
    def test_shared_queue(self):
        self.plan();job=enqueue(self.p,"produire",self.root/"shared")
        shutil.copy2(self.result(),job/"livrables.zip")
        write_json(job/"status.json",{"id":job.name,"state":"completed","sha256":digest(job/"livrables.zip")})
        self.assertTrue(pending_status(self.p,self.root/"shared")[1])
        self.assertEqual(load(self.p)["phase"],"resultat_a_verifier")
if __name__=="__main__":unittest.main()

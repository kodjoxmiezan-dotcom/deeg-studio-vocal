import tempfile, unittest, subprocess
from pathlib import Path
from muse_studio import *

class TestMission(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); self.source=self.root/"cours.txt"; self.source.write_text("Leçon 1"); self.p=create(ATELIERS[0],"Réalise une capsule.",[self.source],self.root/"missions")
    def tearDown(self): self.temp.cleanup()
    def build(self):
        for f in documents(self.p):f.write_text("# Document de travail suffisamment long",encoding="utf-8")
    def test_sources(self): self.assertEqual(next((self.p/"sources").iterdir()).read_text(),"Leçon 1")
    def test_validation(self):
        with self.assertRaises(ValueError):prompt(self.p,"produire")
        self.build(); approve(self.p); self.assertTrue(is_validated(self.p)); documents(self.p)[0].write_text("modification"); self.assertFalse(is_validated(self.p))
    def test_correction(self):
        self.build(); approve(self.p); correct(self.p,"Réduire la dictée"); self.assertFalse(is_validated(self.p)); self.assertIn("Réduire la dictée",prompt(self.p,"preparer"))
    def test_no_consent(self):
        with self.assertRaises(ValueError):run_code(self.p,"preparer",False,executable="mock")
    def test_preparation(self):
        def runner(args,**kw):
            self.assertEqual(args[1],"exec"); self.assertNotIn("--yolo",args); self.assertFalse(kw.get("shell"))
            self.build(); return subprocess.CompletedProcess(args,0,"OK","")
        self.assertIn("prêts",run_code(self.p,"preparer",True,executable="mock",runner=runner)); self.assertEqual(load(self.p)["phase"],"a_valider")
    def test_false_success(self):
        def runner(args,**kw):return subprocess.CompletedProcess(args,0,"OK","")
        with self.assertRaises(RuntimeError):run_code(self.p,"preparer",True,executable="mock",runner=runner)
    def test_production_acceptance(self):
        self.build(); approve(self.p)
        def runner(args,**kw):
            (self.p/"resultats"/"capsule.mp4").write_bytes(b"fichier de test")
            return subprocess.CompletedProcess(args,0,"OK","")
        run_code(self.p,"produire",True,executable="mock",runner=runner); accept(self.p); self.assertEqual(load(self.p)["phase"],"termine")
    def test_doc_and_audio(self):
        for a in ATELIERS[1:]:
            p=create(a,"produire",root=self.root/"missions")
            self.assertEqual(len(documents(p)),1)
            self.assertNotIn("storyboard.md",prompt(p,"preparer"))
if __name__=="__main__":unittest.main()

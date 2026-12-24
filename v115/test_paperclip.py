import json,tempfile,unittest,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from muse_studio import *
from paperclip_bridge import Paperclip,snapshot
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def handle_request(self):
        n=int(self.headers.get("Content-Length","0"))
        b=json.loads(self.rfile.read(n)) if n else {}
        self.server.calls.append((self.command,self.path,b,self.headers.get("Authorization")))
        if self.command=="GET": data=self.server.issues
        elif self.command=="POST":
            data={"id":"issue-1",**b};self.server.issues.append(data)
        else:
            data=self.server.issues[0];data.update(b)
        self.send_response(200);self.send_header("Content-Type","application/json");self.end_headers();self.wfile.write(json.dumps(data).encode())
    do_GET=do_POST=do_PATCH=handle_request

class TestPaperclip(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.p=create(ATELIERS[0],"MISSION ULTRA PRIVEE",root=self.root/"missions")
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.server.calls=[];self.server.issues=[]
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.pc=Paperclip("http://127.0.0.1:"+str(self.server.server_port),"company-1","secret-test")
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def test_api_lifecycle_no_duplicate_or_private_content(self):
        self.pc.sync(self.p,snapshot(self.p));self.pc.sync(self.p,snapshot(self.p))
        self.assertEqual(sum(c[0]=="POST" for c in self.server.calls),1)
        self.assertEqual(len(self.server.calls),3)
        self.assertNotIn("MISSION ULTRA PRIVEE",json.dumps(self.server.issues))
        self.assertNotIn("secret-test",(self.p/"paperclip.json").read_text())
        self.assertEqual(self.server.issues[0]["visibility"],"private")
        self.assertTrue(all(c[3]=="Bearer secret-test" for c in self.server.calls))
        job=enqueue(self.p,"preparer",self.root/"shared")
        self.pc.sync(self.p,snapshot(self.p));self.assertEqual(self.server.issues[0]["status"],"in_progress")
        write_json(job/"status.json",{"id":job.name,"state":"blocked"})
        self.pc.sync(self.p,snapshot(self.p));self.assertEqual(self.server.issues[0]["status"],"blocked")
        for key in PLANS[ATELIERS[0]]:
            (self.p/"validation"/(key+".md")).write_text("Document complet à valider manuellement.")
        s=load(self.p);s.pop("pending");s["phase"]="a_valider";write_json(self.p/"mission.json",s)
        self.pc.sync(self.p,snapshot(self.p));self.assertEqual(self.server.issues[0]["status"],"in_review")
        approve(self.p)
        f=self.root/"film.mp4";f.write_bytes(b"simulation")
        import_files(self.p,[f],"produire")
        self.assertEqual(snapshot(self.p)["status"],"in_review")
        accept(self.p);self.pc.sync(self.p,snapshot(self.p));self.assertEqual(self.server.issues[0]["status"],"done")
    def test_recover_mapping(self):
        self.pc.sync(self.p,snapshot(self.p));(self.p/"paperclip.json").unlink()
        self.pc.sync(self.p,snapshot(self.p))
        self.assertEqual(sum(c[0]=="POST" for c in self.server.calls),1)
    def test_reject_insecure_remote(self):
        with self.assertRaises(ValueError):Paperclip("http://example.org","company","token")
    def test_reject_url_credentials(self):
        with self.assertRaises(ValueError):Paperclip("https://user:pass@example.org","company","token")
if __name__=="__main__":unittest.main()

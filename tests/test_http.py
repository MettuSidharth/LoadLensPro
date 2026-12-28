import json,threading,unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from loadlens_pro.serve import make_server
class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=make_server(0);cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start()
        cls.url=f"http://127.0.0.1:{cls.s.server_port}"
    @classmethod
    def tearDownClass(cls):cls.s.shutdown();cls.s.server_close();cls.t.join(3)
    def test_index(self):
        with urlopen(self.url) as r:self.assertIn(b"LoadLens Pro",r.read())
    def test_computed_outputs(self):
        for d,n,slots in [("appliance_be",822,823),("whole_home_fr",8337,8648)]:
            with urlopen(f"{self.url}/api/{d}/results") as r:
                x=json.load(r);self.assertEqual(x["point"]["Fixed ML"]["n"],n)
                self.assertEqual(len(x["rows"]),slots);self.assertEqual(len(x["point"]),10)
                self.assertEqual(sum(row["actual"] is not None for row in x["rows"]),n)
    def test_runtime_provenance(self):
        with urlopen(self.url+"/api/provenance") as r:self.assertEqual(json.load(r)["whole_home_fr"]["source_rows"],2075259)
        with urlopen(self.url+"/api/whole_home_fr/runtime") as r:self.assertEqual(json.load(r)["weekly_refit_count"],51)
    def test_assets(self):
        for p in ("/style.css","/app.js"):
            with urlopen(self.url+p) as r:self.assertGreater(len(r.read()),1000)
    def test_path_allowlist(self):
        for p in ("/data/whole_home_fr.csv.gz","/../requirements.txt","/api/not_a_series/results"):
            with self.assertRaises(HTTPError) as c:urlopen(self.url+p)
            self.assertEqual(c.exception.code,404)

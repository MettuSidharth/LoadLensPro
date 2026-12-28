"""Loopback-only dashboard, explicit static paths and computed dataset outputs."""
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
PAGES={
 "/":(ROOT/"web/index.html","text/html; charset=utf-8"),"/style.css":(ROOT/"web/style.css","text/css; charset=utf-8"),
 "/app.js":(ROOT/"web/app.js","application/javascript; charset=utf-8"),"/api/provenance":(ROOT/"data/provenance.json","application/json")}
for dataset in ("appliance_be","whole_home_fr"):
    for suffix in ("results","runtime"):
        PAGES[f"/api/{dataset}/{suffix}"]=(ROOT/"data"/f"{dataset}_{suffix}.json","application/json")
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        item=PAGES.get(urlsplit(self.path).path)
        if not item:self.send_error(404);return
        path,mime=item
        if not path.is_file():self.send_error(503,"Generate data and results first");return
        content=path.read_bytes()
        self.send_response(200);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(content)))
        self.send_header("X-Content-Type-Options","nosniff");self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(content)
def make_server(port=8789):return ThreadingHTTPServer(("127.0.0.1",port),Handler)
def main():
    p=ArgumentParser();p.add_argument("--port",type=int,default=8789);a=p.parse_args()
    with make_server(a.port) as s:
        print(f"LoadLens Pro — http://127.0.0.1:{s.server_port}",flush=True);s.serve_forever()
if __name__=="__main__":main()

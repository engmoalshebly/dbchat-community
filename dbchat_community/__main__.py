"""CLI and loopback-only browser preview."""
from __future__ import annotations
import argparse
import json
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3

from .core import ask, create_example_db

PAGE = Path(__file__).with_name("index.html")


def serve(db: Path, port: int, today: date, model: bool) -> None:
    host = f"127.0.0.1:{port}"
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status: int, body: dict) -> None:
            data=json.dumps(body,ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def allowed_host(self) -> bool:
            return self.headers.get("Host") in (host, f"localhost:{port}")

        def do_GET(self) -> None:
            if not self.allowed_host() or self.path!="/":
                self.send_error(404)
                return
            data=PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            if self.path!="/ask" or not self.allowed_host():
                self.send_json(404,{"ok":False,"message":"Not found"})
                return
            origin=self.headers.get("Origin")
            if origin not in (f"http://{host}", f"http://localhost:{port}"):
                self.send_json(403,{"ok":False,"message":"Forbidden"})
                return
            if self.headers.get_content_type()!="application/json":
                self.send_json(415,{"ok":False,"message":"Expected JSON"})
                return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=4096: raise ValueError()
                value=json.loads(self.rfile.read(length))
                if not isinstance(value,dict): raise ValueError()
                result=ask(db,value.get("question"),today=today,model=model)
            except (TypeError,ValueError):
                self.send_json(400,{"ok":False,"message":"Invalid request"})
                return
            except sqlite3.Error:
                self.send_json(422,{"ok":False,"message":"Database is unavailable or not compatible with the sample schema."})
                return
            self.send_json(200,result)

        def log_message(self, format: str, *args: object) -> None:
            # Do not log request content or database values.
            return

    print(f"DBChat Community preview: http://{host}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()


def main() -> None:
    p=argparse.ArgumentParser(description="DBChat Community preview: bilingual read-only analytics")
    p.add_argument("--db",type=Path,default=Path("demo.db"))
    p.add_argument("--today",type=date.fromisoformat,default=date(2026,12,1),help="Reference date for relative date questions")
    p.add_argument("--ollama",action="store_true",help="Opt in to local Ollama intent classification (qwen2.5:3b)")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("init",help="Create fictional demo database; never overwrite")
    single=sub.add_parser("ask",help="Ask a supported analytical question")
    single.add_argument("question")
    web=sub.add_parser("serve",help="Serve local browser UI")
    web.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    if args.command=="init":
        create_example_db(args.db)
        print(f"Created {args.db}")
    elif args.command=="ask":
        print(json.dumps(ask(args.db,args.question,today=args.today,model=args.ollama),ensure_ascii=False,indent=2))
    else:
        serve(args.db,args.port,args.today,args.ollama)

if __name__=="__main__":
    main()

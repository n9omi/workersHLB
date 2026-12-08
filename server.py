"""Same-origin WSGI ciphertext relay. The steward keeps the private key offline."""
import base64
import hashlib
import json
import os
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
STATE = Path(os.getenv("SURVEY_STATE", "state"))
DATABASE = STATE / "sealed.sqlite3"
PUBLIC = Path(os.getenv("SURVEY_PUBLIC_KEY", "public.json"))
EMPTY = {"counts": [0] * 5, "released": None}


def initialize():
    os.umask(0o077)
    STATE.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE) as db:
        db.execute("create table if not exists envelopes(id text primary key, envelope text not null)")


def public_key():
    path = PUBLIC if PUBLIC.is_file() else STATE / "public.json"
    key = json.loads(path.read_bytes())["spki"]
    if not base64.b64decode(key, validate=True):
        raise ValueError("Missing public key")
    return json.dumps({"spki":key}).encode()


def route(env):
    path, method = env["PATH_INFO"], env["REQUEST_METHOD"]
    if method == "GET":
        if path in ("/", "/app.js"):
            file, mime = ("index.html","text/html; charset=utf-8") if path == "/" else ("app.js","application/javascript")
            return "200 OK", mime, (ROOT/file).read_bytes()
        if path == "/results":
            results = STATE/"release.json"
            return "200 OK", "application/json", results.read_bytes() if results.exists() else json.dumps(EMPTY).encode()
        if path in ("/key","/health"):
            key = public_key()
            return "200 OK", "application/json", key if path == "/key" else b'{"ready":true}'
    if method == "POST" and path == "/submit":
        public_key()
        try:
            n = int(env.get("CONTENT_LENGTH") or 0)
            if env.get("CONTENT_TYPE","").split(";")[0] != "application/json" or not 0 < n <= 24000:
                raise ValueError()
            data = json.loads(env["wsgi.input"].read(n))
            if not isinstance(data,dict) or set(data) != {"iv","body","wrapped"}:
                raise ValueError()
            iv,body,wrapped = (base64.b64decode(data[k],validate=True) for k in ("iv","body","wrapped"))
            if len(iv)!=12 or len(wrapped)!=384 or not 16<len(body)<16000:
                raise ValueError()
        except (ValueError, TypeError):
            return "400 Bad Request","text/plain",b"Invalid envelope"
        receipt = hashlib.sha256(iv+wrapped+body).hexdigest()
        with sqlite3.connect(DATABASE) as db:
            db.execute("insert or ignore into envelopes values (?,?)",(receipt,json.dumps(data)))
        return "204 No Content","text/plain",b""
    return "404 Not Found","text/plain",b""


def application(env, start_response):
    try:
        status,mime,body = route(env)
    except (OSError, ValueError, KeyError, sqlite3.Error):
        status,mime,body = "503 Service Unavailable","text/plain",b"Service unavailable"
    start_response(status,[("Content-Type",mime),("Cache-Control","no-store"),("Referrer-Policy","no-referrer"),
        ("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")])
    return [body]


initialize()
if __name__ == "__main__":
    from wsgiref.simple_server import WSGIRequestHandler, make_server
    class QuietHandler(WSGIRequestHandler):
        def log_message(self,*args):
            pass
    make_server("127.0.0.1",int(os.getenv("PORT","8000")),application,handler_class=QuietHandler).serve_forever()

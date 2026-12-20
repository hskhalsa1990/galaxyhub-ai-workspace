#!/usr/bin/env python3
"""GalaxyHub backend: a small JSON API for the dashboard (standard library only).

GET  /           name, version, status
GET  /health     liveness check
GET  /version    version from config/config.conf
GET  /modules    module scripts found in modules/
GET  /projects   folders in projects/ with their README title
GET  /memory     notes kept by the AI Memory module
GET  /vault?q=   Knowledge Vault notes (newest first), filtered by text if q is given
GET  /chats      saved chat transcripts (newest first); GET /chats/NAME reads one
GET  /prompts    prompt names; GET /prompts/NAME returns one prompt
POST /memory     {"text": "..."} adds a note (same file the AI Memory menu uses)
DELETE /memory/N removes note number N
POST /chat       {"provider": "ollama|openrouter", "messages": [{"role","content"}...]}

Environment:
    GALAXYHUB_HOME    base folder (default ~/storage/shared/GalaxyHub)
    GALAXYHUB_HOST    bind address (default 127.0.0.1; use 0.0.0.0 to share on your network)
    GALAXYHUB_PORT    port (default 8000, or PORT= in config/galaxyhub.conf)
    GALAXYHUB_ORIGINS comma-separated origins allowed by CORS
                      (default http://localhost:8080,http://127.0.0.1:8080)

Safety checks: POST and DELETE need Content-Type application/json and are refused when the browser
says they come from an origin that is not allowed. While the API listens on this device only,
the Host header must be localhost, 127.0.0.1 or ::1.
"""
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.environ.get("GALAXYHUB_HOME") or os.path.expanduser("~/storage/shared/GalaxyHub")
sys.path.insert(0, os.path.join(BASE, "core"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core"))

MAX_BODY = 64 * 1024
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")
BIND_HOST = os.environ.get("GALAXYHUB_HOST", "127.0.0.1")
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get(
    "GALAXYHUB_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080").split(",") if o.strip()]


def conf_value(path, key, default=""):
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith(key + "="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return default


def get_version():
    return conf_value(os.path.join(BASE, "config", "config.conf"), "VERSION", "unknown")


def list_modules():
    folder = os.path.join(BASE, "modules")
    try:
        return sorted(n[:-3] for n in os.listdir(folder) if n.endswith(".sh"))
    except OSError:
        return []


def list_projects():
    folder = os.path.join(BASE, "projects")
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for name in names:
        path = os.path.join(folder, name)
        if not os.path.isdir(path):
            continue
        title = name
        try:
            with open(os.path.join(path, "README.md"), encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("# "):
                        title = line[2:].strip()
                        break
        except OSError:
            pass
        out.append({"name": name, "title": title})
    return out


def read_memory():
    notes = []
    try:
        with open(os.path.join(BASE, "data", "memory", "notes.txt"), encoding="utf-8") as fh:
            for line in fh:
                ts, _, text = line.rstrip("\n").partition("|")
                if text:
                    notes.append({"time": ts, "text": text})
    except OSError:
        pass
    return notes


def _vault_entries():
    """Vault notes newest first: [{file, title, date, link, text}]"""
    folder = os.path.join(BASE, "data", "vault")
    try:
        names = [n for n in os.listdir(folder) if n.endswith(".md")]
    except OSError:
        return []
    names.sort(key=lambda n: os.path.getmtime(os.path.join(folder, n)), reverse=True)
    out = []
    for name in names:
        try:
            with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as fh:
                text = fh.read(20000)
        except OSError:
            continue
        title, date, link = name[:-3], "", ""
        for line in text.splitlines()[:6]:
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("Date: "):
                date = line[6:].strip()
            elif line.startswith("Link: "):
                link = line[6:].strip()
        out.append({"file": name, "title": title, "date": date, "link": link, "text": text})
    return out


def search_vault(query, limit=50):
    q = query.lower().strip()
    hits = []
    for e in _vault_entries():
        if not q or q in e["text"].lower() or q in e["title"].lower():
            hits.append({k: e[k] for k in ("file", "title", "date", "link")})
        if len(hits) >= limit:
            break
    return hits


def list_chats():
    folder = os.path.join(BASE, "data", "chats")
    try:
        names = sorted((n for n in os.listdir(folder) if n.endswith(".md") and _safe_chat_name(n)), reverse=True)
    except OSError:
        return []
    return names[:200]


def read_chat(name):
    if not _safe_chat_name(name):
        raise KeyError(name)
    try:
        with open(os.path.join(BASE, "data", "chats", name), encoding="utf-8", errors="replace") as fh:
            return fh.read(200000)
    except OSError:
        raise KeyError(name)


def _safe_chat_name(name):
    import re
    return bool(re.fullmatch(r"[0-9]{8}_[0-9]{6}_[a-z]+\.md", name))


def _safe_prompt_name(name):
    import re
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]{0,79}", name)) and ".." not in name


def list_prompts():
    folder = os.path.join(BASE, "data", "prompts")
    try:
        return sorted(n[:-3] for n in os.listdir(folder) if n.endswith(".md") and _safe_prompt_name(n[:-3]))
    except OSError:
        return []


def read_prompt(name):
    if not _safe_prompt_name(name):
        raise KeyError(name)
    try:
        with open(os.path.join(BASE, "data", "prompts", name + ".md"), encoding="utf-8", errors="replace") as fh:
            return fh.read(MAX_BODY)
    except OSError:
        raise KeyError(name)


def _write_context(notes):
    mem = os.path.join(BASE, "data", "memory")
    os.makedirs(mem, exist_ok=True)
    with open(os.path.join(mem, "notes.txt"), "w", encoding="utf-8") as fh:
        for n in notes:
            fh.write("%s|%s\n" % (n["time"], n["text"]))
    with open(os.path.join(mem, "ai_context.md"), "w", encoding="utf-8") as fh:
        fh.write("# GalaxyHub AI memory\n\nNotes the user asked to keep. Refer to them when relevant.\n\n")
        for n in notes:
            fh.write("- [%s] %s\n" % (n["time"], n["text"]))


def add_note(text):
    from datetime import datetime
    # same cleaning as ai_memory.sh: control characters (ESC included) and "|" become spaces
    text = " ".join(re.sub(r"[\x00-\x1f\x7f|]", " ", text).split())
    if not text or len(text) > 500:
        raise ValueError("note must be 1 to 500 characters")
    notes = read_memory()
    notes.append({"time": datetime.now().strftime("%Y-%m-%d_%H:%M"), "text": text})
    _write_context(notes)
    return notes


def delete_note(number):
    notes = read_memory()
    if not 1 <= number <= len(notes):
        raise IndexError("no such note")
    del notes[number - 1]
    _write_context(notes)
    return notes


def run_chat(provider, messages):
    import chat_client  # imported late so the API still starts if it is missing
    conf = os.path.join(BASE, "config", "ai.conf")
    model = conf_value(conf, provider.upper() + "_MODEL", chat_client.DEFAULT_MODELS[provider])
    use_memory = conf_value(conf, "USE_MEMORY", "yes") != "no"
    ask = chat_client.ask_ollama if provider == "ollama" else chat_client.ask_openrouter
    return ask(model, chat_client.build_messages(messages, use_memory)), model


def host_name(header):
    """Host header without the port: 'localhost:8000' -> 'localhost', '[::1]:8000' -> '::1'."""
    header = (header or "").strip().lower()
    if header.startswith("["):
        return header[1:].split("]", 1)[0]
    return header.rsplit(":", 1)[0] if header.count(":") == 1 else header


class GalaxyHubHandler(BaseHTTPRequestHandler):
    server_version = "GalaxyHub/7"
    timeout = 30  # seconds; a stalled client cannot hold a thread forever

    def _guard(self, changes_data):
        """Refuse requests that a web page in your browser could send behind your back.

        - Host check: while the API listens only on this device, the Host header must name this
          device. This stops DNS-rebinding, where a hostile site's name is pointed at 127.0.0.1.
        - Origin check: a browser always sends Origin on cross-site requests. A request that
          changes data (POST, DELETE) from an origin that is not on the allowed list is refused.
          Tools such as curl send no Origin and still work.
        Returns True if the request may continue; otherwise sends the error and returns False.
        """
        if BIND_HOST in LOOPBACK_HOSTS and host_name(self.headers.get("Host")) not in LOOPBACK_HOSTS:
            self._send_json({"error": "Unexpected Host header"}, 403)
            return False
        if changes_data:
            origin = self.headers.get("Origin")
            if origin is not None and origin not in ALLOWED_ORIGINS:
                self._send_json({"error": "Origin not allowed"}, 403)
                return False
        return True

    def _cors(self):
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _send_json(self, data, status=200):
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    def _read_json(self):
        """Parse the JSON object body, or send the error and return None."""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json({"error": "Bad Content-Length"}, 400)
            return None
        if length <= 0 or length > MAX_BODY:
            self._send_json({"error": "Body must be 1 to %d bytes" % MAX_BODY},
                            413 if length > MAX_BODY else 400)
            return None
        try:
            data = json.loads(self.rfile.read(length))
        except ValueError:
            data = None
        if not isinstance(data, dict):
            self._send_json({"error": "Body must be a JSON object"}, 400)
            return None
        return data

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        if not self._guard(False):
            return
        path = self.path.split("?", 1)[0]
        if path == "/":
            self._send_json({"name": "GalaxyHub", "version": get_version(), "status": "Running"})
        elif path == "/health":
            self._send_json({"status": "OK"})
        elif path == "/version":
            self._send_json({"version": get_version()})
        elif path == "/modules":
            self._send_json({"modules": list_modules()})
        elif path == "/projects":
            self._send_json({"projects": list_projects()})
        elif path == "/memory":
            self._send_json({"notes": read_memory()})
        elif path == "/vault":
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query).get("q", [""])[0][:200]
            self._send_json({"notes": search_vault(q)})
        elif path == "/chats":
            self._send_json({"chats": list_chats()})
        elif path.startswith("/chats/"):
            from urllib.parse import unquote
            try:
                name = unquote(path[len("/chats/"):])
                self._send_json({"name": name, "text": read_chat(name)})
            except KeyError:
                self._send_json({"error": "No such chat"}, 404)
        elif path == "/prompts":
            self._send_json({"prompts": list_prompts()})
        elif path.startswith("/prompts/"):
            from urllib.parse import unquote
            name = unquote(path[len("/prompts/"):])
            try:
                self._send_json({"name": name, "text": read_prompt(name)})
            except KeyError:
                self._send_json({"error": "No such prompt"}, 404)
        else:
            self._send_json({"error": "Not Found"}, 404)

    def do_DELETE(self):
        if not self._guard(True):
            return
        path = self.path.split("?", 1)[0]
        if not path.startswith("/memory/") or not path[8:].isdigit():
            return self._send_json({"error": "Not Found"}, 404)
        try:
            notes = delete_note(int(path[8:]))
        except IndexError:
            return self._send_json({"error": "No such note"}, 404)
        self._send_json({"notes": notes})

    def do_POST(self):
        if not self._guard(True):
            return
        # JSON only. A plain-text body is what a hostile page can send without a CORS preflight.
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            return self._send_json({"error": "Content-Type must be application/json"}, 415)
        path = self.path.split("?", 1)[0]
        if path == "/memory":
            data = self._read_json()
            if data is None:
                return
            text = data.get("text")
            if not isinstance(text, str):
                return self._send_json({"error": "text must be a string"}, 400)
            try:
                return self._send_json({"notes": add_note(text)}, 201)
            except ValueError as exc:
                return self._send_json({"error": str(exc)}, 400)
        if path != "/chat":
            return self._send_json({"error": "Not Found"}, 404)
        data = self._read_json()
        if data is None:
            return
        provider = data.get("provider", "ollama")
        messages = data.get("messages")
        if provider not in ("ollama", "openrouter"):
            return self._send_json({"error": "provider must be ollama or openrouter"}, 400)
        if not isinstance(messages, list) or not messages or not all(
                isinstance(m, dict) and m.get("role") in ("user", "assistant")
                and isinstance(m.get("content"), str) for m in messages):
            return self._send_json({"error": "messages must be a list of user/assistant messages"}, 400)
        try:
            answer, model = run_chat(provider, messages)
        except Exception as exc:  # noqa: BLE001 - report provider failures as JSON
            import chat_client
            return self._send_json({"error": chat_client.explain_error(exc, provider)}, 502)
        self._send_json({"provider": provider, "model": model, "answer": answer})


def make_server(host, port):
    return ThreadingHTTPServer((host, port), GalaxyHubHandler)


def main():
    host = BIND_HOST
    port = int(os.environ.get("GALAXYHUB_PORT")
               or conf_value(os.path.join(BASE, "config", "galaxyhub.conf"), "PORT", "8000"))
    server = make_server(host, port)
    print("GalaxyHub Backend Running on http://%s:%d" % (host, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

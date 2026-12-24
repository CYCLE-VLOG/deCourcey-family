#!/usr/bin/env python3
"""Static server for the family tree landing page + /api/suggest-edit endpoint.

Serves /Users/mythosheaton/decourceyFamilyResearch/landing on 127.0.0.1:8899 (the
Tailscale serve root already proxies here) and accepts multipart form
submissions from the "Suggest an edit" dialog. Each submission is saved under
~/decourceyFamilyResearch/suggestions/ and emailed to EMAIL_ADDRESS via Gmail SMTP
credentials in ~/.hermes/.env.
"""

import email
import json
import mimetypes
import os
import re
import shutil
import smtplib
import ssl
import sys
import threading
import time
import uuid
from collections import defaultdict, deque
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

PORT = 8899
HOST = "127.0.0.1"
LANDING = Path(__file__).resolve().parent
SUGGESTIONS = LANDING.parent / "suggestions"
APPROVALS = LANDING.parent / "approvals"
REF_MAP = LANDING.parent / "ref-map.json"  # local-only: public panel ref -> person name
ENV_FILE = Path.home() / ".hermes" / ".env"

MAX_REQUEST = 30 * 1024 * 1024
MAX_FILES = 5
MAX_FILE = 15 * 1024 * 1024
MAX_TOTAL_FILES = 25 * 1024 * 1024
MAX_MESSAGE = 8000
ALLOWED_EXT = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".avif",
    ".tif", ".tiff", ".bmp", ".pdf",
}
RATE_WINDOW = 3600
RATE_MAX_IP = 12
RATE_MAX_TOTAL = 60

_rate = defaultdict(deque)
_rate_lock = threading.Lock()


def ref_name(ref):
    """Resolve a public panel ref (REF-012) to the person's name from the local map.

    Pages send only the opaque panel ref; the name is looked up here so it never
    travels through the public site.
    """
    try:
        data = json.loads(REF_MAP.read_text(encoding="utf-8"))
        entry = data.get("refs", {}).get(ref) or {}
        if entry.get("name"):
            return entry["name"]
        return (data.get("persons", {}).get(ref) or "")
    except (OSError, ValueError):
        return ""


def load_env(path=ENV_FILE):
    env = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    except OSError as exc:
        print(f"env load failed: {exc}", file=sys.stderr)
    return env


def safe_name(name, fallback="file"):
    base = os.path.basename(name or "")
    base = re.sub(r"[^A-Za-z0-9._ -]+", "_", base).strip(" ._")
    if not base:
        base = fallback
    return base[:120]


def rate_ok(ip):
    now = time.time()
    with _rate_lock:
        q = _rate[ip]
        while q and q[0] < now - RATE_WINDOW:
            q.popleft()
        total = sum(len(v) for v in _rate.values())
        if len(q) >= RATE_MAX_IP or total >= RATE_MAX_TOTAL:
            return False
        q.append(now)
        return True


def walk_parts(body, boundary):
    delim = b"--" + boundary
    chunks = body.split(delim)
    for chunk in chunks[1:]:
        if chunk.startswith(b"--"):
            break
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]
        if chunk.endswith(b"\r\n"):
            chunk = chunk[:-2]
        head, sep, data = chunk.partition(b"\r\n\r\n")
        if not sep:
            head, sep, data = chunk.partition(b"\n\n")
        if not sep:
            continue
        msg = email.message_from_bytes(head + b"\r\n\r\n")
        disp = msg.get("Content-Disposition", "")
        name = msg.get_param("name", header="Content-Disposition")
        filename = msg.get_param("filename", header="Content-Disposition")
        if isinstance(name, tuple):
            name = email.utils.collapse_rfc2231_value(name)
        if isinstance(filename, tuple):
            filename = email.utils.collapse_rfc2231_value(filename)
        ctype = msg.get_content_type()
        yield name, filename, ctype, data


class Handler(BaseHTTPRequestHandler):
    server_version = "FamilyTree/1.0"

    def log_message(self, fmt, *args):
        print("%s %s" % (self.address_string(), fmt % args), file=sys.stderr, flush=True)

    def send_json(self, status, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        parsed = urlparse(self.path)
        rel = unquote(parsed.path)
        if rel.startswith("/api/"):
            if rel == "/api/health":
                return self.send_json(200, {"ok": True})
            return self.send_json(404, {"ok": False, "error": "not found"})
        if rel in ("", "/"):
            rel = "/index.html"
        # Refuse dotfiles, traversal, directory jumps
        parts = [p for p in rel.split("/") if p not in ("", ".")]
        if any(p.startswith(".") or p == ".." for p in parts):
            return self.send_json(403, {"ok": False, "error": "forbidden"})
        target = (LANDING / Path(*parts)).resolve()
        try:
            target.relative_to(LANDING)
        except ValueError:
            return self.send_json(403, {"ok": False, "error": "forbidden"})
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            return self.send_json(404, {"ok": False, "error": "not found"})
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        try:
            st = target.stat()
        except OSError:
            return self.send_json(404, {"ok": False, "error": "not found"})
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(st.st_size))
        self.send_header("Last-Modified", self.date_time_string(st.st_mtime))
        self.send_header("X-Content-Type-Options", "nosniff")
        if target.name.endswith(".html"):
            self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with target.open("rb") as fh:
                shutil.copyfileobj(fh, self.wfile)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        if urlparse(self.path).path != "/api/suggest-edit":
            return self.send_json(404, {"ok": False, "error": "not found"})
        ip = self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()
        if not rate_ok(ip):
            return self.send_json(429, {"ok": False, "error": "Too many submissions. Please try again later."})

        ctype = self.headers.get("Content-Type", "")
        m = re.search(r'boundary=(?:"([^"]+)"|([^;]+))', ctype)
        if not ctype.startswith("multipart/form-data") or not m:
            return self.send_json(400, {"ok": False, "error": "Expected a multipart form submission."})
        boundary = (m.group(1) or m.group(2)).strip().encode("utf-8", "replace")
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            return self.send_json(400, {"ok": False, "error": "Empty submission."})
        if length > MAX_REQUEST:
            return self.send_json(413, {"ok": False, "error": "Attachment(s) too large (25 MB total max)."})
        body = self.rfile.read(length)

        fields = {}
        files = []
        try:
            for name, filename, part_type, data in walk_parts(body, boundary):
                if filename:
                    files.append({"filename": filename, "type": part_type, "data": data})
                elif name:
                    fields[name] = data.decode("utf-8", "replace").strip()
        except Exception as exc:  # malformed body
            print(f"multipart parse error: {exc}", file=sys.stderr)
            return self.send_json(400, {"ok": False, "error": "Could not read the form. Please try again."})

        # Honeypot — silently accept and drop
        if fields.get("website"):
            return self.send_json(200, {"ok": True})
        if fields.get("company_url") or fields.get("fax"):
            return self.send_json(200, {"ok": True})

        person_id = fields.get("person_id", "")[:64]
        person_name = (ref_name(person_id) or fields.get("person_name", ""))[:200]
        sender_name = fields.get("sender_name", "")[:160]
        sender_email = fields.get("sender_email", "")[:200]
        message = fields.get("message", "").strip()
        consent = fields.get("consent", "").strip()[:32]
        if consent not in ("", "approved"):
            consent = ""
        if len(message) > MAX_MESSAGE:
            return self.send_json(400, {"ok": False, "error": "Message is too long (8,000 characters max)."})
        if not message and not files and consent != "approved":
            return self.send_json(400, {"ok": False, "error": "Please describe the suggested change or attach a file."})
        if len(files) > MAX_FILES:
            return self.send_json(400, {"ok": False, "error": "Please attach no more than 5 files."})
        total = 0
        cleaned = []
        for f in files:
            data = f["data"]
            if not data:
                continue
            if len(data) > MAX_FILE:
                return self.send_json(413, {"ok": False, "error": f"{safe_name(f['filename'])} is too large (15 MB max per file)."})
            total += len(data)
            if total > MAX_TOTAL_FILES:
                return self.send_json(413, {"ok": False, "error": "Attachments are too large (25 MB total max)."})
            ext = Path(f["filename"]).suffix.lower()
            if ext not in ALLOWED_EXT:
                return self.send_json(400, {"ok": False, "error": f"File type not allowed: {safe_name(f['filename'])}. Use an image or PDF."})
            cleaned.append({"filename": safe_name(f["filename"]), "type": f["type"], "data": data})
        files = cleaned

        stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        token = uuid.uuid4().hex[:8]
        ptag = safe_name(person_id, "unknown")
        folder = SUGGESTIONS / f"{stamp}_{ptag}_{token}"
        folder.mkdir(parents=True, exist_ok=False)
        saved_files = []
        for i, f in enumerate(files):
            disk = folder / f"{i + 1:02d}_{f['filename']}"
            disk.write_bytes(f["data"])
            saved_files.append({"filename": f["filename"], "path": str(disk), "bytes": len(f["data"]), "type": f["type"]})

        record = {
            "received_at": stamp + "Z",
            "person_id": person_id,
            "person_name": person_name,
            "message": message,
            "consent": consent,
            "sender_name": sender_name,
            "sender_email": sender_email,
            "files": [{"filename": s["filename"], "bytes": s["bytes"], "path": s["path"]} for s in saved_files],
            "remote": ip,
            "user_agent": self.headers.get("User-Agent", "")[:300],
            "email_sent": False,
        }
        (folder / "submission.json").write_text(json.dumps(record, indent=2), encoding="utf-8")

        if consent == "approved" and person_id:
            try:
                APPROVALS.mkdir(parents=True, exist_ok=True)
                approval = {
                    "person_id": person_id,
                    "person_name": person_name,
                    "approved_at": stamp + "Z",
                    "sender_name": sender_name,
                    "sender_email": sender_email,
                    "submission_folder": str(folder),
                    "remote": ip,
                }
                (APPROVALS / f"{safe_name(person_id, 'unknown')}.json").write_text(
                    json.dumps(approval, indent=2), encoding="utf-8"
                )
            except Exception as exc:
                print(f"approval log write failed: {exc}", file=sys.stderr)

        # Send the email
        env = load_env()
        addr = env.get("EMAIL_ADDRESS")
        password = env.get("EMAIL_PASSWORD")
        host = env.get("EMAIL_SMTP_HOST", "smtp.gmail.com")
        port = int(env.get("EMAIL_SMTP_PORT", "465") or 465)
        email_error = None
        if not (addr and password):
            email_error = "Email credentials are not configured on the server."
        else:
            try:
                msg = EmailMessage()
                who = person_name or person_id or "Unknown person"
                if consent == "approved":
                    msg["Subject"] = f"Family tree PUBLISH APPROVAL — {who}" + (f" (panel {person_id})" if person_id else "")
                else:
                    msg["Subject"] = f"Family tree panel note — {who}" + (f" (panel {person_id})" if person_id else "")
                msg["From"] = addr
                msg["To"] = addr
                if sender_email and "@" in sender_email:
                    msg["Reply-To"] = sender_email
                body_lines = [
                    ("APPROVAL TO PUBLISH — this person approved publishing their full info on the public family tree."
                     if consent == "approved" else
                     "New panel note from the family tree page (bio, photo or correction)."),
                    "",
                    f"Panel case no.: {person_id or 'no id'}",
                    f"Person: {person_name or '(not provided)'}",
                    f"From: {sender_name or '(name not provided)'}" + (f" <{sender_email}>" if sender_email else ""),
                    f"Received: {stamp} UTC",
                    "",
                    "Message:",
                    message or "(no message — attachment only)",
                    "",
                ]
                if saved_files:
                    body_lines.append("Attachments:")
                    for s in saved_files:
                        body_lines.append(f"  - {s['filename']} ({s['bytes']:,} bytes)")
                    body_lines.append("")
                body_lines.append(f"Saved copy: {folder}")
                msg.set_content("\n".join(body_lines))
                for s in saved_files:
                    ctype = s["type"] if s["type"] and s["type"] != "application/octet-stream" else (
                        mimetypes.guess_type(s["filename"])[0] or "application/octet-stream")
                    maintype, _, subtype = ctype.partition("/")
                    if not subtype:
                        maintype, subtype = "application", "octet-stream"
                    raw = Path(s["path"]).read_bytes()
                    msg.add_attachment(raw, maintype=maintype, subtype=subtype, filename=s["filename"])
                ctx = ssl.create_default_context()
                with smtplib.SMTP_SSL(host, port, context=ctx, timeout=45) as smtp:
                    smtp.login(addr, password)
                    smtp.send_message(msg)
                record["email_sent"] = True
                (folder / "submission.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
            except Exception as exc:
                email_error = f"{type(exc).__name__}: {exc}"
                print(f"email send failed: {email_error}", file=sys.stderr, flush=True)

        if email_error:
            return self.send_json(500, {
                "ok": False,
                "error": "Your suggestion was saved but the email could not be sent right now. Please try again shortly.",
            })
        return self.send_json(200, {"ok": True})


def main():
    SUGGESTIONS.mkdir(parents=True, exist_ok=True)
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    httpd.daemon_threads = True
    print(f"serving {LANDING} on http://{HOST}:{PORT} (suggestions -> {SUGGESTIONS})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

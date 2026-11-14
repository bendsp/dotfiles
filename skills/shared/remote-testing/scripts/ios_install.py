#!/usr/bin/env python3
"""Prepare and serve an already signed iOS IPA behind an unguessable URL path."""

import argparse
import html
import json
import os
from pathlib import Path
import plistlib
import re
import secrets
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urlsplit
import zipfile


def ipa_info(ipa):
    with zipfile.ZipFile(ipa) as archive:
        matches = [name for name in archive.namelist()
                   if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", name)]
        if len(matches) != 1:
            raise ValueError("Expected one main app in the IPA")
        info = plistlib.loads(archive.read(matches[0]))
    if "iPhoneOS" not in info.get("CFBundleSupportedPlatforms", []):
        raise ValueError("This is not an iPhoneOS device build")
    return {"bundle": info["CFBundleIdentifier"],
            "build": str(info["CFBundleVersion"]),
            "version": str(info.get("CFBundleShortVersionString", "")),
            "title": info.get("CFBundleDisplayName", info.get("CFBundleName", "App"))}


def atomic_write(path, data):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    temporary.chmod(0o600)
    temporary.replace(path)


def prepare(args):
    origin = args.public_url.rstrip("/")
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.password or parsed.path or parsed.query or parsed.fragment):
        raise ValueError("--public-url must be an HTTPS origin, without a path or credentials")
    info = ipa_info(args.ipa)
    root = args.directory.resolve()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    state_path = root / "install.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    token = state.get("token") or secrets.token_urlsafe(32)
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,}", token):
        raise ValueError("Invalid stored access token")
    # Version each package so an update cannot mix an old manifest with new bytes.
    artifact = "app-" + secrets.token_hex(8) + ".ipa"
    temporary = root / (artifact + ".tmp")
    shutil.copyfile(args.ipa, temporary)
    temporary.chmod(0o600)
    temporary.replace(root / artifact)
    state.update(info, token=token, origin=origin, artifact=artifact,
                 artifacts=state.get("artifacts", []) + [artifact])
    atomic_write(state_path, json.dumps(state).encode())
    print(f"{origin}/{token}/")


def manifest(state):
    base = state["origin"] + "/" + state["token"] + "/"
    return plistlib.dumps({"items": [{
        "assets": [{"kind": "software-package", "url": base + state["artifact"]}],
        "metadata": {"bundle-identifier": state["bundle"],
                     "bundle-version": state["build"],
                     "kind": "software", "title": state["title"]}}]})


def page(state):
    manifest_url = state["origin"] + "/" + state["token"] + "/manifest.plist"
    install_url = "itms-services://?action=download-manifest&url=" + quote(manifest_url, safe="")
    return ("<!doctype html><html lang=en><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            "<meta name=referrer content=no-referrer><title>Install app</title>"
            "<style>body{font:17px system-ui;background:#f5f6f8;color:#182332;"
            "max-width:32rem;margin:12vh auto;padding:24px;line-height:1.5}"
            "h1{font-size:30px;line-height:1.2}a{display:block;background:#22374b;"
            "color:white;text-decoration:none;padding:16px;border-radius:12px;"
            "text-align:center;margin:28px 0}small{color:#475569}</style>"
            f"<h1>{html.escape(state['title'])}</h1>"
            f"<p>Version {html.escape(state['version'])} · Build {html.escape(state['build'])}</p>"
            f"<a href='{html.escape(install_url, quote=True)}'>Install on this iPhone</a>"
            "<p>Open this page in Safari. Tap Install, confirm, then open the app from your Home Screen.</p>"
            "<p>If iOS asks for Developer Mode, enable it in Settings → Privacy &amp; Security, "
            "restart, and confirm.</p><small>Private test build. Keep this link private.</small></html>").encode()


def byte_range(value, size):
    if not value:
        return 0, size - 1, False
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", value)
    if not match or not any(match.groups()) or size == 0:
        raise ValueError("Invalid byte range")
    first, last = match.groups()
    if first:
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
    else:
        length = int(last)
        if length == 0:
            raise ValueError("Empty suffix range")
        start, end = max(0, size - length), size - 1
    if start > end or start >= size:
        raise ValueError("Unsatisfiable byte range")
    return start, end, True


class InstallHandler(BaseHTTPRequestHandler):
    server_version = "InstallPreview"

    def log_message(self, format, *args):
        # BaseHTTPRequestHandler logs the request path, which contains the token.
        pass

    def do_HEAD(self):
        self.respond(head=True)

    def do_GET(self):
        self.respond(head=False)

    def send_headers(self, status, content_type, length, extra=()):
        self.send_response(status)
        for name, value in (("Content-Type", content_type), ("Content-Length", str(length)),
                            ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                            ("X-Content-Type-Options", "nosniff"),
                            ("X-Robots-Tag", "noindex, nofollow"), *extra):
            self.send_header(name, value)
        self.end_headers()

    def respond(self, head):
        root = self.server.install_directory
        try:
            state = json.loads((root / "install.json").read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            self.send_error(404)
            return
        path = urlsplit(self.path).path
        pieces = path.split("/")
        if (len(pieces) != 3 or not secrets.compare_digest(pieces[1].encode(), state["token"].encode())):
            self.send_error(404)
            return
        name = pieces[2]
        if name in ("", "index.html", "manifest.plist"):
            payload = manifest(state) if name == "manifest.plist" else page(state)
            kind = "application/xml" if name == "manifest.plist" else "text/html; charset=utf-8"
            self.send_headers(200, kind, len(payload))
            if not head:
                self.wfile.write(payload)
            return
        if (name not in state["artifacts"] or not re.fullmatch(r"app-[0-9a-f]{16}\.ipa", name)):
            self.send_error(404)
            return
        with (root / name).open("rb") as package:
            size = os.fstat(package.fileno()).st_size
            try:
                start, end, partial = byte_range(self.headers.get("Range"), size)
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            extra = [("Accept-Ranges", "bytes")]
            if partial:
                extra.append(("Content-Range", f"bytes {start}-{end}/{size}"))
            self.send_headers(206 if partial else 200, "application/octet-stream", end - start + 1, extra)
            if not head:
                package.seek(start)
                remaining = end - start + 1
                try:
                    while remaining:
                        chunk = package.read(min(65536, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    pass


def serve(args):
    root = args.directory.resolve()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    server = ThreadingHTTPServer((args.host, args.port), InstallHandler)
    server.install_directory = root
    print(f"Install server listening on {args.host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare", help="Package an already signed device IPA")
    prep.add_argument("--ipa", type=Path, required=True)
    prep.add_argument("--directory", type=Path, required=True)
    prep.add_argument("--public-url", required=True)
    prep.set_defaults(run=prepare)
    host = commands.add_parser("serve", help="Serve only the private install resources")
    host.add_argument("--directory", type=Path, required=True)
    host.add_argument("--host", default="127.0.0.1")
    host.add_argument("--port", type=int, default=3211)
    host.set_defaults(run=serve)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()

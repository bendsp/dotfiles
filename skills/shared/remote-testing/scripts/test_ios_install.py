import argparse
import contextlib
import io
import json
from pathlib import Path
import plistlib
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

import ios_install


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.ipa = self.root / "fixture.ipa"
        self.site = self.root / "site"
        self.make_ipa("1")
        self.prepare()
        self.server = ios_install.ThreadingHTTPServer(("127.0.0.1", 0), ios_install.InstallHandler)
        self.server.install_directory = self.site
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def make_ipa(self, build, platform="iPhoneOS"):
        info = {"CFBundleIdentifier": "test.preview", "CFBundleVersion": build,
                "CFBundleShortVersionString": "1.0", "CFBundleDisplayName": "Preview <App>",
                "CFBundleSupportedPlatforms": [platform]}
        with zipfile.ZipFile(self.ipa, "w") as archive:
            archive.writestr("Payload/Preview.app/Info.plist", plistlib.dumps(info))
            archive.writestr("Payload/Preview.app/payload", bytes(range(256)) * 300)

    def prepare(self):
        with contextlib.redirect_stdout(io.StringIO()):
            ios_install.prepare(argparse.Namespace(ipa=self.ipa, directory=self.site,
                                                  public_url="https://preview.example"))
        self.state = json.loads((self.site / "install.json").read_text())
        self.prefix = "/" + self.state["token"] + "/"

    def get(self, path, **kwargs):
        return urlopen(Request(self.base + path, **kwargs), timeout=3)

    def test_access_control_and_no_directory_leak(self):
        for path in ["/", "/install.json", "/invalid/", self.prefix + "../install.json",
                     self.prefix + "%2e%2e/install.json", self.prefix + "install.json"]:
            with self.assertRaises(HTTPError) as caught:
                self.get(path)
            self.assertEqual(caught.exception.code, 404)
            caught.exception.close()

    def test_manifest_download_chain_and_head(self):
        with self.get(self.prefix) as response:
            page = response.read()
            self.assertIn(b"itms-services://", page)
            self.assertIn(b"Preview &lt;App&gt;", page)
            self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
        with self.get(self.prefix + "manifest.plist") as response:
            item = plistlib.loads(response.read())["items"][0]
        self.assertEqual(item["metadata"]["bundle-identifier"], "test.preview")
        url = item["assets"][0]["url"]
        self.assertEqual(url, "https://preview.example" + self.prefix + self.state["artifact"])
        with self.get(self.prefix + self.state["artifact"]) as response:
            self.assertEqual(response.read(), self.ipa.read_bytes())
        with self.get(self.prefix + self.state["artifact"], method="HEAD") as response:
            self.assertEqual(int(response.headers["Content-Length"]), self.ipa.stat().st_size)
            self.assertEqual(response.read(), b"")

    def test_range_requests(self):
        path = self.prefix + self.state["artifact"]
        data = self.ipa.read_bytes()
        for header, expected in [("bytes=10-19", data[10:20]), ("bytes=-5", data[-5:]),
                                 ("bytes=15-", data[15:])]:
            with self.get(path, headers={"Range": header}) as response:
                self.assertEqual(response.status, 206)
                self.assertEqual(response.read(), expected)
        for header in ["bytes=99999999-", "bytes=9-3", "bytes=-0", "bytes=0-1,5-6"]:
            with self.assertRaises(HTTPError) as caught:
                self.get(path, headers={"Range": header})
            self.assertEqual(caught.exception.code, 416)
            caught.exception.close()

    def test_update_keeps_url_and_existing_package(self):
        old_prefix, old_artifact, old_bytes = self.prefix, self.state["artifact"], self.ipa.read_bytes()
        self.make_ipa("2")
        self.prepare()
        self.assertEqual(self.prefix, old_prefix)
        self.assertNotEqual(self.state["artifact"], old_artifact)
        with self.get(self.prefix + old_artifact) as response:
            self.assertEqual(response.read(), old_bytes)
        with self.get(self.prefix + "manifest.plist") as response:
            self.assertEqual(plistlib.loads(response.read())["items"][0]["metadata"]["bundle-version"], "2")

    def test_reject_simulator(self):
        self.make_ipa("3", "iPhoneSimulator")
        with self.assertRaisesRegex(ValueError, "iPhoneOS"):
            self.prepare()

    def test_reject_non_https_origin(self):
        for origin in ["http://preview.example", "https://user:pass@preview.example",
                       "https://preview.example/path", "https://preview.example?token=x"]:
            with self.assertRaisesRegex(ValueError, "HTTPS origin"):
                ios_install.prepare(argparse.Namespace(ipa=self.ipa, directory=self.site, public_url=origin))


if __name__ == "__main__":
    unittest.main()

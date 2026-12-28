"""Network-free tests for mixamo.py: token location precedence, token parsing, staleness, redaction, the host
guard for the bearer token, the rigging body, error codes and the export. No call reaches Mixamo; nothing here needs
a real token."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("mixamo", HERE / "mixamo.py")
mixamo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mixamo)

FAKE = "eyJfake.header.signature-0123456789"


class TokenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        mixamo._token, mixamo._token_flag = None, None

    def tearDown(self):
        mixamo._token, mixamo._token_flag = None, None
        self.tmp.cleanup()

    def write(self, name, text, age_hours=0):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        stamp = time.time() - age_hours * 3600
        os.utime(path, (stamp, stamp))
        return str(path)

    def test_precedence_flag_then_env_token_then_env_file_then_default(self):
        env = {"MIXAMO_TOKEN": FAKE, "MIXAMO_TOKEN_FILE": "/elsewhere/token"}
        self.assertEqual(mixamo.token_source("/flag/token", env), ("file", "/flag/token"))
        self.assertEqual(mixamo.token_source(None, env), ("env", "MIXAMO_TOKEN"))
        self.assertEqual(mixamo.token_source(None, {"MIXAMO_TOKEN": " ", "MIXAMO_TOKEN_FILE": "/elsewhere/token"}),
                         ("file", "/elsewhere/token"))
        self.assertEqual(mixamo.token_source(None, {}), ("file", os.path.expanduser(mixamo.DEFAULT_TOKEN_FILE)))

    def test_parse_token_forms(self):
        self.assertEqual(mixamo.parse_token(FAKE + "\n"), FAKE)
        self.assertEqual(mixamo.parse_token(f"# comment\n\ntoken={FAKE}\n"), FAKE)
        self.assertEqual(mixamo.parse_token(f"token = Bearer {FAKE}"), FAKE)
        self.assertEqual(mixamo.parse_token(f"Bearer {FAKE}"), FAKE)
        self.assertIsNone(mixamo.parse_token("# only a comment\n\n"))

    def test_fresh_file_loads_and_env_token_strips_bearer(self):
        path = self.write("token", f"token={FAKE}", age_hours=1)
        token, age = mixamo.load_token(path, {})
        self.assertEqual(token, FAKE)
        self.assertLess(age, 2)
        self.assertEqual(mixamo.load_token(None, {"MIXAMO_TOKEN": f"Bearer {FAKE}"}), (FAKE, None))

    def test_stale_missing_and_empty_files_exit_without_the_token(self):
        stale = self.write("stale", FAKE, age_hours=mixamo.MAX_AGE_HOURS + 1)
        empty = self.write("empty", "# nothing\n")
        for path, code in ((stale, "TOKEN_STALE"), (str(self.dir / "absent"), "TOKEN_MISSING"), (empty, "TOKEN_MISSING")):
            with self.assertRaises(SystemExit) as raised:
                mixamo.load_token(path, {})
            self.assertIn(code, str(raised.exception.code))
            self.assertNotIn(FAKE, str(raised.exception.code))

    def test_token_command_never_prints_the_token(self):
        path = self.write("token", FAKE, age_hours=0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mixamo.main(["token", "--token-file", path])
        self.assertIn("TOKEN_OK", out.getvalue())
        self.assertNotIn(FAKE, out.getvalue())

    def test_redact(self):
        self.assertEqual(mixamo.redact(f"echo {FAKE} twice {FAKE}", FAKE), "echo <redacted> twice <redacted>")
        self.assertEqual(mixamo.redact("no token here", None), "no token here")


class RequestTest(unittest.TestCase):
    def test_api_url_keeps_the_token_on_mixamo(self):
        self.assertEqual(mixamo.api_url("/characters/primary"), mixamo.API + "/characters/primary")
        self.assertEqual(mixamo.api_url("products"), mixamo.API + "/products")
        self.assertEqual(mixamo.api_url("https://www.mixamo.com/api/v1/x"), "https://www.mixamo.com/api/v1/x")
        for url in ("https://example.com/api", "http://www.mixamo.com/api", "https://mixamo.com.example.com/x"):
            with self.assertRaises(SystemExit) as raised:
                mixamo.api_url(url)
            self.assertIn("REFUSED", str(raised.exception.code))

    def test_rig_inputs(self):
        markers = {m: [i, i + 0.5] for i, m in enumerate(mixamo.MARKERS)}
        inputs = mixamo.rig_inputs(markers, "NoFingers")
        self.assertEqual(inputs["chin"], {"x": 0, "y": 0.5, "z": 0})
        self.assertEqual(inputs["skeleton-lod"], "NoFingers")
        with self.assertRaises(SystemExit):
            mixamo.rig_inputs({"chin": [0, 1]})
        with self.assertRaises(SystemExit):
            mixamo.rig_inputs(markers, "AllFingers")

    def test_rig_inputs_refuse_bad_points(self):
        markers = {m: [1, 2] for m in mixamo.MARKERS}
        for bad in (None, [0], [0, 0, 3], [False, 1], ["a", 0], [float("nan"), 5]):
            with self.assertRaises(SystemExit):
                mixamo.rig_inputs({**markers, "chin": bad})

    def test_error_codes_and_the_token_header(self):
        cases = [(401, "", "TOKEN_REJECTED"), (403, "invalid_token", "TOKEN_REJECTED"), (403, "unavailable", "HTTP 403"),
                 (429, "slow down", "HTTP 429")]
        for code, body, expected in cases:
            error = HTTPError(mixamo.API, code, "", {}, io.BytesIO(body.encode()))
            with patch.object(mixamo, "read_token", return_value=FAKE), \
                    patch.object(mixamo.urllib.request, "urlopen", side_effect=error) as opened:
                with self.assertRaisesRegex(SystemExit, expected):
                    mixamo.call("GET", "/characters/primary")
            request = opened.call_args.args[0]
            self.assertNotIn("Authorization", request.headers)              # these would follow a redirect
            self.assertIn("Authorization", request.unredirected_hdrs)
        with patch.object(mixamo, "read_token", return_value=FAKE), \
                patch.object(mixamo.urllib.request, "urlopen", side_effect=URLError("offline")):
            with self.assertRaisesRegex(SystemExit, "NETWORK_ERROR"):
                mixamo.call("GET", "/characters/primary")

    def test_links_lose_their_query(self):
        for text in ('{"job_result":"https://example.com/a.fbx?key=secret"}',
                     r'{"job_result":"https:\/\/example.com\/a.fbx?key=secret"}'):
            self.assertNotIn("secret", mixamo.safe_output(text))
            self.assertIn("https://example.com/a.fbx?<hidden>", mixamo.safe_output(text))

    def test_product_id(self):
        self.assertTrue(mixamo.is_product_id("0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0"))
        self.assertFalse(mixamo.is_product_id("Walking"))

    def test_a_name_must_be_exact_and_single(self):
        rows = [{"id": "1", "name": "Block"}, {"id": "2", "name": "Block"}, {"id": "3", "name": "Walking"}]
        with patch.object(mixamo, "search", return_value=rows):
            self.assertEqual(mixamo.product_by_name("walking"), "3")
            for name, expected in (("Block", "2 animations.*\n  1 .*\n  2 "), ("Blok", "0 animations.*\n  1 ")):
                with self.assertRaisesRegex(SystemExit, expected):
                    mixamo.product_by_name(name)


class ExportTest(unittest.TestCase):
    PRODUCT = "0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0"

    def export(self, target, data):
        answers = [{"name": "Block", "details": {"gms_hash": {"params": [["rate", 1]], "inplace": False}}}, {},
                   {"status": "completed", "job_result": "https://example.com/a.fbx?key=secret"}]
        with patch.object(mixamo, "call", side_effect=answers) as calls, \
                patch.object(mixamo.urllib.request, "urlopen", return_value=io.BytesIO(data)):
            mixamo.download_animation("actor", self.PRODUCT, str(target), in_place=True)
        return calls

    def test_export_writes_the_clip_and_its_record_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "new/block.fbx"
            content = b"Kaydara FBX Binary  \x00" + b"0" * 70000
            calls = self.export(target, content)
            self.assertEqual(calls.call_args_list[1].args[2]["gms_hash"][0]["params"], "1")
            self.assertEqual(target.read_bytes(), content)
            text = (target.parent / "block.fbx.json").read_text(encoding="utf-8")
            self.assertNotIn("secret", text)
            record = json.loads(text)
            self.assertEqual((record["name"], record["product_id"], record["in_place"], record["sha256"]),
                             ("Block", self.PRODUCT, True, hashlib.sha256(content).hexdigest()))
            with self.assertRaisesRegex(SystemExit, "exists"):
                self.export(target, content)

    def test_a_web_page_is_not_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(SystemExit, "not an FBX"):
                self.export(pathlib.Path(tmp) / "block.fbx", b"<html>")
            self.assertEqual(os.listdir(tmp), [])


if __name__ == "__main__":
    sys.exit(unittest.main())

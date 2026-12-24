import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

from dbchat_community.core import create_example_db


class HTTPTests(unittest.TestCase):
    def test_local_ui_and_results(self):
        with tempfile.TemporaryDirectory() as work:
            db=Path(work)/"demo.db"
            create_example_db(db)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0))
                port=sock.getsockname()[1]
            base=f"http://127.0.0.1:{port}"
            process=subprocess.Popen(
                [sys.executable,"-m","dbchat_community","--db",str(db),"serve","--port",str(port)],
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                for _ in range(50):
                    try:
                        with urllib.request.urlopen(base+"/",timeout=1) as response:
                            self.assertIn("DBChat Community",response.read().decode())
                        break
                    except OSError:
                        time.sleep(.05)
                else:
                    self.fail("Local application did not start")
                for question,expected in [("ما إجمالي المبيعات في نوفمبر 2026؟",[[56000]]),("How many branches?",[[3]])]:
                    request=urllib.request.Request(base+"/ask",headers={"Content-Type":"application/json","Origin":base},data=json.dumps({"question":question}).encode())
                    with urllib.request.urlopen(request,timeout=2) as response:
                        result=json.load(response)
                    self.assertTrue(result["ok"])
                    self.assertEqual(result["rows"],expected)
                request=urllib.request.Request(base+"/ask",headers={"Content-Type":"application/json","Origin":"https://example.com"},data=b'{"question":"How many branches?"}')
                with self.assertRaises(urllib.error.HTTPError) as err:
                    urllib.request.urlopen(request,timeout=2)
                self.assertEqual(err.exception.code,403)
            finally:
                process.terminate()
                process.wait(timeout=5)

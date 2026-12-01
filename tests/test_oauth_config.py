import tempfile,unittest,sqlite3
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
from nexusops.google_auth import GoogleAuth

class OAuthConfigTests(unittest.TestCase):
    def test_malformed_optional_configuration_does_not_break_local_login(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"client.json";p.write_text('{"web":{"client_id":"invalid"}}')
            with patch.dict("os.environ",{"NEXUSOPS_GOOGLE_CONFIG":str(p)}):
                with self.assertLogs("nexusops.google_auth",level="WARNING"):
                    self.assertIsNone(GoogleAuth.load())

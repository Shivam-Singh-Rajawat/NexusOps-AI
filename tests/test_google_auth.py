import unittest
from urllib.parse import parse_qs,urlsplit
from unittest.mock import patch
from nexusops.google_auth import GoogleAuth

class GoogleStateTests(unittest.TestCase):
    def test_one_time_state_bound_to_browser_and_redirect(self):
        auth=GoogleAuth({"client_id":"fixture.apps.googleusercontent.com","client_secret":"fixture"})
        redirect="http://127.0.0.1:8765/api/auth/google/callback"
        url,browser=auth.begin(redirect)
        params=parse_qs(urlsplit(url).query);state=params["state"][0]
        self.assertEqual(params["scope"],["openid email"])
        self.assertEqual(params["code_challenge_method"],["S256"])
        with patch.object(auth,"exchange",return_value=("subject","user@example.test")) as exchange:
            with self.assertRaises(ValueError):auth.finish(state,"other-browser","code",redirect)
            with self.assertRaises(ValueError):auth.finish(state,browser,"code","http://localhost:8765/api/auth/google/callback")
            exchange.assert_not_called()
            self.assertEqual(auth.finish(state,browser,"code",redirect),("subject","user@example.test"))
            with self.assertRaises(ValueError):auth.finish(state,browser,"code",redirect)
            exchange.assert_called_once()

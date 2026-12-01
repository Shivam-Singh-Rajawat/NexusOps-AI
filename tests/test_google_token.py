import io,json,time,unittest
from types import SimpleNamespace
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from nexusops.google_auth import GoogleAuth

class GoogleTokenTests(unittest.TestCase):
    def test_signed_identity_requires_matching_nonce_audience_and_verified_email(self):
        auth=GoogleAuth({"client_id":"fixture.apps.googleusercontent.com","client_secret":"fixture"})
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        now=int(time.time())
        claims={"iss":"https://accounts.google.com","sub":"fixture-subject","aud":auth.client_id,"exp":now+300,"iat":now,"nonce":"nonce","email":"user@example.test","email_verified":True}
        def exchange(changes):
            token=jwt.encode(dict(claims,**changes),key,algorithm="RS256",headers={"kid":"fixture"})
            with patch("nexusops.google_auth.urlopen",return_value=io.BytesIO(json.dumps({"id_token":token}).encode())),patch("jwt.PyJWKClient") as jwks:
                jwks.return_value.get_signing_key_from_jwt.return_value=SimpleNamespace(key=key.public_key())
                return auth.exchange("code","verifier","nonce","http://127.0.0.1:8765/api/auth/google/callback")
        self.assertEqual(exchange({}),("fixture-subject","user@example.test"))
        for changes in [{"aud":"wrong"},{"nonce":"wrong"},{"email_verified":False},{"exp":now-10},{"aud":[auth.client_id,"other"]}]:
            with self.subTest(changes=changes),self.assertRaises((ValueError,jwt.PyJWTError)):
                exchange(changes)

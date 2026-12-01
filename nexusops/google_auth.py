"""Google OIDC authorization code flow, configured only with local OAuth credentials."""
import logging
import base64,hashlib,hmac,json,os,secrets,time,threading
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen

class GoogleAuth:
    def __init__(self,config):
        self.client_id=config["client_id"];self.client_secret=config["client_secret"]
        if not isinstance(self.client_id,str) or not self.client_id.endswith(".apps.googleusercontent.com") or not isinstance(self.client_secret,str) or not self.client_secret:raise ValueError("Invalid Google OAuth client")
        self.pending={};self.lock=threading.Lock()
    @classmethod
    def load(cls):
        path=Path(os.environ.get("NEXUSOPS_GOOGLE_CONFIG","runs/google-oauth.json"))
        if not path.is_file():return None
        try:return cls(json.loads(path.read_text(encoding="utf-8"))["web"])
        except (OSError,ValueError,TypeError,KeyError):
            logging.getLogger(__name__).warning("Google sign-in disabled: invalid local OAuth configuration")
            return None
    def begin(self,redirect):
        state=secrets.token_urlsafe(32);browser=secrets.token_urlsafe(32)
        verifier=secrets.token_urlsafe(48);nonce=secrets.token_urlsafe(32)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        with self.lock:
            now=time.monotonic()
            self.pending={k:v for k,v in self.pending.items() if v[0]>now}
            if len(self.pending)>=100:raise ValueError("Too many pending requests")
            self.pending[state]=(now+300,browser,verifier,nonce,redirect)
        url="https://accounts.google.com/o/oauth2/v2/auth?"+urlencode({"client_id":self.client_id,"redirect_uri":redirect,"response_type":"code","scope":"openid email","state":state,"nonce":nonce,"code_challenge":challenge,"code_challenge_method":"S256","prompt":"select_account"})
        return url,browser
    def finish(self,state,browser,code,redirect):
        with self.lock:
            value=self.pending.get(state)
            if not value or value[0]<=time.monotonic() or not hmac.compare_digest(value[1],browser) or value[4]!=redirect:raise ValueError("Invalid OAuth state")
            del self.pending[state]
        return self.exchange(code,value[2],value[3],redirect)
    def exchange(self,code,verifier,nonce,redirect):
        import jwt
        body=urlencode({"code":code,"client_id":self.client_id,"client_secret":self.client_secret,"redirect_uri":redirect,"grant_type":"authorization_code","code_verifier":verifier}).encode()
        with urlopen(Request("https://oauth2.googleapis.com/token",data=body,headers={"Content-Type":"application/x-www-form-urlencoded"}),timeout=15) as response:
            token=json.load(response)["id_token"]
        key=jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs",timeout=10).get_signing_key_from_jwt(token)
        claims=jwt.decode(token,key.key,algorithms=["RS256"],audience=self.client_id,issuer=["https://accounts.google.com","accounts.google.com"],options={"require":["exp","iat","sub","iss","aud","nonce"]})
        aud=claims["aud"]
        if isinstance(aud,list) and len(aud)>1 and claims.get("azp")!=self.client_id:raise ValueError("Missing or invalid authorized party")
        if not isinstance(claims["nonce"],str) or not hmac.compare_digest(claims["nonce"],nonce) or claims.get("email_verified") is not True or claims.get("azp",self.client_id)!=self.client_id:raise ValueError("Unverified Google identity")
        return claims["sub"],claims["email"]

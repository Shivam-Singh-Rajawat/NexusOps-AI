import unittest,threading
from urllib.request import urlopen
from urllib.error import HTTPError
from nexusops.a2a_verify import A2AVerifier,create_verifier
class A2ATests(unittest.TestCase):
    def test_real_http_agent_discovery_and_citation_check(self):
        server=create_verifier(0,"test-token");t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            client=A2AVerifier(server.server_port,"test-token")
            answer={"status":"hypothesis","service":"db","reason":"shift","evidence_ids":["m1"]}
            self.assertEqual(client(answer,[{"id":"m1","service":"db"}],["db"])["status"],"hypothesis")
            self.assertEqual(client(answer,[{"id":"m1","service":"web"}],["db","web"])["status"],"abstain")
            with self.assertRaises(HTTPError) as e:urlopen(f"http://127.0.0.1:{server.server_port}/.well-known/agent-card.json")
            self.assertEqual(e.exception.code,403)
        finally:server.shutdown();server.server_close();t.join()

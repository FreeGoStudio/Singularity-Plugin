"""Exercise the personal OAuth flow without touching a real account or OS credential."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import account_gateway as gateway

ORIGIN = "https://plane.test"
URL = ORIGIN + "/mcp"


class AccountFlow(unittest.TestCase):
    def test_browser_login_session_reuse_and_refresh(self):
        oauth_client = gateway.OAuth2Client
        vault = {}
        requests = []

        def exchange(request):
            fields = parse_qs(request.content.decode())
            requests.append(fields)
            self.assertEqual(fields["resource"], [URL])
            self.assertEqual(fields["client_id"], [gateway.CLIENT])
            return gateway.httpx.Response(200, json={"access_token": "fixture-" + str(len(requests)),
                "refresh_token": "fixture-refresh", "token_type": "Bearer", "expires_in": 600})

        def client(*args, **kwargs):
            return oauth_client(*args, **kwargs, transport=gateway.httpx.MockTransport(exchange))

        def open_browser(url):
            fields = parse_qs(urlsplit(url).query)
            self.assertEqual(fields["code_challenge_method"], ["S256"])
            self.assertEqual(fields["resource"], [URL])
            self.assertEqual(fields["redirect_uri"], [gateway.CALLBACK])
            callback = gateway.CALLBACK + "?" + urlencode({"code": "fixture", "iss": ORIGIN,
                                                          "state": fields["state"][0]})
            threading.Thread(target=lambda: urlopen(callback, timeout=5).close(), daemon=True).start()
            return True

        metadata = {"issuer": ORIGIN, "authorization_endpoint": ORIGIN + "/authorize",
                    "token_endpoint": ORIGIN + "/token"}
        with tempfile.TemporaryDirectory() as directory, patch.object(gateway, "HOME", Path(directory)), \
                patch.object(gateway, "metadata", return_value=metadata), \
                patch.object(gateway, "OAuth2Client", side_effect=client), \
                patch.object(gateway.webbrowser, "open", side_effect=open_browser) as browser, \
                patch.object(gateway.keyring, "get_password", side_effect=lambda service, url: vault.get(url)), \
                patch.object(gateway.keyring, "set_password", side_effect=lambda service, url, value: vault.update({url: value})):
            self.assertEqual(gateway.access_token(URL, interactive=True), "fixture-1")
            self.assertEqual(gateway.access_token(URL), "fixture-1")
            vault[URL] = json.dumps({**json.loads(vault[URL]), "expires_at": 1})
            self.assertEqual(gateway.access_token(URL), "fixture-2")
        browser.assert_called_once()
        self.assertIn("code_verifier", requests[0])
        self.assertEqual(requests[1]["grant_type"], ["refresh_token"])


if __name__ == "__main__":
    unittest.main()

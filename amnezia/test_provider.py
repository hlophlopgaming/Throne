"""Offline regression test. No account or network required."""
import base64
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch
import zlib

from provider import fetch, Premium
from client.gateway import Gateway


def encode(value):
    return "vpn://" + base64.urlsafe_b64encode(b"\0\0\0\xff" + zlib.compress(json.dumps(value).encode())).decode()


key = encode({"auth_data": {"api_key": "synthetic-test-only"},
              "api_config": {"service_type": "amnezia-premium"}})
locations = [{"server_country_code": code, "available_protocols": protocols}
             for code, protocols in [("nl", ["vless"]), ("fi", ["awg"]), ("de", ["vless"]), ("nl", ["vless"])]]
config = {"inbounds": [{}], "log": {"error": "untrusted"},
          "outbounds": [{"protocol": "vless", "tag": "exit", "settings": {"id": "$XRAY_CLIENT_ID"},
                         "streamSettings": {"sockopt": {"dialerProxy": "relay"}, "masterKeyLog": "bad"}},
                        {"protocol": "vless", "tag": "relay"}]}
reply = encode({"containers": [{"xray": {"last_config": json.dumps(config)}}]})
account = "a" * 64
root = Path.cwd()


def run(**data):
    try:
        return fetch({"account": account, **data})
    finally:
        os.chdir(root)


if __name__ == "__main__":
    assert Gateway()._encrypt_request({"test": True})[0]
    with tempfile.TemporaryDirectory() as tmp, patch.object(Premium, "_post") as post:
        initial = root
        root = Path(tmp)
        os.chdir(root)
        post.side_effect = [{"available_countries": locations}, {"config": reply}]
        assert [c["code"] for c in run(key=key)["locations"]] == ["de", "nl"]
        assert "error" in run(country="de", test=True)
        result = run(country="de")
        assert result == run(country="de") == run(country="de", test=True)
        assert post.call_count == 2
        assert result["outbounds"][0]["settings"]["id"] == post.call_args.args[1]["public_key"]
        assert result["outbounds"][0]["streamSettings"] == {"sockopt": {"dialerProxy": "relay"}}
        assert set(result) == {"outbounds"} and len(result["outbounds"]) == 2
        assert (root / "amnezia-premium" / account / "premium.json").stat().st_mode & 0o777 == 0o600
        os.chdir(initial)

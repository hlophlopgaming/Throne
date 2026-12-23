"""Private stdin/stdout interface for Throne. Never log keys or gateway responses."""
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client.premium import Premium, PremiumError, COUNTRY_RE, _parse_time


def scrub(value):
    if isinstance(value, dict):
        blocked = {"certificatefile", "keyfile", "masterkeylog", "access", "error"}
        return {k: "chrome" if k == "fingerprint" and v == "Mozilla/5.0" else scrub(v)
                for k, v in value.items() if k.lower() not in blocked}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


def fetch(request):
    account = request["account"]
    if not re.fullmatch("[a-f0-9]{64}", account):
        raise ValueError()
    base = Path("amnezia-premium") / account
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chdir(base)
    with open("lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        client = Premium()
        if request.get("key"):
            client.set_key(request["key"])
        if not client.has_key:
            raise PremiumError("Missing key")
        country = request.get("country")
        if country is None:
            locations = client.account(refresh=True)["countries"]
            return {"locations": [c for c in locations if "vless" in c["protocols"]]}
        if not COUNTRY_RE.fullmatch(country):
            raise ValueError()
        record = client.cached_config(country, "vless")
        if not record or (_parse_time(record["expires_at"]) or record["issued_at"] + 86400) <= time.time() + 60:
            if request.get("test"):
                return {"error": "Connect to this location before testing it."}
            if not any(c["code"] == country and "vless" in c["protocols"]
                       for c in client.account()["countries"]):
                raise PremiumError("Unknown country")
            record = client.issue(country, "vless", connect_event=True)
        config = record["xray"]
        if not any(o.get("protocol") == "vless" for o in config["outbounds"]):
            raise ValueError()
        return {k: scrub(config[k]) for k in ("outbounds", "routing", "dns", "policy", "observatory",
                                        "burstObservatory") if k in config}


if __name__ == "__main__":
    os.umask(0o077)
    try:
        response = fetch(json.load(sys.stdin))
    except PremiumError:
        response = {"error": "Check the Premium key, device limit and network connection."}
    except Exception:
        response = {"error": "Could not read the Premium configuration."}
    print(json.dumps(response))

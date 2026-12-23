import contextlib
import json
import os

# Throne sets the working directory to the private account directory.
PREMIUM = "premium.json"
ACCOUNT = "account.json"
GATEWAY_CACHE = "gateway-cache.json"
CONFIGS = "locations"


def log(message):
    pass  # Never relay API responses to the GUI log.


def ensure_dirs():
    os.makedirs(CONFIGS, mode=0o700, exist_ok=True)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as handle:
            value = json.load(handle)
    except (OSError, ValueError):
        return default
    return value if value is not None else default


def write_json(path, value, mode=0o600):
    ensure_dirs()
    tmp = "%s.%d.tmp" % (path, os.getpid())
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=1, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def remove(path):
    with contextlib.suppress(FileNotFoundError):
        os.unlink(path)

"""Exercise a running CI instance, with a disposable PostgreSQL database."""
import json
import sys
from urllib.error import HTTPError
from urllib.request import urlopen


def check(path, code, status):
    try:
        response = urlopen("http://127.0.0.1:8127/" + path, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        if response.status != code or json.load(response) != {"status": status}:
            raise AssertionError(f"Unexpected {path} response, HTTP {response.status}")
    print(f"GET /{path} returned {code} {status}")


if __name__ == "__main__":
    if sys.argv[1:] not in (["ready"], ["unavailable"]):
        raise SystemExit("Expected ready or unavailable")
    check("live", 200, "ok")
    if sys.argv[1] == "ready":
        check("health", 200, "ok")
    else:
        check("health", 503, "unavailable")

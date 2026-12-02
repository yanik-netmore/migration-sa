#!/usr/bin/env python3
"""Look up a gateway EUI in Netmore RAM and print the JSON response.

The bearer token is read from RAM_TOKEN (environment, else the .env file in
the project root). Exit codes: 0 found, 3 not found (HTTP 404), 1 other error.
"""
import argparse
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://global.ram.netmoregroup.com/v1/gateways"
ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, ".env")


def read_token():
    token = os.environ.get("RAM_TOKEN")
    if token:
        return token
    try:
        with open(ENV_FILE, encoding="utf-8") as fh:
            for line in fh:
                key, sep, value = line.strip().partition("=")
                if sep and key.strip() == "RAM_TOKEN" and value.strip().strip("\"'"):
                    return value.strip().strip("\"'")
    except OSError:
        pass
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("eui", help="Gateway EUI, e.g. b0fd0b70024b0000")
    a = p.parse_args()

    token = read_token()
    if not token:
        print("RAM_TOKEN not set in environment or .env", file=sys.stderr)
        return 1

    eui = a.eui.strip()
    req = Request(
        f"{API_URL}?{urlencode({'eui': eui})}",
        headers={
            "Accept": "application/json, text/plain, */*",
            "Authorization": f"Bearer {token}",
            "Referer": f"https://global.ram.netmoregroup.com/gateway?eui={eui.lower()}",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)",
        },
    )
    try:
        with urlopen(req, timeout=30) as resp:
            print(resp.read().decode("utf-8"))
        return 0
    except HTTPError as exc:
        print(exc.read().decode("utf-8", errors="replace"), file=sys.stderr)
        print(f"HTTP {exc.code}", file=sys.stderr)
        return 3 if exc.code == 404 else 1
    except URLError as exc:
        print(f"Request failed: {exc.reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

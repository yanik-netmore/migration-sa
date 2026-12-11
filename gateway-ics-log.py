#!/usr/bin/env python3
"""Fetch and display a gateway's ICS event log."""

import argparse
import json
import sys
import urllib.parse
from pathlib import Path

import requests

DEFAULT_CONFIG = Path(__file__).with_name("se-test.json")


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def find_config() -> Path:
    """Use the conventional local config, or discover one unambiguously."""
    if DEFAULT_CONFIG.is_file():
        return DEFAULT_CONFIG
    candidates = []
    for path in Path(__file__).parent.glob("*.json"):
        try:
            creds = load_config(path)["credentials"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if creds.get("ics_token") or (creds.get("platform_hostname") and (
            (creds.get("client_id") and creds.get("client_secret"))
            or (creds.get("ope_said") and creds.get("ope_sasecret"))
        )):
            candidates.append(path)
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise ValueError("No credentials config found; pass --config PATH")
    raise ValueError("Multiple credentials configs found; pass --config PATH")


def get_log(uuid: str, api_key: str) -> bytes:
    url = f"https://ics.thingpark.com/manager/v1/gateways/{urllib.parse.quote(uuid, safe='')}/log"
    response = requests.get(
        url,
        params={"revert": "false", "timezone": "Asia/Singapore"},
        headers={
            "X-Api-key": api_key,
            "Accept": "application/json, text/plain, */*",
            "Referer": f"https://ics.thingpark.com/gateways/list/{uuid.upper()}",
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.content


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and save a gateway's ICS log.")
    parser.add_argument("-u", "--uuid", required=True, help="Gateway UUID")
    parser.add_argument("-c", "--config", type=Path, help="Credentials JSON config")
    args = parser.parse_args()

    config_path = args.config or find_config()
    creds = load_config(config_path)["credentials"]
    api_key = creds.get("ics_token")
    if not api_key:
        raise ValueError(f"No 'ics_token' API key in {config_path}")

    content = get_log(args.uuid, api_key)
    output_path = Path(f"{args.uuid}.log")
    output_path.write_bytes(content)
    try:
        payload = json.loads(content)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    except (json.JSONDecodeError, UnicodeDecodeError):
        sys.stdout.write(content.decode("utf-8", errors="replace"))
        if content and not content.endswith(b"\n"):
            sys.stdout.write("\n")
    print(f"Saved log to {output_path}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except requests.HTTPError as error:
        response = error.response
        status = response.status_code if response is not None else "unknown"
        detail = response.text if response is not None else str(error)
        print(f"HTTP error: {status} {detail}", file=sys.stderr)
        sys.exit(1)
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

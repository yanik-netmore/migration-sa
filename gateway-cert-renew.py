#!/usr/bin/env python3
"""Regenerate the certificate for a ThingPark gateway."""

import argparse
import json
import logging
import sys
import time

import requests

TOKEN_REFRESH_MARGIN = 30
logging.basicConfig(level=logging.INFO, format="%(asctime)s : %(levelname)s : %(message)s", datefmt="%Y-%m-%dT%H:%M:%S%z")
log = logging.getLogger(__name__)


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class TokenManager:
    """Fetch and cache a client-credentials Bearer token."""

    def __init__(self, hostname: str, client_id: str, client_secret: str):
        self.hostname = hostname
        self.client_id = client_id
        self.client_secret = client_secret
        self._token = None
        self._expires_at = 0.0

    @property
    def token(self) -> str:
        if time.monotonic() >= self._expires_at:
            response = requests.post(
                f"https://{self.hostname}/admins-auth/protocol/openid-connect/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "grant_type": "client_credentials",
                },
            )
            response.raise_for_status()
            body = response.json()
            self._token = body["access_token"]
            self._expires_at = time.monotonic() + int(body.get("expires_in", 300)) - TOKEN_REFRESH_MARGIN
            log.info("Login successful")
        return self._token


def credentials_for_auth(creds: dict) -> tuple[str, str, bool, dict | None]:
    # gateway-status.v3.py uses operator credentials when present; otherwise it
    # authenticates with the service account's own client credentials.
    client_id = str(creds.get("ope_said") or "").strip()
    client_secret = str(creds.get("ope_sasecret") or "").strip()
    if client_id and client_secret:
        accounts = creds.get("service_accounts") or []
        account = accounts[0] if accounts else None
        return client_id, client_secret, True, account

    for account in creds.get("service_accounts", []):
        client_id = str(account.get("client_id") or "").strip()
        client_secret = str(account.get("client_secret") or "").strip()
        if client_id and client_secret:
            return client_id, client_secret, False, account

    client_id = str(creds.get("client_id") or "").strip()
    client_secret = str(creds.get("client_secret") or "").strip()
    if client_id and client_secret:
        return client_id, client_secret, False, None
    raise ValueError("No complete operator or service account client credentials found")


def main() -> int:
    parser = argparse.ArgumentParser(description="Display or renew ThingPark gateway certificates.")
    parser.add_argument("-c", "--config", required=True, help="Path to JSON config file")
    parser.add_argument("-i", "--uuid", required=True, help="Comma-separated gateway UUIDs")
    parser.add_argument("--dryrun", action="store_true", help="Only display current certificate dates")
    args = parser.parse_args()

    creds = load_config(args.config)["credentials"]
    hostname = creds["platform_hostname"]
    client_id, client_secret, is_operator, account = credentials_for_auth(creds)
    token = TokenManager(hostname, client_id, client_secret).token

    wanted = {uuid.strip().upper() for uuid in args.uuid.split(",") if uuid.strip()}
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    partner_path = "mine"
    if is_operator and account:
        sub_id = str(account.get("sub") or "").strip()
        partner_type = "sub" if sub_id else "sup"
        partner_id = sub_id or str(account.get("np") or "").strip()
        partner_path = f"id:{partner_type}:{partner_id}"
    url = f"https://{hostname}/thingpark/wireless/rest/partners/{partner_path}/bss"
    briefs = []
    page_after = None
    page_number = 1
    while True:
        log.info("GW page %s", page_number)
        params = {"sort": "lrrID,asc", "pageSize": 100}
        if page_after:
            params["pageAfter"] = page_after
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        payload = response.json()
        page_briefs = payload.get("briefs")
        if not isinstance(page_briefs, list):
            raise ValueError("Unexpected response: 'briefs' is missing or not a list")
        briefs.extend(page_briefs)
        if not payload.get("more"):
            break
        page_after = (payload.get("cursors") or {}).get("last")
        if not page_after:
            raise ValueError("Unexpected response: pagination cursor is missing")
        page_number += 1

    matches = {
        str(brief.get("lrrUUID") or brief.get("bsUid") or "").removeprefix("u").upper(): brief
        for brief in briefs if isinstance(brief, dict)
    }
    for uuid in sorted(wanted):
        brief = matches.get(uuid)
        if not brief:
            log.info("%s: not found", uuid)
            continue
        security = brief.get("bsSecurity") or {}
        log.info("%s: exp: %s gen:%s", uuid,
                 format_date(security.get("expirationDate")),
                 format_date(security.get("generationDate")))
        if not args.dryrun:
            bs_uid = str(brief.get("bsUid") or f"u{uuid}")
            renew_partner = partner_path if is_operator else "mine"
            renew_url = (f"https://{hostname}/thingpark/wireless/rest/partners/"
                         f"{renew_partner}/bss/{bs_uid}/regenerateCertificate")
            response = requests.post(renew_url, headers=headers, json={})
            if response.status_code == 204:
                log.info("%s: CertRenewal success", uuid)
            else:
                log.info("%s: HTTP %s", uuid, response.status_code)
            if not response.ok:
                raise requests.HTTPError(
                    f"Certificate renewal failed for {uuid}: HTTP {response.status_code} {response.text}",
                    response=response,
                )
    return 0


def format_date(value) -> str:
    if not value:
        return ""
    from datetime import datetime, timezone
    raw = str(value).strip()
    try:
        epoch_ms = int(raw)
    except ValueError:
        epoch_ms = None
    if epoch_ms is not None:
        date = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc)
        return date.strftime("%Y-%m-%d %H:%M:%S")
    # API responses commonly use ISO dates, but some deployments serialize
    # day and month in the opposite order. Accept both layouts.
    try:
        date = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        date = None
        for pattern in ("%Y-%d-%m %H:%M:%S", "%Y-%d-%mT%H:%M:%S", "%Y-%d-%m"):
            try:
                date = datetime.strptime(raw, pattern)
                break
            except ValueError:
                continue
        if date is None:
            raise ValueError(f"Unrecognized certificate date: {raw!r}")
    if date.tzinfo is not None:
        date = date.astimezone(timezone.utc)
    return date.strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except requests.RequestException as error:
        if error.response is not None:
            print(f"HTTP {error.response.status_code}: {error}", file=sys.stderr)
        else:
            print(f"HTTP request failed: {error}", file=sys.stderr)
        sys.exit(1)
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

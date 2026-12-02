#!/usr/bin/env python3
"""Fetch Netmore RAM connection details for a gateway EUI."""

import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_URL = "https://global.ram.netmoregroup.com/v1/gateways/connections"


CONFIG_PATH = os.path.expanduser("~/.gwl-config")


def read_token():
	try:
		with open(CONFIG_PATH, encoding="utf-8") as config:
			lines = config.read().splitlines()
	except OSError as exc:
		print(f"Error: cannot read {CONFIG_PATH}: {exc.strerror}", file=sys.stderr)
		return None
	for line in lines:
		key, sep, value = line.partition("=")
		if sep and key.strip() == "AUTH_TOKEN":
			value = value.strip().strip("\"'")
			if value:
				return value
	print(f"Error: AUTH_TOKEN missing in {CONFIG_PATH}", file=sys.stderr)
	return None


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("eui", help="Gateway EUI, for example b0fd0bfffe7005ad")
	args = parser.parse_args()

	token = read_token()
	if not token:
		return 1

	eui = args.eui.strip()
	url = f"{API_URL}?{urlencode({'eui': eui})}"
	headers = {
		"Accept": "application/json, text/plain, */*",
		"Authorization": f"Bearer {token}",
		"Cache-Control": "no-cache",
		"Referer": f"https://global.ram.netmoregroup.com/gateway?eui={eui.upper()}",
	}
	# The endpoint normally uses bearer auth; set this only if your session also
	# requires browser cookies.
	cookie = os.environ.get("NETMORE_COOKIE")
	if cookie:
		headers["Cookie"] = cookie

	request = Request(url, headers=headers)
	try:
		with urlopen(request, timeout=30) as response:
			body = response.read().decode("utf-8")
	except HTTPError as exc:
		body = exc.read().decode("utf-8", errors="replace")
		print(f"HTTP {exc.code}: {body}", file=sys.stderr)
		return 1
	except URLError as exc:
		print(f"Request failed: {exc.reason}", file=sys.stderr)
		return 1

	try:
		payload = json.loads(body)
	except json.JSONDecodeError:
		print(body)
		return 0

	connections = payload.get("connections", []) if isinstance(payload, dict) else []
	print(f"GW {eui}")
	for connection in connections:
		server_name = str(connection.get("serverName", ""))
		connection_type = str(connection.get("connectionType", ""))
		is_online = connection.get("online")
		online = str(is_online).lower()
		if is_online is True:
			color = "\033[32m"
		elif is_online is False:
			color = "\033[33m"
		else:
			color = ""
		reset = "\033[0m" if color else ""
		print(f"- {server_name} {connection_type} {color}{online}{reset}")
	return 0


if __name__ == "__main__":
	sys.exit(main())

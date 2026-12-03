#!/usr/bin/env python3
"""Run a shell command as root on a gateway through gateway-login.sh.

The command is taken from the MIGRATION_CMD environment variable (not argv, so
it stays out of the process list). Strings listed in MIGRATION_REDACT
(comma-separated) are masked in the returned output. Prints one JSON record:
{"eui", "status" (OK|Failed|Timeout), "rc", "output", "detail"}.
Reuses the RAM token / sudo password handling of gather-data.py.
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile

_spec = importlib.util.spec_from_file_location(
    "gather_data", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gather-data.py"))
gd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gd)

START = "@@MIG_START@@"
RC = re.compile(r"^@@MIG_RC@@ (\d+)$")


def redact(text, secrets):
    for s in secrets:
        text = text.replace(s, "***")
    return text


def parse(out):
    """(command output lines, command rc) or (None, None) if it did not finish."""
    lines, inside = [], False
    for line in out.replace("\r", "").splitlines():
        line = line.rstrip()
        if line == START:
            inside, lines = True, []
        elif inside:
            m = RC.match(line.strip())
            if m:
                return "\n".join(lines).strip(), int(m.group(1))
            lines.append(line)
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("eui")
    ap.add_argument("--timeout", type=int, default=120, help="seconds for the command")
    a = ap.parse_args()

    secrets = [s for s in os.environ.get("MIGRATION_REDACT", "").split(",") if s]
    cmd = os.environ.get("MIGRATION_CMD", "")
    rec = {"eui": a.eui, "status": "Failed", "rc": 1, "output": "", "detail": ""}

    def finish():
        for k in ("output", "detail"):
            rec[k] = redact(rec[k], secrets)
        print(json.dumps(rec))
        return 0

    if not cmd:
        rec["detail"] = "MIGRATION_CMD is empty"
        return finish()
    token = gd.read_token()
    if not token:
        rec["detail"] = "RAM_TOKEN not set in environment or .env"
        return finish()

    home = tempfile.mkdtemp()
    try:
        cfg = os.path.expanduser("~/.gwl-config")
        lines = []
        if os.path.exists(cfg):
            with open(cfg, encoding="utf-8") as fh:
                lines = [l for l in fh.read().splitlines() if not l.startswith("AUTH_TOKEN=")]
        lines.append(f'AUTH_TOKEN="{token}"')
        path = os.path.join(home, ".gwl-config")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        os.chmod(path, 0o600)

        try:
            password = gd.fetch_password(a.eui, token)
        except Exception as exc:  # noqa: BLE001 - reported to the caller
            rec["detail"] = f"cannot get gateway password: {exc}"
            return finish()

        # Markers are built with printf so a pty echoing the script back is not
        # mistaken for output; the command's own rc is reported explicitly.
        # The command may be a multi-line script: run it in a subshell that stops at the first failure.
        body = (f"printf '@@%s@@\\n' MIG_START\n(\nset -e\n{cmd}\n)\nrc=$?\n"
                "printf '@@%s@@ %s\\n' MIG_RC \"$rc\"\n")
        rc, out, err = gd.run_as_root(home, a.eui, body, a.timeout, password, errexit=False)
        output, cmd_rc = parse(out)
        if rc == 124:
            rec.update(status="Timeout", rc=124, detail=err)
        elif output is None:
            rec.update(rc=rc or 1, detail=gd.last_line(out, err) or "command did not complete")
        else:
            rec.update(rc=cmd_rc, output=output, status="OK" if cmd_rc == 0 else "Failed")
            if cmd_rc != 0:
                rec["detail"] = gd.last_line(output) or f"command exited with rc {cmd_rc}"
    finally:
        shutil.rmtree(home, ignore_errors=True)
    return finish()


if __name__ == "__main__":
    sys.exit(main())

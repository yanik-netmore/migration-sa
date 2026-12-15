#!/usr/bin/env python3
"""Gather data from one gateway through gateway-login.sh.

Vendors with a tasks/<vendor>-gather.sh script get it piped to `sudo bash -s` (with `set -e`) on
the gateway (sudo password = the gateway login secret from RAM, sent over
stdin); the script prints key=value lines (eui, serial, mac, firmware,
model, apn, uptime, rat_version). Other vendors fall back to IP/MAC of eth0,
wwan0, ppp0 (`ip addr show`) and `uname -r`.
Prints one JSON record. RAM_TOKEN is read from the environment or the .env file
in the project root and handed to gateway-login.sh through a throwaway HOME,
so the real ~/.gwl-config is never modified.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, ".env")


def read_env(name):
    """Value of `name` from the environment, else from the .env file."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        with open(ENV_FILE, encoding="utf-8") as fh:
            for line in fh:
                key, sep, val = line.strip().partition("=")
                if sep and key.strip() == name and val.strip().strip("\"'"):
                    return val.strip().strip("\"'")
    except OSError:
        pass
    return None


GATEWAY_LOGIN = read_env("GWL") or "/home/ycawidro/dev/gateway-login/app/gateway-login.sh"
GET_INFO = os.environ.get("GET_INFO") or os.path.join(os.path.dirname(GATEWAY_LOGIN), "get-info.py")
TASKS_DIR = os.environ.get("TASKS_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "tasks")
INTERFACES = ("eth0", "wwan0", "ppp0")

# First 6 hex digits of the EUI -> vendor.
VENDORS = {
    "1C497B": "browan-pico", "001616": "browan-pico", "A8C246": "browan-odu",
    "005F86": "cisco",
    "B0FD0B": "cloudcell",
    "70B3D5": "everynet",
    "7076FF": "kerlink", "7276FF": "kerlink",
    "24E124": "milesight", "C0BA1F": "milesight",
    "000800": "multitech",
    "647FDA": "tektelic",
    "001558": "ufispace",
}

# Per-vendor overrides of DEFAULT_PROFILE (add entries as vendors differ).
DEFAULT_PROFILE = {"addr_cmd": "ip addr show", "kernel_cmd": "uname -r",
                   "interfaces": INTERFACES}
PROFILES = {}


def vendor_of(eui):
    return VENDORS.get(eui.strip().upper()[:6], "unknown")


def profile_for(vendor):
    return dict(DEFAULT_PROFILE, **PROFILES.get(vendor, {}))


def read_token():
    return read_env("RAM_TOKEN")


def parse_ip_addr(text):
    """Return {iface: {"ip": ..., "mac": ...}} from `ip addr show` output."""
    result = {}
    blocks = re.split(r"(?m)^(?=\d+: )", text.replace("\r", ""))
    for block in blocks:
        head = re.match(r"\d+: ([^:@\s]+)", block)
        if not head:
            continue
        ip = re.search(r"\binet (\d+\.\d+\.\d+\.\d+)", block)
        mac = re.search(r"\blink/ether ([0-9a-fA-F:]{17})", block)
        result[head.group(1)] = {"ip": ip.group(1) if ip else "",
                                 "mac": mac.group(1).lower() if mac else ""}
    return result


SCRIPT_KEYS = ("eui", "serial", "mac", "firmware", "model", "apn", "uptime", "rat_version")
START, END = "@@GATHER_START@@", "@@GATHER_END@@"


def parse_script_output(text):
    """key=value lines between the markers; None when the script did not finish."""
    found, inside, done = {}, False, False
    for line in text.replace("\r", "").splitlines():
        line = line.strip()
        if line == START:
            inside = True
        elif line == END:
            done = inside
            break
        elif inside:
            m = re.match(r"(\w+)=(.*)$", line)
            if m and m.group(1) in SCRIPT_KEYS:
                found[m.group(1)] = m.group(2).strip()
    return found if done else None


def fetch_password(eui, token):
    """Gateway login secret from RAM (as gateway-login.sh does); "" for key-based logins."""
    fd, outfile = tempfile.mkstemp(prefix="gather-info-")
    os.close(fd)
    try:
        p = subprocess.run([GET_INFO, "--id", eui, "--auth-token", token, "--outfile", outfile],
                           cwd=os.path.dirname(GET_INFO), stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            raise RuntimeError(last_line(p.stderr, p.stdout) or f"get-info.py rc={p.returncode}")
        with open(outfile, encoding="utf-8") as fh:
            cred = json.load(fh).get("credential") or {}
    finally:
        os.remove(outfile)
    return cred.get("secret", "") if cred.get("authenticationMethod") == "password" else ""


def run_as_root(home, eui, body, timeout, password="", errexit=True):
    """Pipe `body` into `sudo bash -s` on the gateway; returns (rc, stdout, stderr)."""
    # The sudo password goes over stdin (never argv), followed by the script.
    # The prompt is set to a word because empty args are lost in the remote shell.
    # Some gateways also feed that first line to the root shell ("command not
    # found"), so it must be inert: reject passwords with shell metacharacters.
    # `set -e` is inside the payload (not `bash -e`) so that stray line is not fatal.
    # Key-based logins: `sh -s` (some gateways have no sudo and no bash). The script is first
    # written to a temp file with a heredoc, then run with sudo when not root and with bash when
    # available. Re-exec'ing a shell on the pty would flush the pending input and lose lines.
    cmd = ["sudo", "-S", "-p", "P:", "bash", "-s"] if password else ["sh", "-s"]
    # Over a pty (ssh -tt) stdin EOF is not delivered, so the shell must exit by itself.
    if password:
        payload = ("set -e\n" if errexit else "") + body + "\nexit\n"
    else:
        eof = "GW_EOF_8f3a1c"
        payload = (f"f=/tmp/.gw-run-$$\ncat > $f <<'{eof}'\n" + ("set -e\n" if errexit else "")
                   + body.rstrip("\n") + f"\n{eof}\n"
                   'if [ "$(id -u)" = 0 ]; then S=; else S="sudo -n"; fi\n'
                   "B=$(command -v bash || echo sh)\n"
                   "$S $B $f\nrc=$?\nrm -f $f\nexit $rc\n")
    if password:
        if not re.fullmatch(r"[A-Za-z0-9._@%+=:,/-]+", password):
            return 1, "", "gateway password has shell metacharacters, refusing to send it to sudo"
        payload = password + "\n" + payload
    try:
        p = subprocess.run([GATEWAY_LOGIN, eui] + cmd,
                           env=dict(os.environ, HOME=home, USER=f"gwl-{os.getpid()}"), input=payload,
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        drop_key_file()
        return 124, "", f"timeout after {timeout}s"
    drop_key_file()
    out, err = p.stdout, p.stderr
    if password:
        out, err = out.replace(password, "<password>"), err.replace(password, "<password>")
    return p.returncode, out, err


def drop_key_file():
    # gateway-login leaves its ssh key in /tmp/gwl-identity-$USER.key
    try:
        os.remove(f"/tmp/gwl-identity-gwl-{os.getpid()}.key")
    except OSError:
        pass


def run_script(home, eui, script_path, timeout, password=""):
    with open(script_path, encoding="utf-8") as fh:
        body = fh.read()
    # The markers are built with printf so that a pty echoing the script back
    # cannot be mistaken for real output.
    body = f"printf '@@%s@@\\n' GATHER_START\n{body}\nprintf '@@%s@@\\n' GATHER_END\n"
    return run_as_root(home, eui, body, timeout, password)


def run_on_gateway(home, eui, command, timeout):
    env = dict(os.environ, HOME=home, USER=f"gwl-{os.getpid()}")
    try:
        p = subprocess.run([GATEWAY_LOGIN, eui] + command.split(), env=env,
                           stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        drop_key_file()
        return 124, "", f"timeout after {timeout}s"
    drop_key_file()
    return p.returncode, p.stdout, p.stderr


def last_line(*texts):
    lines = [l.strip() for t in texts for l in t.replace("\r", "").splitlines() if l.strip()]
    return lines[-1] if lines else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("eui")
    ap.add_argument("--timeout", type=int, default=30, help="seconds per command")
    a = ap.parse_args()

    vendor = vendor_of(a.eui)
    prof = profile_for(vendor)
    rec = {"eui": a.eui, "vendor": vendor, "status": "Failed", "rc": 0, "detail": "", "kernel": ""}
    for i in INTERFACES:
        rec[f"{i}_ip"] = rec[f"{i}_mac"] = ""
    for k in SCRIPT_KEYS:
        rec["eui_reported" if k == "eui" else k] = ""

    token = read_token()
    if not token:
        rec.update(rc=2, detail="RAM_TOKEN not set in environment or .env")
        print(json.dumps(rec))
        return 0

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

        script = os.path.join(TASKS_DIR, f"{vendor}-gather.sh")
        if os.path.isfile(script):
            try:
                password = fetch_password(a.eui, token)
            except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
                rec.update(rc=1, detail=f"cannot get gateway password: {exc}")
                print(json.dumps(rec))
                return 0
            rc, out, err = run_script(home, a.eui, script, a.timeout, password)
            values = parse_script_output(out) if rc == 0 else None
            if rc == 0 and values is None:
                rc, err = 1, "gather script did not complete: " + last_line(out, err)
            for k, v in (values or {}).items():
                if k == "apn" and v.strip().upper() == "NA":
                    v = ""  # tektelic-gather.sh prints NA when no APN is configured
                rec["eui_reported" if k == "eui" else k] = v
        else:
            rc, out, err = run_on_gateway(home, a.eui, prof["addr_cmd"], a.timeout)
            if rc == 0:
                info = parse_ip_addr(out)
                for i in prof["interfaces"]:
                    rec[f"{i}_ip"] = info.get(i, {}).get("ip", "")
                    rec[f"{i}_mac"] = info.get(i, {}).get("mac", "")
                rc, out, err = run_on_gateway(home, a.eui, prof["kernel_cmd"], a.timeout)
                if rc == 0:
                    rec["kernel"] = last_line(out)
        rec["rc"] = rc
        if rc == 0:
            rec["status"] = "OK"
        else:
            rec["status"] = "Timeout" if rc == 124 else "Failed"
            rec["detail"] = last_line(out, err)
    finally:
        shutil.rmtree(home, ignore_errors=True)

    print(json.dumps(rec))
    return 0


if __name__ == "__main__":
    sys.exit(main())

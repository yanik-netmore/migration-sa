#!/usr/bin/env python3
"""Generate an Ansible inventory (INI or YAML) from a CSV file or CLI args.

CSV columns (header required): hostname (or EUI),ip,group,user,port,vars
  - all optional except hostname/EUI; other columns become host vars
  - group may hold several groups separated by ';'
  - vars is a space-separated list of key=value pairs

Examples:
  ./gen_inventory.py -i hosts.csv -o inventory.ini     # -> ../hosts/inventory.ini
  ./gen_inventory.py -i hosts.csv -f yaml              # -> ../hosts/hosts.yml
  ./gen_inventory.py -H web1=10.0.0.1:web -H db1=10.0.0.2:db --stdout

Inventory files are written to the hosts/ directory (bare filenames only).
"""
import argparse
import csv
import os
import shlex
import sys
from collections import OrderedDict

HOSTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "hosts")


def parse_vars(text):
    out = OrderedDict()
    for item in shlex.split(text or ""):
        if "=" not in item:
            sys.exit(f"Invalid var '{item}', expected key=value")
        k, v = item.split("=", 1)
        out[k] = v
    return out


def host_entry(name, ip, user, port, extra):
    h = OrderedDict()
    if ip:
        h["ansible_host"] = ip
    if user:
        h["ansible_user"] = user
    if port:
        h["ansible_port"] = port
    h.update(extra)
    return name, h


KNOWN = {"hostname", "eui", "ip", "group", "user", "port", "vars"}
SKIP_COLS = {"curl_command"}


def load_csv(path, default_group):
    hosts = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            name = row.get("hostname") or row.get("eui")
            if not name:
                continue
            groups = [g for g in row.get("group", "").split(";") if g] or [default_group]
            extra = parse_vars(row.get("vars"))
            # Unrecognised columns become host vars; empty values and unfilled
            # "PREENCHER_*" placeholders are skipped.
            for k, v in row.items():
                if k and k not in KNOWN | SKIP_COLS and v and not v.startswith("PREENCHER"):
                    extra[k.replace("-", "_")] = v
            name, hv = host_entry(name, row.get("ip"), row.get("user"),
                                  row.get("port"), extra)
            hosts.append((name, hv, groups))
    return hosts


def load_args(specs, default_group):
    hosts = []
    for spec in specs:
        # name=ip:group1;group2
        try:
            name, rest = spec.split("=", 1)
            ip, _, grp = rest.partition(":")
        except ValueError:
            sys.exit(f"Invalid host '{spec}', expected name=ip[:group[;group]]")
        groups = [g for g in grp.split(";") if g] or [default_group]
        name, hv = host_entry(name, ip, None, None, {})
        hosts.append((name, hv, groups))
    return hosts


SSH_ARGS = ("-o KexAlgorithms=+diffie-hellman-group1-sha1 -o HostkeyAlgorithms=+ssh-rsa "
            "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null")


def all_vars(platform):
    v = OrderedDict()
    v["ansible_ssh_common_args"] = SSH_ARGS
    v["ansible_become_pass"] = "{{ ansible_ssh_pass }}"
    v["ansible_port"] = "22"
    if platform:
        v["tp_tpe_region"] = platform
    return v


def ini_value(v):
    s = str(v)
    if not s or any(c in s for c in " \t\"'"):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def render_ini(hosts, platform=None):
    groups = OrderedDict()
    for name, hv, gs in hosts:
        for g in gs:
            groups.setdefault(g, []).append((name, hv))
    lines = ["[all:vars]"]
    # Single quotes (as ansible expects for values with spaces/braces)
    lines += [f"{k}='{v}'" if (" " in v or "{" in v) else f"{k}={v}"
              for k, v in all_vars(platform).items()]
    lines.append("")
    for g, members in groups.items():
        lines.append(f"[{g}]")
        for name, hv in members:
            lines.append(" ".join([name] + [f"{k}={ini_value(v)}" for k, v in hv.items()]))
        lines.append("")
    return "\n".join(lines)


def render_yaml(hosts, platform=None):
    groups = OrderedDict()
    for name, hv, gs in hosts:
        for g in gs:
            groups.setdefault(g, OrderedDict())[name] = hv
    lines = ["all:", "  vars:"]
    lines += [f"    {k}: {_yaml_scalar(v)}" for k, v in all_vars(platform).items()]
    lines.append("  children:")
    for g, members in groups.items():
        lines += [f"    {g}:", "      hosts:"]
        for name, hv in members.items():
            if not hv:
                lines.append(f"        {name}: {{}}")
                continue
            lines.append(f"        {name}:")
            for k, v in hv.items():
                lines.append(f"          {k}: {_yaml_scalar(v)}")
    return "\n".join(lines) + "\n"


def _yaml_scalar(v):
    s = str(v)
    return s if s.isdigit() else '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-i", "--input", help="CSV file with hosts")
    p.add_argument("-H", "--host", action="append", default=[],
                   help="host spec name=ip[:group[;group]] (repeatable)")
    p.add_argument("-f", "--format", choices=["ini", "yaml"], default="ini")
    p.add_argument("-o", "--output", help="output filename inside hosts/ (default: input name with csv -> ini|yml)")
    p.add_argument("-g", "--group", default="gateways",
                   help="group for hosts without one (default: gateways)")
    p.add_argument("--platform", help="ThingPark region, written as tp_tpe_region in [all:vars] (e.g. eu2)")
    p.add_argument("--stdout", action="store_true", help="print instead of writing a file")
    a = p.parse_args()

    if not a.input and not a.host:
        p.error("provide --input and/or --host")
    hosts = (load_csv(a.input, a.group) if a.input else []) + load_args(a.host, a.group)
    if not hosts:
        sys.exit("No hosts found: CSV needs a 'hostname' or 'EUI' column")
    out = render_yaml(hosts, a.platform) if a.format == "yaml" else render_ini(hosts, a.platform)

    if a.stdout:
        sys.stdout.write(out)
        return
    ext = "yml" if a.format == "yaml" else "ini"
    if a.output:
        name = a.output
    elif a.input:
        base = os.path.basename(a.input)
        name = base[:-3] + ext if base.lower().endswith("csv") else f"{base}.{ext}"
    else:
        name = f"inventory.{ext}"
    name = os.path.basename(name)
    os.makedirs(HOSTS_DIR, exist_ok=True)
    path = os.path.normpath(os.path.join(HOSTS_DIR, name))
    with open(path, "w") as fh:
        fh.write(out)
    print(f"Wrote {len(hosts)} hosts to {path}", file=sys.stderr)


if __name__ == "__main__":
    main()

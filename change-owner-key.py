#!/usr/bin/env python3
"""Replace the Owner-Key in a BS importation CSV (CREATE_BS rows, ';' separated) or in an
agent CSV (header with Owner-Key / curl_command columns, ',' separated; the key= of the
curl command is updated too)."""
import argparse
import csv
import io
import sys
from pathlib import Path

OWNER_KEY_COL = 2


def change_agent_csv(text, owner):
    """Agent CSV: header row with an 'Owner-Key' column. Returns (text, changed rows) or None."""
    eol = "\r\n" if "\r\n" in text else "\n"
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    if not rows or "Owner-Key" not in rows[0]:
        return None
    key_i = rows[0].index("Owner-Key")
    cmd_i = rows[0].index("curl_command") if "curl_command" in rows[0] else None
    changed = 0
    for row in rows[1:]:
        if len(row) <= key_i or not row[key_i]:
            continue
        old = row[key_i]
        if cmd_i is not None and len(row) > cmd_i:
            row[cmd_i] = row[cmd_i].replace(f"key={old}", f"key={owner}")
        row[key_i] = owner
        changed += 1
    out = io.StringIO()
    csv.writer(out, lineterminator=eol).writerows(rows)
    return out.getvalue(), changed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--infile", "-i", required=True, help="BS importation CSV (';' separated)")
    p.add_argument("--owner", "-o", required=True, help="new Owner-Key value")
    p.add_argument("--outfile", help="write here instead of modifying infile in place")
    args = p.parse_args()

    src = Path(args.infile)
    if not src.is_file():
        sys.exit(f"error: input file not found: {src}")

    # newline="" keeps original line endings; utf-8-sig is not used so a BOM is preserved
    with open(src, newline="", encoding="utf-8") as f:
        lines = f.read().splitlines(keepends=True)

    agent = change_agent_csv("".join(lines), args.owner)
    if agent:
        text, changed = agent
        dst = Path(args.outfile) if args.outfile else src
        with open(dst, "w", newline="", encoding="utf-8") as f:
            f.write(text)
        print(f"updated Owner-Key in {changed} rows -> {dst}")
        return

    changed = 0
    out = []
    for line in lines:
        body = line.rstrip("\r\n")
        eol = line[len(body):]
        cols = body.split(";")
        if cols[0].lstrip("\ufeff").strip() == "CREATE_BS" and len(cols) > OWNER_KEY_COL:
            cols[OWNER_KEY_COL] = args.owner
            changed += 1
        out.append(";".join(cols) + eol)

    dst = Path(args.outfile) if args.outfile else src
    with open(dst, "w", newline="", encoding="utf-8") as f:
        f.writelines(out)
    print(f"updated Owner-Key in {changed} rows -> {dst}")


if __name__ == "__main__":
    main()

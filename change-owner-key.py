#!/usr/bin/env python3
"""Replace the Owner-Key column of every CREATE_BS row in a BS importation CSV."""
import argparse
import sys
from pathlib import Path

OWNER_KEY_COL = 2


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

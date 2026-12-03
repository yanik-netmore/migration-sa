#!/usr/bin/env python3
"""Convert an Everynet gateway list (XLSX) to a BS importation CSV (ICS template).

Output: <input name>.ics.csv next to the input (or in --outdir), ';' separated,
with the two comment header lines and one CREATE_BS row per gateway.
Placeholder values in the XLSX (PREENCHER_CONF_ID) are replaced by the template
defaults; PREENCHER_OWNER_KEY is kept as is.
"""
import argparse
import csv
import sys
from pathlib import Path

NCOLS = 34
TITLE = "# BASE STATION IMPORTATION (CSV) - Netmore SA - {name}"
HEADER = [
    "# Directive (CREATE_BS)", "LRR-UUID", "Owner-Key", "Information", "BS-Manufacturer-ID",
    "BS-Model-ID", "BS-Name", "Platform-ID", "Operator-ID", "NetworkPartner-ID", "CONF-ID",
    "CommitMode: ics|auto", "Suspend: TRUE | FALSE", "No key sync enforcement: TRUE | FALSE",
    "Configuration Only: TRUE | FALSE", "Ignore Firmware Images: TRUE | FALSE",
    "Force Fresh Install: TRUE | FALSE", "Custom Ethernet Static IP", "Custom WiFi Static IP",
    "n/a", "n/a", "ThingPark Provisioning: TRUE | FALSE",
] + ["n/a"] * 12

DEFAULT_CONF_ID = "network_auto_discovery_with_TLS"
DEFAULT_COMMIT = "ics"
# Fixed flags, as in the reference template (the XLSX Suspend / ThingPark columns are not used).
SUSPEND, NO_KEY_SYNC, CONFIG_ONLY, IGNORE_FW, TP_PROVISIONING = "TRUE", "FALSE", "FALSE", "FALSE", "FALSE"
# column positions in the BS importation CSV
IDX = {"uuid": 1, "key": 2, "info": 3, "model": 5, "name": 6, "platform": 7, "operator": 8,
       "partner": 9, "conf": 10, "commit": 11, "suspend": 12, "nokey": 13, "cfgonly": 14,
       "ignorefw": 15, "tp": 21, "rfregion": 22, "lat": 25, "lon": 26, "altitude": 27}


def read_rows(path):
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    if not rows:
        sys.exit(f"error: {path} is empty")
    header = [str(c or "").strip().lower() for c in rows[0]]
    return header, rows[1:]


def number(value):
    try:
        float(value)
    except ValueError:
        return ""
    return value


def convert(infile, outfile):
    header, rows = read_rows(infile)
    missing = [c for c in ("lrr-uuid", "bs-name") if c not in header]
    if missing:
        sys.exit(f"error: missing column(s) in {infile}: {', '.join(missing)}")

    def get(row, name, default=""):
        if name not in header:
            return default
        i = header.index(name)
        v = "" if i >= len(row) or row[i] is None else str(row[i]).strip()
        return default if not v or v == "---" or v.startswith("PREENCHER_CONF") else v

    n = 0
    with open(outfile, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\r\n")
        w.writerow([TITLE.format(name=Path(infile).stem)] + [""] * (NCOLS - 1))
        w.writerow(HEADER)
        for row in rows:
            uuid = get(row, "lrr-uuid")
            if not uuid:
                continue
            out = [""] * NCOLS
            out[0] = "CREATE_BS"
            out[IDX["uuid"]] = uuid.upper()
            out[IDX["key"]] = get(row, "owner-key", "PREENCHER_OWNER_KEY")
            out[IDX["info"]] = get(row, "information")
            out[IDX["model"]] = get(row, "bs-model-id")
            out[IDX["name"]] = get(row, "bs-name")
            out[IDX["platform"]] = get(row, "platform-id")
            out[IDX["operator"]] = get(row, "operator-id")
            out[IDX["partner"]] = get(row, "networkpartner-id")
            out[IDX["conf"]] = get(row, "conf-id", DEFAULT_CONF_ID)
            out[IDX["commit"]] = DEFAULT_COMMIT
            out[IDX["suspend"]] = SUSPEND
            out[IDX["nokey"]] = NO_KEY_SYNC
            out[IDX["cfgonly"]] = CONFIG_ONLY
            out[IDX["ignorefw"]] = IGNORE_FW
            out[IDX["tp"]] = TP_PROVISIONING
            out[IDX["rfregion"]] = get(row, "rf-region-id")
            # non-numeric placeholders (e.g. "GPS") mean no fixed position
            out[IDX["lat"]] = number(get(row, "lat"))
            out[IDX["lon"]] = number(get(row, "lon"))
            out[IDX["altitude"]] = get(row, "altitude", get(row, "alt", "0"))
            w.writerow(out)
            n += 1
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--infile", "-i", required=True, help="Everynet gateway list (XLSX), e.g. GTWs_NTL_RN_20261203.xlsx")
    p.add_argument("--outdir", "-o", help="output directory (default: next to the input file)")
    args = p.parse_args()

    src = Path(args.infile)
    if not src.is_file():
        sys.exit(f"error: input file not found: {src}")
    out = Path(args.outdir) if args.outdir else src.parent
    out.mkdir(parents=True, exist_ok=True)
    dst = out / f"{src.stem}.ics.csv"
    n = convert(src, dst)
    print(f"wrote {dst} ({n} gateways)")


if __name__ == "__main__":
    main()

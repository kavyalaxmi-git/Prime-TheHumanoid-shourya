"""CSV or JSON (list of dicts / list of lists) -> markdown table. Plain Python.

  python md_table.py data.csv [--cols a,b,c] [--digits 2] [--sort col] [--out table.md]
  python md_table.py audit/parts.json --cols idx,name,volume,grams
"""

import argparse
import csv
import json

import _common as C  # noqa: F401
from cadkit.report import md_table


def num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in str(v) else f
    except (TypeError, ValueError):
        return v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--cols")
    ap.add_argument("--digits", type=int, default=2)
    ap.add_argument("--sort")
    ap.add_argument("--desc", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.file.endswith(".json"):
        data = json.load(open(a.file))
        if data and isinstance(data[0], dict):
            head = a.cols.split(",") if a.cols else list(data[0])
            rows = [[r.get(h) for h in head] for r in data]
        else:
            head, rows = (a.cols.split(",") if a.cols else [f"c{i}" for i in range(len(data[0]))]), data
    else:
        rd = list(csv.DictReader(open(a.file, encoding="utf-8-sig")))
        head = a.cols.split(",") if a.cols else list(rd[0])
        rows = [[num(r.get(h)) for h in head] for r in rd]
    if a.sort:
        k = head.index(a.sort)
        rows.sort(key=lambda r: (r[k] is None, r[k]), reverse=a.desc)
    out = md_table(rows, head, a.digits)
    print(out)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out + "\n")


if __name__ == "__main__":
    main()

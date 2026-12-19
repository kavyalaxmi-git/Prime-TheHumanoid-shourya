"""BOM CSV -> markdown BOM grouped by category, with mass and cost totals. Plain Python.

CSV columns (header names, any order; only qty and part are required):
  category, qty, part, size, standard, source, unit_g, unit_cost, status, note

  python bom_md.py bom.csv [--title "Hip actuator BOM"] [--currency INR] [--out bom.md]
"""

import argparse
import csv
from collections import OrderedDict

import _common as C  # noqa: F401
from cadkit.report import md_table


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--title", default="Bill of materials")
    ap.add_argument("--currency", default="")
    ap.add_argument("--out")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.csv, encoding="utf-8-sig")))
    groups = OrderedDict()
    for r in rows:
        groups.setdefault(r.get("category") or "Parts", []).append(r)
    cols = [c for c in ("qty", "part", "size", "standard", "source", "status", "note") if any(r.get(c) for r in rows)]
    text = [f"# {a.title}", ""]
    tot_g = tot_c = 0.0
    summary = []
    for cat, rs in groups.items():
        g = sum((f(r.get("unit_g")) or 0) * (f(r.get("qty")) or 0) for r in rs)
        c = sum((f(r.get("unit_cost")) or 0) * (f(r.get("qty")) or 0) for r in rs)
        tot_g += g
        tot_c += c
        summary.append((cat, len(rs), g, c))
        body = [[r.get(k, "") for k in cols] + ([f"{(f(r.get('unit_g')) or 0) * (f(r.get('qty')) or 0):.1f}"] if any(r.get("unit_g") for r in rs) else [])
                + ([f"{(f(r.get('unit_cost')) or 0) * (f(r.get('qty')) or 0):.2f}"] if any(r.get("unit_cost") for r in rs) else []) for r in rs]
        head = cols + (["g"] if any(r.get("unit_g") for r in rs) else []) + ([f"cost {a.currency}".strip()] if any(r.get("unit_cost") for r in rs) else [])
        text += [f"## {cat}", "", md_table(body, head), ""]
    text += ["## Totals", "", md_table(summary + [("all", len(rows), tot_g, tot_c)], ["category", "lines", "g", f"cost {a.currency}".strip()], 1)]
    out = "\n".join(text) + "\n"
    print(out)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out)


if __name__ == "__main__":
    main()

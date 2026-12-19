"""checks.txt reporting in the project format (agent-guide/humanoid-cad-gates.md).

    r = Report("motion: rotor -> sun -> planets -> carrier")
    r.want("wall at screw", 1.6, lo=1.35)          # adds a line; a miss adds a problem
    r.line("mass PLA 123 g")
    r.write("cad/checks.txt"); sys.exit(r.exit_code())

A problem reads `name: measured, wanted lo to hi`.
"""

import json
import math
import sys


def fmt(v, digits=2):
    """Number to text: fixed digits, '-' for None, ints stay ints."""
    if v is None:
        return "-"
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return str(v)
    if math.isinf(v):
        return "inf"
    return f"{v:.{digits}f}"


def md_table(rows, headers, digits=2, align=None):
    """Markdown table text. rows: list of sequences; numbers formatted with fmt."""
    out = ["| " + " | ".join(map(str, headers)) + " |"]
    al = align or ["---"] * len(headers)
    out.append("|" + "|".join(al) + "|")
    for r in rows:
        out.append("| " + " | ".join(fmt(c, digits) for c in r) + " |")
    return "\n".join(out)


def text_table(rows, headers, digits=2):
    """Fixed-width text table for terminals and checks.txt."""
    cells = [[str(h) for h in headers]] + [[fmt(c, digits) for c in r] for r in rows]
    w = [max(len(r[i]) for r in cells) for i in range(len(headers))]
    lines = ["  ".join(c.ljust(w[i]) for i, c in enumerate(r)) for r in cells]
    lines.insert(1, "  ".join("-" * x for x in w))
    return "\n".join(lines)


class Report:
    """Collects report lines and problems; one instance per generator or audit run."""

    def __init__(self, first_line=None):
        self.lines, self.problems, self.data = [], [], {}
        if first_line:
            self.lines.append(first_line)

    def line(self, s=""):
        self.lines.append(str(s))

    def section(self, title):
        self.lines.append("")
        self.lines.append(f"== {title} " + "=" * max(0, 60 - len(title)))

    def table(self, rows, headers, digits=2):
        self.lines.append(text_table(rows, headers, digits))

    def problem(self, text):
        self.problems.append(text)

    def want(self, name, value, lo=None, hi=None, unit="", digits=2, note=""):
        """Record value against the band [lo, hi]. Returns True when inside."""
        ok = (lo is None or value >= lo) and (hi is None or value <= hi)
        band = f"{fmt(lo, digits) if lo is not None else '-inf'} to {fmt(hi, digits) if hi is not None else 'inf'}"
        u = f" {unit}" if unit else ""
        tail = f"  ({note})" if note else ""
        self.lines.append(f"{'  ' if ok else '! '}{name}: {fmt(value, digits)}{u}  [{band}]{tail}")
        if not ok:
            self.problems.append(f"{name}: {fmt(value, digits)}{u}, wanted {band}")
        self.data[name] = value
        return ok

    def text(self):
        body = list(self.lines)
        body.append("")
        if self.problems:
            body.append(f"PROBLEMS ({len(self.problems)}):")
            body += [f"  {p}" for p in self.problems]
        else:
            body.append("PROBLEMS: none")
        return "\n".join(body) + "\n"

    def write(self, path, also_json=False):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.text())
        if also_json:
            with open(path.rsplit(".", 1)[0] + ".json", "w", encoding="utf-8") as f:
                json.dump(dict(data=self.data, problems=self.problems), f, indent=1, default=str)
        return path

    def print(self):
        sys.stdout.write(self.text())

    def exit_code(self):
        return 1 if self.problems else 0

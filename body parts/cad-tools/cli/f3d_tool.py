"""Fusion .f3d archive: list members, extract them, pull component / body names.

  python f3d_tool.py list  <file.f3d>
  python f3d_tool.py counts <file.f3d>     B-rep body count (compare with the STEP solid count)
  python f3d_tool.py names <file.f3d>      best effort
  python f3d_tool.py extract <file.f3d> <out_dir> [--only .png,.json]

Needs zstandard: run with the anaconda python (C:/Users/Sheshank Gahlawat/anaconda3/python.exe).
Geometry inside is ShapeManager (.smt/.smb), not STEP: use the STEP for measurements.
"""

import argparse

import _common as C  # noqa: F401
from cadkit import f3d
from cadkit.report import text_table


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["list", "counts", "names", "extract"])
    ap.add_argument("file")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--only")
    a = ap.parse_args()
    if a.what == "list":
        rows = [(n, {0: "stored", 8: "deflate", 93: "zstd"}.get(m, m), c, s) for n, m, c, s in f3d.entries(a.file)]
        print(text_table(rows, ["member", "method", "packed", "size"], 0))
        print(f3d.counts(a.file))
    elif a.what == "counts":
        print(f3d.counts(a.file))
    elif a.what == "names":
        print("\n".join(f3d.names(a.file)))
    else:
        done = f3d.extract(a.file, a.out, a.only.split(",") if a.only else None)
        print(f"{len(done)} files -> {a.out}")


if __name__ == "__main__":
    main()

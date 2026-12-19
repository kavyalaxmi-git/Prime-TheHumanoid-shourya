"""Shared CLI plumbing: put tools/ on sys.path, parse index lists, load STEP parts, pick output dirs."""

import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")   # the Windows console code page cannot print Ø
    except (AttributeError, ValueError):
        pass


def indices(text, n=None):
    """'1,4,7-9' -> [1, 4, 7, 8, 9]; 'all' or None -> range(n)."""
    if text in (None, "", "all"):
        return list(range(n or 0))
    out = []
    for part in str(text).split(","):
        part = part.strip()
        if "-" in part[1:]:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def pairs(text):
    """'3-50,40-37' -> [(3, 50), (40, 37)]."""
    out = []
    for p in str(text).split(","):
        a, b = p.strip().split("-")
        out.append((int(a), int(b)))
    return out


def out_dir(step_path, given=None, sub="audit"):
    d = given or os.path.join(os.path.dirname(os.path.abspath(step_path)), sub)
    os.makedirs(d, exist_ok=True)
    return d


def load_parts(step_path, names=True):
    from cadkit import stepio
    return stepio.load(step_path, names=names)


def material_map(spec, parts):
    """Material per part index from 'PLA', 'steel:9-34,42-49;PLA:rest' or a JSON file {idx|name: mat}."""
    import json
    if spec is None:
        return {p.idx: None for p in parts}
    if os.path.isfile(spec):
        raw = json.load(open(spec))
        m = {}
        for p in parts:
            m[p.idx] = raw.get(str(p.idx)) or raw.get(p.name) or raw.get("rest")
        return m
    if ":" not in spec:
        return {p.idx: spec for p in parts}
    m, rest = {}, None
    for chunk in spec.split(";"):
        mat, idx = chunk.split(":", 1)
        if idx.strip() == "rest":
            rest = mat.strip()
        else:
            for i in indices(idx):
                m[i] = mat.strip()
    return {p.idx: m.get(p.idx, rest) for p in parts}

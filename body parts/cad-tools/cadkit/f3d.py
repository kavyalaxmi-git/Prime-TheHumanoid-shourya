"""Fusion 360 .f3d archives: list and extract. f3d is a zip whose big entries use zstd
(compression method 93), which Python's zipfile cannot read. Needs `zstandard`
(the anaconda python in env.F3D_PYTHON has it).

What is inside: Fusion stores B-rep as .smt / .smb (ShapeManager, not STEP), a design
JSON/XML tree with component and body names, and PNG thumbnails. Use the names and the
thumbnail to cross-check a STEP; geometry still comes from the STEP.
"""

import os
import struct
import zipfile


def entries(path):
    """[(name, method, compressed, size)] of every member."""
    with zipfile.ZipFile(path) as z:
        return [(i.filename, i.compress_type, i.compress_size, i.file_size) for i in z.infolist()]


def read(path, name):
    """Bytes of one member, zstd or deflate or stored."""
    with zipfile.ZipFile(path) as z:
        info = z.getinfo(name)
        if info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            return z.read(name)
    with open(path, "rb") as f:
        f.seek(info.header_offset)
        head = f.read(30)
        nlen, xlen = struct.unpack("<HH", head[26:30])
        f.seek(info.header_offset + 30 + nlen + xlen)
        raw = f.read(info.compress_size)
    if info.compress_type == 93:
        import zstandard
        return zstandard.ZstdDecompressor().decompress(raw, max_output_size=max(info.file_size, 1))
    raise NotImplementedError(f"compression {info.compress_type} for {name}")


def extract(path, out_dir, only=None):
    """Extract members (all, or those whose name contains any string in only). Returns paths."""
    os.makedirs(out_dir, exist_ok=True)
    done = []
    for name, *_ in entries(path):
        if name.endswith("/") or (only and not any(o in name for o in only)):
            continue
        parts = name.replace("\\", "/").split("/")
        if parts[0] == "" or ":" in parts[0]:
            continue  # absolute or drive-letter member name
        root = os.path.normcase(os.path.realpath(out_dir))
        dest = os.path.join(out_dir, *parts)
        if os.path.commonpath([root, os.path.normcase(os.path.realpath(dest))]) != root:
            continue  # zip-slip guard: the member would land outside out_dir
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(read(path, name))
        done.append(dest)
    return done


def counts(path):
    """Members by kind: B-rep bodies (.smb/.smbh/.smt), images, other. Body count ~ STEP solid count."""
    import collections
    c = collections.Counter()
    for name, _, _, size in entries(path):
        if name.endswith("/"):
            continue
        low = name.lower()
        kind = ("brep" if low.endswith((".smb", ".smt")) else "brep header" if low.endswith(".smbh")
                else "image" if low.endswith((".png", ".jpg")) else "other")
        c[kind] += 1
    return dict(c)


def names(path, min_len=3):
    """Best effort: quoted name fields in text members. Fusion keeps most names in binary
    segments, so this is often empty; then use counts() and the thumbnail."""
    import re
    found = set()
    for name, _, _, size in entries(path):
        if size > 20e6 or name.lower().endswith((".png", ".jpg", ".smt", ".smb")):
            continue
        try:
            data = read(path, name)
        except Exception:
            continue
        for m in re.finditer(rb'"(?:name|Name|displayName)"\s*:\s*"([^"]{%d,80})"' % min_len, data):
            found.add(m.group(1).decode("utf-8", "replace"))
    return sorted(found)

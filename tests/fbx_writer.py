"""Writer FBX tối thiểu (binary + ASCII) chỉ để test bộ đọc."""
import struct, zlib
import numpy as np

class N:
    def __init__(s, name, props=(), children=()):
        s.name, s.props, s.children = name, list(props), list(children)

def _prop(p):
    if isinstance(p, bool): return b"C" + bytes([int(p)])
    if isinstance(p, (int, np.integer)) and abs(int(p)) > 2**31-1: return b"L" + struct.pack("<q", int(p))
    if isinstance(p, (int, np.integer)): return b"I" + struct.pack("<i", int(p))
    if isinstance(p, float): return b"D" + struct.pack("<d", p)
    if isinstance(p, str):
        b = p.encode(); return b"S" + struct.pack("<I", len(b)) + b
    if isinstance(p, np.ndarray):
        code, dt = {"f8": (b"d", "<f8"), "i4": (b"i", "<i4"), "i8": (b"l", "<i8")}[p.dtype.kind + str(p.dtype.itemsize)]
        raw = p.astype(dt).tobytes(); comp = zlib.compress(raw)
        return code + struct.pack("<III", len(p), 1, len(comp)) + comp
    raise TypeError(p)

def write_binary(path, nodes, version=7400):
    out = bytearray(b"Kaydara FBX Binary  \x00\x1a\x00" + struct.pack("<I", version))
    def w(n, base):
        pb = b"".join(_prop(p) for p in n.props)
        nm = n.name.encode()
        hdr = 13 + len(nm)
        start = base
        body = bytearray()
        pos = start + hdr + len(pb)
        for c in n.children:
            body += w(c, pos + len(body))
        if n.children: body += b"\0" * 13
        end = start + hdr + len(pb) + len(body)
        return struct.pack("<III", end, len(n.props), len(pb)) + bytes([len(nm)]) + nm + pb + bytes(body)
    for n in nodes: out += w(n, len(out))
    out += b"\0" * 13
    open(path, "wb").write(out)

def write_ascii(path, nodes):
    lines = ["; FBX 7.4.0 project file"]
    def fmt(p):
        if isinstance(p, str): return '"' + p + '"'
        if isinstance(p, bool): return str(int(p))
        return repr(p)
    def w(n, ind):
        t = "\t" * ind
        arrs = [p for p in n.props if isinstance(p, np.ndarray)]
        if arrs:
            a = arrs[0]
            lines.append(f"{t}{n.name}: *{len(a)} {{")
            lines.append(f"{t}\ta: " + ",".join(repr(float(x)) if a.dtype.kind == 'f' else str(int(x)) for x in a))
            lines.append(f"{t}}}")
            return
        pr = ", ".join(fmt(p) for p in n.props)
        if n.children:
            lines.append(f"{t}{n.name}: {pr} {{")
            for c in n.children: w(c, ind + 1)
            lines.append(f"{t}}}")
        else:
            lines.append(f"{t}{n.name}: {pr}")
    for n in nodes: w(n, 0)
    open(path, "w").write("\n".join(lines))

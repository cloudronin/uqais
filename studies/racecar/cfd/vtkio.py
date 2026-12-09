# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# SPDX-FileCopyrightText: 2026 Vishnu Vettrivel
"""Reader for the legacy VTK POLYDATA files OpenFOAM's `surfaces` function object writes.

Handles ASCII and binary (big-endian) files with POINTS, POLYGONS, and CELL_DATA / POINT_DATA
blocks written as FIELD arrays or SCALARS/VECTORS.
"""

import numpy as np

_DT = {"float": ">f4", "double": ">f8", "int": ">i4", "vtktypeint32": ">i4", "vtktypeint64": ">i8", "long": ">i8"}


class _Reader:
    def __init__(self, data):
        self.d = data
        self.i = 0
        self.binary = False

    def line(self):
        j = self.d.index(b"\n", self.i)
        s = self.d[self.i:j].decode("latin-1").strip()
        self.i = j + 1
        return s

    def nonempty(self):
        while self.i < len(self.d):
            s = self.line()
            if s:
                return s
        return None

    def array(self, n, dtype):
        dt = np.dtype(_DT[dtype.lower()])
        if self.binary:
            nb = n * dt.itemsize
            a = np.frombuffer(self.d[self.i:self.i + nb], dt).copy()
            self.i += nb
            return a
        vals = []
        while len(vals) < n:
            vals += self.line().split()
        return np.array(vals[:n], dtype=dt.newbyteorder("="))


def read_polydata(path):
    """Return dict: points (N,3), faces (list of int arrays), cell_data {name: arr}, point_data {...}."""
    r = _Reader(open(path, "rb").read())
    r.line()
    r.line()
    r.binary = r.line().upper() == "BINARY"
    out = {"points": None, "faces": [], "cell_data": {}, "point_data": {}}
    target = {}  # FIELD blocks before any CELL_DATA/POINT_DATA (e.g. TimeValue) land here
    while True:
        s = r.nonempty()
        if s is None:
            break
        tok = s.split()
        key = tok[0].upper()
        if key == "DATASET":
            continue
        if key == "POINTS":
            n = int(tok[1])
            out["points"] = r.array(3 * n, tok[2]).reshape(n, 3).astype(np.float64)
        elif key in ("POLYGONS", "LINES", "VERTICES"):
            if len(tok) == 3:   # legacy: n size, then n records "k i0 .. ik-1"
                n, size = int(tok[1]), int(tok[2])
                conn = r.array(size, "int")
                faces, k = [], 0
                for _ in range(n):
                    m = conn[k]
                    faces.append(conn[k + 1:k + 1 + m])
                    k += 1 + m
            else:
                raise ValueError(f"unsupported {s}")
            if key == "POLYGONS":
                out["faces"] = faces
            elif key == "LINES":
                out["lines"] = faces
        elif key == "OFFSETS":   # newer legacy form: OFFSETS / CONNECTIVITY
            offs = r.array(int(tok[1]) if len(tok) > 1 else 0, tok[-1])
            s2 = r.nonempty().split()
            conn = r.array(int(s2[1]) if len(s2) > 2 else len(offs), s2[-1])
            out["faces"] = [conn[offs[i]:offs[i + 1]] for i in range(len(offs) - 1)]
        elif key in ("CELL_DATA", "POINT_DATA"):
            target = out["cell_data"] if key == "CELL_DATA" else out["point_data"]
        elif key == "FIELD":
            for _ in range(int(tok[2])):
                f = r.nonempty().split()
                name, ncomp, ntup, dtype = f[0], int(f[1]), int(f[2]), f[3]
                a = r.array(ncomp * ntup, dtype).astype(np.float64)
                target[name] = a.reshape(ntup, ncomp) if ncomp > 1 else a
        elif key in ("SCALARS", "VECTORS", "NORMALS"):
            name, dtype = tok[1], tok[2]
            ncomp = 3 if key != "SCALARS" else (int(tok[3]) if len(tok) > 3 else 1)
            if key == "SCALARS":
                r.line()  # LOOKUP_TABLE
            npts = len(out["faces"]) if target is out["cell_data"] else len(out["points"])
            a = r.array(ncomp * npts, dtype).astype(np.float64)
            target[name] = a.reshape(npts, ncomp) if ncomp > 1 else a
        elif key == "METADATA":
            while r.line():
                pass
    return out


def triangulate(faces):
    """Fan-triangulate polygons. Returns (tris (M,3), owner (M,) index of source face)."""
    tris, owner = [], []
    for fi, f in enumerate(faces):
        for k in range(1, len(f) - 1):
            tris.append((f[0], f[k], f[k + 1]))
            owner.append(fi)
    return np.array(tris, np.int64), np.array(owner, np.int64)


def read_polydata_lines(path):
    """Polylines (e.g. OpenFOAM streamLine output): points (N,3), offsets (L+1,) into a
    concatenated point list, and every POINT_DATA field reordered to match."""
    d = read_polydata(path)
    lines = d.get("lines") or []
    idx = np.concatenate(lines) if lines else np.zeros(0, int)
    offsets = np.concatenate([[0], np.cumsum([len(l) for l in lines])]).astype(np.int64)
    out = {"points": d["points"][idx], "offsets": offsets}
    for k, v in d["point_data"].items():
        out[k] = v[idx]
    return out

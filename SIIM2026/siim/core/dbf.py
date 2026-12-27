"""Lector mínimo de archivos dBase/FoxPro (.DBF) sin dependencias. Soporta tipos C, N, F, D, L (los memo M se devuelven vacíos)."""
import struct
from pathlib import Path

ENCODINGS = {0x01: "cp437", 0x02: "cp850", 0x03: "cp1252", 0xC8: "cp1250", 0x65: "cp866"}


class DbfFile:
    def __init__(self, path):
        self.path = Path(path)
        with open(self.path, "rb") as f:
            h = f.read(32)
            self.n, self.hl, self.rl = struct.unpack("<IHH", h[4:12])
            self.enc = ENCODINGS.get(h[29], "cp1252")
            self.fields, off = [], 1
            while True:
                b = f.read(32)
                if not b or b[0] == 0x0D:
                    break
                nm = b[:11].split(b"\0")[0].decode("latin1")
                t, ln, dc = chr(b[11]), b[16], b[17]
                self.fields.append((nm, t, off, ln, dc))
                off += ln
        self.names = [x[0] for x in self.fields]

    def __len__(self):
        return self.n

    def __iter__(self):
        enc, fields = self.enc, self.fields
        with open(self.path, "rb") as f:
            f.seek(self.hl)
            for _ in range(self.n):
                raw = f.read(self.rl)
                if len(raw) < self.rl:
                    break
                if raw[:1] == b"*":              # registro borrado
                    continue
                s = raw.decode(enc, "replace")
                d = {}
                for nm, t, off, ln, dc in fields:
                    v = s[off:off + ln].strip()
                    if t in "NF":
                        if not v or v in ("-", "."):
                            v = None
                        else:
                            try:
                                v = float(v) if (dc or "." in v) else int(v)
                            except ValueError:
                                v = None
                    elif t == "D":
                        v = f"{v[:4]}-{v[4:6]}-{v[6:8]}" if len(v) == 8 and v.strip("0") else None
                    elif t == "L":
                        v = v.upper() in ("T", "Y")
                    elif t == "M":
                        v = None
                    d[nm] = v
                yield d

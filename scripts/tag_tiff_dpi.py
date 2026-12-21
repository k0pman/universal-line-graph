"""Patch the resolution tags of a classic TIFF in place (no re-encoding).

Origin exports the page with the requested pixel size but leaves the 300 dpi
tag in the header; call tag_tiff_dpi(path, 600) after every "tif" save_fig.

The RATIONAL values are two 4-byte LONGs, not SHORTs - reading them as
SHORTs silently yields a denominator of 0 and the patch is skipped.
"""
import struct


def tag_tiff_dpi(path, dpi=600):
    try:
        with open(path, "r+b") as fh:
            head = fh.read(8)
            if head[:2] == b"II":
                end = "<"
            elif head[:2] == b"MM":
                end = ">"
            else:
                return False
            if struct.unpack(end + "H", head[2:4])[0] != 42:
                return False
            off = struct.unpack(end + "I", head[4:8])[0]
            fh.seek(off)
            n = struct.unpack(end + "H", fh.read(2))[0]
            for i in range(n):
                base = off + 2 + i * 12
                fh.seek(base)
                entry = fh.read(12)
                tag, typ, cnt = struct.unpack(end + "HHI", entry[:8])
                if tag in (282, 283):                 # XResolution / YResolution
                    voff = struct.unpack(end + "I", entry[8:12])[0]
                    fh.seek(voff)
                    fh.write(struct.pack(end + "II", dpi, 1))
                elif tag == 296:                      # ResolutionUnit -> inch
                    fh.seek(base + 8)
                    fh.write(struct.pack(end + "H", 2))
        return True
    except Exception:
        return False

"""Universal CSV/table reader for the line-graph builders (stdlib only).

Any delimiter (comma, semicolon, tab or plain whitespace), optional comment
lines, header rows (dropped automatically because they carry no numbers),
Fortran D exponents, and the band-structure export convention where a y value
of 1e+308 marks the end of one curve and the start of the next.
"""
import os

_SEPS = (",", ";", "\t")
_COMMENTS = ("#", "//", "!")


def sniff_separator(path, max_lines=20):
    """Pick the delimiter from the first data lines (majority vote)."""
    with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
        lines = [ln.rstrip("\r\n") for _, ln in zip(range(max_lines), fh)
                 if ln.strip()]
    if not lines:
        return ","
    best, best_count = None, -1
    for sep in _SEPS:
        cnts = [ln.count(sep) for ln in lines]
        if cnts and min(cnts) == max(cnts) and cnts[0] > 0:
            if cnts[0] > best_count:
                best, best_count = sep, cnts[0]
    if best is not None:
        return best
    return None                        # None = split on whitespace


def read_columns(path, separator="auto", skip_rows=0, comment=None):
    """Return (columns, ncols) as a list of column lists (row-major parse).

    Rows that contain no numeric token at all (header lines, units rows,
    blank lines) are dropped.  Non-numeric cells become float('nan').
    """
    if separator == "auto":
        separator = sniff_separator(path)
    rows = []
    with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
        for i, line in enumerate(fh):
            if i < skip_rows:
                continue
            line = line.strip()
            if not line:
                continue
            if comment and line.startswith(comment):
                continue
            if line.startswith(_COMMENTS):
                continue
            parts = line.split(separator) if separator else line.split()
            nums, ok = [], False
            for t in parts:
                t = t.strip()
                if not t:
                    nums.append(float("nan"))
                    continue
                try:
                    nums.append(float(t.replace("D", "E").replace("d", "e")))
                    ok = True
                except ValueError:
                    nums.append(float("nan"))
            if ok:
                rows.append(nums)
    if not rows:
        return [], 0
    ncol = max(len(r) for r in rows)
    cols = [[r[i] if i < len(r) else float("nan") for r in rows]
            for i in range(ncol)]
    return cols, ncol


def load_series(spec):
    """Return [(x_list, y_list), ...] for one series spec.

    Data source: either a CSV file (`file`, `xcol`, `ycol`, ...) or inline
    `x` / `y` lists in the config (handy for short bar panels).
    Normal mode: a single (x, y) pair.
    band_mode: the y column is split at every value > 1e+300 (the band-structure
    band separator) into one (x, y) segment per curve.
    """
    if spec.get("file"):
        path = spec["file"]
        if not os.path.isabs(path):
            path = os.path.join(spec.get("_base_dir", ""), path)
        cols, ncol = read_columns(path, spec.get("separator", "auto"),
                                  spec.get("skip_rows", 0), spec.get("comment"))
        if ncol < 2:
            raise RuntimeError(
                "series '%s': fewer than 2 columns in %s" % (spec.get("id"), path))
        x = cols[int(spec.get("xcol", 0))]
        y = cols[int(spec.get("ycol", 1))]
    else:
        x = [float(v) for v in spec.get("x", [])]
        y = [float(v) for v in spec.get("y", [])]
        if not x or not y or len(x) != len(y):
            raise RuntimeError(
                "series '%s': inline data needs equal-length x and y lists"
                % spec.get("id"))
        return [(x, y)]
    if not spec.get("band_mode"):
        return [(x, y)]
    segs, cur_x, cur_y = [], [], []
    for xi, v in zip(x, y):
        if v == v and v > 1e300:                       # band separator row
            if cur_y:
                segs.append((cur_x, cur_y))
                cur_x, cur_y = [], []
        else:
            cur_x.append(xi)
            cur_y.append(v)
    if cur_y:
        segs.append((cur_x, cur_y))
    return segs

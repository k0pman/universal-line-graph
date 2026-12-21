"""Shared axis-limit helper for publication line graphs.

The limits are derived from the data instead of being copied from a
reference figure.  The curves get a head room above the maximum so that
nothing touches the frame, and the tick step is a "nice" number with only
a few labels.  Pure python (no numpy) so the module works both inside the
OriginPro embedded interpreter and in a normal matplotlib environment.
"""
import math

# "nice" tick steps only (1 / 2 / 2.5 / 5 x 10^k)
_NICE = (1.0, 2.0, 2.5, 5.0, 10.0)


def _steps(span):
    out = set()
    mag = 10.0 ** math.floor(math.log10(span)) if span > 0 else 1.0
    for k in (-3, -2, -1, 0, 1, 2):
        for m in _NICE:
            s = m * (10.0 ** k)
            if s > 0:
                out.add(round(s, 12))
    return sorted(out)


def nice_axis(vals, n_min=4, n_max=8, zero_base=True, headroom=0.12):
    """Return (lo, hi, ticks) for an axis that leaves the curves room.

    * non-negative data start at exactly 0
    * the limits are placed a head room (12 % of the data range by default)
      above the maximum, so that no curve touches the frame and the panels
      are not crowded (target: peak at 73-88 % of the panel height)
    * the tick step is taken from the "nice" set (1 / 2 / 2.5 / 5 x 10^k)
      with 4 to 8 intervals, and the candidate with the least wasted space
      wins (ties -> the larger step, i.e. fewer labels)
    """
    v = [x for x in vals if x is not None and x == x and abs(x) < 1e30]
    if not v:
        return 0.0, 1.0, [0.0, 0.5, 1.0]
    lo, hi = min(v), max(v)
    if zero_base and lo >= 0.0:
        lo = 0.0
    span = hi - lo
    if span <= 0:
        span = max(abs(hi), 1.0)

    best = None
    for hr, nmax in ((headroom, n_max), (headroom * 0.6, n_max),
                     (headroom * 0.3, n_max), (0.0, n_max),
                     (headroom, n_max + 3), (0.0, n_max + 5)):
        dlo = lo * (1.0 + hr) if lo < 0.0 else lo
        dhi = hi * (1.0 + hr)
        cand = None
        for s in _steps(span):
            nlo = math.floor(dlo / s + 1e-9) * s
            nhi = math.ceil(dhi / s - 1e-9) * s
            if nhi < dhi - 1e-9 or nlo > lo + 1e-9:
                continue
            n = int(round((nhi - nlo) / s))
            if n < n_min or n > nmax:
                continue
            waste = (nhi - dhi) + (dlo - nlo)
            key = (round(waste, 9), n)      # least waste, then fewest labels
            if cand is None or key < cand[0]:
                cand = (key, s, nlo, nhi)
        if cand is not None:
            best = cand
            break

    if best is None:                          # fall back to 5 equal intervals
        s = span / 5.0
        nlo = math.floor(lo / s) * s
        nhi = math.ceil(hi / s) * s
    else:
        _, s, nlo, nhi = best

    n = int(round((nhi - nlo) / s))
    ticks = [round(nlo + i * s, 10) for i in range(n + 1)]
    return nlo, nhi, ticks


def nice_step(lo, hi, n_min=4, n_max=8):
    """Return only the tick step that nice_axis() would use."""
    return nice_axis([lo, hi], n_min, n_max)[1]

"""Universal publication graph builder for OriginPro (originpro over COM).

One JSON config drives everything: series (CSV files or inline arrays;
line / scatter / line+symbol / bar; colours, hatches, borders, markers),
graphs (page + layers + axes + category/value labels + legends), exports and
editable .opju project files.  Nothing in this file is project-specific.

Run inside a running Origin via COM (if an Origin MCP bridge is running, shut
it down first - COM `run -pyf` silently fails otherwise - and restart it
afterwards with start_bridge.ps1):

    powershell -ExecutionPolicy Bypass -File "scripts\\run_in_origin.ps1" `
        -Py "C:\\path\\build_origin.py" -Args "-c C:\\path\\config.json"

Verified building blocks (see ../references/lessons_learned.md):
  * page.kar = 0 before any page.width/height assignment
  * page defined in 600-dpi dots; layers placed as percent of page
  * X title = real axis-title object (label -xb) + explicit fsize
  * Y title = free label created at POSITIVE x, rotate 90, scale-unit
    position, rotation re-asserted after the position setters
  * line width only via p.set_cmd("-wp <pt>")
  * bar borders: `set -pbc color(r,g,b)` is ignored for column plots; use
    palette index 1 (-pbc 1 = black) for a uniform border; bar width via
    `-vg <gap % of slot>`; per-bar fill via an RGB column + `-pfbr <range>`
  * grouped bars: separate numeric-X series with explicit offsets, never
    `layer -g` (grouped columns touch and get per-series coloured borders)
  * labels: .text first, position properties LAST (a text write resets
    the box geometry)
  * legend recreated AFTER the layer is positioned
  * export only after save -> reload (labels draw beneath plots in-session)
  * 600 dpi TIFF: save with width=0 (native page pixels), then patch the
    RATIONAL resolution tags (Origin leaves 300 in the header)
"""
import argparse
import json
import os
import shutil
import sys
import traceback

import originpro as op

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from limits import nice_axis
from tag_tiff_dpi import tag_tiff_dpi
from csv_io import load_series

LOG_PATH = None


def log(*a):
    if LOG_PATH:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(" ".join(str(x) for x in a) + "\n")


def lt(stmt):
    try:
        r = op.lt_exec(stmt)
        if r is False:
            log("   FAILED LT:", stmt)
        return r
    except Exception as e:
        log("   LT EXC:", stmt, e)
        return None


try:
    from originpro.utils import ocolor as _ocolor
except Exception:
    _ocolor = op.ocolor


def font_index(font):
    try:
        return op.lt_int('font("%s")' % font)
    except Exception:
        return -1


def rich(text, font, bold=True):
    """Wrap plain text into Origin rich text; pass through existing escapes."""
    if text.startswith("\\f:"):
        return text
    return "\\f:%s(\\b(%s))" % (font, text) if bold else "\\f:%s(%s)" % (font, text)


def get_label(gname, idx, *names):
    gl = op.find_graph(gname)[idx - 1]
    for nm in names:
        try:
            o = gl.label(nm)
            if o:
                return o
        except Exception:
            pass
    return None


def clean(v):
    """Origin from_list dislikes NaN; turn it into None."""
    return None if v != v else v


def lt_color(rgb):
    """Origin colour index for an RGB triple (used by per-bar fill columns)."""
    return op.lt_int("color(%d,%d,%d)" % (int(rgb[0]), int(rgb[1]), int(rgb[2])))


# plot_type -> Origin add_plot type string
_PLOT_TYPES = {"line": "l", "bar": "c", "scatter": "s", "line_symbol": "y"}


# --------------------------------------------------------------------------- #
#  data: one workbook per series
# --------------------------------------------------------------------------- #
def build_book(series_id, spec, segs, cfg):
    ws = op.new_sheet("w", "Series_" + series_id)
    if spec.get("band_mode"):
        for i, (x, y) in enumerate(segs):
            ws.from_list(2 * i, [clean(v) for v in x], lname="", axis="X")
            ws.from_list(2 * i + 1, [clean(v) for v in y], lname="", axis="Y")
        log("   book", series_id, "bands", len(segs))
    else:
        x, y = segs[0]
        ws.from_list(0, [clean(v) for v in x], lname="", axis="X")
        ws.from_list(1, [clean(v) for v in y],
                     lname=spec.get("label", series_id), axis="Y")
        fills = spec.get("fills")
        if fills:
            # per-bar / per-point RGB fill column -> `set -pfbr` range
            if len(fills) != len(y):
                raise RuntimeError(
                    "series '%s': fills has %d colours for %d points"
                    % (series_id, len(fills), len(y)))
            ws.from_list(2, [lt_color(c) for c in fills], lname="RGB", axis="Y")
        log("   book", series_id, "points", len(x))
    try:
        ws.get_book().name = "Series_" + series_id
    except Exception as e:
        log("   book rename warn", e)
    return ws


# --------------------------------------------------------------------------- #
#  geometry
# --------------------------------------------------------------------------- #
def set_page(gname, w_in, h_in, dpi):
    lt("win -a %s; page.kar = 0;" % gname)
    lt("page.resx = %d;" % dpi)
    lt("page.resy = %d;" % dpi)
    lt("page.width = %d;" % int(round(w_in * dpi)))
    lt("page.height = %d;" % int(round(h_in * dpi)))


def place_layer(gname, idx, layer, pw, ph):
    gl = op.find_graph(gname)[idx - 1]
    gl.set_float("left", layer["left_in"] / pw * 100.0)
    gl.set_float("top", layer["top_in"] / ph * 100.0)
    gl.set_float("width", layer["width_in"] / pw * 100.0)
    gl.set_float("height", layer["height_in"] / ph * 100.0)


# --------------------------------------------------------------------------- #
#  limits (explicit or data-driven)
# --------------------------------------------------------------------------- #
def resolve_limits(layer, cfg, series_map, segs_cache):
    x = dict(layer.get("x", {}))
    y = dict(layer.get("y", {}))
    cat = x.get("categorical")
    if cat:
        x["from"] = cat["positions"][0]
        x["to"] = cat["positions"][-1]
    if x.get("auto") and not cat:
        vals = []
        for sid in layer["series"]:
            for (xs, ys) in segs_cache[sid]:
                vals += [xi for xi in xs if xi == xi and abs(xi) < 1e30]
        lo, hi, ticks = nice_axis(vals, headroom=x.get("headroom", 0.05))
        x["from"], x["to"] = lo, hi
        x.setdefault("inc", ticks[1] - ticks[0] if len(ticks) > 1
                     else (hi - lo) / 5.0)
    if y.get("auto"):
        vals = []
        for sid in layer["series"]:
            for (xs, ys) in segs_cache[sid]:
                for xi, yi in zip(xs, ys):
                    if yi != yi or abs(yi) > 1e30:
                        continue
                    if "from" in x and xi < x["from"]:
                        continue
                    if "to" in x and xi > x["to"]:
                        continue
                    vals.append(yi)
        lo, hi, ticks = nice_axis(vals, headroom=y.get("headroom", 0.12))
        y["from"], y["to"] = lo, hi
        y.setdefault("inc", ticks[1] - ticks[0] if len(ticks) > 1
                     else (hi - lo) / 5.0)
    x.setdefault("inc", (x.get("to", 1) - x.get("from", 0)) / 5.0)
    y.setdefault("inc", (y.get("to", 1) - y.get("from", 0)) / 5.0)
    return x, y


_STYLES = {"solid": 0, "dash": 2, "dot": 3, "dashdot": 4, "shortdash": 5}


def _ref_color(r):
    c = r.get("color", [0, 0, 0])
    return "color(%d,%d,%d)" % (int(c[0]), int(c[1]), int(c[2]))


# --------------------------------------------------------------------------- #
#  layer styling
# --------------------------------------------------------------------------- #
def style_axes(gname, idx, layer, x, y, cfg):
    tick_pt = cfg.get("tick_size", 22)
    frame_th = cfg.get("frame_thickness", 2.0)
    tick_len = cfg.get("tick_length", 8)

    def lts(stmt):
        return lt("win -a %s; layer -s %d; %s" % (gname, idx, stmt))

    cat = x.get("categorical")
    if cat:
        pos = cat["positions"]
        lts("layer.x.from = %g;" % pos[0])
        lts("layer.x.to = %g;" % pos[-1])
        lts("layer.x.label.type = 10;")
        lts('layer.x.label.string$ = "%s";' % " ".join(cat["labels"]))
        lts('layer.x.ticksbydata$ = "%s";' % " ".join("%.12f" % p for p in pos))
    else:
        if "from" not in x or "to" not in x:
            raise RuntimeError(
                "layer '%s' (graph '%s'): x needs from/to, auto, or categorical"
                % (layer.get("name", idx), gname))
        lts("layer.x.from = %g;" % x["from"])
        lts("layer.x.to = %g;" % x["to"])
        lts("layer.x.inc = %g;" % x.get("inc"))
    if "from" not in y or "to" not in y:
        raise RuntimeError(
            "layer '%s' (graph '%s'): y needs from/to or auto"
            % (layer.get("name", idx), gname))
    lts("layer.y.from = %g;" % y["from"])
    lts("layer.y.to = %g;" % y["to"])
    lts("layer.y.inc = %g;" % y.get("inc"))

    for ax in ("x", "y"):
        lts("layer.%s.thickness = %g;" % (ax, frame_th))
        lts("layer.%s.tickthickness = %g;" % (ax, frame_th))
        lts("layer.%s.ticks = 1;" % ax)
        lts("layer.%s.ticklength = %g;" % (ax, tick_len))
        lts("layer.%s.opposite = 1;" % ax)
        lts("layer.%s.label.pt = %g;" % (ax, tick_pt))
        lts('layer.%s.label.font = font("%s");' % (ax, cfg["font"]))
        lts("layer.%s.label.bold = 1;" % ax)
        lts("layer.%s.label.color = color(black);" % ax)
        lts("layer.%s.color = color(black);" % ax)
        lts("layer.%s.showGrids = 0;" % ax)
        if layer.get("minor_ticks"):
            lts("layer.%s.minorticks = 1;" % ax)

    # numeric-X bar charts: hide the numeric tick labels and put the ticks
    # at the category centres; rich-text category labels are added later
    # (set_categories) so they match the rest of the typography exactly
    if layer.get("categories"):
        pos = layer["categories"]["positions"]
        lts("layer.x.ticks = 1;")
        lts("layer.x.opposite = 1;")
        lts("layer.x.showLabels = 0;")
        lts('layer.x.ticksbydata$ = "%s";' % " ".join("%.12f" % p for p in pos))

    # reference lines (dashed guides / zero lines)
    for ax, rkey, refs in (("x", "x", x.get("refs") or []),
                           ("y", "y", y.get("refs") or [])):
        if not refs:
            continue
        lts("layer.%s.reflines.count = %d;" % (ax, len(refs)))
        lts("layer.%s.reflines.lineshow = 1;" % ax)
        for i, r in enumerate(refs, 1):
            lts("layer.%s.refline%d.value = %.12g;" % (ax, i, r["value"]))
            lts("layer.%s.refline%d.labelshow = 0;" % (ax, i))
            lts("layer.%s.refline%d.LINECOLOR = %s;" % (ax, i, _ref_color(r)))
            lts("layer.%s.refline%d.LINESTYLE = %d;" % (ax, i,
                _STYLES.get(r.get("style", "dash"), 2)))
            lts("layer.%s.refline%d.LINETHICKNESS = %g;" % (ax, i,
                r.get("thickness", 2.5)))


def _style_bar(gname, idx, pidx, spec, ws):
    """Column/bar styling: fill, hatch, uniform black border, width (`-vg`)."""
    p = op.find_graph(gname)[idx - 1].plot_list()[pidx - 1]
    try:
        p.color = tuple(spec.get("color", [0, 0, 0]))
    except Exception as e:
        log("   bar colour warn", e)
    cmds = []
    if spec.get("fills") and ws is not None:
        try:
            # per-bar RGB column: one `set` statement with the sheet range
            cmds.append("range __rgb = %s!3; set __pr -pfbr __rgb;" % ws.lt_range())
        except Exception as e:
            log("   bar fills warn", e)
    pattern = spec.get("pattern")
    if pattern is not None:
        cmds.append("set __pr -pfp %d;" % int(pattern))
        pc = spec.get("pattern_color", [35, 35, 35])
        cmds.append("set __pr -pfc color(%d,%d,%d);"
                    % (int(pc[0]), int(pc[1]), int(pc[2])))
    if spec.get("border", 1) is not None:
        # `set -pbc color(r,g,b)` is silently ignored for column plots and
        # the border stays on Origin's per-series increment colour; the
        # palette index 1 (black) is the only reliable uniform border.
        cmds.append("set __pr -pbc 1;")
    bw = spec.get("border_width", 1.0)
    if bw is not None:
        cmds.append("set __pr -pbw %g;" % float(bw))
    gap = spec.get("gap", 52)
    if gap is not None:
        cmds.append("set __pr -vg %g;" % float(gap))
    if cmds:
        lt("win -a %s; layer -s %d; range __pr = !%d; %s"
           % (gname, idx, pidx, " ".join(cmds)))


def _style_xy(gname, idx, pidx, p, ptype, spec, cfg):
    """Line / scatter / line+symbol styling."""
    col = tuple(spec.get("color", [0, 0, 0]))
    try:
        p.color = col
    except Exception as e:
        log("   colour warn", e)
    width = spec.get("width", cfg.get("line_width", 2.0))
    if ptype in ("line", "line_symbol"):
        # line width only goes through the plot command:
        # -wp = points, -w = pts * 500 (legacy pair)
        for cmd in ("-wp %g" % width, "-w %d" % int(round(width * 500))):
            try:
                p.set_cmd(cmd)
            except Exception as e:
                log("   width warn", cmd, e)
    if spec.get("style") == "dash":
        try:
            p.set_cmd("-d 1")               # dashed curve (verified code)
        except Exception as e:
            log("   dash warn", e)
    marker = spec.get("marker")
    if ptype in ("scatter", "line_symbol") and marker is None:
        marker = 2                          # circle default
    if marker:
        fill = spec.get("marker_fill", spec.get("color", [0, 0, 0]))
        edge = spec.get("marker_edge", [0, 0, 0])
        stmts = ("range __s = !%d; set __s -kf 0; set __s -k %d; set __s -z %g; "
                 "set __s -csf color(%d,%d,%d); set __s -cse color(%d,%d,%d);"
                 % (pidx, int(marker), float(spec.get("marker_size", 7.5)),
                    int(fill[0]), int(fill[1]), int(fill[2]),
                    int(edge[0]), int(edge[1]), int(edge[2])))
        lt("win -a %s; layer -s %d; %s" % (gname, idx, stmts))


def style_plots(gname, idx, layer, series_map, segs_cache, books, cfg):
    gl = op.find_graph(gname)[idx - 1]
    plots = gl.plot_list()
    pi = 0
    for sid in layer["series"]:
        spec = series_map[sid]
        ptype = spec.get("plot_type", "line")
        n = len(segs_cache[sid]) if spec.get("band_mode") else 1
        for _ in range(n):
            if pi >= len(plots):
                log("   plot index overflow", sid)
                break
            p = plots[pi]
            pi += 1
            if ptype == "bar":
                _style_bar(gname, idx, pi, spec, books.get(sid))
            else:
                _style_xy(gname, idx, pi, p, ptype, spec, cfg)


def set_axis_titles(gname, idx, layer, x, y, cfg, show_y):
    font = cfg["font"]
    title_pt = cfg.get("title_size", 22)

    def lts(stmt):
        return lt("win -a %s; layer -s %d; %s" % (gname, idx, stmt))

    xt = x.get("title")
    if layer.get("show_x_title", True) and xt:
        # keep the REAL axis-title object: label -xb renders bold and
        # auto-centred under the frame
        lts('label -xb "%s";' % rich(xt, font))
        o = get_label(gname, idx, "XB", "xb")
        if o is not None:
            try:
                # explicit size: without it the object inherits the
                # template's 14 pt default and looks much smaller
                o.set_int("fsize", int(title_pt))
                o.set_int("font", font_index(font))
            except Exception as e:
                log("   x-title size warn", e)
    else:
        lts('label -xb " ";')

    yt = y.get("title")
    if show_y and layer.get("show_y_title", True) and yt:
        # The built-in yl title object is pinned at the template's page
        # position and cannot be moved while keeping its rotation - the Y
        # title must be a FREE label:
        #   1. create it at POSITIVE coordinates (negative x breaks the
        #      object-name registration),
        #   2. set position in raw scale units (x = axis units left of the
        #      frame, y = the title's vertical centre),
        #   3. re-assert the rotation because position setters reset it.
        lts('label -yl " ";')                       # suppress the built-in title
        nm = "YTT%d" % idx
        lts('label -p 2 40 -n %s "placeholder";' % nm)
        o = get_label(gname, idx, nm)
        if o is None:
            log("   y-title label missing", nm)
            return
        try:
            o.text = rich(yt, font)
            o.set_int("fsize", int(title_pt))
            o.set_int("font", font_index(font))
            o.color = (0, 0, 0)
            o.set_float("rotate", 90.0)
            # x is on the X scale (left of the frame), y on the Y scale
            xspan = x["to"] - x["from"]
            tx = y.get("title_x", x["from"] - 0.12 * xspan)
            ty = y.get("title_y", (y["from"] + y["to"]) / 2.0)
            o.set_float("x", tx)
            o.set_float("y", ty)
            o.set_float("rotate", 90.0)             # re-assert
        except Exception as e:
            log("   y-title warn", e)
    else:
        lts('label -yl " ";')


def set_legend(gname, idx, layer, series_map, segs_cache, cfg):
    spec = layer.get("legend") or {}
    if not spec.get("show", bool(layer.get("legend"))):
        # deleting the legend object is reliable; `layer.legend.show = 0`
        # can be silently ignored on a freshly templated graph
        lt("win -a %s; layer -s %d; label -r Legend;" % (gname, idx))
        return

    def lts(stmt):
        return lt("win -a %s; layer -s %d; %s" % (gname, idx, stmt))

    # recreate AFTER the layer has been positioned, otherwise only the
    # first layer of a multi-layer graph gets a legend
    lts("legend -r;")
    lts("layer.legend.show = 1;")
    lts("layer.legend.fsize = %d;" % spec.get("size", cfg.get("legend_size", 20)))
    lts('layer.legend.font = font("%s");' % cfg["font"])
    lts('layer.legend.fname = "%s";' % cfg["font"])

    # plot indices: plots were added in layer.series order
    idx_of, pi = {}, 1
    for sid in layer["series"]:
        idx_of[sid] = pi
        pi += len(segs_cache[sid]) if series_map[sid].get("band_mode") else 1

    entries = spec.get("entries", layer["series"])

    def entry_text(sid):
        t = series_map[sid].get("label", sid)
        if t.startswith("\\"):
            return t
        return "\\b( %s )" % t                    # padding spaces widen rows

    ncol = spec.get("columns", 1)
    lines = []
    for i in range(0, len(entries), ncol):
        chunk = entries[i:i + ncol]
        lines.append("".join("\\l(%d)%s" % (idx_of.get(sid, 1), entry_text(sid))
                             for sid in chunk))
    text = "\r\n".join(lines) + "\r\n"            # trailing newline = box height

    o = get_label(gname, idx, "legend", "Legend")
    if o is None:
        log("   legend object missing")
        return
    try:
        o.set_int("attach", 0)
        boxed = spec.get("boxed", True)
        o.set_int("background", 1 if boxed else 0)
        if boxed:
            o.set_int("fillcolor", _ocolor(tuple(spec.get("background", [255, 255, 255]))))
            o.set_int("bordercolor", _ocolor(tuple(spec.get("border", [0, 0, 0]))))
        o.set_int("font", font_index(cfg["font"]))
        o.text = text                              # text before geometry
        o.set_int("fsize", int(spec.get("size", cfg.get("legend_size", 20))))
        if spec.get("x") is not None:
            o.set_float("x", spec["x"])            # axis-unit box centre
        if spec.get("y") is not None:
            o.set_float("y", spec["y"])
    except Exception as e:
        log("   legend warn", e)


def set_labels(gname, idx, layer, cfg):
    font = cfg["font"]
    for lab in layer.get("labels", []):
        nm = lab["name"]
        box = lab.get("fill") is not None or lab.get("border") is not None
        coords = lab.get("coords", "percent")
        stmt = "label"
        if box:
            stmt += " -b 1 -j 1"
        if coords == "percent":
            # percent of the x/y scale; values beyond 0-100 draw outside
            # the frame (e.g. an E_F label at x = 102)
            stmt += " -p %.4f %.4f" % (lab["x"], lab["y"])
        stmt += ' -n %s "placeholder";' % nm
        lt("win -a %s; layer -s %d; %s" % (gname, idx, stmt))
        o = get_label(gname, idx, nm)
        if o is None:
            log("   label missing", nm)
            continue
        try:
            # text FIRST: assigning .text resets the box geometry
            o.text = rich(lab["text"], font, lab.get("bold", True))
            o.set_int("fsize", int(lab.get("size", cfg.get("label_size", 20))))
            o.set_int("font", font_index(font))
            if lab.get("color"):
                o.color = tuple(lab["color"])
            if lab.get("fill") is not None:
                o.set_int("fillcolor", _ocolor(tuple(lab["fill"])))
            if lab.get("border") is not None:
                o.set_int("bordercolor", _ocolor(tuple(lab["border"])))
            if coords == "data":
                # position LAST, in raw scale units
                o.set_float("x", lab["x"])
                o.set_float("y", lab["y"])
        except Exception as e:
            log("   label warn", nm, e)


def add_data_label(gname, idx, name, text, x, y, cfg, size, bold=True, color=None):
    """Create a free rich-text label at data coordinates (centre anchor)."""
    lt("win -a %s; layer -s %d; label -n %s \"placeholder\";" % (gname, idx, name))
    o = get_label(gname, idx, name)
    if o is None:
        log("   label missing", name)
        return
    try:
        o.text = rich(text, cfg["font"], bold)
        o.set_int("fsize", int(round(size)))
        o.set_int("font", font_index(cfg["font"]))
        if color:
            o.color = tuple(color)
        o.set_float("x", x)
        o.set_float("y", y)
    except Exception as e:
        log("   label warn", name, e)


def set_categories(gname, idx, layer, x, y, cfg):
    """Manual rich-text category labels under a numeric-X bar axis.

    layer["categories"] = {"positions": [...], "labels": [...],
                           "offset_in": 0.17, "size": <tick_size>}
    """
    cat = layer.get("categories")
    if not cat:
        return
    y0, y1 = y["from"], y["to"]
    off_in = cat.get("offset_in", 0.17)
    h_in = layer.get("height_in", 5.0)
    y_lab = y0 - off_in * (y1 - y0) / h_in
    size = cat.get("size", cfg.get("tick_size", 22))
    for i, (pos, label) in enumerate(zip(cat["positions"], cat["labels"])):
        add_data_label(gname, idx, "CAT%d" % i, label, pos, y_lab, cfg, size,
                       bold=True, color=cat.get("color"))


def set_value_labels(gname, idx, layer, series_map, segs_cache, y, cfg):
    """Value labels above bars / points (`value_labels` on a series spec).

    value_labels = {"format": "{:.3f}", "size": 20, "offset_pct": 3.0,
                    "color": [0, 0, 0], "below": false}
    """
    yr = y["to"] - y["from"]
    vn = 0
    for sid in layer["series"]:
        spec = series_map[sid]
        vl = spec.get("value_labels")
        if not vl:
            continue
        if vl is True:
            vl = {}
        off = vl.get("offset_pct", 3.0) / 100.0 * yr
        fmt = vl.get("format", "{:.3f}")
        size = vl.get("size", cfg.get("legend_size", 20))
        col = vl.get("color", spec.get("color", [0, 0, 0]))
        for (xs, ys) in segs_cache[sid]:
            for xi, yi in zip(xs, ys):
                if yi != yi or abs(yi) > 1e30:
                    continue
                below = vl.get("below")
                if below is None:
                    below = yi < 0
                y_pos = yi - off if below else yi + off
                add_data_label(gname, idx, "VAL%d" % vn, fmt.format(yi),
                               xi, y_pos, cfg, size, bold=True, color=col)
                vn += 1


def set_lines(gname, idx, layer):
    gl = op.find_graph(gname)[idx - 1]
    for ln in layer.get("lines", []):
        segs = [(ln["x1"], ln["y1"], ln["x2"], ln["y2"])]
        arrow = ln.get("arrow")
        if arrow == "both":
            # draw the same segment twice (A->B and B->A) so both ends
            # carry arrowheads
            segs.append((ln["x2"], ln["y2"], ln["x1"], ln["y1"]))
        for (x1, y1, x2, y2) in segs:
            obj = gl.add_line(x1, y1, x2, y2)
            if obj is None:
                log("   add_line failed")
                continue
            try:
                obj.width = ln.get("width", 2.0)
                obj.color = tuple(ln.get("color", [0, 0, 0]))
                if arrow:
                    obj.set_int("arrowendshape", 2)
                    obj.set_int("arrowendwidth", int(ln.get("head_width", 6)))
            except Exception as e:
                log("   line warn", e)


# --------------------------------------------------------------------------- #
#  graph assembly
# --------------------------------------------------------------------------- #
def build_graph(gspec, cfg, books, series_map, segs_cache):
    gp = op.new_graph(gspec["name"])
    gname = gp.name
    target = gspec["name"]
    if len(target) > 24:
        log("   graph name longer than 24 chars - Origin will truncate:", target)
    try:
        gp.name = target[:24]
        gname = gp.name
    except Exception as e:
        log("   graph rename warn", e)

    layers = [gp[0]]
    for _ in range(len(gspec["layers"]) - 1):
        layers.append(gp.add_layer(0))

    for i, layer in enumerate(gspec["layers"]):
        for sid in layer["series"]:
            spec = series_map[sid]
            ws = books[sid]
            ptype = _PLOT_TYPES.get(spec.get("plot_type", "line"), "l")
            if spec.get("band_mode"):
                for k in range(len(segs_cache[sid])):
                    layers[i].add_plot(ws, 2 * k + 1, 2 * k, type="l")
            else:
                layers[i].add_plot(ws, 1, 0, type=ptype)

    page = gspec.get("page", cfg.get("page",
                                     {"width_in": 7.75, "height_in": 7.3}))
    pw, ph = page["width_in"], page["height_in"]
    set_page(gname, pw, ph, cfg["dpi"])

    for i, layer in enumerate(gspec["layers"]):
        place_layer(gname, i + 1, layer, pw, ph)
        x, y = resolve_limits(layer, cfg, series_map, segs_cache)
        style_axes(gname, i + 1, layer, x, y, cfg)
        style_plots(gname, i + 1, layer, series_map, segs_cache, books, cfg)
        set_axis_titles(gname, i + 1, layer, x, y, cfg,
                        show_y=layer.get("show_y_title", i == 0))
        set_legend(gname, i + 1, layer, series_map, segs_cache, cfg)
        set_labels(gname, i + 1, layer, cfg)
        set_categories(gname, i + 1, layer, x, y, cfg)
        set_value_labels(gname, i + 1, layer, series_map, segs_cache, y, cfg)
        set_lines(gname, i + 1, layer)
    return gp, gname


# --------------------------------------------------------------------------- #
#  projects, exports, delivery
# --------------------------------------------------------------------------- #
def build_project_file(proj, cfg, series_map, segs_cache, graph_by_name):
    try:
        op.new(asksave=False)
    except Exception as e:
        log("new warn:", e)
    books, used = {}, set()
    for gname in proj["graphs"]:
        for layer in graph_by_name[gname]["layers"]:
            used.update(layer["series"])
    for sid in used:
        books[sid] = build_book(sid, series_map[sid], segs_cache[sid], cfg)
    keep = []
    for gname in proj["graphs"]:
        gp, g = build_graph(graph_by_name[gname], cfg, books, series_map,
                            segs_cache)
        keep.append(g)
    try:
        for g in op.graph_list():
            if g.name not in keep:
                g.destroy()
    except Exception as e:
        log("   graph cleanup warn", e)
    keep_b = set()
    for b in books.values():
        try:
            keep_b.add(b.get_book().name)
        except Exception:
            pass
    try:
        for p in op.pages():
            nm = getattr(p, "name", "")
            if nm and "Book" in nm and nm not in keep_b:
                p.destroy()
    except Exception as e:
        log("   book cleanup warn", e)
    out = os.path.join(cfg["out_dir"], proj["file"])
    try:
        op.save(out)
        log("   project saved", out, os.path.getsize(out))
    except Exception as e:
        log("   project save error", out, e)
    return out


def export_graphs(cfg, graph_by_name):
    for proj in cfg.get("project_files", []):
        path = os.path.join(cfg["out_dir"], proj["file"])
        # reload the saved project: labels created in-session draw BENEATH
        # the data plots; only after a save/reload round trip do they draw
        # above the curves
        try:
            op.new(asksave=False)
            if not op.open(path, asksave=False):
                log("   reload failed", path)
                continue
        except Exception as e:
            log("   reload error", path, e)
            continue
        for gname in proj["graphs"]:
            gspec = graph_by_name[gname]
            ex = gspec.get("export", {})
            if not ex:
                continue
            gp = op.find_graph(gspec["name"][:24])
            if gp is None:
                log("   reload lost graph", gname)
                continue
            stem = ex.get("stem", gname)
            if ex.get("png", True):
                p = os.path.join(cfg["out_dir"], stem + ".png")
                try:
                    gp.save_fig(p, type="png", replace=True,
                                width=ex.get("png_width", 1400))
                    log("   exported", p, os.path.getsize(p))
                except Exception as e:
                    log("   export error", stem, e)
            if ex.get("tiff", True):
                p = os.path.join(cfg["out_dir"], stem + ".tif")
                try:
                    # width=0 keeps the page's native 600-dpi pixels
                    gp.save_fig(p, type="tif", replace=True,
                                width=ex.get("tiff_width", 0))
                    tag_tiff_dpi(p, cfg["dpi"])
                    log("   exported", p, os.path.getsize(p))
                except Exception as e:
                    log("   export error", stem, e)


def deliver(cfg, graph_by_name):
    dest = cfg.get("deliver_dir")
    if not dest:
        return
    wanted = set()
    for proj in cfg.get("project_files", []):
        wanted.add(proj["file"])
        for gname in proj["graphs"]:
            ex = graph_by_name[gname].get("export", {})
            if not ex:
                continue
            stem = ex.get("stem", gname)
            if ex.get("png", True):
                wanted.add(stem + ".png")
            if ex.get("tiff", True):
                wanted.add(stem + ".tif")
    for f in wanted:
        src_f = os.path.join(cfg["out_dir"], f)
        if os.path.exists(src_f):
            shutil.copy2(src_f, os.path.join(dest, f))
    # hygiene: an explicit allow-list; remove only stale files that carry
    # this project's token - never glob-delete in a shared destination
    token = cfg.get("token", "")
    for f in os.listdir(dest):
        low = f.lower()
        if token and token.lower() not in low:
            continue
        if low.endswith((".png", ".tif", ".tiff", ".opju")) and f not in wanted:
            os.remove(os.path.join(dest, f))
            log("   removed stale file", f)


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-c", "--config", default="config.json")
    args = ap.parse_args()
    cfg_path = args.config
    if not os.path.isabs(cfg_path):
        # relative -c: current directory first, then the scripts directory
        cand = os.path.abspath(cfg_path)
        cfg_path = cand if os.path.exists(cand) else os.path.join(HERE, cfg_path)
    with open(cfg_path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    cfg_dir = os.path.dirname(cfg_path)

    def resolve(p, default):
        if not p:
            return default
        return p if os.path.isabs(p) else os.path.join(cfg_dir, p)

    cfg["out_dir"] = resolve(cfg.get("out_dir"), os.path.join(cfg_dir, "out"))
    if cfg.get("deliver_dir"):
        cfg["deliver_dir"] = resolve(cfg["deliver_dir"], None)
    os.makedirs(cfg["out_dir"], exist_ok=True)

    global LOG_PATH
    LOG_PATH = os.path.join(cfg["out_dir"], "build.log")

    cfg.setdefault("font", "Times New Roman")
    cfg.setdefault("dpi", 600)

    series_map, segs_cache = {}, {}
    for spec in cfg.get("series", []):
        sid = spec.get("id") or os.path.splitext(os.path.basename(spec["file"]))[0]
        spec["id"] = sid
        spec["_base_dir"] = cfg_dir
        if spec.get("file"):
            spec["file"] = resolve(spec["file"], None)
        series_map[sid] = spec
        segs_cache[sid] = load_series(spec)
        log("== series", sid, "segments", len(segs_cache[sid]),
            "points", len(segs_cache[sid][0][0]))
    graph_by_name = {g["name"]: g for g in cfg.get("graphs", [])}

    op.set_show(True)
    log("---- build start ----")
    for proj in cfg.get("project_files", []):
        build_project_file(proj, cfg, series_map, segs_cache, graph_by_name)
    export_graphs(cfg, graph_by_name)
    deliver(cfg, graph_by_name)
    try:
        op.new(asksave=False)                 # release the last project file
    except Exception as e:
        log("close warn:", e)
    log("---- build done ----")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        if LOG_PATH:
            with open(LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write("EXCEPTION:\n" + traceback.format_exc())
        raise

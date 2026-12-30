"""Universal line/bar-graph builder, matplotlib fallback (no Origin required).

Reads the SAME JSON config as build_origin.py, so a figure can be previewed
on any machine and finalised in Origin later (or vice versa).  Project
files (.opju) are an Origin concept - matplotlib only writes the image
exports (600 dpi LZW TIFF + PNG preview) into out_dir and copies them to
deliver_dir.

Run:
    python build_matplotlib.py -c path\\to\\config.json

Style parity with the Origin builder:
  * Times New Roman bold axis text; italic reserved for symbols (mathtext)
  * ticks on all four sides, inward, no grid lines
  * data-driven "nice" axis limits (limits.nice_axis) when "auto" is set
  * legend straight and bold - never italic (prop style="normal")
  * panel labels (a), (b) ... inside the plot frame
"""
import argparse
import json
import os
import re
import shutil
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from limits import nice_axis
from csv_io import load_series

plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 12,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Times New Roman",
    "mathtext.it": "Times New Roman:italic",
    "mathtext.bf": "Times New Roman:bold",
    "mathtext.default": "it",
    "axes.linewidth": 1.3,
    "xtick.major.width": 1.3,
    "ytick.major.width": 1.3,
    "xtick.major.size": 5.0,
    "ytick.major.size": 5.0,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
})

_LOCS = {
    "top_right": "upper right",
    "top_left": "upper left",
    "bottom_right": "lower right",
    "bottom_left": "lower left",
    "center": "center",
}
_STYLES = {"solid": "-", "dash": "--", "dot": ":",
           "dashdot": "-.", "shortdash": (0, (4, 2))}


def rich_to_mpl(text):
    """Convert Origin rich-text escapes to matplotlib mathtext.

    \\-(x) -> subscript, \\+(x) -> superscript, \\b(x) -> x, \\i(x) -> $x$,
    \\f:font(x) -> x.  Good enough for common labels; complex strings can be
    overridden per element with "mpl_text".
    """
    if not text:
        return text
    text = re.sub(r"\\f:[^(]*\(([^()]*)\)", lambda m: m.group(1), text)
    text = re.sub(r"\\b\(([^()]*)\)", lambda m: m.group(1), text)
    text = re.sub(r"\\i\(([^()]*)\)", lambda m: r"$%s$" % m.group(1), text)
    text = re.sub(r"\\\+\(([^()]*)\)", lambda m: r"$^{%s}$" % m.group(1), text)
    text = re.sub(r"\\-\(([^()]*)\)", lambda m: r"$_{%s}$" % m.group(1), text)
    return text


def resolve_limits(layer, cfg, series_map, segs_cache):
    x = dict(layer.get("x", {}))
    y = dict(layer.get("y", {}))
    cat = x.get("categorical")
    if cat:
        x["from"] = cat["positions"][0]
        x["to"] = cat["positions"][-1]
    if x.get("auto") and not cat:
        vals = [xi for sid in layer["series"]
                for (xs, ys) in segs_cache[sid] for xi in xs
                if xi == xi and abs(xi) < 1e30]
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


def _col(rgb):
    return tuple(c / 255.0 for c in rgb)


def _ticks(axr, cat=False):
    """Explicit tick list from from/to/inc (handles float noise)."""
    lo, hi, inc = axr["from"], axr["to"], axr.get("inc")
    n = int(round((hi - lo) / inc)) + 1
    return [lo + i * inc for i in range(n)]


def build_figure(gspec, cfg, series_map, segs_cache):
    page = gspec.get("page", cfg.get("page",
                                     {"width_in": 7.75, "height_in": 7.3}))
    pw, ph = page["width_in"], page["height_in"]
    fig = plt.figure(figsize=(pw, ph))

    for i, layer in enumerate(gspec["layers"]):
        L, T, W, H = (layer["left_in"], layer["top_in"],
                      layer["width_in"], layer["height_in"])
        # same percent-of-page placement as the Origin builder
        ax = fig.add_axes([L / pw, 1.0 - (T + H) / ph, W / pw, H / ph])
        x, y = resolve_limits(layer, cfg, series_map, segs_cache)

        # --- curves / bars -------------------------------------------------
        _MK = {1: "s", 2: "o", 3: "^", 4: "D", 5: "v",
               "square": "s", "circle": "o", "triangle": "^",
               "diamond": "D", "none": None}
        for sid in layer["series"]:
            spec = series_map[sid]
            ptype = spec.get("plot_type", "line")
            col = _col(spec.get("color", [0, 0, 0]))
            label = rich_to_mpl(spec.get("mpl_label", spec.get("label", sid)))
            lw = spec.get("width", cfg.get("line_width", 2.0))
            style = _STYLES.get(spec.get("style", "solid"), "-")
            if ptype == "bar":
                gap = float(spec.get("gap", 52))
                bw = max(0.02, (100.0 - gap) / 100.0)
                hatch = "///" if int(spec.get("pattern", 0) or 0) == 2 else None
                fills = spec.get("fills")
                bcol = [_col(c) for c in fills] if fills else col
                edge = _col([0, 0, 0])
                for k, (xs, ys) in enumerate(segs_cache[sid]):
                    ax.bar(xs, ys, width=bw, color=bcol, edgecolor=edge,
                           linewidth=float(spec.get("border_width", 1.0)) * 0.9,
                           hatch=hatch, label=label if k == 0 else None,
                           zorder=2)
                continue
            marker = None
            if ptype in ("scatter", "line_symbol"):
                marker = _MK.get(spec.get("marker", 2), "o")
            for k, (xs, ys) in enumerate(segs_cache[sid]):
                kw = dict(color=col, lw=lw,
                          ls="none" if ptype == "scatter" else style,
                          label=label if k == 0 else None)
                if marker:
                    kw.update(
                        marker=marker,
                        markersize=float(spec.get("marker_size", 7.5)) * 0.75,
                        markerfacecolor=_col(spec.get("marker_fill",
                                                      spec.get("color", [0, 0, 0]))),
                        markeredgecolor=_col(spec.get("marker_edge", [0, 0, 0])),
                        markeredgewidth=0.8)
                else:
                    kw["solid_capstyle"] = "round"
                ax.plot(xs, ys, **kw)

        # --- axes ---------------------------------------------------------
        cat = x.get("categorical")
        if cat:
            ax.set_xlim(cat["positions"][0], cat["positions"][-1])
            ax.set_xticks(cat["positions"], cat["labels"])
        else:
            ax.set_xlim(x["from"], x["to"])
            cats = layer.get("categories")
            if cats:
                # numeric-X bar axis: ticks at category centres, rich-text
                # category labels instead of numeric digits
                ax.set_xticks(cats["positions"])
                ax.set_xticklabels([rich_to_mpl(s) for s in cats["labels"]])
            else:
                ax.set_xticks(_ticks(x))
        ax.set_ylim(y["from"], y["to"])
        ax.set_yticks(_ticks(y))
        ax.tick_params(which="both", direction="in", top=True, right=True,
                       labelsize=cfg.get("tick_size", 22) * 0.55)
        for lbl in ax.get_xticklabels() + ax.get_yticklabels():
            lbl.set_fontweight("bold")
        for spine in ax.spines.values():
            spine.set_linewidth(cfg.get("frame_thickness", 2.0) * 0.65)
        ax.grid(False)

        for r in x.get("refs", []):
            ax.axvline(r["value"], color=_col(r.get("color", [0, 0, 0])),
                       ls=_STYLES.get(r.get("style", "dash"), "--"),
                       lw=r.get("thickness", 2.5) * 0.7)
        for r in y.get("refs", []):
            ax.axhline(r["value"], color=_col(r.get("color", [0, 0, 0])),
                       ls=_STYLES.get(r.get("style", "dash"), "--"),
                       lw=r.get("thickness", 2.5) * 0.7)

        # --- value labels ----------------------------------------------------
        yr_span = y["to"] - y["from"]
        for sid in layer["series"]:
            spec = series_map[sid]
            vl = spec.get("value_labels")
            if not vl:
                continue
            if vl is True:
                vl = {}
            off = vl.get("offset_pct", 3.0) / 100.0 * yr_span
            fmt = vl.get("format", "{:.3f}")
            vsize = vl.get("size", cfg.get("legend_size", 20)) * 0.62
            vcol = _col(vl.get("color", spec.get("color", [0, 0, 0])))
            for (xs, ys) in segs_cache[sid]:
                for xi, yi in zip(xs, ys):
                    if yi != yi or abs(yi) > 1e30:
                        continue
                    below = vl.get("below")
                    if below is None:
                        below = yi < 0
                    ax.text(xi, yi - off if below else yi + off, fmt.format(yi),
                            ha="center",
                            va="top" if below else "bottom",
                            fontsize=vsize, fontweight="bold", color=vcol,
                            zorder=4)

        # --- axis titles ---------------------------------------------------
        if layer.get("show_x_title", True) and x.get("title"):
            ax.set_xlabel(rich_to_mpl(x.get("mpl_title", x["title"])),
                          fontsize=cfg.get("title_size", 22) * 0.62,
                          fontweight="bold", labelpad=4)
        if layer.get("show_y_title", i == 0) and y.get("title"):
            ax.set_ylabel(rich_to_mpl(y.get("mpl_title", y["title"])),
                          fontsize=cfg.get("title_size", 22) * 0.62,
                          fontweight="bold", labelpad=4)

        # --- labels ---------------------------------------------------------
        for lab in layer.get("labels", []):
            if lab.get("coords", "data") == "data":
                px, py = lab["x"], lab["y"]
            else:                      # percent of the x/y scale
                px = x["from"] + lab["x"] / 100.0 * (x["to"] - x["from"])
                py = y["from"] + lab["y"] / 100.0 * (y["to"] - y["from"])
            bbox = None
            if lab.get("fill") is not None or lab.get("border") is not None:
                bbox = dict(facecolor=_col(lab.get("fill", [255, 255, 255])),
                            edgecolor=_col(lab.get("border", [0, 0, 0])),
                            pad=1.2)
            ax.text(px, py, rich_to_mpl(lab.get("mpl_text", lab["text"])),
                    fontsize=lab.get("size", cfg.get("label_size", 20)) * 0.62,
                    fontweight="bold" if lab.get("bold", True) else "normal",
                    color=_col(lab.get("color", [0, 0, 0])),
                    ha="left", va="center", clip_on=False, bbox=bbox)

        # --- lines / arrows --------------------------------------------------
        for ln in layer.get("lines", []):
            col = _col(ln.get("color", [0, 0, 0]))
            lw = ln.get("width", 2.0) * 0.7
            if ln.get("arrow") == "both":
                ax.annotate("", xy=(ln["x2"], ln["y2"]),
                            xytext=(ln["x1"], ln["y1"]),
                            arrowprops=dict(arrowstyle="<->", color=col,
                                            lw=lw))
            else:
                ax.plot([ln["x1"], ln["x2"]], [ln["y1"], ln["y2"]],
                        color=col, lw=lw)

        # --- legend -----------------------------------------------------------
        spec = layer.get("legend") or {}
        if spec.get("show", bool(layer.get("legend"))):
            handles, labels = [], []
            for sid in spec.get("entries", layer["series"]):
                s = series_map[sid]
                if s.get("plot_type") == "bar":
                    fills = s.get("fills")
                    fc = _col(fills[0]) if fills else _col(
                        s.get("color", [0, 0, 0]))
                    h = Patch(facecolor=fc, edgecolor=_col([0, 0, 0]),
                              lw=0.8,
                              hatch="///" if int(s.get("pattern", 0) or 0) == 2
                              else None)
                else:
                    h = Line2D([], [], color=_col(s.get("color", [0, 0, 0])),
                               lw=s.get("width", cfg.get("line_width", 2.0)))
                handles.append(h)
                labels.append(rich_to_mpl(
                    s.get("mpl_label", s.get("label", sid))))
            # straight + bold, NEVER italic - house style
            prop = {"family": "Times New Roman",
                    "weight": "bold", "style": "normal"}
            boxed = spec.get("boxed", True)
            ax.legend(handles, labels, loc=_LOCS.get(spec.get("loc"), "upper right"),
                      fontsize=spec.get("size", cfg.get("legend_size", 20)) * 0.62,
                      prop=prop, frameon=boxed, handlelength=1.9,
                      handletextpad=0.55, borderpad=0.25, labelspacing=0.25)
            if boxed:
                leg = ax.get_legend()
                leg.get_frame().set_edgecolor(
                    _col(spec.get("border", [0, 0, 0])))
                leg.get_frame().set_facecolor(
                    _col(spec.get("background", [255, 255, 255])))

    # --- exports -------------------------------------------------------------
    ex = gspec.get("export", {})
    if not ex:
        plt.close(fig)
        return
    stem = ex.get("stem", gspec["name"])
    if ex.get("png", True):
        dpi = ex.get("png_width", 1400) / pw
        fig.savefig(os.path.join(cfg["out_dir"], stem + ".png"), dpi=dpi,
                    facecolor="white")
        print("   wrote", stem + ".png")
    if ex.get("tiff", True):
        fig.savefig(os.path.join(cfg["out_dir"], stem + ".tif"),
                    dpi=cfg["dpi"], facecolor="white",
                    pil_kwargs={"compression": "tiff_lzw"})
        print("   wrote", stem + ".tif")
    plt.close(fig)


def deliver(cfg, graph_by_name):
    dest = cfg.get("deliver_dir")
    if not dest:
        return
    wanted = set()
    for gname, gspec in graph_by_name.items():
        ex = gspec.get("export", {})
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
    token = cfg.get("token", "")
    for f in os.listdir(dest):
        low = f.lower()
        if token and token.lower() not in low:
            continue
        if low.endswith((".png", ".tif", ".tiff")) and f not in wanted:
            os.remove(os.path.join(dest, f))
            print("   removed stale file", f)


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
        print("== series", sid, "segments", len(segs_cache[sid]))

    graph_by_name = {g["name"]: g for g in cfg.get("graphs", [])}
    for gspec in cfg.get("graphs", []):
        build_figure(gspec, cfg, series_map, segs_cache)
    deliver(cfg, graph_by_name)
    print("---- build done ----")


if __name__ == "__main__":
    main()

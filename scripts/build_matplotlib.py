"""Universal line-graph builder, matplotlib fallback (no Origin required).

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

        # --- curves -------------------------------------------------------
        for sid in layer["series"]:
            spec = series_map[sid]
            col = _col(spec.get("color", [0, 0, 0]))
            label = rich_to_mpl(spec.get("mpl_label", spec.get("label", sid)))
            lw = spec.get("width", cfg.get("line_width", 2.0))
            style = _STYLES.get(spec.get("style", "solid"), "-")
            for k, (xs, ys) in enumerate(segs_cache[sid]):
                ax.plot(xs, ys, color=col, lw=lw, ls=style,
                        label=label if k == 0 else None,
                        solid_capstyle="round")

        # --- axes ---------------------------------------------------------
        cat = x.get("categorical")
        if cat:
            ax.set_xlim(cat["positions"][0], cat["positions"][-1])
            ax.set_xticks(cat["positions"], cat["labels"])
        else:
            ax.set_xlim(x["from"], x["to"])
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
        cfg_path = os.path.join(HERE, cfg_path)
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

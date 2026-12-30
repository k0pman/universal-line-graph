---
name: Universal Line Graph
description: Build publication-quality line, scatter and bar graphs from ANY CSV/table data file or inline arrays (arbitrary delimiters, headers, multi-column pairs, multi-curve band files, band separators) using Origin (originpro + LabTalk over COM) with a matplotlib fallback that reads the same config. One JSON config drives series, colours, panels, page geometry, axis limits (data-driven "nice" limits), legends, guides, arrows, boxed labels, numeric-X grouped bars, uniform black bar borders, hatches, rich-text category labels, value labels, 600 dpi tagged TIFF + PNG export and editable .opju projects. Generic and project-agnostic: Times New Roman bold typography with italic reserved for symbols, one unified typography scale for multi-panel sets, ticks on all four sides inward, no grids, rotated Y titles that hug the axis, bold straight legends, measured-minimal inter-panel gaps, the Origin COM build workflow, TIFF dpi tag patching, and export-after-reload labelling. Fully portable: no absolute paths, no compound names, GitHub-ready.
---

# Universal Line Graph

One config-driven workflow for turning **any tabular data** (CSV files
with arbitrary delimiters or short inline arrays) into publication
figures — line, scatter, line+symbol and bar charts — rendered in Origin
(publication deliverable) or matplotlib (quick preview on any machine)
from the **same JSON config**.

Nothing in the scripts is project-specific: no compound names, no hard-coded
colours, no absolute paths. Drop the folder next to your data, copy
`scripts/config.example.json` to `config.json`, edit, run.

Supporting files in `scripts/`:

| file | purpose |
| --- | --- |
| `build_origin.py` | master Origin builder: books, graphs, bars/lines/symbols, styling, legends, exports, `.opju` projects |
| `build_matplotlib.py` | matplotlib fallback builder, reads the same config |
| `limits.py` | data-driven "nice" axis limits (shared, pure python) |
| `csv_io.py` | universal CSV/table reader + inline `x`/`y` arrays (band separators) |
| `tag_tiff_dpi.py` | patches TIFF resolution tags after Origin export |
| `run_in_origin.ps1` | runs any Python script (with arguments) inside Origin via COM |
| `start_bridge.ps1` | restarts the Origin MCP bridge after a build |
| `config.example.json` | annotated template: line panels + a grouped bar panel; runs against the bundled `data/*.csv` |

## 1. Quick start

Copy `scripts/config.example.json` to `config.json` in the repo root (the
example's `data/series_*.csv` paths resolve relative to the config file):

```powershell
# matplotlib preview (no Origin needed)
python scripts\build_matplotlib.py -c config.json

# Origin publication build (Origin running, bridge shut down first)
powershell -ExecutionPolicy Bypass -File "scripts\run_in_origin.ps1" `
    -Py "C:\...\scripts\build_origin.py" -Args "-c C:\...\config.json"
```

`run_in_origin.ps1` writes a tiny wrapper that sets `sys.argv` and calls
`runpy.run_path(...)`, because Origin's `run -pyf` **does not accept
arguments** (`run -pyf "script.py -c config.json"` silently returns False and
runs nothing); the wrapper is run with a plain `run -pyf "<wrapper>"`.

The Origin build writes `---- build done ----` into `out/build.log`; the
matplotlib build prints it to stdout. Deliverables: 600 dpi TIFF, PNG
preview, and (Origin only) editable `.opju` projects.

## 2. Config reference

All keys are optional except the ones each feature needs. Paths resolve
relative to the config file. Full example: `scripts/config.example.json`.

### globals

| key | default | meaning |
| --- | --- | --- |
| `token` | `""` | name token; only stale files carrying it are cleaned in `deliver_dir` |
| `font` | Times New Roman | font for all text |
| `dpi` | 600 | export resolution |
| `line_width`, `tick_size`, `title_size`, `label_size`, `legend_size` | 2.0 / 22 / 22 / 20 / 20 | global text/line defaults (Origin points) |
| `frame_thickness`, `tick_length` | 2.0 / 8 | axis frame + tick styling |
| `out_dir`, `deliver_dir` | `out`, none | build staging / published copies |
| `page` | 7.75 × 7.3 in | default `{width_in, height_in}` |

For multi-panel comparison sets use one **unified scale** (see §4.1), e.g.
`tick_size: 12, title_size: 14, label_size: 15, legend_size: 9.2,
frame_thickness: 2.0, tick_length: 6`.

### series (one entry per curve, bar group or symbol set)

| key | default | meaning |
| --- | --- | --- |
| `id` | file stem | unique id, referenced by layers (required for inline data) |
| `plot_type` | `line` | `line`, `bar`, `scatter`, `line_symbol` |
| `file` | — | CSV path (relative to config or absolute); omit when using inline `x`/`y` |
| `x`, `y` | — | inline numeric lists (equal length) — replaces `file` for short bar/symbol panels |
| `xcol`, `ycol` | 0, 1 | column indices (file mode) |
| `label` | id | legend/axis text; Origin rich text supported (`Sample\-(A)`) |
| `mpl_label` | `label` | matplotlib-specific override |
| `color` | black | `[r, g, b]` 0–255 (line/marker colour or uniform bar fill) |
| `width` | `line_width` | line width in pt |
| `style` | solid | `solid / dash / dot / dashdot / shortdash` (mpl); Origin: solid or `dash` (`-d 1`) |
| `band_mode` | false | split y at values > 1e300 (band exports) into separate curves |
| `separator`, `skip_rows`, `comment` | auto, 0, none | CSV parsing options |
| `fills` | — | per-point/per-bar RGB list → Origin RGB column + `-pfbr` |
| `pattern`, `pattern_color` | — / `[35,35,35]` | bar hatch (`2` = diagonal; `0` = none) and its colour |
| `border`, `border_width` | `1`, 1.0 | bar outline: palette index `1` = black (always black in Origin); width in pt |
| `gap` | 52 | bar gap in % of the X slot → bar width = `(100-gap)%` of the X spacing |
| `marker`, `marker_size` | 2 / 7.5 | symbol kind (`1` square, `2` circle, `3` up triangle, `4` diamond; strings accepted by mpl) and size pt |
| `marker_fill`, `marker_edge` | colour / black | marker colours (mpl; see §5.2 for Origin caveat) |
| `value_labels` | — | `{format: "{:.3f}", size, offset_pct: 3.0, color, below: false}` |

### graphs (one page per entry)

| key | meaning |
| --- | --- |
| `name` | graph page name; **≤ 24 chars** (Origin truncates) |
| `page` | `{width_in, height_in}` override |
| `layers` | list of panels (below) |
| `export` | `{stem, png_width, png, tiff, tiff_width}` — stem defaults to `name`; TIFF `tiff_width: 0` = native 600-dpi pixels |

### layers (panels)

| key | meaning |
| --- | --- |
| `left_in, top_in, width_in, height_in` | panel frame rect in inches on the page |
| `series` | list of series ids drawn in this panel |
| `x`, `y` | axis dicts (below) |
| `categories` | `{positions: [...], labels: [...], offset_in: 0.17, size, color}` — numeric-X bar axis with manual rich-text category labels (§5.1) |
| `labels`, `lines`, `legend` | annotations (below) |
| `show_x_title`, `show_y_title` | title toggles; y defaults to **first layer only** (shared scale) |

### x / y axis dicts

| key | default | meaning |
| --- | --- | --- |
| `from, to` | — | explicit range (or auto) |
| `inc` | span/5 | tick step |
| `auto` | false | derive limits from data via `nice_axis` (12 % head room, zero-base, 4–8 nice intervals) |
| `headroom` | 0.12 | head-room fraction when auto |
| `title` | — | axis title; Origin rich text supported |
| `title_x, title_y` | `x.from − 0.12·xspan`, mid | rotated Y-title anchor: **x on the X scale**, y on the Y scale |
| `categorical` | — | `{labels: [...], positions: [...]}` → type-10 categorical ticks (k-path style) |
| `refs` | — | list of `{value, color, style, thickness}` guide lines (dashed grid / zero / target style) |
| `minor_ticks` (layer) | false | one minor tick per interval |

### labels / lines / legend

* **label**: `{name, text, x, y, coords: percent|data, size, bold, color, fill, border}`.
  `coords: percent` = percent of the x/y **scale** (0–100 inside; 102 draws
  outside the frame, e.g. an E_F label). `fill`/`border` = boxed label.
* **line/arrow**: `{x1,y1,x2,y2, color, width, arrow: none|both, head_width}`.
  `arrow: both` draws the segment twice (A→B, B→A) so both ends carry heads.
* **legend**: `{show, entries, columns, size, boxed, background, border, x, y, loc}`.
  `entries` = series ids (default all layer series); `columns` > 1 builds a
  multi-column layout; `x/y` = axis-unit box centre (only Origin); `loc` is
  the matplotlib location name. `show: false` removes the legend object.

### project_files

```json
[ { "file": "All.opju", "graphs": ["Single_A", "Combined"] },
  { "file": "Single_A.opju", "graphs": ["Single_A"] } ]
```

Each entry is built as a standalone, editable Origin project (own data
books + its graphs). matplotlib skips these.

## 3. Reading any CSV (or inline data)

`csv_io.py` handles: comma / semicolon / tab / whitespace separators
(autodetected), header rows (dropped automatically - they carry no numbers),
comment lines (`#`, `//`, `!`, or a custom prefix), Fortran `D` exponents,
and the band-structure export convention where a y value of `1e+308` separates curves
(`band_mode: true` → one plot per segment, same colour/width). Short panels
(bar charts with two categories, stop values) use inline `x`/`y` lists
instead of a file.

**Inspect before plotting.** Column layouts differ per file - check, do not
assume (e.g. optical 4-column files carry the second quantity at index 3,
not 2). Log the segment/point count per series as a checksum. Sanity-check
the physics before trusting the plots (e.g. `n² − k² = ε1`, `2nk = ε2`,
`L = Im(−1/ε)`; verify an E_F-referenced data set has VBM = 0 before
shifting anything).

## 4. House style

* Times New Roman **bold everywhere**. **Italic is reserved for symbols
  only** - the *g* of E_g, orbital letters s/p/d/f, physics symbols in axis
  titles. Compound names, chemical formulas, numerals, subscripts, tick
  digits, E_F: upright. Origin: `\b(\i(E\-(g)) = 1.234 eV)`; subscripts
  `\-(6)` stay upright inside `\b(...)`.
* One colour per series, reused for that series everywhere (curves, bars,
  labels, legends). Colourblind-safe default palette (Okabe-Ito): blue
  (0,114,178), vermillion (213,94,0), green (0,158,115), sky (86,180,233),
  reddish purple (204,121,167), orange (230,159,0).
* Ticks on **all four sides**, inward, bold, black, thickness 2; no solid
  grid lines; white background. Only dashed light-grey horizontal guides
  where a bar panel needs them (see §4.2).
* Dashed **yellow** zero/E_F guide in the generic style; dashed light-grey
  grid guides + solid black zero line in comparison bar panels; dashed black
  interior guides (k-path / phase transitions) - never at path ends.
* Panel serials (a), (b) … inside the frame, bold, white or silver box, or
  (comparison-set variant) just outside the top-left corner at 16 pt.
* Compound/series boxed label: silver fill (200,200,200), border (70,70,70).
* Plot line width only via `p.set_cmd("-wp <pt>")` in Origin (the property
  route silently does nothing); straight line objects honour
  `ln.width`/`ln.color`.
* Legends: **straight and bold, never italic** - in matplotlib force
  `prop={"family": "Times New Roman", "weight": "bold", "style": "normal"}`
  and never let mathtext `$...$` leak italics into labels. Boxed legends on
  bar/storage panels, frameless on DOS panels.

### 4.1 One unified typography scale per figure set

A multi-panel comparison set must read as one figure even when the panels
are exported singly. Pick one scale or relative table for **all** figures of
the set and never drift between panels:

| element | unified value | rule |
| --- | --- | --- |
| tick digits | 12 pt bold | same on x and y of every panel |
| axis titles | 14 pt bold | same size for x and y; rotated Y title hugs the axis |
| compound / panel headers | 15 pt bold | centred over the panel |
| panel tags `(a)`, `(b)` … | 16 pt bold | at the panel's top-left |
| legends, value labels, annotations | 9.2 pt bold | boxed legends with thin grey border |
| frame / tick thickness | 2.0 (frame), tick length 6 | ticks inward on four sides |
| major/minor ticks | major only, or one minor per interval when asked | no grids |

Absolute sizes depend on the page size; the ratios matter. For a 9.4 × 9.4 in
2 × 2 sheet (panel ≈ 3.3 in square) the table is the working value set.
For single large 5–7 in panels scale up together (e.g. ×2) — never scale one
element alone.

### 4.2 Guides and reference lines (Origin)

`refs` entries map to `layer.x.reflines` / `layer.y.reflines`:
`style: "dash"` → `LINESTYLE 2`, `style: "solid"` → `1`; grid guides
thickness 0.9–1.0 light grey (190–201,190–201,190–201), zero/target lines
solid black 1.3 or dashed dark grey 1.4. A bar panel's zero line is solid
black so negative bars read clearly; tick marks are drawn at category
centres only on bar panels (§5.1).

## 5. Bars, grouped bars, scatter and symbols

### 5.1 Bar charts - the rules

1. **Numeric X, never Origin's auto categorical labels.** A `bar` series is
   plotted against explicit numeric x positions (`[0, 1]`, or offsets for
   grouped bars). Starts with `layer.x.ticks = 1; layer.x.opposite = 1;
   layer.x.showLabels = 0;` plus the layer-level `categories` dict, which
   writes `layer.x.ticksbydata$` at the category centres and adds **manual
   centred rich-text labels** below the axis (`offset_in` ≈ 0.17–0.22 in
   below the frame). This is the only way the category names get the same
   font, size and true subscripts as the rest of the figure; Origin's
   automatic categorical tick text looks smaller and cannot be rich-text
   controlled consistently.
2. **Uniform black borders.** `set %C -pbc color(r,g,b)` is silently ignored
   for column plots: the border keeps Origin's per-series colour increment
   (grey/red/blue) and swatches disagree between panels. Use the palette
   index `set %C -pbc 1` (black) on **every** bar series and legend swatch;
   `border_width` 1.0–1.1 pt.
3. **Equal width and equal gap.** Bar width is set by `-vg <gap % of the X
   slot>` (bar width in X units = `(100 − gap)/100 × X spacing`, with the
   usual category spacing of 1.0). Standard values:

   | layout | offsets (X units) | `gap` | bar width | gap between bars |
   | --- | --- | --- | --- | --- |
   | single series | 0 | 52 | 0.48 | — |
   | 2 series | −0.17 / +0.17 | 70 | 0.30 | 0.04 |
   | 3 series | −0.25 / 0 / +0.25 | 77.5 | 0.225 | 0.025 |

4. **Grouped bars = separate numeric-X series (preferred), not `layer -g`.**
   Origin grouping makes bars touch each other and gives each series a
   different border colour. Give every group member its own workbook columns
   `(x, y)` where x already carries the offset (`[-0.17, 0.83]`,
   `[0.17, 1.17]`, …), plot all series ungrouped with `type="c"`, and set
   the same `gap` on each.
5. **Hatching.** `pattern: 2` → `set %C -pfp 2; set %C -pfc color(35,35,35)`
   (diagonal hatch). **Never set `-pfw`** — large pattern widths fill the bar
   with rounded black blobs. Pattern 0 = solid fill.
6. **Per-bar fills.** A `fills` list of RGB triples is written as an extra
   RGB column (colour-index ints from `color(r,g,b)`) and applied with one
   statement: `range __rgb = [Book]Sheet!3; set %C -pfbr __rgb;` (keep the
   sheet range from `ws.lt_range()`).
7. **Value labels.** `value_labels` puts formatted values above each bar
   (+3 % of the Y span) or below negative bars (`below` defaults to
   `value < 0`), bold 9.2 pt in the series colour or black. Do not let a
   value label sit on a guide line; raise the bar's `offset_pct` if needed.
8. **Dual-axis bar panels.** Draw the left-axis series in one layer and the
   right-axis series in an independent second layer with its own X offsets
   (e.g. left `[-0.17, 0.83]`, right `[+0.17, 1.17]`); hide the right layer's
   X axis (`layer.x.showAxes = 0; layer.x.showLabels = 0`) and give the right
   axis its own Y title, colour and tick digits.
9. Bar-axis ranges usually start at 0 (negative bars include their minimum)
   and leave ~10 % head room above the tallest bar + label.

### 5.2 Scatter, line+symbol and markers

* `plot_type: "scatter"` → Origin `type="s"`; `"line_symbol"` → `type="y"`
  (line + symbols); `"line"` → `"l"`; `"bar"` → `"c"`.
* Symbol kind via a `set` statement (verified on both scatter and
  line+symbol plots): `range __s = !n; set __s -kf 0; set __s -k <kind>;`
  `set __s -z <size>; set __s -csf color(r,g,b); set __s -cse color(0,0,0);`
  `kind` 1 = square, 2 = circle, 3 = up triangle, 4 = diamond; size 7.5 pt.
  In Origin, `-csf` is accepted but markers can still render black-filled;
  treat the series colour as the line/legend colour and accept black-filled
  markers with a black edge. matplotlib honours `marker_fill`/`marker_edge`.
* Line width for `line` / `line_symbol` goes through `-wp <pt>` (and the
  legacy `-w <pt×500>` pair); `style: "dash"` adds `-d 1`.
* For a correlation inset (y vs x with a theoretical line), plot the line as
  its own series with `style: "dash"`, grey colour, width 1.5, and the data
  points as `line_symbol`/`scatter` series with distinct markers per group;
  add short coloured point labels with rich-text text at data coordinates.

### 5.3 Minimal grouped-bar config

```json
"series": [
  { "id": "Bar_A", "plot_type": "bar", "x": [-0.17, 0.83], "y": [2.4, 3.6],
    "label": "Group A", "color": [22, 87, 166], "pattern": 2,
    "pattern_color": [35, 35, 35], "border": 1, "border_width": 1.0,
    "gap": 70,
    "value_labels": { "format": "{:.2f}", "size": 18, "offset_pct": 3.0 } },
  { "id": "Bar_B", "plot_type": "bar", "x": [0.17, 1.17], "y": [1.8, 2.9],
    "label": "Group B", "color": [200, 68, 44], "pattern": 2,
    "pattern_color": [35, 35, 35], "border": 1, "border_width": 1.0,
    "gap": 70,
    "value_labels": { "format": "{:.2f}", "size": 18, "offset_pct": 3.0 } }
],
"layers": [ { "series": ["Bar_A", "Bar_B"],
  "categories": { "positions": [0, 1],
                  "labels": ["Sample\\-(A)", "Sample\\-(B)"],
                  "offset_in": 0.22, "size": 20 },
  "x": { "from": -0.55, "to": 1.55, "inc": 0.5, "title": "" },
  "y": { "from": 0.0, "to": 5.0, "inc": 1.0, "title": "Response (arb. units)" },
  "legend": { "show": true, "boxed": true, "columns": 2, "size": 13,
              "x": 0.55, "y": 4.62 }, "show_x_title": false } ]
```

## 6. Axis limits - data driven

Never copy limits from a reference figure. Use `auto: true` (or
`limits.nice_axis` directly): 12 % head room above the max (peak at
73–88 % of panel height - don't hug at 95 %, don't drown below ~70 %),
non-negative data start exactly at 0, tick step from the nice set
(1/2/2.5/5 × 10^k) with 4–8 intervals, least wasted space wins. Bar panels
usually take explicit limits so that the label row under the axis and the
value labels above bars have room.

## 7. Page geometry and layouts

Inches; exported at 600 dpi. In Origin: `page.kar = 0` FIRST (default 1
aspect-locks pages and silently discards height), then `page.resx/resy =
600`, then `page.width/height` in dots; layers placed as **percent of page**
via `set_float`.

Square panels are the default for comparison sets: measure the panel side
from the page (e.g. two square panels side by side on a wide canvas; 2 × 2
square panels on a square canvas; 3-panel layout with two on top and one
centred below). Keep the panel boxes identical across figures of a set where
the sample layout allows.

| layout | recipe |
| --- | --- |
| square single | `ml 1.20, mr 0.85, mt 0.45, mb 1.15, panel 5.70` → 7.75 × 7.30 in |
| side-by-side panels | share margins; inter-panel gap must be **measured, not guessed** (see §12) |
| 2 × 2 square sheet | page 9.4 × 9.4 in, panels 3.29 in at x = 0.705 / 5.405, top = 0.799 (upper) / 5.405 (lower) |
| 3-panel sheet | top row two square panels, bottom row one centred square panel (e.g. 8.8 × 8.8 in, panel 3.17–3.6 in) |

Inter-panel gaps are content-minimal: the floor is set by whatever sticks
into the corridor (a right-anchored label at 102 % vs the next panel's
widest tick digit, e.g. "−20" or "40"). Never hand-guess a tighter gap -
re-measure (§12) whenever tick fonts or label anchors change.

## 8. Axis titles - the expensive lessons (Origin)

* **X title**: keep the real axis-title object (`label -xb "..."` - renders
  bold and auto-centred). **Set its size explicitly** via
  `gl.label("XB").set_int("fsize", N)`; otherwise it inherits the
  template's 14 pt default. `layer.x.title.pt = N` in LabTalk is silently
  ignored.
* **Y title**: the built-in `yl` title object is pinned at the template's
  page position - it must be a **free label**: create at **positive**
  coordinates (`label -p 2 40 -n YTT...` - a negative x breaks the object
  registration), set `.text` + `fsize` + `rotate 90`, then position in
  **raw scale units**, then **re-assert `rotate 90`** - position setters reset
  it.
* **Y-title anchor is on the X scale.** `title_x` (x coordinate of the
  rotated title) must be computed as `x.from − 0.12·(x.to − x.from)`, not
  from the Y range; if the x and y ranges differ (e.g. x 0–2 vs y −1–1) a
  Y-derived x sends the title off-page or into the tick digits. `title_y`
  is the Y-scale mid-point. Override `title_x` per layer when tick digits are
  wide.
* Suppressing the built-in title also makes tick digits hug the axis
  automatically (it was reserving ~0.5 in of blank margin).
* In side-by-side panels sharing a scale, **only the first panel** carries a
  Y title - later ones collide with the previous panel's labels.
* Writing `.text` on a yl/xb object through the API turns it into a free
  horizontal label pinned at the page edge - object writes of numeric
  properties (`fsize`, colour) are safe; position and rotation survive.

## 9. Legends (Origin)

* Recreate the legend **after the layer is positioned**, otherwise only the
  first layer of a multi-layer graph gets one: `legend -r` then
  `layer.legend.show/fsize/font/fname`.
* Hide a legend by deleting its object (`label -r Legend;`):
  `layer.legend.show = 0` can be silently ignored on a freshly templated
  graph.
* Custom entries: set the legend object's `.text` to `\l(n)` rows (n = the
  plot's 1-based index in the layer) wrapped in `\b( ... )`; a trailing
  `\r\n` restores the box height; padding spaces inside `\b(...)` keep
  multi-column rows apart (`\l(1)\b( A )\l(3)\b( B )`). For bar entries the
  swatch carries the bar fill/hatch/border automatically.
* Assign `.text` before geometry (`fsize`, `x/y`): a text write resets the
  box. `attach = 0` + `x/y` = axis-unit box centre; `background` + fill =
  boxed (white fill, thin grey border) or bare.
* Alternative (property-plot pattern): bake rich-text long names into the Y
  columns - the Origin Legend object itself cannot be re-fonted/bolded
  through LabTalk, so the long name carries `\f:Times New Roman(\b(...))`.
* Labels created during a build session draw **beneath** data plots; only
  after a save → reload do they draw above. Always export from the reloaded
  project.

## 10. Build and run in Origin (COM)

1. If an **Origin MCP bridge** is running inside Origin, shut it down first
   (keep Origin open). While such a bridge runs, COM `run -pyf` of user
   scripts silently fails.
2. Run the builder (see §1). `Execute` returns True while the build
   continues inside Origin - poll `out/build.log` for
   `---- build done ----` (typical full build ≈2–3 min). Treat every
   `FAILED LT:` / `warn` / `export error` line as a failure.
   * Origin's `run -pyf` takes **no arguments**: passing
     `"script.py -c config.json"` returns False and runs nothing. Use the
     wrapper written by `run_in_origin.ps1 -Args ...` (§1).
   * If Origin was just started, give it ~20 s before the first execute; a
     COM `Execute` call that returns False immediately may mean Origin is
     still initialising (retry once it is responsive).
3. If you shut a bridge down in step 1, restart it afterwards - launch
   `scripts\start_bridge.ps1` in the background (it blocks while serving,
   so a timeout is success). Confirm `netstat -ano | Select-String 47631`
   shows LISTENING and the bridge answers again.

## 11. Export and delivery

* Origin exports at **300 dpi regardless of the page definition**: set the
  pixel width explicitly, or save TIFF with `width=0` (native 600-dpi page
  pixels), then patch the resolution tags with `tag_tiff_dpi` - the
  RATIONAL values are **two 4-byte LONGs**, not SHORTs (reading as SHORTs
  silently yields denominator 0). Verify with PIL:
  `Image.open(f).info["dpi"] == (600.0, 600.0)`.
* `gp.save_fig` `type` string must match the extension. PNG width in px
  (≈1400 singles, page-proportional for combined; a square 9.4 in page →
  5640 px PNG and TIFF); TIFF LZW.
* Save the editable `.opju` per project file; verify `LastWriteTime` after
  every run; check no file lock remains (try
  `[System.IO.File]::Open(path,'Open','Read','None')`).
* Deliverables copy: explicit `wanted` allow-list; stale cleanup **only**
  for files carrying the `token` - never glob-delete in a shared
  destination. If one copy aborts (an `Errno 22` on a TIFF was seen once),
  copy that single file by hand with `Copy-Item`.
* **PowerShell copy trap:** `Get-ChildItem <dir> -Include *.png` (without a
  wildcard path like `<dir>\*`) silently returns **nothing** while exiting 0;
  a stale preview then stays in the destination and gets embedded in a
  manuscript/DOCX. Use `Copy-Item <src>\* -Include *.png,*.tif -Destination
  <dst>` or an explicit per-file loop, and verify hashes afterwards (§12).
* matplotlib fallback: `savefig(dpi=600, pil_kwargs={"compression":
  "tiff_lzw"})` writes the same deliverables without Origin.

## 12. Verification

```powershell
# builder log triage (Origin)
Select-String -Path out\build.log -Pattern "warn|FAILED|error" | ForEach-Object { $_.Line }
# deliverable freshness
Get-ChildItem figures | Select-Object Name, LastWriteTime, Length
```

```python
# peak position inside the axis range - aim for 73-88 %
print(100 * (v.max() - lo) / (hi - lo))
# legend must be straight + bold: no italic escapes
bad = [n for n in long_names if "\\i(" in n]
assert not bad, bad
```

**Pixel-verify the rendered PNG before declaring anything done.** Rotations,
hugs, offsets and inter-panel clearances only prove themselves on rendered
pixels. Gap-measurement kit: PowerShell `System.Drawing` `GetPixel` scans of
the corridor between panels - skip each frame line by ±6 px (or the scan
just reports the frames), split pixels into features attached to panel (a)
vs panel (b) tick labels, detect label-box fill as flat grey ≈195–240, and
require ≥0.05 in clearance. When tick fonts or label anchors change,
re-measure the gaps - never hand-guess.

Extra checks for bar/grouped/comparison builds:

* **Uniform black bar borders:** sample a few pixels along the vertical edge
  of one bar per series in the TIFF (e.g. a horizontal scan at mid-bar
  height, count colours); the edge colour must be black (0,0,0) or the
  antialiased blend of fill + black - not the series colour or a different
  hue per panel. Origin's ignored `-pbc color(...)` shows up here as grey,
  red or blue borders.
* **Bar width/gap:** in the same scan the fill run length must equal the bar
  width in pixels (width in X units × pixels per X unit) and the gap between
  bars ≥ ~0.03 X units; touching bars mean the series were grouped or the
  offsets are wrong.
* **Embedded-image identity:** if the figures are embedded in a manuscript
  (DOCX/PPTX), open the archive (`word/media/*`), hash each image and
  compare to the delivered PNG hashes - all must match byte-for-byte; a
  stale copy is otherwise invisible in page previews. This also catches the
  PowerShell wildcard copy trap of §11.
* **No stray legend on legend-free panels:** confirm the legend object was
  removed (e.g. single-panel charts with one series should have none).

## 13. Common figure recipes

| figure type | config sketch |
| --- | --- |
| band structure | `band_mode: true`, `categorical` x (`X R M Γ R` positions read from the DFT output - never reuse), yellow `refs` at 0 eV, magenta double arrow + boxed E_g label, no legend, boxed series label |
| spin DOS | up/down series as separate curves (negated y for down), vertical black dashed `refs` at 0, `Spin (↑/↓)` boxed labels, 2-column legend |
| multi-panel overview | grid layers, per-panel (a)(b)(c) labels, `auto` y per panel, legend only where wanted |
| per-series panels | one graph per series + a combined side-by-side graph; first-layer-only y title |
| convergence-style (mpl) | scatter/line pairs of (parameter, ΔE) columns, `auto` limits, matplotlib builder |
| optical properties | one graph per property, all series overlaid, `auto` y, boxed straight legend |
| single-series bars | `plot_type: bar`, numeric X `[0, 1]`, `gap: 52`, `fills` per bar, `categories` labels, `value_labels` |
| grouped bars | 2 series offsets ±0.17 / `gap: 70` or 3 series ±0.25 / `gap: 77.5`, `border: 1`, boxed one-row legend |
| dual-axis bars | left layer + independent right layer with its own X offsets; hide the right X axis; colour the right Y axis and title to match its series |
| correlation inset | dashed theoretical line series + `scatter`/`line_symbol` groups (circle/square), short colour-coded point labels, boxed legend |

## 14. Portability and GitHub

* No absolute paths anywhere: config paths resolve relative to the config
  file; `start_bridge.ps1` auto-detects the Origin MCP bridge launcher
  (override with `-BridgePy`).
* The folder is a self-contained repo: `SKILL.md` + `README.md` +
  `scripts/` + `data/` + `.gitignore`. `git init`, commit, push. To use it
  as an AI-agent skill, drop the folder into your agent's skills directory
  (OpenCode `.opencode/skills/`, Claude Code `.claude/skills/`, Cursor
  rules, ...) or paste `SKILL.md` into the agent's instructions. The
  command-line builders run standalone without any agent.
* Keep the config with the data set, not inside the skill folder, so the
  skill stays universal (see `config.example.json` for the schema).

## 15. Tunables quick reference

| knob | single (large) | combined / comparison sheet | used for |
| --- | --- | --- | --- |
| tick label font | 24 pt | 12 pt | any figure |
| axis-title font | 22 pt | 14 pt | any figure |
| panel/compound header | 22 pt | 15 pt | any figure |
| panel tag (a)/(b) | 19–22 pt | 16 pt | multi-panel sets |
| legend font | 20–24 pt | 9.2 pt | multi-curve / comparison |
| value label font | — | 9.2 pt | bar charts |
| curve width | 2.2–2.4 pt | 1.3–1.6 pt | line / scatter |
| frame / tick thickness | 2.0 | 2.0 | any figure |
| tick length | 8–9 | 6 | any figure |
| bar border width | — | 1.0–1.1 pt (`-pbc 1`) | bar charts |
| bar gap (`-vg`) | — | 52 / 70 / 77.5 (1/2/3 series) | bar charts |
| refline thickness | 2.5 | 0.9–1.4 | guides |
| arrow head width | 7 | 6 | annotations |
| PNG export width | 1400 px | page ∝ (≈600 px/in; 5640 px for 9.4 in) | exports |
| TIFF | native 600-dpi, dpi-tag patched | same | exports |

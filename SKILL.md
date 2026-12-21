---
name: Universal Line Graph
description: Build publication-quality line graphs from ANY CSV/table data file (arbitrary delimiters, headers, multi-column pairs, multi-curve band files, band separators) using Origin (originpro + LabTalk over COM) with a matplotlib fallback that reads the same config. One JSON config drives series, colours, panels, page geometry, axis limits (data-driven "nice" limits), legends, guides, arrows, boxed labels, 600 dpi tagged TIFF + PNG export and editable .opju projects. Merges the conventions of the Band_Nospin, DOS_Spin, Optical Line Graph, Physics Figure Set and KPoint_Cutoff skills into one project-agnostic skill: Times New Roman bold typography with italic reserved for symbols, ticks on all four sides inward, no grids, rotated Y titles that hug the axis, bold straight legends, measured-minimal inter-panel gaps, the Origin bridge/COM build dance, TIFF dpi tag patching, and export-after-reload labelling. Fully portable: no absolute paths, GitHub-ready.
---

# Universal Line Graph

One skill that replaces all five project-specific graph skills
(Band_Nospin, DOS_Spin, Optical, Physics Figure Set, KPoint_Cutoff) with a
single, config-driven workflow for **any CSV data file**, rendered in
Origin (publication deliverable) or matplotlib (quick preview on any
machine) from the **same JSON config**.

Nothing in the scripts is project-specific: no compound names, no hard-coded
colours, no absolute paths. Drop the folder next to your data, copy
`scripts/config.example.json` to `config.json`, edit, run.

Supporting files in `scripts/`:

| file | purpose |
| --- | --- |
| `build_origin.py` | master Origin builder: books, graphs, styling, legends, exports, `.opju` projects |
| `build_matplotlib.py` | matplotlib fallback builder, reads the same config |
| `limits.py` | data-driven "nice" axis limits (shared, pure python) |
| `csv_io.py` | universal CSV reader (delimiters, headers, band separators) |
| `tag_tiff_dpi.py` | patches TIFF resolution tags after Origin export |
| `run_in_origin.ps1` | runs any Python script inside Origin via COM |
| `start_bridge.ps1` | restarts the Origin MCP bridge after a build |
| `config.example.json` | annotated template; runs against the bundled `data/*.csv` |

## 1. Quick start

```powershell
# matplotlib preview (no Origin needed)
python scripts\build_matplotlib.py -c config.json

# Origin publication build (Origin running, bridge shut down first)
powershell -ExecutionPolicy Bypass -File "scripts\run_in_origin.ps1" -Py "C:\...\scripts\build_origin.py" -Args "-c C:\...\config.json"
```

The Origin build writes `---- build done ----` into `out/build.log`;
the matplotlib build prints it to stdout. Deliverables: 600 dpi TIFF,
PNG preview, and (Origin only) editable `.opju` projects.

## 2. Config reference

All keys are optional except the ones each feature needs. Paths resolve
relative to the config file. Full example: `scripts/config.example.json`.

| key | default | meaning |
| --- | --- | --- |
| `token` | `""` | name token; only stale files carrying it are cleaned in `deliver_dir` |
| `font` | Times New Roman | font for all text |
| `dpi` | 600 | export resolution |
| `line_width`, `tick_size`, `title_size`, `label_size`, `legend_size` | 2.0 / 22 / 22 / 20 / 20 | global text/line defaults |
| `frame_thickness`, `tick_length` | 2.0 / 8 | axis frame + tick styling |
| `out_dir`, `deliver_dir` | `out`, none | build staging / published copies |
| `page` | 7.75 × 7.3 in | default `{width_in, height_in}` |

### series (one entry per curve source)

| key | default | meaning |
| --- | --- | --- |
| `id` | file stem | unique id, referenced by layers |
| `file` | — | CSV path (relative to config or absolute) |
| `xcol`, `ycol` | 0, 1 | column indices |
| `label` | id | legend/axis text; Origin rich text supported (`Sample\-(A)`) |
| `mpl_label` | `label` | matplotlib-specific override |
| `color` | black | `[r, g, b]` 0–255 |
| `width` | `line_width` | curve width in pt |
| `style` | solid | `solid / dash / dot / dashdot / shortdash` (mpl); Origin plots are always solid |
| `band_mode` | false | split y at values > 1e300 (CASTEP band exports) into separate curves |
| `separator` | auto | `auto / , / ; / tab / space` |
| `skip_rows`, `comment` | 0, none | skip leading rows / comment prefix |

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
| `title_x, title_y` | from−0.12·span, mid | rotated Y-title anchor in **scale units** |
| `categorical` | — | `{labels: [...], positions: [...]}` → type-10 categorical ticks (k-path style) |
| `refs` | — | list of `{value, color, style, thickness}` guide lines (dashed zero/E_F style) |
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
  the matplotlib location name.

### project_files

```json
[ { "file": "All.opju", "graphs": ["Single_A", "Combined"] },
  { "file": "Single_A.opju", "graphs": ["Single_A"] } ]
```

Each entry is built as a standalone, editable Origin project (own data
books + its graphs). matplotlib skips these.

## 3. Reading any CSV

`csv_io.py` handles: comma / semicolon / tab / whitespace separators
(autodetected), header rows (dropped automatically - they carry no numbers),
comment lines (`#`, `//`, `!`, or a custom prefix), Fortran `D` exponents,
and the CASTEP band convention where a y value of `1e+308` separates curves
(`band_mode: true` → one plot per segment, same colour/width).

**Inspect before plotting.** Column layouts differ per file - check, do not
assume (e.g. optical 4-column files carry the second quantity at index 3,
not 2). Log the segment/point count per series as a checksum. Sanity-check
the physics before trusting the plots (e.g. `n² − k² = ε1`, `2nk = ε2`,
`L = Im(−1/ε)`; verify an E_F-referenced data set has VBM = 0 before
shifting anything).

## 4. House style (the merged convention)

* Times New Roman **bold everywhere**. **Italic is reserved for symbols
  only** - the *g* of E_g, orbital letters s/p/d/f, physics symbols in axis
  titles. Compound names, chemical formulas, numerals, subscripts, tick
  digits, E_F: upright. Origin: `\b(\i(E\-(g)) = 1.234 eV)`; subscripts
  `\-(6)` stay upright inside `\b(...)`.
* One colour per series, reused for that series everywhere (curves + labels).
  Colourblind-safe default palette (Okabe-Ito): blue (0,114,178),
  vermillion (213,94,0), green (0,158,115), sky (86,180,233),
  reddish purple (204,121,167), orange (230,159,0).
* Ticks on **all four sides**, inward, bold, black, thickness 2; no grid
  lines; white background.
* Dashed **yellow** zero/E_F guide; dashed black interior guides (k-path or
  phase transitions) - never at path ends.
* Panel serials (a), (b) … inside the frame, bold, white or silver box.
* Compound/series boxed label: silver fill (200,200,200), border (70,70,70).
* Plot line width only via `p.set_cmd("-wp <pt>")` in Origin (the
  property route silently does nothing); straight line objects honour
  `ln.width`/`ln.color`.
* Legends: **straight and bold, never italic** - in matplotlib force
  `prop={"family": "Times New Roman", "weight": "bold", "style": "normal"}`
  and never let mathtext `$...$` leak italics into labels.

## 5. Axis limits - data driven

Never copy limits from a reference figure. Use `auto: true` (or
`limits.nice_axis` directly): 12 % head room above the max (peak at
73–88 % of panel height - don't hug at 95 %, don't drown below ~70 %),
non-negative data start exactly at 0, tick step from the nice set
(1/2/2.5/5 × 10^k) with 4–8 intervals, least wasted space wins.

## 6. Page geometry and layouts

Inches; exported at 600 dpi. In Origin: `page.kar = 0` FIRST (default 1
aspect-locks pages and silently discards height), then `page.resx/resy =
600`, then `page.width/height` in dots; layers placed as **percent of page**
via `set_float`.

| layout | recipe |
| --- | --- |
| square single | `ml 1.20, mr 0.85, mt 0.45, mb 1.15, panel 5.70` → 7.75 × 7.30 in |
| side-by-side panels | share margins; inter-panel gap must be **measured, not guessed** (see §10) |
| grid (2×2, 2×3) | compute panel size from margins + gaps; per-panel titles if scales differ |

Inter-panel gaps are content-minimal: the floor is set by whatever sticks
into the corridor (a right-anchored label at 102 % vs the next panel's
widest tick digit, e.g. "−20" or "40"). Never hand-guess a tighter gap -
re-measure (§10) whenever tick fonts or label anchors change.

## 7. Axis titles - the expensive lessons (Origin)

* **X title**: keep the real axis-title object (`label -xb "..."` - renders
  bold and auto-centred). **Set its size explicitly** via
  `gl.label("XB").set_int("fsize", N)`; otherwise it inherits the
  template's 14 pt default. `layer.x.title.pt = N` in LabTalk is silently
  ignored.
* **Y title**: the built-in `yl` title object is pinned at the template's
  page position - it must be a **free label**: create at **positive**
  coordinates (`label -p 2 40 -n YTT...` - a negative x breaks the object
  registration), set `.text` + `fsize` + `rotate 90`, then position in
  **raw scale units** (x = left of frame ≈ `from − 0.12·span`, y = the
  axis mid), then **re-assert `rotate 90`** - position setters reset it.
  The rotation exists only through `set_float("rotate", 90)` - not through
  `set -tr`, `angle`, attach modes, or axis-title LT objects.
* Suppressing the built-in title also makes tick digits hug the axis
  automatically (it was reserving ~0.5 in of blank margin).
* In side-by-side panels sharing a scale, **only the first panel** carries a
  Y title - later ones collide with the previous panel's labels.
* Writing `.text` on a yl/xb object through the API turns it into a free
  horizontal label pinned at the page edge - object writes of numeric
  properties (`fsize`, colour) are safe; position and rotation survive.

## 8. Legends (Origin)

* Recreate the legend **after the layer is positioned**, otherwise only the
  first layer of a multi-layer graph gets one: `legend -r` then
  `layer.legend.show/fsize/font/fname`.
* Custom entries: set the legend object's `.text` to `\l(n)` rows (n = the
  plot's 1-based index in the layer) wrapped in `\b( ... )`; a trailing
  `\r\n` restores the box height; padding spaces inside `\b(...)` keep
  multi-column rows apart (`\l(1)\b( A )\l(3)\b( B )`).
* Assign `.text` before geometry (`fsize`, `x/y`): a text write resets the
  box. `attach = 0` + `x/y` = axis-unit box centre; `background` + fill =
  boxed (white fill, thin grey border) or bare.
* Alternative (Optical-skill pattern): bake rich-text long names into the Y
  columns - the Origin Legend object itself cannot be re-fonted/bolded
  through LabTalk, so the long name carries `\f:Times New Roman(\b(...))`.
* Labels created during a build session draw **beneath** data plots; only
  after a save → reload do they draw above. Always export from the reloaded
  project.

## 9. Build and run - the bridge/COM dance (Origin)

1. **Shut the MCP bridge down first** (`origin_bridge_shutdown`, keeps
   Origin open). While the bridge runs inside Origin, COM `run -pyf` of
   user scripts silently fails.
2. Run the builder (see §1). `Execute` returns True while the build
   continues inside Origin - poll `out/build.log` for
   `---- build done ----` (typical full build ≈2–3 min). Treat every
   `FAILED LT:` / `warn` / `export error` line as a failure.
3. **Restart the bridge afterwards** - launch `scripts\start_bridge.ps1` in
   the background (it blocks while serving, so a timeout is success).
   Confirm `netstat -ano | Select-String 47631` shows LISTENING and
   `origin_ping` reconnects.

## 10. Export and delivery

* Origin exports at **300 dpi regardless of the page definition**: set the
  pixel width explicitly, or save TIFF with `width=0` (native 600-dpi page
  pixels), then patch the resolution tags with `tag_tiff_dpi` - the
  RATIONAL values are **two 4-byte LONGs**, not SHORTs (reading as SHORTs
  silently yields denominator 0). Verify with PIL:
  `Image.open(f).info["dpi"] == (600.0, 600.0)`.
* `gp.save_fig` `type` string must match the extension. PNG width in px
  (≈1400 singles, page-proportional for combined); TIFF LZW.
* Save the editable `.opju` per project file; verify `LastWriteTime` after
  every run; check no file lock remains (try
  `[System.IO.File]::Open(path,'Open','Read','None')`).
* Deliverables copy: explicit `wanted` allow-list; stale cleanup **only**
  for files carrying the `token` - never glob-delete in a shared
  destination. If one copy aborts (an `Errno 22` on a TIFF was seen once),
  copy that single file by hand with `Copy-Item`.
* matplotlib fallback: `savefig(dpi=600, pil_kwargs={"compression":
  "tiff_lzw"})` writes the same deliverables without Origin.

## 11. Verification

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

## 12. Recipes (from the merged skills)

| figure type | config sketch |
| --- | --- |
| band structure | `band_mode: true`, `categorical` x (`X R M Γ R` positions read from the DFT output - never reuse), yellow `refs` at 0 eV, magenta double arrow + boxed E_g label, no legend, boxed series label |
| spin DOS | up/down series as separate curves (negated y for down), vertical black dashed `refs` at 0, `Spin (↑/↓)` boxed labels, 2-column legend |
| multi-panel overview | grid layers, per-panel (a)(b)(c) labels, `auto` y per panel, legend only where wanted |
| per-series panels | one graph per series + a combined side-by-side graph; first-layer-only y title |
| convergence-style (mpl) | scatter/line pairs of (parameter, ΔE) columns, `auto` limits, matplotlib builder |
| optical properties | one graph per property, all series overlaid, `auto` y, boxed straight legend |

## 13. Portability and GitHub

* No absolute paths anywhere: config paths resolve relative to the config
  file; `start_bridge.ps1` auto-detects the Origin MCP bridge launcher
  (override with `-BridgePy`).
* The folder is a self-contained repo: `SKILL.md` + `README.md` +
  `scripts/` + `data/` + `.gitignore`. `git init`, commit, push - and to
  use it as an AI-agent skill, drop the folder into your agent's skills
  directory (OpenCode `.opencode/skills/`, Claude Code `.claude/skills/`,
  Cursor rules, …) or paste `SKILL.md` into the agent's instructions. The
  command-line builders run standalone without any agent.
* Keep the config with the data set, not inside the skill folder, so the
  skill stays universal (see `config.example.json` for the schema).

## 14. Tunables quick reference

| knob | single | combined | source |
| --- | --- | --- | --- |
| tick label font | 24 pt | 20 pt | band/DOS skills |
| axis-title font | 22 pt | 19 pt | band skill |
| boxed label font | 22 pt | 19 pt | band skill |
| legend font | 20–24 pt | 14–20 pt | DOS/optical |
| curve width | 2.2–2.4 pt | 1.8–2 pt | band/optical |
| refline thickness | 2.5 | 2.2 | band |
| tick length | 9 | 7 | band |
| arrow head width | 7 | 6 | band |
| PNG export width | 1400 px | page ∝ (≈228 px/in) | all |
| TIFF | native 600-dpi, dpi-tag patched | same | DOS/optical |

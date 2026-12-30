# Lessons learned (collected from every project-specific build)

Every entry below cost real debugging time in at least one of the five
source skills (Band_Nospin, DOS_Spin, Optical, Physics, KPoint_Cutoff).
Read before touching the builders.

## Page geometry

* `page.kar` (keep aspect ratio) defaults to **1** on a fresh Origin page;
  a height assignment then re-derives the width and silently discards the
  intended size. Set `page.kar = 0` FIRST, then `page.resx/resy = 600`,
  then `page.width/height` (dots = inch × 600).
* Layers are positioned as **percent of page** via `set_float("left"/"top"/
  "width"/"height")` - dot writes are page-size dependent, percents are not.
* Page height for a fixed slot must be measured from rendered pixels, not
  assumed: the ink clearance rule (top ≈ bottom clearance) is what decides
  the page closes correctly; too short a page clips the x title.
* Margins: a rotated Y title + wide tick digits (e.g. 38 pt "−N" labels)
  cannot share a narrow left margin - widen it or the digits and title
  collide.

## Axis titles

* **X title**: keep the real axis-title object (`label -xb`). Set its size
  explicitly (`gl.label("XB").set_int("fsize", N)`); without it the object
  inherits the template's **14 pt** default. `layer.x.title.pt = N` in
  LabTalk is accepted but silently does nothing.
* **Y title**: three dead ends first - (1) the built-in `label -yl` object
  is pinned at the template's page position and moving it strips the
  rotation; (2) `layer.y.label.offset` has no visible effect;
  (3) `layer.y.title.pt/text$` via LabTalk is accepted but never renders.
  Working pipeline: free label created at **positive** coordinates
  (`label -p 2 40 -n Name` - a negative x breaks the object-name
  registration and `gl.label(name)` can no longer find the object), then
  `.text` → `fsize` → `rotate 90` → position in **raw scale units**
  (x = axis units left of the frame ≈ `from − 0.12·span`, y = the title's
  vertical centre) → **re-assert `rotate 90`** (position setters reset it).
* Rotation exists **only** through `o.set_float("rotate", 90)` - not
  `set -tr`, `angle` properties, attach modes, or axis-title LT objects.
* **The free Y title's x anchor is on the X scale.** Use
  `x.from − 0.12·(x.to − x.from)` for `title_x` and the Y-scale mid for
  `title_y`. Taking the x anchor from the Y range (`y.from − 0.12·yspan`)
  places the title off-page (when x and y ranges differ, e.g. x 0–2,
  y −1–1 [x = −1.24] → clipped outside the page) or right on top of the tick
  digits (e.g. y 0–5 → x = −0.6 with an x frame at −0.55). This was a
  long-hidden bug in the generic builder, fixed and verified by rendering.
* Suppressing the built-in yl title also makes tick digits hug the axis -
  it had been reserving ~0.5 in of blank margin.
* Only the **first panel** of a shared-scale combined figure carries a Y
  title; adding it to later panels collides with the previous panel's
  E_F label and tick digits.
* Writing `.text` on a yl/xb object through the API turns it into a free
  horizontal label pinned at the page edge. Object writes of numeric
  properties (`fsize`, colour) are safe.

## Labels

* `label -p px py` uses **percent of the x/y scale**; values beyond 0–100
  draw outside the frame (E_F label at x = 102). Never nest `\p` segments
  into a `\f:` string - it corrupts the escape block.
* **Text first, position last**: assigning `.text` resets the box geometry,
  so position/fsize/border properties must be written after the text.
* In-session labels draw **beneath** data plots; only after save → reload
  (`op.new` + `op.open`) do they draw above. Always export from the
  reloaded project, or labels print under the curves.

## Plots, lines, legends

* Plot line width **only** via `p.set_cmd("-wp <pt>")` (legacy pair
  `-w <pt*500>`); the property/`linewidth` route silently does nothing.
* Straight line objects (`gl.add_line`) DO honour `ln.width`, `ln.color`,
  `set_int("arrowendshape", 2)`, `set_int("arrowendwidth", n)`.
* Double-headed arrow: draw the same segment twice (A→B and B→A) so both
  ends carry heads.
* Legend: recreate **after the layer is positioned** (`legend -r`),
  otherwise only the first layer of a multi-layer graph gets one.
* Hiding a legend with `layer.legend.show = 0` can be silently ignored on a
  freshly templated graph (the legend still renders). Delete the legend
  object instead: `label -r Legend;`.
* Bar legend swatches inherit each plot's fill, hatch and border, so fixing
  the bar styling (`-pbc 1`, `-pfp 2`, `-pfbr`) also fixes the legend.
* The Origin Legend object cannot be re-fonted/bolded through LabTalk -
  either set custom `.text` with `\l(n)` rows wrapped in `\b(...)`
  (padding spaces inside the bold groups widen the rows; the trailing
  `\r\n` restores the box height), or bake the rich text into the Y column
  long names.
* Legend anchor semantics: the object's (x, y) is the **block centre**,
  not a corner.

## Bars, grouped bars, category labels (Origin)

* **`set -pbc color(r,g,b)` is silently ignored for column plots.** The bar
  border keeps Origin's per-series colour increment, so two series drawn with
  the same code end up with grey/red/blue borders and legend swatches. Only
  the palette index works: `set %C -pbc 1;` = black. Apply it to every bar
  series.
* **Grouped columns touch.** `layer -g` grouping packs bars edge to edge,
  spreads the group by an automatic fraction of the axis width and assigns
  rotated/pivot borders. For controlled widths use **separate numeric-X
  series**: each series has its own `(x, y)` columns with the offset already
  in x (2 series `[-0.17, 0.83]` / `[+0.17, 1.17]`; 3 series offsets
  −0.25 / 0 / +0.25), plotted ungrouped with `type="c"`.
* `set %C -vg <gap>` sets the bar gap as a percentage of the X slot: bar
  width = `(100 − gap)/100 × X spacing`. Verified sets: single series gap 52
  (width 0.48), 2 series gap 70 (width 0.30, gap 0.04), 3 series gap 77.5
  (width 0.225, gap 0.025). Always set it explicitly.
* **Categorical auto tick labels look wrong** on bar charts: Origin renders
  them in a different size/weight from the rich-text headers and Unicode
  subscripts cannot be matched. Use numeric X, hide the numeric labels
  (`layer.x.showLabels = 0`), put ticks at the category centres
  (`layer.x.ticksbydata$ = "0 1"`), and add manual centred rich-text labels
  below the frame (data coordinates, y = `y0 − offset_in·yrange/panel_in`).
* **Hatch pattern width `-pfw`:** large values fill the bar with rounded
  black blobs. Use `set %C -pfp 2;` + `set %C -pfc color(35,35,35);` and
  never set `-pfw`.
* **Per-bar RGB fill:** add an extra column of colour-index ints
  (`op.lt_int("color(r,g,b)")`) and apply the range in one LabTalk statement
  with the sheet range from `ws.lt_range()`:
  `range __rgb = [Book]Sheet!3; set %C -pfbr __rgb;`.
* **Plot type strings:** `add_plot(..., type=...)` - `"l"` line, `"c"`
  column/bar, `"s"` scatter, `"y"` line+symbol. A line+symbol series must be
  added as `"y"` before symbol options take effect.
* **Symbols:** `set %C -kf 0 -k <kind> -z <size> -csf color(r,g,b)
  -cse color(0,0,0)`; kinds 1 square, 2 circle. `-csf` is accepted but
  symbols can still render black-filled - do not promise coloured marker
  fills in Origin. `set -d 1` gives a dashed curve; `-wp <pt>` (and legacy
  `-w <pt×500>`) sets line width.
* **Value labels** are plain free labels at data coordinates; place them
  `+3 %` of the Y span above the bar, or below for negative bars. They are
  only reliably drawn above plots after the save → reload → export cycle,
  like all in-session labels.

## Build/COM dance

* While the Origin MCP bridge runs inside Origin, COM `run -pyf` of user
  scripts **silently fails**. Shut the bridge down first
  (`origin_bridge_shutdown` keeps Origin open), build, then restart the
  bridge (`start_bridge.ps1`, background - it blocks while serving, so a
  timeout is success; confirm `127.0.0.1:47631 LISTENING`).
* **`run -pyf` takes no arguments.** `run -pyf "script.py -c config.json"`
  returns False and runs nothing (a plain `run -pyf "script.py"` returns
  True). To pass arguments, write a tiny wrapper that sets `sys.argv` and
  calls `runpy.run_path(script, run_name="__main__")`, then run the wrapper
  (see `run_in_origin.ps1 -Args`). The same wrapper sidesteps quoting
  problems with spaces in script paths.
* A freshly launched Origin needs ~20 s before COM `Execute` returns True;
  early calls return False without running anything. Do not use modal
  LabTalk commands (`type -b ...`) in probes - they block the COM call on a
  message box.
* `Execute` returns True while the script keeps running inside Origin -
  poll the builder log for `---- build done ----`. Treat every
  `FAILED LT:` / `warn` / `export error` as a failure.
* If the COM `Execute` call intermittently returns False right after
  success, kill Origin processes and retry with the **full** script path.
* Origin truncates graph page names at **24 characters**; rename pages
  through `gp.name` and keep a ≤24-char lookup name.

## Exports

* Origin exports at **300 dpi regardless of the page definition** - set the
  pixel width explicitly, or save with `width=0` (native 600-dpi page
  pixels) and patch the resolution tags.
* TIFF RATIONAL values are **two 4-byte LONGs**, not SHORTs - reading them
  as SHORTs silently yields a denominator of 0 and the patch is skipped.
* `gp.save_fig` `type` string must match the file extension.
* Export retries: transient `save_fig` failures at the native 600-dpi size
  happen - retry with 12000 / 9000 px widths before giving up.

## Folder hygiene and delivery

* Shared destination folders: use an explicit `wanted` allow-list; scope
  stale-file deletion to files carrying the project token - otherwise one
  builder deletes another builder's deliverables. Never glob-delete in a
  shared destination.
* Delete Origin's default empty Book1 before saving a master project,
  otherwise every derived project inherits it.
* Verify `.opju` `LastWriteTime` after every run, and check the files are
  unlocked (`[System.IO.File]::Open(path,'Open','Read','None')`) before
  declaring done.
* A copy step can abort on a single file (an `Errno 22` on a TIFF was
  observed once) - copy that one file by hand with `Copy-Item`.
* **PowerShell wildcard copy trap:** `Get-ChildItem <dir> -Include *.png`
  without a wildcard path (`<dir>\*`) silently returns nothing while
  reporting success. The destination keeps its old files, and a manuscript
  build then embeds stale (e.g. matplotlib) previews instead of the new
  Origin exports. Use `Copy-Item <src>\* -Include *.png,*.tif -Destination
  <dst>` or an explicit per-file loop, then compare SHA-256 hashes between
  the source folder, the DOCX `word/media/*` entries and the package copy.
  Add that byte-identity test to the verification suite so it cannot regress.
* If a render is inspected at reduced size, downsampling can hide thin
  border-colour errors - pixel-sample the full-resolution TIFF along a bar
  edge (black border should give black + fill + antialias blends only).

## Measurement (inter-panel gaps and rotations)

* Only rendered pixels prove rotations, hugs and offsets - always open the
  exported PNG before declaring a title/gap fix done.
* Gap scans: skip each frame line by ±6 px or the scan just reports the
  frames; split corridor pixels into features attached to panel (a) vs
  panel (b) tick labels; detect box fill as flat grey ≈195–240;
  minimal shift Δ = labLeft − protRight − 0.05 in clearance.
* Never hand-guess a tighter gap; re-measure whenever the tick font size,
  tick labels, or label anchors change.
* Bar-panel verification: scan a horizontal line across the full-resolution
  TIFF at mid-bar height. Each bar must show a black outline run (~1–2 px +
  antialias), a fill run equal to `width_in_data × px_per_x_unit`, and an
  inter-bar gap matching the offsets; compare the set of edge colours across
  panels/series (must be black-based, not per-series hues).
* Embedded deliverables: hash every `word/media/*` member of a DOCX and
  compare with the SHA-256 of the delivered PNGs; also check the package's
  PNG/TIFF copies, so no stale figure survives in any layer.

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
* The Origin Legend object cannot be re-fonted/bolded through LabTalk -
  either set custom `.text` with `\l(n)` rows wrapped in `\b(...)`
  (padding spaces inside the bold groups widen the rows; the trailing
  `\r\n` restores the box height), or bake the rich text into the Y column
  long names.
* Legend anchor semantics: the object's (x, y) is the **block centre**,
  not a corner.

## Build/COM dance

* While the Origin MCP bridge runs inside Origin, COM `run -pyf` of user
  scripts **silently fails**. Shut the bridge down first
  (`origin_bridge_shutdown` keeps Origin open), build, then restart the
  bridge (`start_bridge.ps1`, background - it blocks while serving, so a
  timeout is success; confirm `127.0.0.1:47631 LISTENING`).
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

## Measurement (inter-panel gaps and rotations)

* Only rendered pixels prove rotations, hugs and offsets - always open the
  exported PNG before declaring a title/gap fix done.
* Gap scans: skip each frame line by ±6 px or the scan just reports the
  frames; split corridor pixels into features attached to panel (a) vs
  panel (b) tick labels; detect box fill as flat grey ≈195–240;
  minimal shift Δ = labLeft − protRight − 0.05 in clearance.
* Never hand-guess a tighter gap; re-measure whenever the tick font size,
  tick labels, or label anchors change.

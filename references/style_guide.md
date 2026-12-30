# Style guide (merged from Band_Nospin, DOS_Spin, Optical, Physics, KPoint skills)

The house style every figure produced by this skill follows. Change it here
or in the config defaults, not inside the builders.

## Typography

* **Times New Roman bold everywhere.** Tick digits, axis titles, labels,
  legends: bold, black.
* **Italic is reserved for symbols only.**
  * band/DOS skills: the *g* of E_g (`\b(\i(E\-(g)) = 1.234 eV)`), orbital
    letters s/p/d/f in legends.
  * optical skill: axis-title symbols (`\i(\g(e))\-(1)`), never legend text.
  * Everything else - compound names, formulas, E_F, numerals, tick digits,
    subscripts - stays upright. Subscripts are upright even inside bold
    groups: `A\-(1)B\-(2)`.
* Origin rich text escapes: `\f:font(...)` font, `\b(...)` bold, `\i(...)`
  italic, `\-(...)` subscript, `\+(...)` superscript. Never nest `\p`
  segments inside a `\f:` string (corrupts the escape block).
* matplotlib: mathtext custom fontset mapped to Times New Roman;
  `prop={"family": "Times New Roman", "weight": "bold", "style": "normal"}`
  for legends; do not let `$...$` leak italics into legend labels.

### One unified scale per figure set

When several panels / figures belong to one deliverable (a comparison set),
use **one** typography scale everywhere; drift between panels is the most
visible inconsistency. Working scale for a 9.4 × 9.4 in 2 × 2 sheet
(panel ≈ 3.3 in square):

| element | value |
| --- | --- |
| tick digits | 12 pt bold |
| axis titles | 14 pt bold |
| compound / panel headers | 15 pt bold |
| panel tags `(a)`…`(d)` | 16 pt bold |
| legends, value labels | 9.2 pt bold |
| frame / tick thickness | 2.0 pt; tick length 6 |
| guides | dashed 0.9–1.0 light grey; zero line solid black 1.3 |

Scale all sizes together for larger single panels (e.g. ×2 for 5–7 in
panels); never change one element alone.

## Colour

* One colour per series, reused for that series' curves, bars, panel labels
  and boxes in every figure type - the same colour convention carries through
  to every figure the series appears in.
* Colourblind-safe default (Okabe-Ito): blue (0,114,178), vermillion
  (213,94,0), green (0,158,115), sky blue (86,180,233), reddish purple
  (204,121,167), orange (230,159,0). DOS orbital palette variants:
  TDOS (128,0,0) or sky (86,180,233), s (16,185,129), p (247,1,26),
  d (0,208,208), f (255,0,255).
* Panel titles are coloured via the label object property (`o.color`),
  not via `\c` escapes inside the rich text.
* Boxed labels: silver fill RGB(200,200,200), border RGB(70,70,70);
  white fill + black border for Spin (↑/↓) boxes; white fill + thin grey
  (150,150,150) for boxed legends.

## Axes and frames

* Ticks on all four sides (`opposite = 1` / mpl `top=True, right=True`),
  inward, bold black digits, frame + tick thickness 2 (Origin) or 1.3
  (mpl), tick length 6–9. No grid lines. Minor ticks: at most one per
  interval, only when requested.
* Guide lines: dashed **yellow** horizontal zero/E_F line (RGB 255,255,0) in
  the generic style; dashed black vertical guides at interior high-symmetry
  points - never at path ends; dashed black vertical E_F guide in spin-DOS
  figures; phonon figures: dashed 0 THz guide aligned with the "0" tick row.
  **Comparison-set variant:** hatched bars on a dashed light-grey horizontal
  grid (0.9–1.0 pt) with a solid black zero line; band E_F can be a pink
  dashed line labelled at the right; total DOS a maroon dashed line; phonon
  dispersion green with a black dashed 0 THz guide (dispersion only when no
  phonon-DOS file exists).
* Categorical x (k-paths): Origin `layer.x.label.type = 10` +
  `layer.x.label.string$` + `layer.x.ticksbydata$`. **Read the positions
  from the DFT output for every new path - never reuse numbers.**
* Numeric-x bar axes: do **not** use the auto categorical labels. Hide the
  numeric tick labels (`layer.x.showLabels = 0`), put ticks at the category
  centres with `layer.x.ticksbydata$`, and add manual centred rich-text
  category labels below the frame (§ Bars). This keeps category text in the
  exact same font/size as the rest of the figure and gives true subscripts.

## Bars and grouped bars

* **Borders:** black, 1.0–1.1 pt, on every bar and legend swatch. Origin
  ignores `set -pbc color(r,g,b)` on column plots; use `set %C -pbc 1`.
* **Fills/hatches:** uniform fill via the series `color`, or a per-bar RGB
  column (`fills`) applied with `set %C -pfbr <range>`. Diagonal hatch
  `-pfp 2` with `-pfc color(35,35,35)`; never set `-pfw`. Pattern 0 = solid.
* **Width/gap:** `set %C -vg <gap>`; bar width = `(100-gap)%` of the X slot.
  Single series `gap 52` (width 0.48); 2 series offsets ±0.17, `gap 70`
  (width 0.30, gap 0.04); 3 series offsets −0.25/0/+0.25, `gap 77.5`
  (width 0.225, gap 0.025). Grouped bars are separate numeric-X series,
  never `layer -g`.
* **Value labels:** formatted values above bars (or below negative bars),
  bold 9.2 pt, series colour or black; offset ~3 % of the Y span.
* **Dual-axis bar panels:** independent right-axis layer with its own X
  offsets; right layer's X axis hidden; right Y axis coloured to match its
  series; right Y title a rotated free label to the right of the frame.
* **Correlation insets:** dashed grey theoretical line (1.5 pt) + filled
  markers with black edges (circle / square, size ≈ 7.5 pt), short coloured
  point labels, boxed legend top-left, relation note bottom-right.

## Axis limits

* Data-driven (`nice_axis`): 12 % head room (peak at 73–88 % of panel
  height), non-negative data start at 0, tick step from {1, 2, 2.5, 5}×10^k
  with 4–8 intervals. Never copy a reference figure's limits; never hug the
  data; never pad it into the lower 70 %.
* Bar panels: start at 0 (or the negative minimum); leave head room above
  the tallest bar plus its value label; tick steps 1/2/2.5/5 × 10^k.

## Panels, labels, arrows

* Panel serials (a), (b), (c) inside the frame, top-left, bold 20 pt,
  white background - never in the window outside the axes. Comparison-set
  variant: tags `(a)`-`(d)` 16 pt bold, anchored just outside the top-left
  corner of each panel, aligned at the left of the panel group.
* Double-headed arrows (E_g): draw the same segment twice, A→B and B→A, so
  both ends carry heads; magenta, ~3.5 pt singles / 3 pt combined, boxed
  grey label midway.
* Labels beyond 0–100 percent of the scale draw outside the frame
  (E_F label anchored at x = 102 %).

## Legends

* Straight + bold only, never italic; subscripts upright.
* Origin: recreate after the layer is positioned; `.text` before geometry;
  `\l(n)` rows with padding spaces for multi-column layouts; trailing
  `\r\n` for box height. Delete the object (`label -r Legend;`) to hide it.
* Boxed inside the plot frame, white fill, thin border - or bare
  (attach = 0, no background) like the DOS sample. Bar/storage panels use
  boxed one-row legends; DOS panels use frameless legends.

## Exports

* 600 dpi. Origin: page in 600-dpi dots, TIFF `width=0`, then patch the
  RATIONAL dpi tags (two 4-byte LONGs). mpl: `dpi=600` + LZW.
* PNG previews ≈228 px/in of page width for large singles (1400 px);
  comparison sheets use page-proportional PNG widths (≈600 px/in, e.g.
  5640 px for a 9.4 in page).
* Editable `.opju` per figure or group - every delivered figure must be
  editable after delivery.
* Embedded images in a manuscript must be **byte-identical** to the
  delivered PNGs; verify archive hashes after every rebuild.

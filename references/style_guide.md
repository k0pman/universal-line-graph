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

## Colour

* One colour per series, reused for that series' curves, panel labels and
  boxes in every figure type - the same colour convention carries through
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
* Guide lines: dashed **yellow** horizontal zero/E_F line (RGB 255,255,0);
  dashed black vertical guides at interior high-symmetry points - never at
  path ends; dashed black vertical E_F guide in spin-DOS figures. Phonon
  figures: yellow dashed 0 THz guide that must align with the "0" tick row.
* Categorical x (k-paths): Origin `layer.x.label.type = 10` +
  `layer.x.label.string$` + `layer.x.ticksbydata$`. **Read the positions
  from the DFT output for every new path - never reuse numbers.**

## Axis limits

* Data-driven (`nice_axis`): 12 % head room (peak at 73–88 % of panel
  height), non-negative data start at 0, tick step from {1, 2, 2.5, 5}×10^k
  with 4–8 intervals. Never copy a reference figure's limits; never hug the
  data; never pad it into the lower 70 %.

## Panels, labels, arrows

* Panel serials (a), (b), (c) inside the frame, top-left, bold 20 pt,
  white background - never in the window outside the axes.
* Double-headed arrows (E_g): draw the same segment twice, A→B and B→A, so
  both ends carry heads; magenta, ~3.5 pt singles / 3 pt combined, boxed
  grey label midway.
* Labels beyond 0–100 percent of the scale draw outside the frame
  (E_F label anchored at x = 102 %).

## Legends

* Straight + bold only, never italic; subscripts upright.
* Origin: recreate after the layer is positioned; `.text` before geometry;
  `\l(n)` rows with padding spaces for multi-column layouts; trailing
  `\r\n` for box height.
* Boxed inside the plot frame, white fill, thin border - or bare
  (attach = 0, no background) like the DOS sample.

## Exports

* 600 dpi. Origin: page in 600-dpi dots, TIFF `width=0`, then patch the
  RATIONAL dpi tags (two 4-byte LONGs). mpl: `dpi=600` + LZW.
* PNG previews ≈228 px/in of page width (1400 px singles; page-
  proportional combined).
* Editable `.opju` per figure or group - every delivered figure must be
  editable after delivery.

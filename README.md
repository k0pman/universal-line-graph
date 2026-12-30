# Universal Line Graph

Publication-quality line, scatter and bar graphs from **any CSV data file**
(or short inline arrays) — one JSON config, two renderers:

* **Origin** (`originpro` + LabTalk over COM) — the publication deliverable:
  600 dpi tagged TIFF, PNG previews, editable `.opju` projects.
* **matplotlib** — a faithful fallback that reads the *same* config, so you
  can preview figures on any machine without Origin.

One project-agnostic pipeline: no hard-coded paths, colours, or compound
names anywhere. It covers single curves, multi-curve band exports,
categorical k-path axes, scatter and line+symbol plots, and bar charts
(including numeric-X grouped bars with uniform black borders, hatches,
rich-text category labels and value labels).

## Requirements

| backend | needs |
| --- | --- |
| Origin | OriginPro with the embedded Python (originpro), running Origin, PowerShell |
| matplotlib | Python 3.8+, `numpy`, `matplotlib` (`pip install numpy matplotlib`) |

## Quick start

```powershell
# 1. copy the example config to the repo root (data/ paths are relative to it)
copy scripts\config.example.json config.json

# 2a. matplotlib preview (works everywhere, runs against the bundled data/)
python scripts\build_matplotlib.py -c config.json

# 2b. Origin build (Origin running; if an Origin MCP bridge is active, shut it down first)
powershell -ExecutionPolicy Bypass -File "scripts\run_in_origin.ps1" `
    -Py "C:\path\to\scripts\build_origin.py" -Args "-c C:\path\to\config.json"
```

`-Args` is wrapped automatically (Origin's `run -pyf` does not accept
arguments; the runner writes a tiny `runpy` wrapper). The example config
builds three figures: two line panels and one grouped bar panel built from
inline data (numeric X, hatched bars, black borders, rich-text category
labels, value labels).

Outputs land in `out/` (and `figures/` if `deliver_dir` is set):

| file | content |
| --- | --- |
| `*.tif` | 600 dpi LZW TIFF (Origin: dpi tags patched) |
| `*.png` | preview render |
| `*.opju` | editable Origin project per `project_files` entry |
| `build.log` | full build log (Origin backend) |

## Config in 60 seconds

```json
{
  "series": [
    { "id": "A", "file": "data/series_A.csv", "xcol": 0, "ycol": 1,
      "label": "Sample\\-(A)", "color": [0, 0, 255], "width": 2.2 }
  ],
  "graphs": [
    {
      "name": "Single_A",
      "page": { "width_in": 7.75, "height_in": 7.30 },
      "layers": [
        {
          "left_in": 1.20, "top_in": 0.45, "width_in": 5.70, "height_in": 5.70,
          "series": ["A"],
          "x": { "from": 0, "to": 2, "inc": 0.5, "title": "X" },
          "y": { "auto": true, "title": "Y",
                 "refs": [{ "value": 0, "color": [255, 255, 0], "style": "dash" }] },
          "legend": { "show": false }
        }
      ],
      "export": { "png_width": 1400 }
    }
  ],
  "project_files": [ { "file": "Figures.opju", "graphs": ["Single_A"] } ]
}
```

The full schema (band mode, categorical axes, grid layouts, multi-column
legends, arrows, boxed labels, auto axis limits, CSV parser options, inline
series, `plot_type: bar|scatter|line_symbol`, per-bar fills/hatches,
numeric-X `categories` labels, `value_labels`) is documented in `SKILL.md`
§2 and §5 and exemplified in `scripts/config.example.json`.

## Features

* **Any CSV**: auto delimiter detection, header/comment skipping, Fortran
  exponents, and the band-structure separator (`y > 1e300` → new curve).
* **Data-driven axis limits**: `"auto": true` uses the "nice" limit engine
  (`scripts/limits.py`) — 12 % head room, zero-base, 4–8 nice tick steps.
* **House typography**: Times New Roman bold everywhere; italics reserved
  for symbols; upright subscripts; straight bold legends; one unified scale
  across all panels of a multi-panel comparison set.
* **Bar charts**: numeric-X grouped bars with explicit offsets and equal
  width/gap (`-vg`), uniform black borders (`-pbc 1`), diagonal hatches,
  per-bar RGB fills, manual rich-text category labels, value labels and
  dual-axis variants. The same config drives the matplotlib fallback.
* **Origin gotchas solved** (see `references/lessons_learned.md`): rotated
  Y titles that hug the axis and are anchored on the X scale, `page.kar = 0`,
  label text-before-position, legend-after-positioning, legend removal,
  export-after-reload, TIFF dpi tag patching, `run -pyf` argument wrapper,
  bar border/grouping/hatch traps, PowerShell wildcard copy + embedded-image
  hash checks.
* **Editable Origin deliverables**: standalone `.opju` per figure or group,
  each with its own data books.
* **Safe folder hygiene**: explicit allow-list copies; stale cleanup only
  for files carrying your project `token`.

## Repository layout

```
universal-line-graph/
  SKILL.md                # the skill: full schema + conventions + recipes
  README.md               # this file
  .gitignore              # out/, figures/, *.log, __pycache__/, *.opju
  scripts/
    build_origin.py       # Origin builder
    build_matplotlib.py   # matplotlib fallback builder
    limits.py             # nice axis limits (shared)
    csv_io.py             # universal CSV reader (shared)
    tag_tiff_dpi.py       # TIFF dpi tag patch (Origin exports)
    run_in_origin.ps1     # COM runner
    start_bridge.ps1      # Origin MCP bridge restart
    config.example.json   # annotated template
  data/
    series_A.csv, series_B.csv   # sample data for the example config
  references/
    style_guide.md        # house style incl. bars, unified scale
    lessons_learned.md    # every expensive Origin lesson, collected
```

## Using it as an AI-agent skill

`SKILL.md` uses the widely supported skill frontmatter format
(`name` + `description`). Drop the folder into whichever agent you use:

| agent | where |
| --- | --- |
| OpenCode | `~/.config/opencode/skills/` or `<project>/.opencode/skills/` |
| Claude Code | `~/.claude/skills/` or `<project>/.claude/skills/` |
| Cursor | copy `SKILL.md` into a `.cursor/rules/` file |
| any other agent | paste `SKILL.md` into your system prompt, or ask it to read the file |

The frontmatter makes a skill-aware agent load it whenever a data-file
plotting task appears. No agent is required: both builders
(`build_origin.py`, `build_matplotlib.py`) run standalone from the command
line as shown above.

## Contributing / forking

The config is the only file a data set touches — keep the scripts generic.
If you find a new CSV dialect or an Origin quirk, add it to `csv_io.py` /
`references/lessons_learned.md` and keep both builders in parity.

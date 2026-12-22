# Universal Line Graph

Publication-quality line graphs from **any CSV data file** — one JSON config,
two renderers:

* **Origin** (`originpro` + LabTalk over COM) — the publication deliverable:
  600 dpi tagged TIFF, PNG previews, editable `.opju` projects.
* **matplotlib** — a faithful fallback that reads the *same* config, so you
  can preview figures on any machine without Origin.

This skill merges five project-specific graph workflows (band structures,
spin-polarized DOS, optical properties, phonon/figure sets, convergence
plots) into one project-agnostic pipeline. No hard-coded paths, colours, or
compound names anywhere.

## Requirements

| backend | needs |
| --- | --- |
| Origin | OriginPro with the embedded Python (originpro), running Origin, PowerShell |
| matplotlib | Python 3.8+, `numpy`, `matplotlib` (`pip install numpy matplotlib`) |

## Quick start

```powershell
# 1. copy the example config
copy scripts\config.example.json config.json

# 2a. matplotlib preview (works everywhere, runs against the bundled data/)
python scripts\build_matplotlib.py -c config.json

# 2b. Origin build (Origin running; shut the MCP bridge down first)
powershell -ExecutionPolicy Bypass -File "scripts\run_in_origin.ps1" `
    -Py "C:\path\to\scripts\build_origin.py" -Args "-c C:\path\to\config.json"
```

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
legends, arrows, boxed labels, auto axis limits, CSV parser options) is
documented in `SKILL.md` §2 and exemplified in `scripts/config.example.json`.

## Features inherited from the merged skills

* **Any CSV**: auto delimiter detection, header/comment skipping, Fortran
  exponents, and the CASTEP band separator (`y > 1e300` → new curve).
* **Data-driven axis limits**: `"auto": true` uses the "nice" limit engine
  (`scripts/limits.py`) — 12 % head room, zero-base, 4–8 nice tick steps.
* **House typography**: Times New Roman bold everywhere; italics reserved
  for symbols; upright subscripts; straight bold legends.
* **Origin gotchas solved** (see `references/lessons_learned.md`): rotated
  Y titles that hug the axis, `page.kar = 0`, label text-before-position,
  legend-after-positioning, export-after-reload, TIFF dpi tag patching.
* **Editable Origin deliverables**: standalone `.opju` per figure or group,
  each with its own data books.
* **Safe folder hygiene**: explicit allow-list copies; stale cleanup only
  for files carrying your project `token`.

## Repository layout

```
Universal Line Graph/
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
    style_guide.md        # merged house style from all five skills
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

## License

MIT — see [LICENSE](LICENSE).

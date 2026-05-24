# MIE 2026 Programme Viewer

A small static website to browse the MIE 2026 conference programme: a per-day
timetable grid (rooms × time slots), a mobile-friendly list view, click-through to
each session's presentations, and full-text search over titles, presenters and
session codes.

It is built from the official programme PDF and has **no build step** — plain
HTML/CSS/JS. The parsed data is embedded in `data.js` (as `window.PROGRAM`) so the
site works both from `file://` and over HTTP.

## Files

| File | Purpose |
|------|---------|
| `index.html`, `styles.css`, `app.js` | The website. |
| `data.js` | Generated programme data (`window.PROGRAM = {...}`). |
| `programme.pdf` | The source programme PDF (also the "Download full PDF" link). |
| `build_data.py` | Parser: PDF → `data.js`. |

## Run locally

```bash
cd program-viewer
python -m http.server 8000
# open http://localhost:8000
```

(You can also just double-click `index.html`; the data is embedded, so no server is
strictly required.)

## Regenerate the data

If the programme PDF changes, drop the new file in as `programme.pdf` (or pass a path)
and re-run the parser:

```bash
pip install pymupdf
python build_data.py path/to/new_programme.pdf
```

This rewrites `data.js` and copies the PDF to `programme.pdf`. The script prints a
sanity report (day/room/session/item counts and a few spot-checks).

### How the parser works

The parser reads text **with position information** (PyMuPDF), which makes extraction
robust against the multi-column layout:

- **Grid pages (7-10)** → the authoritative timetable. Spans are clustered into room
  columns (by x) and time slots (by the `HH:MM` pairs in the left column).
- **Detail pages (11-57)** → one record per `Session <CODE> - <Title>` header, with its
  room, time, chair and the list of presentations. Item columns are separated by x
  (ID / TYPE / PRESENTER / TITLE) and rows are rebuilt by assigning each fragment to its
  nearest ID anchor — handling multi-line titles, "Short communication" and
  multi-organizer panels.

## Deployment (GitHub Pages)

`.github/workflows/pages.yml` publishes this folder to GitHub Pages on every push to
the feature branch. **One-time setup:** in the repository, go to
*Settings → Pages → Build and deployment* and set the **Source** to **GitHub Actions**.
After the next push the site is served at the URL shown in the workflow's
`github-pages` environment.

## Notes

This is an **unofficial** viewer generated automatically from the PDF; parsing can
contain errors. Always defer to the official PDF when in doubt.

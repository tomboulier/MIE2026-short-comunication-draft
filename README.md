# MIE2026 Short Communication – If-PBM Reports

This repository contains the Markdown source of the short communication submitted to MIE2026, describing the implementation of real-time reports for monitoring adherence to PBM recommendations using the PREDIMED data warehouse.

## Build

```bash
make          # Show available commands
make pdf      # Build the article PDF
make clean    # Remove auxiliary files (.aux, .log, .out, .toc)
make distclean  # Remove all generated files including PDFs and PPTX
```

## Slides

The oral presentation (MIE2026 short communication: 5 slides max, 16:9, 5 min) is written
in [Marp](https://marp.app) Markdown (`slides.md`) with a custom theme (`theme.css`).

```bash
make slides       # Build slides.pdf + slides.pptx
make slides-pdf   # PDF only
make slides-pptx  # Editable PPTX only (for retouching in PowerPoint)
```

Requires Node.js (the Marp CLI is run via `npx`) and a Chromium browser for export;
the editable PPTX additionally requires LibreOffice (`soffice`).

## Sources

- MIE 2026 call for papers: https://mie2026.efmi.org/call-for-papers
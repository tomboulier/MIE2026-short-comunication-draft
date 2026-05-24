# MIE2026 Short Communication - Build system
# Requires: pdflatex, wget

MAIN = article_MIE2026_meatball
TEX = pdflatex
CLS_FILE = IOS-Book-Article.cls
CLS_URL = https://raw.githubusercontent.com/vtex-soft/texsupport.IOS-Book-Article/master/IOS-Book-Article.cls

# Slides (Marp). PDF/PPTX export needs a Chromium browser; editable PPTX also needs LibreOffice (soffice).
SLIDES = slides
MARP = npx --yes @marp-team/marp-cli@latest

# Default target: show help
.DEFAULT_GOAL := help

help:
	@echo "Usage: make <target>"
	@echo ""
	@echo "Targets:"
	@echo "  pdf          Build the article PDF (runs pdflatex twice for references)"
	@echo "  slides       Build the presentation (slides.pdf + slides.pptx)"
	@echo "  slides-pdf   Build the presentation PDF only"
	@echo "  slides-pptx  Build the editable presentation PPTX only"
	@echo "  clean        Remove auxiliary files (.aux, .log, .out, .toc)"
	@echo "  distclean    Remove all generated files including PDFs and PPTX"
	@echo "  help         Show this help message"

pdf: $(CLS_FILE)
	@echo "Building $(MAIN).pdf..."
	@$(TEX) -interaction=batchmode $(MAIN).tex > /dev/null
	@$(TEX) -interaction=batchmode $(MAIN).tex > /dev/null
	@echo "✓ $(MAIN).pdf built ($(shell pdfinfo $(MAIN).pdf 2>/dev/null | grep Pages | awk '{print $$2}' || echo '?') pages)"

slides: slides-pdf slides-pptx

slides-pdf: $(SLIDES).md theme.css
	@echo "Building $(SLIDES).pdf..."
	@$(MARP) $(SLIDES).md --theme-set theme.css --pdf --allow-local-files -o $(SLIDES).pdf
	@echo "✓ $(SLIDES).pdf built"

slides-pptx: $(SLIDES).md theme.css
	@echo "Building $(SLIDES).pptx (editable)..."
	@$(MARP) $(SLIDES).md --theme-set theme.css --pptx --pptx-editable --allow-local-files -o $(SLIDES).pptx
	@echo "✓ $(SLIDES).pptx built"

# Download the required class file if not present
$(CLS_FILE):
	@echo "Downloading $(CLS_FILE)..."
	@wget -q $(CLS_URL) -O $(CLS_FILE)
	@echo "✓ $(CLS_FILE) downloaded"

clean:
	@rm -f $(MAIN).aux $(MAIN).log $(MAIN).out $(MAIN).toc
	@echo "✓ Auxiliary files removed"

distclean: clean
	@rm -f $(MAIN).pdf $(SLIDES).pdf $(SLIDES).pptx $(SLIDES).html
	@echo "✓ Generated PDFs and PPTX removed"

.PHONY: help pdf slides slides-pdf slides-pptx clean distclean

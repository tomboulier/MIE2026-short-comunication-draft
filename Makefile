# MIE2026 Short Communication - Build system
# Requires: pdflatex, wget

MAIN = article_MIE2026_meatball
TEX = pdflatex
CLS_FILE = IOS-Book-Article.cls
CLS_URL = https://raw.githubusercontent.com/vtex-soft/texsupport.IOS-Book-Article/master/IOS-Book-Article.cls

# Default target: show help
.DEFAULT_GOAL := help

help:
	@echo "Usage: make <target>"
	@echo ""
	@echo "Targets:"
	@echo "  pdf      Build the PDF (runs pdflatex twice for references)"
	@echo "  clean    Remove auxiliary files (.aux, .log, .out, .toc)"
	@echo "  distclean  Remove all generated files including PDF"
	@echo "  help     Show this help message"

pdf: $(CLS_FILE)
	@echo "Building $(MAIN).pdf..."
	@$(TEX) -interaction=batchmode $(MAIN).tex > /dev/null
	@$(TEX) -interaction=batchmode $(MAIN).tex > /dev/null
	@echo "✓ $(MAIN).pdf built ($(shell pdfinfo $(MAIN).pdf 2>/dev/null | grep Pages | awk '{print $$2}' || echo '?') pages)"

# Download the required class file if not present
$(CLS_FILE):
	@echo "Downloading $(CLS_FILE)..."
	@wget -q $(CLS_URL) -O $(CLS_FILE)
	@echo "✓ $(CLS_FILE) downloaded"

clean:
	@rm -f $(MAIN).aux $(MAIN).log $(MAIN).out $(MAIN).toc
	@echo "✓ Auxiliary files removed"

distclean: clean
	@rm -f $(MAIN).pdf
	@echo "✓ PDF removed"

.PHONY: help pdf clean distclean

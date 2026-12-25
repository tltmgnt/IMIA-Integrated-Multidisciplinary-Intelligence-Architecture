LATEXMK ?= latexmk

.PHONY: pdf clean
pdf:
	$(LATEXMK) -pdf -interaction=nonstopmode -halt-on-error manuscript/main.tex

clean:
	$(LATEXMK) -C manuscript/main.tex
	rm -f manuscript/main.bbl manuscript/main.run.xml

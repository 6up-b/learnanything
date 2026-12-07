# LearnLoop Modelling Paper

This directory contains the LaTeX source for the as-built mathematical modelling paper describing LearnLoop at algorithm tag `mvp-0.86`, together with its BibTeX bibliography and claim-to-code verification table.

## Files

- `learnloop-modelling.tex` — main LaTeX document.
- `sections/*.tex` — modular paper sections.
- `references.bib` — upstream statistical, cognitive-modelling, and machine-learning citations referenced by the implemented models.
- `CLAIMS.md` — verification table mapping every numbered equation and stated rule in the paper to its implementing file, function or constant, and governing `algorithm_version` tag.
- `.gitignore` — excludes PDF and LaTeX build artifacts so no compiled PDF is tracked in git.

## How to Build

From this directory (`docs/paper/`):

```bash
latexmk -pdf learnloop-modelling.tex
```

To remove intermediate build artifacts while keeping the PDF (or remove all build outputs including the PDF):

```bash
latexmk -c learnloop-modelling.tex
latexmk -C learnloop-modelling.tex
```

The document uses standard TeX Live packages (`amsmath`, `amssymb`, `mathtools`, `booktabs`, `longtable`, `tabularx`, `geometry`, `microtype`, `hyperref`, `natbib`, `tikz`, `enumitem`, `xcolor`).

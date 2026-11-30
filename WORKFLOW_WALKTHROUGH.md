> **Archive (5) compatibility:** This upload has no differences in `main.tex`, `bib.bib` or figures from the prior project, so no converter or validator behavior was changed. The newly uploaded article README is saved verbatim as `ARTICLE_README.md`. The previous source-to-current exact diffs are empty.

# How the GitHub Actions conversion workflow works

This project preserves the latest uploaded `main.tex` and `bib.bib` **byte-for-byte**. Any LaTeX compatibility changes happen in a generated, disposable intermediate. The original PDF/LaTeX manuscript is not rewritten or overwritten.

## Data flow

```text
[Push / PR affecting source, assets or build code]   [Manual run]
                         \                          /
                          GitHub Actions trigger
                                   |
                            Checkout repo
                                   |
                        Set up Python 3.12
                                   |
                Install Python packages + Pandoc 3.14
                                   |
                Test validator (six regression tests)
                                   |
                check_source.py [FAIL EARLY if invalid]
                                   |
                  main.tex + bib.bib + figures/
                                   |
                     convert_source.py
                  -> build/article-portable.tex
                                   |
                       assemble_ast.py
                  -> build/article.json
                                   |
                         Pandoc + citeproc
                          /                \
                  HTML with CSS          editable DOCX
                     + figures             + figures
                          \                /
                      check_output.py
                 [FAIL if structure is missing]
                                   |
                 Upload artifact: post-training-article
                   (article.html, article.docx)
```

## 1. What triggers the workflow?

`.github/workflows/build-article.yml` runs on:

- `push` when `main.tex`, `bib.bib`, `figures/**`, `scripts/**`, `tests/**`, `styles/**`, `requirements.txt` or the workflow itself changes;
- `pull_request` when the same paths change;
- `workflow_dispatch`, which lets you run it manually from the GitHub Actions tab.

It checks out the exact commit that triggered the run. It has read-only repository permissions and does not push changes back into your branch.

## 2. Dependencies

The workflow configures Python 3.12, installs the dependencies pinned in `requirements.txt`, and installs **Pandoc 3.14** from the named official release package. Pinning Pandoc limits variation between CI runs. The local test performed for this project used Pandoc 3.1.11.1, so the GitHub-hosted Pandoc 3.14 environment has not been independently exercised here.

## 3. Test the validator itself

`python -m unittest discover -s tests -v` runs regression tests. It checks that:

1. The unchanged manuscript is accepted.
2. Unknown commands such as `\rotatebox` are rejected.
3. Unsupported environments are rejected.
4. A citation to a missing BibTeX key is rejected.
5. A missing figure path is rejected.
6. A `\ref` with no corresponding `\label` is rejected.

The negative tests **must fail validation** to pass the unit tests. They prove the error reporting is active.

## 4. Validate the source before converting

`scripts/check_source.py main.tex bib.bib` examines commands and environments **inside the document body**, rejecting anything not in the project-specific supported subset. It additionally checks that referenced image files exist, all citations have a BibTeX key, `\ref` targets have labels, and supported environments are balanced.

It prints GitHub error annotations, for example:

```text
::error file=main.tex,line=191::Unsupported LaTeX command \rotatebox.
Use a pre-rendered image for rotated content or implement a tested exporter.
Validation failed: 1 issue(s). Conversion was stopped before producing incomplete output.
```

The action stops here and **does not upload incomplete documents**.

**Scope:** This is a tested allowlist for this manuscript, not an arbitrary-LaTeX compiler or comprehensive grammar checker. LaTeX setup commands in the **preamble** are not subject to the body-command allowlist, because most are PDF-only styling directives. If you introduce a new body command, you need to implement and test how it exports. Do not simply add it to the allowlist.

## 5. Produce an export-only TeX file

`scripts/convert_source.py` reads `main.tex`, extracting the article body between `\maketitle` and `\end{document}`. It writes `build/article-portable.tex` without editing the canonical file.

This stage mechanically removes or normalises PDF-only layout wrappers that Pandoc cannot reliably interpret, including:

- `landscape` wrappers and custom landscape page hooks;
- `tabularx`/`xltabular` to standard table constructs;
- custom column aliases (`L`, `Q`, `X`, `Y`) to columns Pandoc can parse;
- repeated `longtable` page headers and footers, retaining the first header and data;
- `\printbibliography`, which will be supplied by Pandoc's citation processor;
- equation `\label` commands moved to an adjacent anchor for Word's equation representation;
- a soft line break in the SFT equation's underbrace label, while retaining its visible words.

These are export-specific changes; they are **not** edits to the prose in the master source.

## 6. Parse the tables safely

`scripts/assemble_ast.py` isolates each captioned table or `longtable`, converts it to a Pandoc JSON structure on its own, then inserts that structure back into the article. This prevents the Pandoc reader from silently losing wide or page-spanning tables. For the current manuscript it finds **7 captioned table regions and 8 total tables** (one additional uncaptioned table).

The assembly step raises an error if a table cannot be parsed or a marker is left behind.

## 7. Generate HTML and DOCX

`scripts/build.py` runs Pandoc twice on the same JSON article representation, resolving references with `--citeproc`, `bib.bib` and `styles/numeric.csl`. The title, author and date are read from the current `main.tex` rather than being fixed strings in the script.

- **HTML:** `dist/article.html` uses `styles/blog.css`, builds a sidebar, adds numbering to figure/table anchors, and embeds all local figures directly as base64. MathJax renders supported mathematics in the browser and requires an internet connection.
- **DOCX:** `dist/article.docx` has editable text, tables, images, cited references and supported Word equations. Very wide research tables may appear cramped in a portrait document and can be reflowed by Google Docs.

The workflow does not generate a PDF, publish to GitHub Pages, or create a Google Doc in Drive. The `.docx` is ready for upload to Google Docs.

## 8. Fail closed when output is incomplete

`scripts/check_output.py` checks that:

- all **8 HTML tables** are present;
- all **4 figures** are included and embedded in the HTML;
- the HTML contains the expected **90 cited bibliography entries**;
- the PPO code listing is preserved;
- all internal HTML anchor links resolve;
- the DOCX contains at least the expected number of tables and images.

A failed assertion stops the build before artifact upload. These are **structural checks**: they do not prove pixel-perfect rendering or word-by-word semantic equivalence for every equation/table cell. Inspect complex tables and equations after major changes.

## 9. Upload the artifact

On success, `actions/upload-artifact@v4` stores `dist/article.html` and `dist/article.docx` under the artifact name **`post-training-article`**, retained for **30 days**. Open the run's summary in GitHub Actions to download it.

If any test, source check, parser, Pandoc conversion or output check fails, the job is red and the artifact upload step is skipped.

## Running locally

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/check_source.py main.tex bib.bib
python scripts/build.py
```

The generated outputs are in `dist/`, and the intermediate files in `build/`. Both folders are excluded from version control via `.gitignore`.

## Updating the article

1. Edit only the canonical `main.tex`, `bib.bib` and `figures/` files.
2. Commit and push. The workflow will run.
3. If the validator rejects a new command, change its conversion rule in `scripts/convert_source.py` or `scripts/assemble_ast.py` and add a corresponding regression test. Only then update the allowlist in `scripts/check_source.py`.
4. Download the generated artifact after the job succeeds.

The `diffs/` directory in this ZIP documents differences between the **previous project** and this **latest upload**. Those snapshots are historical review artifacts, not part of the regular conversion pipeline.

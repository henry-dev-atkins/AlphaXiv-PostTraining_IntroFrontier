# Exact comparison against the prior upload

Compared:
- Previous source archive: `PostTrainingEvolution (4).zip`
- Latest source archive: `PostTrainingEvolution (5).zip`

## Source file results

- **`main.tex`: identical byte-for-byte** (no additions, removals or modified lines).
- **`bib.bib`: identical byte-for-byte** (no additions, removals or modified lines).
- Four referenced PNG figures and their four Excalidraw sources are unchanged.
- `README.md` is NEW in the latest source ZIP. It is retained verbatim in the project as `ARTICLE_README.md` so it does not replace the GitHub workflow README.

The two `*.previous_to_new.patch` files for `main.tex` and `bib.bib` are **zero-byte empty unified diffs**. This is the exact, valid result of `diff -u` for identical inputs. `*.uploaded_to_project.patch` files are also empty: the committed canonical text matches the uploaded bytes.

`README.md.previous_to_new.patch` shows the complete added article README.
`all_uploaded_files_sha256.tsv` records comparison status and hashes of every source file.
`source_comparison.html` shows this same inventory with checksums.

No source claims are inferred from ZIP names, file modification times or sizes; all comparisons use decompressed file bytes.

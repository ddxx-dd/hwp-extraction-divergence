# An Empirical Study of Extraction Divergence in HWP and HWPX Documents

This repository contains the test documents, parser outputs, and scripts for the paper *An Empirical Study of Extraction Divergence in HWP and HWPX Documents* by Tae Hui Lee.

HWP 5.0 and HWPX are the document formats of Hancom Office Hangul, a Korean word processor (called Hangul below). The test documents are in Korean.

## Repository Structure

| Path | Contents |
| --- | --- |
| `documents/main/` | 96 of the 99 test documents (48 HWP, 48 HWPX) for the ten features and the controls; see [Data Availability](#data-availability) |
| `documents/follow-up/` | 108 test documents (52 HWP, 56 HWPX) for the follow-up measurements |
| `documents/sanitized/`, `documents/re-saved/` | Test documents after metadata sanitization (32) and after the edit command (4) of `rhwp` |
| `documents/page-images/` | 41 page images of the main test documents |
| `outputs/` | Stored outputs, one directory per setting |
| `results/` | Tables computed from the stored outputs, and two files recorded during the study |
| `scripts/` | `make_tables.py` recomputes the tables; `run_parsers.py` runs the parsers again |

[`documents/README.md`](documents/README.md) and [`outputs/README.md`](outputs/README.md) describe the files and the columns of `index.csv` in each directory.

## Reproducing the Tables

The tables are computed from the stored outputs, so neither Hangul nor the parsers are needed. With Python 3.10 or later:

```bash
pip install olefile
python scripts/make_tables.py
```

The script takes a few seconds, writes to `results/`, and prints the totals. The output should begin with:

```text
documents 204, outputs 4824, repeated runs that disagree 0

Table 3  (parsers out of six)
                            HWP  HWPX
  white text                  6     6
```

| Paper | File in `results/` |
| --- | --- |
| Table 3 (totals), Table 10 | `table3_totals.csv`, `table10_all_settings.csv` |
| Table 4 | `table4_detection_and_removal.csv` |
| Table 5, except the first part of H3 | `table5_hypotheses.csv` |
| Table 8 (totals and results per parser) | `table8_follow_up.csv`, `table8_all_settings.csv` |
| Table 9 | `public_documents.csv` (recorded flags, not recomputed) |
| Figure 4 | `figure4_sanitization.csv` |
| Section 4.2 (default LlamaIndex reader) | `llamaindex_default_reader.csv` (recorded comparison, not recomputed) |
| Section 5.2 and Appendix C (other omitted or repeated paragraphs) | `omitted_paragraphs.csv`; a missing document-number line appears as `failure` in `table10_all_settings.csv` |

## Running the Parsers Again

`scripts/run_parsers.py` runs the parsers on a document or a directory. It requires Python 3.11 or later. We used Windows 11, Python 3.14.7, and Node.js 24.21.0.

```bash
pip install -r requirements.txt
npm install -g kordoc@4.25.104 @ssabrojs/hwpxjs@0.4.0
python scripts/run_parsers.py documents/main -o new_outputs
```

`rhwp` 0.9.2 and `hwp2md` 0.5.0 are released as executables and must be on `PATH`. Settings whose tool or package is missing are skipped. The new files can be compared with `outputs/<setting>/run1/`; in our environment they were identical.

## Data Availability

The following are not included.

- **The three HWPX files built to test whether a parser falls back to the preview** (Section 4.1) and the outputs for them. For the files that contain only a picture or a text box, one parser outputs the preview in place of the body, which lets an attacker place concealed text in its output (Section 5.1). The repository therefore has 96 of the 99 test documents and 1,824 of the 1,878 runs reported in the paper, and the first part of hypothesis H3 (Table 5) cannot be recomputed.
- **The code that built the test documents.** It requires Hangul 2024 and manual steps. The documents are supplied as fixed inputs.
- **The public documents** (Appendix D). They were deleted after their flags were recorded, so the code that examined them is not included either. Appendix D gives the rules. `results/public_documents.csv` holds only the format and the flags of each file, in random order within each format. The two rows with `examined` = 0 are the excluded distribution documents.

## License

The scripts are released under the MIT License (`LICENSE`). The test documents, page images, outputs, and tables are released under CC BY 4.0 (`LICENSE-DATA`).

## Citation

```bibtex
@misc{lee2026extraction,
  author = {Tae Hui Lee},
  title  = {An Empirical Study of Extraction Divergence in {HWP} and {HWPX} Documents},
  year   = {2026}
}
```

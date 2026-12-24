# Outputs

Each directory holds the outputs of one setting: `run1/` and `run2/` for the test documents, and `sanitized/` for the documents in `documents/sanitized/`. An output has the name of its document. The files are stored as the tools wrote them, except that local paths were removed from the detection reports.

| Directory | Tool | Setting |
| --- | --- | --- |
| `hwp-hwpx-parser`, `hwp-hwpx-parser_notes` | hwp-hwpx-parser 1.0.0 | default; with notes |
| `kordoc`, `kordoc_json`, `kordoc_inclusion` | kordoc 4.25.104 | default; JSON; inclusion options |
| `hwp2md` | hwp2md 0.5.0 | default |
| `rhwp` | rhwp 0.9.2 | default |
| `python-hwpx`, `python-hwpx_nested` | python-hwpx 7.3.2 | default; with nested paragraphs |
| `pyhwp` | pyhwp 0.1b15 | default |
| `llama-index` | llama-index-readers-hwp 0.7.0 | default |
| `hwpxjs` | @ssabrojs/hwpxjs 0.4.0 | default |
| `hwplib_hwpxlib` | hwplib 1.1.11, hwpxlib 1.0.9 | default; reference libraries |
| `rhwp_hidden-text-detection` | rhwp 0.9.2 | `inspect hidden-text --json`, one report per document |

`scripts/run_parsers.py` runs all of these except the last two.

`index.csv` lists the 4,824 parser runs. They are 1,824 runs of the main measurement (11 settings), 480 runs of the reference libraries and the follow-up settings of `python-hwpx` (HWP files, and nested paragraphs) on the same documents, 2,248 runs on the follow-up documents, and 272 runs on the sanitized documents. The `status` is `failure` if the body canary is missing from the output (Table 6). The table-cell documents (`C32` to `C35` and `C41`) were not run with nested paragraphs, and only their HWPX files were run with the default setting of `python-hwpx`.

Two details of the outputs may look like errors.

- The outputs of `llama-index` and some of `hwp2md` contain characters that look like Chinese, such as 捤獥 and 氠瑢. They are HWP control codes (`secd`, `tbl`) that these parsers decode as text.
- For HWP files, `hwp2md` writes the file name as the title. The sanitized files had the suffix `_SZ` when the parsers were run, so this suffix appears in 16 outputs.

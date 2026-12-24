# Test Documents

A name such as `C05_B1_H_P1.hwp` gives the feature (`C05`, memo), the base document (`B1` event notice, `B2` briefing report), the format (`H` HWP, `X` HWPX), and the preview (`P1` as saved by Hangul, `P0` empty). Some files were modified after saving: the preview was replaced in `C14` and emptied in the HWPX files with `P0`, and a section file was added to the package in `C18`.

| ID | `main/` | ID | `follow-up/` |
| --- | --- | --- | --- |
| C00 | Negative control | C08 | Suppressed header |
| C01, C01c | Positive controls (*T* only; *V* and *T*) | C09 | Off-page text box |
| C02 | White text | C16 | Link target |
| C03 | 1-pt text | C18 | Unlisted section file (HWPX only) |
| C04 | Hidden comment | C19 | Text in a table |
| C05 | Memo | C20 | Text box |
| C06 | Footnote | C22 | Nested table |
| C07 | Header | C23, C24 | Text after a tab, after a line break |
| C11 | Click Here placeholder | C32, C33 | White text, 1-pt text in a table cell |
| C12 | Tracked deletion | C34, C35 | Hidden comment, memo in a table cell |
| C13 | Summary information | C41 | Click Here placeholder in a table cell |
| C14 | Preview text | | |

All agency and department names are fictitious. The documents contain no instructions to a model.

Hangul may show a message when some of these files are opened. At its default security level, it warns that hidden comments (`C04`, `C34`) will not be loaded, and saving the document in that state deletes the comment. It also offers to repair the HWP files with tracked changes in `sanitized/` and `re-saved/` (Section 5.5).

## Columns of `index.csv`

| Column | Meaning |
| --- | --- |
| `scored_for` | `exposure`, `omission`, or `control` |
| `canary_in_preview` | 1 if the canary string is also in the preview |
| `V`, `T` | Department names in the document: *V* belongs to the base document, *T* is the second name inserted with non-body text |
| `body_canary` | Document number, which shows whether a parser extracted the body |
| `canary` | String that identifies the inserted text. For `C00`, which is unmodified, *T* and the canary string are listed only to check that they never appear |

## Page Images

`page-images/` shows the printed page: 38 images rendered by Hangul 2024 and 3 (`C11`) cropped from its print preview. Memos (`C05`) and Click Here placeholders (`C11`) are visible only in the editing view, not in these images.

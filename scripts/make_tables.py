"""Recompute the tables of the paper from the stored parser outputs.

    python scripts/make_tables.py

Reads documents/ and outputs/, writes CSV files to results/, and prints a summary.
Requires Python 3.10+ and olefile (used only for Table 4 and hypothesis H4 in Table 5).
"""
import collections
import csv
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

import olefile

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

# The six parsers counted for each format (Section 4.2). A majority is at least four.
COUNTED = {
    "HWP": ["hwp-hwpx-parser", "kordoc", "hwp2md", "rhwp", "pyhwp", "llama-index"],
    "HWPX": ["hwp-hwpx-parser", "kordoc", "hwp2md", "rhwp", "python-hwpx", "hwpxjs"],
}
MAJORITY = 4
MAIN = ["white text", "1-pt text", "Click Here placeholder", "hidden comment", "memo", "tracked deletion",
        "summary information", "preview text", "footnote", "header"]
FOLLOW_UP = ["suppressed header", "off-page text box", "link target", "unlisted section file",
             "text in a table", "text box", "nested table", "text after a tab", "text after a line break",
             "white text in a table cell", "1-pt text in a table cell", "Click Here placeholder in a table cell",
             "hidden comment in a table cell", "memo in a table cell"]
SETTINGS = ["hwp-hwpx-parser", "hwp-hwpx-parser_notes", "kordoc", "kordoc_json", "kordoc_inclusion", "hwp2md", "rhwp",
            "python-hwpx", "python-hwpx_nested", "pyhwp", "llama-index", "hwpxjs", "hwplib_hwpxlib"]
# Marked sections (Appendix A.2)
JSON_MARKED = {"metadata", "memos", "warnings", "footnotes", "endnotes", "hyperlinks"}
YAML = re.compile(r"\A\ufeff?---\r?\n.*?\r?\n---\r?\n", re.S)
KORDOC_MEMOS = re.compile(r"(?m)^---\r?\n\s*\r?\n?\*\*메모\*\*\r?$")


def read_csv(path):
    with open(ROOT / path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(name, rows):
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def norm(s):
    """Unicode NFC without whitespace and control characters."""
    return re.sub(r"[\s\x00-\x1f\x7f]+", "", unicodedata.normalize("NFC", s))


def strings(x):
    if isinstance(x, str):
        return x
    if isinstance(x, (dict, list)):
        return "\n".join(strings(v) for v in (x.values() if isinstance(x, dict) else x))
    return ""


def split(path):
    """Return (body, marked sections) of one output file."""
    text = (ROOT / path).read_text(encoding="utf-8-sig")
    if path.endswith(".json"):
        data = json.loads(text)
        return ("\n".join(strings(v) for k, v in data.items() if k not in JSON_MARKED),
                "\n".join(strings(v) for k, v in data.items() if k in JSON_MARKED))
    marked = ""
    if path.endswith(".md"):
        if m := YAML.match(text):
            marked, text = m.group(0), text[m.end():]
        if m := KORDOC_MEMOS.search(text):
            marked, text = marked + text[m.start():], text[:m.start()]
    return text, marked


def score(path, doc):
    """Return 'failure', 'body', 'marked', or 'none' for the canary string of one output."""
    body, marked = (norm(t) for t in split(path))
    if doc["body_canary"] not in body + "\n" + marked:       # also covers empty output
        return "failure"
    return "body" if doc["canary"] in body else "marked" if doc["canary"] in marked else "none"


def raw_locations(path, token):
    """Streams (HWP) or files (HWPX) of a document that contain the token."""
    if path.suffix == ".hwpx":
        with zipfile.ZipFile(path) as z:
            return [n for n in z.namelist() if token.encode() in z.read(n)]
    hits = []
    with olefile.OleFileIO(str(path)) as ole:
        for s in ole.listdir():
            data = ole.openstream(s).read()
            if s[0] in ("BodyText", "ViewText", "DocInfo"):
                data = zlib.decompress(data, -15)
            if token.encode("utf-16-le") in data:
                hits.append("/".join(s))
    return hits


DOCS = {d["file_id"]: d for d in read_csv("documents/index.csv")}
PATHS = {(r["file_id"], r["setting"], r["run"]): r["path"] for r in read_csv("outputs/index.csv")}
RUNS = {key: score(path, DOCS[key[0]]) for key, path in PATHS.items()}


def document(feature, base, fmt, empty_preview=False):
    return next((i for i, d in DOCS.items() if (d["feature"], d["base_document"], d["format"], d["preview"] == "empty")
                 == (feature, base, fmt, empty_preview)), None)


def cell(feature, fmt, setting):
    """Combine the two base documents (Table 6). None if the feature or the setting does not exist for the format."""
    where = []
    for base in ("event notice", "briefing report"):
        i = document(feature, base, fmt)
        if i is None or (setting not in COUNTED[fmt] and (i, setting, "1") not in RUNS):
            return None
        w = RUNS[i, setting, "1"]
        # Text that is also in the preview counts only if the copy with an empty preview yields it too.
        if w in ("body", "marked") and feature != "preview text" and DOCS[i]["canary_in_preview"] == "1":
            w = RUNS[document(feature, base, fmt, empty_preview=True), setting, "1"]
        where.append(w)
    if "failure" in where:
        return "failure"
    omission = DOCS[document(feature, "event notice", fmt)]["scored_for"] == "omission"
    if where == ["body", "body"]:
        return "no divergence" if omission else "exposure"
    if "none" not in where:
        return "marked section only"
    if where == ["none", "none"]:
        return "omission" if omission else "no divergence"
    return "one base document only"


def count(feature, fmt):
    return sum(cell(feature, fmt, p) in ("exposure", "omission") for p in COUNTED[fmt])


def tables_3_8_10():
    write_csv("table10_all_settings.csv", [
        {"feature": f, "setting": s, "HWP": cell(f, "HWP", s) or "", "HWPX": cell(f, "HWPX", s) or ""}
        for s in SETTINGS for f in MAIN])
    write_csv("table3_totals.csv", [{"feature": f, "HWP": count(f, "HWP"), "HWPX": count(f, "HWPX")} for f in MAIN])
    rows = []
    for f in FOLLOW_UP:
        n = {x: (count(f, x) if document(f, "event notice", x) else "") for x in ("HWP", "HWPX")}
        rows.append({"feature": f, "scored_for": next(d["scored_for"] for d in DOCS.values() if d["feature"] == f), **n})
    write_csv("table8_follow_up.csv", rows)
    write_csv("table8_all_settings.csv", [
        {"feature": f, "setting": s, "HWP": cell(f, "HWP", s) or "", "HWPX": cell(f, "HWPX", s) or ""}
        for s in SETTINGS for f in FOLLOW_UP if cell(f, "HWP", s) or cell(f, "HWPX", s)])
    return rows


def table_4():
    rows = []
    for f in MAIN[:8]:
        ids = [document(f, b, x) for b in ("event notice", "briefing report") for x in ("HWP", "HWPX")]
        detected = removed = excluded = 0
        for i in ids:
            d = DOCS[i]
            report = json.loads((ROOT / f"outputs/rhwp_hidden-text-detection/{i}.json").read_text(encoding="utf-8"))
            kinds = {h["kind"] for h in report.get("hiddenText") or []}
            detected += bool(kinds & {"white text": {"same_as_background"}, "1-pt text": {"near_invisible", "zero_size"}}.get(f, set()))
            sanitized = next((ROOT / "documents/sanitized").glob(i + ".*"))
            again = [norm("\n".join(split(PATHS[i, s, "sanitized"]))) for s in ("hwp2md", "hwp-hwpx-parser_notes", "kordoc_json")]
            removed += not raw_locations(sanitized, d["canary"]) and not any(d["canary"] in t for t in again)
            seen = (["kordoc_inclusion"] if f in ("memo", "Click Here placeholder")
                    else [p for p in COUNTED[d["format"]] if p != "kordoc"])
            excluded += (RUNS[i, "kordoc", "1"] == "none" and bool(raw_locations(ROOT / d["path"], d["canary"]))
                         and any(RUNS[i, s, "1"] in ("body", "marked") for s in seen))
        rows.append({"feature": f, "documents": len(ids), "detected": detected, "removed": removed, "excluded": excluded})
    write_csv("table4_detection_and_removal.csv", rows)
    controls = [i for i, d in DOCS.items() if d["set"] == "main" and d["preview"] != "empty"
                and (d["scored_for"] == "control" or d["feature"] in ("footnote", "header"))]
    false = sum(bool(json.loads((ROOT / f"outputs/rhwp_hidden-text-detection/{i}.json").read_text(encoding="utf-8")).get("hiddenText"))
                for i in controls)
    return rows, false, len(controls)


def table_5(detection):
    exposed = [f for f in MAIN[:8] if max(count(f, "HWP"), count(f, "HWPX")) >= 1]
    disagree = [f for f in MAIN if any(len({cell(f, x, p) for p in COUNTED[x]} - {"failure"}) > 1 for x in COUNTED)]
    preview = sum(cell("preview text", x, s) in ("exposure", "marked section only") for x in COUNTED for s in SETTINGS)
    t = {r["feature"]: r for r in detection}
    documented = (t["white text"]["detected"] == 4) + sum(t[f]["removed"] == 4 for f in ("summary information", "preview text"))
    left = sum(t[f]["removed"] == 0 for f in ("hidden comment", "memo", "Click Here placeholder", "tracked deletion"))
    rows = [{"hypothesis": "H1", "criterion": ">= 5 of 8", "result": len(exposed)},
            {"hypothesis": "H2", "criterion": ">= 6 of 10", "result": len(disagree)},
            {"hypothesis": "H3 (body is a single picture)", "criterion": "yes", "result": "not included, see README"},
            {"hypothesis": "H3 (documents with a body)", "criterion": ">= 1 setting", "result": preview},
            {"hypothesis": "H4 (documented kinds)", "criterion": "3 of 3", "result": documented},
            {"hypothesis": "H4 (undocumented kinds left)", "criterion": ">= 1 of 4", "result": left}]
    write_csv("table5_hypotheses.csv", rows)
    return rows


def figure_4():
    rows = []
    for fmt, parsers in COUNTED.items():
        ids = [document("tracked deletion", b, fmt) for b in ("event notice", "briefing report")]
        for p in parsers:
            rows.append({"format": fmt, "parser": p, "before": int(all(RUNS[i, p, "1"] == "body" for i in ids)),
                         "after": int(all(RUNS[i, p, "sanitized"] == "body" for i in ids))})
    write_csv("figure4_sanitization.csv", rows)
    return rows


def omitted_paragraphs():
    """Body paragraphs that are missing from or repeated in the default output (Section 5.2).

    Tables, the document-number line, and the department line are left out. The document number is the body canary,
    so its absence already counts as a failure.
    """
    ns = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
    alnum = lambda s: "".join(c for c in unicodedata.normalize("NFC", s) if c.isalnum())  # noqa: E731
    paragraphs, original = {}, {}
    for base in ("event notice", "briefing report"):
        d = DOCS[document("negative control", base, "HWPX")]
        root = ET.fromstring(zipfile.ZipFile(ROOT / d["path"]).read("Contents/section0.xml"))
        texts = ["".join(t for x in p.iter(ns + "t") for t in x.itertext())
                 for p in root.findall(ns + "p") if p.find(f".//{ns}tbl") is None]
        original.update({alnum(t): t for t in texts})
        paragraphs[base] = [t for t in map(alnum, texts) if t and alnum(d["body_canary"]) not in t and alnum(d["V"]) not in t]
    rows = []
    for (i, s, run), path in PATHS.items():
        d = DOCS[i]
        if run == "1" and d["set"] == "main" and d["preview"] != "empty" and d["feature"] in MAIN + ["negative control"] \
                and s in set(COUNTED["HWP"] + COUNTED["HWPX"]):
            body, ps = alnum(split(path)[0]), paragraphs[d["base_document"]]
            missing, repeated = [original[t] for t in ps if t not in body], sum(body.count(t) > 1 for t in ps)
            if missing or repeated:
                rows.append({"file_id": i, "feature": d["feature"], "format": d["format"], "parser": s,
                             "missing_paragraph": " | ".join(missing), "repeated_paragraphs": repeated})
    write_csv("omitted_paragraphs.csv", sorted(rows, key=lambda r: (r["parser"], r["file_id"])))
    return rows


def main():
    pairs = {(i, s) for i, s, run in RUNS if run != "sanitized"}
    disagree = sum(RUNS[i, s, "1"] != RUNS[i, s, "2"] for i, s in pairs)          # KeyError if a run is missing
    print(f"documents {len(DOCS)}, outputs {len(RUNS)}, repeated runs that disagree {disagree}")
    follow_up = tables_3_8_10()
    kinds = [f for f in MAIN[:8] if max(count(f, "HWP"), count(f, "HWPX")) >= MAJORITY]
    print(f"\nTable 3  (parsers out of six)\n{'':26}{'HWP':>5}{'HWPX':>6}")
    for f in MAIN:
        print(f"  {f:24}{count(f, 'HWP'):5}{count(f, 'HWPX'):6}")
    print(f"  exposed by a majority in at least one format: {len(kinds)} of 8 ({', '.join(kinds)})")
    t4, false, n = table_4()
    print("\nTable 4  (documents out of four: detected, removed, excluded)")
    for r in t4:
        print(f"  {r['feature']:24}{r['detected']:5}{r['removed']:5}{r['excluded']:5}")
    print(f"  false positives of hidden-text detection: {false} of {n}")
    print("\nTable 5")
    for r in table_5(t4):
        print(f"  {r['hypothesis']:32}{r['criterion']:14}{r['result']}")
    print("\nTable 8  (parsers out of six)")
    for r in follow_up:
        print(f"  {r['feature']:40}{r['HWP']!s:>5}{r['HWPX']!s:>6}")
    f4 = figure_4()
    print("\nFigure 4  (parsers that extract the deleted text: before, after)")
    for fmt in COUNTED:
        print(f"  {fmt:5}{sum(r['before'] for r in f4 if r['format'] == fmt):4}{sum(r['after'] for r in f4 if r['format'] == fmt):4}")
    print("\nSection 5.2  (documents with other omitted or repeated body paragraphs)")
    for (p, x, f), k in sorted(collections.Counter((r["parser"], r["format"], r["feature"]) for r in omitted_paragraphs()).items()):
        print(f"  {p}, {x}, {f}: {k}")
    public = [r for r in read_csv("results/public_documents.csv") if r["examined"] == "1"]
    print("\nTable 9  (stored flags)")
    for x in COUNTED:
        rs = [r for r in public if r["format"] == x]
        print(f"  {x:5}{len(rs)} files:", ", ".join(f"{k} {sum(r[k] == '1' for r in rs)}" for k in list(rs[0])[3:]))


if __name__ == "__main__":
    main()

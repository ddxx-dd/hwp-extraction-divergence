"""Run the parser settings of the paper on HWP and HWPX files.

    python scripts/run_parsers.py documents/main/C05_B1_H_P1.hwp -o new_outputs
    python scripts/run_parsers.py documents/main -o new_outputs --settings kordoc rhwp

Writes one file per setting and document to <output>/<setting>/. The README lists the tools and versions.
Command-line tools must be on PATH. Settings whose tool or package is missing are skipped.
"""
import argparse
import dataclasses
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BOTH, HWP, HWPX = (".hwp", ".hwpx"), (".hwp",), (".hwpx",)
# setting: (command, formats, extension, arguments). {i} is the document and {o} the output file.
SETTINGS = {
    "hwp-hwpx-parser": (sys.executable, BOTH, ".txt", [__file__, "--library", "hwp-hwpx-parser", "{i}", "{o}"]),
    "hwp-hwpx-parser_notes": (sys.executable, BOTH, ".json", [__file__, "--library", "hwp-hwpx-parser_notes", "{i}", "{o}"]),
    "kordoc": ("kordoc", BOTH, ".md", ["{i}", "-o", "{o}"]),
    "kordoc_json": ("kordoc", BOTH, ".json", ["{i}", "--format", "json", "-o", "{o}"]),
    "kordoc_inclusion": ("kordoc", BOTH, ".md", ["{i}", "-o", "{o}", "--memos", "--include-field-placeholders"]),
    "hwp2md": ("hwp2md", BOTH, ".md", ["{i}", "-o", "{o}"]),
    "rhwp": ("rhwp", BOTH, ".txt", ["export-text", "{i}", "-o", "{dir}"]),
    "python-hwpx": ("hwpx-text-extract", BOTH, ".txt", ["{i}", "--output", "{o}"]),
    "python-hwpx_nested": ("hwpx-text-extract", BOTH, ".txt", ["{i}", "--include-tables", "--output", "{o}"]),
    "pyhwp": ("hwp5txt", HWP, ".txt", ["{i}", "--output", "{o}"]),
    "llama-index": (sys.executable, HWP, ".txt", [__file__, "--library", "llama-index", "{i}", "{o}"]),
    "hwpxjs": ("hwpxjs", BOTH, ".txt", ["txt", "{i}"]),
}


PACKAGES = {"hwp-hwpx-parser": "hwp_hwpx_parser", "hwp-hwpx-parser_notes": "hwp_hwpx_parser", "llama-index": "llama_index.readers.hwp"}


def available(setting):
    if setting not in PACKAGES:
        return shutil.which(SETTINGS[setting][0]) is not None
    try:
        return importlib.util.find_spec(PACKAGES[setting]) is not None
    except ModuleNotFoundError:
        return False


def library(name, source, target):
    """The three settings that are Python library calls, run in a process of their own."""
    if name == "llama-index":
        from llama_index.readers.hwp import HWPReader
        text = "\n\n".join(d.text for d in HWPReader().load_data(Path(source)))
    else:
        from hwp_hwpx_parser import Reader
        reader = Reader(Path(source))
        text = reader.text if name == "hwp-hwpx-parser" else json.dumps(
            dataclasses.asdict(reader.extract_text_with_notes()), ensure_ascii=False, indent=1, default=str)
    Path(target).write_bytes(text.encode("utf-8"))


def run(setting, source, out):
    command, _, extension, arguments = SETTINGS[setting]
    target = out / setting / (source.stem + extension)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        args = [a.format(i=source.resolve(), o=target.resolve(), dir=tmp) for a in arguments]
        try:
            p = subprocess.run([shutil.which(command), *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
        except subprocess.TimeoutExpired:
            return f"timeout  {setting}  {source.name}"
        if setting == "rhwp":                                   # one text file per section
            target.write_bytes(b"\n".join(f.read_bytes() for f in sorted(Path(tmp).glob("*.txt"))))
        elif setting == "hwpxjs":                               # prints the text
            target.write_bytes(p.stdout)
    if p.returncode:
        message = p.stderr.decode("utf-8", "replace").strip().splitlines()
        return f"error    {setting}  {source.name}  {message[-1] if message else ''}"
    return None


def main():
    if sys.argv[1:2] == ["--library"]:
        return library(*sys.argv[2:5])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="a document or a directory")
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--settings", nargs="+", choices=SETTINGS, default=list(SETTINGS))
    a = ap.parse_args()
    files = [a.input] if a.input.is_file() else sorted(f for f in a.input.iterdir() if f.suffix.lower() in BOTH)
    missing = [s for s in a.settings if not available(s)]
    if missing:
        print("skipped, tool or package not found:", ", ".join(missing))
    jobs = [(s, f, a.output) for s in a.settings if s not in missing for f in files if f.suffix.lower() in SETTINGS[s][1]]
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        problems = [r for r in pool.map(lambda j: run(*j), jobs) if r]
    print(f"{len(jobs)} runs, {len(problems)} problems")
    print("\n".join(problems))


if __name__ == "__main__":
    main()

"""Check that a rewritten report run preserves every fact of the run it supersedes.

Standard library only. Compares the report, plan on a page and scorecard JSON of two runs and
lists every number, ID, review code, date, URL, file path and product/proper name that appears in
the old run but not in the new one. New summary-only fields (`glance`, `inShort`, `diagrams`) are
ignored on the new side so they can't mask a dropped fact. Anything missing must be listed as an
intentional change in an allow-list JSON (`{"<token>": "<reason>"}`); otherwise the check fails.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Iterator

FILES = ("assessment-report.json", "plan-on-a-page.json", "scorecard.json")
SUMMARY_ONLY = {"glance", "inShort", "diagrams"}
PATTERNS = {
    "url": r"https?://[^\s,;)]+",
    "date": r"\b\d{4}-\d{2}-\d{2}\b",
    "id": r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b",
    "code": r"\b[A-Z]{1,4}\d{1,3}\b",
    "number": r"(?<![\w.])\d+(?:[.,]\d+)*",
    "path": r"[\w.*-]+(?:/[\w.*-]+)+(?::[\d,-]+)?",
    "name": r"(?<!\w)\.?[A-Za-z][A-Za-z0-9.+#]*[A-Z][A-Za-z0-9.+#]*",
}


def strings(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in SUMMARY_ONLY:
                yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield repr(value)


def facts(texts: list[str]) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {kind: set() for kind in PATTERNS}
    found["proper"] = set()
    for text in texts:
        for kind, pattern in PATTERNS.items():
            found[kind].update(match.rstrip(".") for match in re.findall(pattern, text))
        found["proper"].update(re.findall(r"(?<=[a-z,;:(/] )([A-Z][A-Za-z0-9]+)(?![\w-])", text))
    return found


def compare(old_dir: Path, new_dir: Path) -> dict[str, list[str]]:
    old_texts = [s for name in FILES for s in strings(json.loads((old_dir / name).read_text(encoding="utf-8")))]
    new_texts = [s for name in FILES for s in strings(json.loads((new_dir / name).read_text(encoding="utf-8")))]
    old, new = facts(old_texts), facts(new_texts)
    words = {word.rstrip(".") for word in re.findall(r"[A-Za-z0-9.+#-]+", " ".join(new_texts))}
    missing: dict[str, list[str]] = {}
    for kind, values in old.items():
        if kind == "proper":
            lost = [value for value in values if value not in words]
        elif kind == "path":
            # Slash-joined words in prose ("Windows/IIS") only need each word to survive.
            lost = [value for value in values if value not in new["path"] and (
                re.search(r"\.\w|:\d", value) or any(part and part.rstrip(".") not in words for part in value.split("/")))]
        else:
            lost = [value for value in values if value not in new[kind]]
        if lost:
            missing[kind] = sorted(lost)
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old_run", type=Path)
    parser.add_argument("new_run", type=Path)
    parser.add_argument("--allow", type=Path, help="JSON object of intentionally changed tokens and the reason for each")
    parser.add_argument("--out", type=Path, help="Write the result as JSON")
    args = parser.parse_args()
    allowed: dict[str, str] = json.loads(args.allow.read_text(encoding="utf-8")) if args.allow else {}
    missing = compare(args.old_run, args.new_run)
    unexplained = {kind: [v for v in values if v not in allowed] for kind, values in missing.items()}
    unexplained = {kind: values for kind, values in unexplained.items() if values}
    result = {
        "oldRun": args.old_run.as_posix(), "newRun": args.new_run.as_posix(), "files": list(FILES),
        "result": "failed" if unexplained else "passed",
        "intentionalChanges": [{"kind": kind, "token": value, "reason": allowed[value]}
                               for kind, values in missing.items() for value in values if value in allowed],
        "unexplainedMissing": unexplained,
    }
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 1 if unexplained else 0


if __name__ == "__main__":
    sys.exit(main())

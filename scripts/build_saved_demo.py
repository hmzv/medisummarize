"""Package fictional records and their verified Kaggle summaries for offline import."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data/synthetic"
DEFAULT_RESULTS = ROOT / "output/fyp-i/evaluation/follow-up/structured/latest.json"
DEFAULT_OUTPUT = ROOT / "output/fyp-i/MediSummarize_Saved_Demo.zip"
CASE_LABELS = {
    "A": "Demo A — Longitudinal review",
    "D": "Demo D — Medication change",
    "E": "Demo E — Negation",
}
SOURCE_HEADER = re.compile(r"^\[ID=(S\d+)\]\n", re.MULTILINE)


def display_excerpt(excerpt: str) -> str:
    lines = []
    for line in excerpt.splitlines():
        if line == "SYNTHETIC — NOT A REAL PATIENT" or line.startswith("This file is a demonstration fixture."):
            continue
        lines.append(line.removesuffix(" (fictional)"))
    return "\n".join(lines).strip()


def build_saved_demo(results: Path, destination: Path) -> None:
    cases = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))["cases"]
    rows = json.loads(results.read_text(encoding="utf-8"))
    selected = {
        row["case_id"]: row for row in rows
        if row["condition"] == "rag" and not row["is_mock"]
        and row["valid_json"] and row.get("evaluation_variant") == "structured"
    }
    manifest = {"schema_version": 1, "synthetic": True, "cases": []}
    files: dict[str, bytes] = {}
    for fixture in cases:
        case_id = fixture["id"]
        if case_id not in CASE_LABELS:
            continue
        row = selected.get(case_id)
        if row is None:
            raise ValueError(f"No valid real-model summary for case {case_id}.")
        folder = FIXTURES / fixture["slug"]
        index = len(manifest["cases"]) + 1
        sources = {name: (folder / name).read_bytes() for name in fixture["files"]}
        if any(not name.endswith(".txt") for name in sources):
            raise ValueError("Saved demo bundles use text fixtures.")
        documents = []
        for name, raw in sources.items():
            files[f"sources/{index}/{name}"] = raw
            documents.append({"filename": name, "sha256": hashlib.sha256(raw).hexdigest()})
        prompt = row["input_prompt"].split("Evidence passages:\n", 1)[1]
        headers = list(SOURCE_HEADER.finditer(prompt))
        evidence = []
        for offset, match in enumerate(headers):
            excerpt_end = headers[offset + 1].start() if offset + 1 < len(headers) else len(prompt)
            excerpt = display_excerpt(prompt[match.end():excerpt_end])
            source_id = match.group(1)
            name = row["source_files"][source_id]
            if not excerpt or excerpt not in sources[name].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n"):
                raise ValueError(f"Saved evidence for {case_id}/{source_id} differs from its source.")
            evidence.append({"id": source_id, "filename": name, "text": excerpt})
        if {item["id"] for item in evidence} != set(row["allowed_source_ids"]):
            raise ValueError(f"Saved citation IDs for case {case_id} do not match its prompt.")
        manifest["cases"].append({
            "label": CASE_LABELS[case_id],
            "documents": documents,
            "evidence": evidence,
            "summary": row["summary"],
            "generated_at": row["run_at"],
            "generation_model": row["model"],
            "generation_provider": row["provider"],
            "embedding_model": row["embedding_provider"],
            "prompt_version": row["prompt_version"],
            "is_mock": False,
        })

    if len(manifest["cases"]) != len(CASE_LABELS):
        raise ValueError("Some demo cases are missing.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("bundle.json", json.dumps(manifest, indent=2, ensure_ascii=False))
        for name, raw in files.items():
            archive.writestr(name, raw)
    print(f"Wrote {len(manifest['cases'])} saved cases and {len(files)} source files to {destination}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build_saved_demo(args.results, args.out)

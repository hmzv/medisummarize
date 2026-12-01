"""Convert a standard Synthea CSV export into MediSummarize text charts."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Encounter:
    id: str
    patient: str
    day: date
    description: str
    kind: str


@dataclass(frozen=True)
class Fact:
    day: date
    text: str
    csv_file: str
    csv_line: int


# CSV table, event date field, and note label. These are encounter-linked exports.
CLINICAL_TABLES = (
    ("conditions.csv", "START", "Condition first recorded"),
    ("medications.csv", "START", "Medication start"),
    ("observations.csv", "DATE", "Observation"),
    ("procedures.csv", "START", "Procedure"),
    ("allergies.csv", "START", "Allergy first recorded"),
)


def rows(path: Path, *columns: str):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = set(columns).difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            yield reader.line_num, {key: (row[key] or "").strip() for key in columns}


def read_encounters(folder: Path) -> dict[str, list[Encounter]]:
    patients = defaultdict(list)
    seen = set()
    for line, row in rows(folder / "encounters.csv", "Id", "PATIENT", "START", "DESCRIPTION", "ENCOUNTERCLASS"):
        encounter_id, patient = row["Id"], row["PATIENT"]
        if not encounter_id or not patient or encounter_id in seen:
            raise ValueError(f"Missing key or duplicate encounter in encounters.csv at line {line}")
        seen.add(encounter_id)
        patients[patient].append(Encounter(
            encounter_id, patient, date.fromisoformat(row["START"][:10]),
            row["DESCRIPTION"], row["ENCOUNTERCLASS"],
        ))
    for encounters in patients.values():
        encounters.sort(key=lambda encounter: (encounter.day, encounter.id))
    return patients


def clinical_facts(folder: Path, encounters: dict[str, Encounter]) -> dict[str, list[Fact]]:
    facts = defaultdict(list)
    for filename, date_field, label in CLINICAL_TABLES:
        value_fields = ("VALUE", "UNITS") if filename == "observations.csv" else ()
        stop_fields = ("STOP",) if filename in {"conditions.csv", "medications.csv", "allergies.csv"} else ()
        path = folder / filename
        for line, row in rows(path, "PATIENT", "ENCOUNTER", "DESCRIPTION", date_field, *value_fields, *stop_fields):
            encounter = encounters.get(row["ENCOUNTER"])
            if encounter is None:
                continue
            if encounter.patient != row["PATIENT"]:
                raise ValueError(f"Patient does not match encounter in {filename} at line {line}")
            day = date.fromisoformat(row[date_field][:10])
            description = " ".join(row["DESCRIPTION"].split())
            if not description:
                continue
            value = " ".join(row[field] for field in value_fields if row[field])
            detail = f"{description}: {value}" if value else description
            stop = row.get("STOP")
            if stop:
                end = date.fromisoformat(stop[:10])
                detail += f" (recorded end {end})"
            facts[encounter.id].append(Fact(day, f"{day} — {label}: {detail}", filename, line))
    return facts


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def write_chart(folder: Path, encounters: list[Encounter], facts: dict[str, list[Fact]], limit: int):
    key = hashlib.sha256(encounters[0].patient.encode("utf-8")).hexdigest()[:20]
    case_id = f"SYN-{key}"
    chart = folder / case_id
    chart.mkdir()
    filenames, anchors = [], []
    for index, encounter in enumerate(encounters, start=1):
        filename = f"{encounter.day}_encounter-{index:03d}.txt"
        filenames.append(filename)
        entries = sorted(facts[encounter.id], key=lambda fact: (fact.day, fact.csv_file, fact.text))
        lines = [f"Encounter date: {encounter.day}", f"Visit: {encounter.description}", f"Visit type: {encounter.kind}"]
        lines.extend(fact.text for fact in entries)
        (chart / filename).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        anchors.extend((fact, filename) for fact in entries)

    # Spread a small reference set across the timeline for a readable comparison.
    anchors.sort(key=lambda entry: (entry[0].day, entry[1], entry[0].text))
    count = min(limit, len(anchors))
    indices = [i * (len(anchors) - 1) // (count - 1) for i in range(count)] if count > 1 else [0]
    selected = [anchors[i] for i in indices]
    case = {
        "id": case_id, "slug": case_id, "split": "unassigned", "purpose": "Synthea longitudinal chart",
        "files": filenames,
        "reference_facts": [fact.text for fact, _ in selected],
        "reference_summary": "\n".join(fact.text for fact, _ in selected),
    }
    references = [(case_id, fact.day, filename, fact.csv_file, fact.csv_line, fact.text) for fact, filename in selected]
    return case, references


def convert(args: argparse.Namespace) -> tuple[int, int]:
    patients = read_encounters(args.csv_dir)
    eligible = [visits for _, visits in sorted(patients.items()) if len(visits) >= args.min_encounters
                and (visits[-1].day - visits[0].day).days >= args.min_span_days]
    encounters = {visit.id: visit for visits in eligible for visit in visits}
    facts = clinical_facts(args.csv_dir, encounters)
    eligible = [visits for visits in eligible if any(visit.id in facts for visit in visits)]
    if not eligible or (args.patients is not None and len(eligible) < args.patients):
        raise ValueError(f"Only {len(eligible)} charts meet the criteria. Generate more patients or adjust the thresholds.")
    selected = eligible[:args.patients]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        folder = Path(temp) / "dataset"
        folder.mkdir()
        cases, references, hashes = [], [], {}
        for visits in selected:
            case, anchors = write_chart(folder, visits, facts, args.reference_facts)
            cases.append(case)
            references.extend(anchors)
            for name in case["files"]:
                relative = f"{case['slug']}/{name}"
                hashes[relative] = sha256(folder / relative)
        write_json(folder / "manifest.json", {
            "dataset": "synthea-encounters-v1",
            "notice": "Simulated records with automatically sampled reference facts for research.",
            "source_csv_sha256": {name: sha256(args.csv_dir / name) for name in (
                "encounters.csv", *(name for name, _, _ in CLINICAL_TABLES),
            )},
            "selection": {
                "min_encounters": args.min_encounters, "min_span_days": args.min_span_days,
                "reference_facts_per_patient": args.reference_facts,
                "eligible_patients": len(eligible), "selected_patients": len(cases),
            },
            "cases": cases,
        })
        write_json(folder / "source-sha256.json", hashes)
        with (folder / "reference-facts.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(("case_id", "event_date", "source_file", "source_csv", "source_csv_end_line", "reference_fact"))
            writer.writerows(references)
        folder.rename(args.out)
    return len(cases), len(hashes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv-dir", type=Path, required=True, help="Synthea's csv export folder")
    parser.add_argument("--out", type=Path, required=True, help="New dataset directory")
    parser.add_argument("--patients", type=int, help="Number of eligible patients to keep; defaults to all")
    parser.add_argument("--min-encounters", type=int, default=3)
    parser.add_argument("--min-span-days", type=int, default=90)
    parser.add_argument("--reference-facts", type=int, default=8)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"Output already exists: {args.out}. Choose a new directory.")
    if min(args.min_encounters, args.reference_facts, args.patients if args.patients is not None else 1) < 1:
        parser.error("Patient, encounter, and reference counts must be positive.")
    if args.min_span_days < 0:
        parser.error("Minimum span cannot be negative.")
    try:
        patients, notes = convert(args)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Wrote {patients} patient charts and {notes} encounter notes to {args.out}")


if __name__ == "__main__":
    main()

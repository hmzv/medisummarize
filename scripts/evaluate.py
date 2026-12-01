"""Evaluation harness (Segment 11).

Runs RAG-style passage prompts and a non-retrieval baseline with the same
generation provider. Does not invent scores. Mock results are quarantined.

Usage (from backend/ with venv):

    python ../scripts/evaluate.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings  # noqa: E402
from app.prompts.summarize_v1 import PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt  # noqa: E402
from app.schemas.summaries import StructuredSummary  # noqa: E402
from app.services.evaluation.cases import load_cases  # noqa: E402
from app.services.evaluation.metrics import flatten_summary_text, score_summary  # noqa: E402
from app.services.generation.providers import get_generation_provider  # noqa: E402
from app.services.chunking.service import chunk_extracted_pages  # noqa: E402
from app.services.embeddings.providers import get_embedding_provider  # noqa: E402
from app.models.extracted_page import ExtractedPage  # noqa: E402
from app.services.summarization import SECTION_QUERIES  # noqa: E402
import numpy as np  # noqa: E402


SOURCE_ID_INSTRUCTION = "In source_ids, copy only the ID label inside each source header, such as S1."
TIMELINE_INSTRUCTION = (
    "When dated notes describe a change, state what changed and when. "
    "Preserve explicit medication stops, starts, and dose changes with their documented dates. "
    "Keep prior and current instructions distinct, and cite the note that documents each change."
)


def _run_condition(name, evidence, notes, case, provider, variant) -> dict:
    system_prompt = SYSTEM_PROMPT
    prompt_version = PROMPT_VERSION
    if variant != "original":
        system_prompt += "\n" + SOURCE_ID_INSTRUCTION
        prompt_version = "summarize-v2"
    if variant == "timeline":
        system_prompt += "\n" + TIMELINE_INSTRUCTION
        prompt_version = "summarize-v3"
    user_prompt = build_user_prompt(evidence, notes, compact_source_ids=variant != "original")
    allowed_ids = {item["id"] for item in evidence}
    started = time.perf_counter()
    result = provider.generate(system_prompt, user_prompt)
    generation_ms = round((time.perf_counter() - started) * 1000, 3)
    try:
        summary = StructuredSummary.model_validate_json(result.text)
        payload = summary.model_dump()
        valid = True
        error = None
    except Exception as exc:  # noqa: BLE001 — evaluation must record parse failures
        payload = None
        valid = False
        error = str(exc)
    metrics = score_summary(
        summary=payload,
        reference_summary=case.reference_summary,
        reference_facts=list(case.reference_facts),
        allowed_ids=allowed_ids,
        is_mock=result.is_mock,
    )
    if not valid and not result.is_mock:
        metrics = {"reportable": False, "quarantine_reason": "Invalid structured JSON", "debug_scores": metrics.get("scores", {})}
    return {
        "condition": name,
        "provider": result.provider,
        "model": result.model_id,
        "is_mock": result.is_mock,
        "prompt_version": prompt_version,
        "evaluation_variant": variant,
        "valid_json": valid,
        "error": error,
        "output": result.text,
        "summary": payload,
        "prediction_text": flatten_summary_text(payload),
        "metrics": metrics,
        "generation_ms": generation_ms,
        "input_characters": len(user_prompt),
        "input_prompt": user_prompt,
        "system_prompt": system_prompt,
        "allowed_source_ids": sorted(allowed_ids),
        "source_files": {item["id"]: item["original_filename"] for item in evidence},
    }


def _case_passages(case, *, short_ids=False) -> list[dict[str, object]]:
    settings = get_settings()
    pages = []
    record_id = uuid.uuid5(uuid.NAMESPACE_URL, case.slug)
    for filename, text in case.documents:
        pages.append(ExtractedPage(owner_id=record_id, record_id=record_id,
            document_id=uuid.uuid5(record_id, filename), page_number=1, text=text,
            extraction_method="fixture_text", warnings_json="[]"))
    chunks = chunk_extracted_pages(pages, settings.chunk_size, settings.chunk_overlap)
    names = {uuid.uuid5(record_id, filename): filename for filename, _ in case.documents}
    return [
        {
            "id": f"S{index}" if short_ids else str(chunk.chunk_id),
            "document_id": str(chunk.document_id),
            "original_filename": names[chunk.document_id],
            "page": chunk.source_page,
            "method": "fixture_text",
            "text": chunk.text,
        }
        for index, chunk in enumerate(chunks, start=1)
    ]


def _select_rag_evidence(passages, *, source_order=False) -> list[dict[str, object]]:
    if not passages:
        return []
    provider = get_embedding_provider()
    matrix = np.asarray(provider.embed([p["text"] for p in passages]), dtype=float)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.maximum(norms, 1e-12)
    selected: dict[int, None] = {}
    for _, query in SECTION_QUERIES:
        vector = np.asarray(provider.embed([query])[0], dtype=float)
        vector /= max(float(np.linalg.norm(vector)), 1e-12)
        scores = matrix @ vector
        for i in np.argsort(-scores, kind="stable")[:4]:
            selected[int(i)] = None
    indices = sorted(selected) if source_order else selected
    return [passages[index] for index in indices]


def _rag_evidence(case) -> list[dict[str, object]]:
    return _select_rag_evidence(_case_passages(case))


def _baseline_evidence(case) -> list[dict[str, object]]:
    combined = "\n\n".join(text for _, text in case.documents)
    if not combined:
        return []
    return [
        {
            "id": f"{case.id}-fulltext",
            "document_id": case.slug,
            "original_filename": "concatenated-record.txt",
            "page": 1,
            "method": "utf8_text",
            "text": combined,
        }
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=("original", "structured", "timeline"))
    parser.add_argument("--dataset-dir", type=Path, help="Directory with manifest.json and case folders")
    args = parser.parse_args()
    dataset_dir = args.dataset_dir
    try:
        cases = load_cases(dataset_dir)
        manifest_hash = hashlib.sha256((dataset_dir / "manifest.json").read_bytes()).hexdigest() if dataset_dir else None
    except (OSError, ValueError, KeyError) as exc:
        parser.error(f"Failed to load evaluation dataset: {exc}")
    if not cases:
        parser.error("The evaluation dataset has no cases.")
    variant = args.variant or ("structured" if dataset_dir else "original")
    revised = variant != "original"
    settings = get_settings()
    schema = StructuredSummary.model_json_schema() if revised else None
    provider = get_generation_provider(response_schema=schema)
    rows: list[dict] = []
    for case in cases:
        retrieval_started = time.perf_counter()
        if revised:
            baseline_evidence = _case_passages(case, short_ids=True)
            rag_evidence = _select_rag_evidence(baseline_evidence, source_order=True)
            rag_notes = baseline_notes = list(case.notes)
        else:
            rag_evidence = _rag_evidence(case)
            baseline_evidence = _baseline_evidence(case)
            rag_notes = [f"{case.id}: section-query cosine retrieval, top 4 per section", *case.notes]
            baseline_notes = [f"{case.id}: non-retrieval full extracted text", *case.notes]
        retrieval_ms = round((time.perf_counter() - retrieval_started) * 1000, 3)
        rag = _run_condition("rag", rag_evidence, rag_notes, case, provider, variant)
        baseline = _run_condition(
            "non_retrieval", baseline_evidence, baseline_notes, case, provider, variant
        )
        for item in (rag, baseline):
            if manifest_hash:
                item["dataset_manifest_sha256"] = manifest_hash
            item.update(
                {
                    "case_id": case.id,
                    "slug": case.slug,
                    "split": case.split,
                    "purpose": case.purpose,
                    "reference_facts": list(case.reference_facts),
                    "harness_notes": list(case.notes),
                    "embedding_provider": settings.embedding_provider,
                    "generation_provider_setting": settings.generation_provider,
                    "retrieval_ms": retrieval_ms if item["condition"] == "rag" else 0,
                    "run_at": datetime.now(timezone.utc).isoformat(),
                    "retrieval_backend": "numpy_exact",
                    "chunk_size": settings.chunk_size,
                    "chunk_overlap": settings.chunk_overlap,
                }
            )
            rows.append(item)

    out_dir = ROOT / "data" / "evaluation" / "results"
    if manifest_hash:
        out_dir = out_dir / "datasets" / manifest_hash
    if revised:
        out_dir /= variant
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "latest.json"
    csv_path = out_dir / "latest.csv"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "case_id",
                "split",
                "condition",
                "evaluation_variant",
                "is_mock",
                "reportable",
                "valid_json",
                "provider",
                "model",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "split": row["split"],
                    "condition": row["condition"],
                    "evaluation_variant": row["evaluation_variant"],
                    "is_mock": row["is_mock"],
                    "reportable": row["metrics"]["reportable"],
                    "valid_json": row["valid_json"],
                    "provider": row["provider"],
                    "model": row["model"],
                }
            )
    mocked = any(row["is_mock"] for row in rows)
    reportable = sum(1 for row in rows if row["metrics"]["reportable"])
    print(f"wrote {json_path}")
    print(f"wrote {csv_path}")
    if mocked:
        print("MOCK/TEST OUTPUT: scores are quarantined (reportable=false).")
    print(f"reportable rows: {reportable}/{len(rows)}")
    print("No clinical performance claims are implied by this run.")


if __name__ == "__main__":
    main()

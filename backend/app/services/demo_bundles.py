"""Restore saved summaries and their exact fictional text sources from a portable ZIP."""

import json
from datetime import timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4, uuid5
from zipfile import BadZipFile, ZipFile
from zlib import error as CompressionError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models.document import Document, DocumentStatus, FileKind
from app.models.extracted_page import ExtractedPage
from app.models.patient_record import PatientRecord
from app.models.summary import Summary
from app.schemas.records import RecordResponse
from app.schemas.summaries import DISCLAIMER, EvidencePassage, StructuredSummary
from app.services.ingestion.storage import record_dir
from app.services.ingestion.validation import MEDIA_TYPES, sniff_header
from app.services.record_lock import record_write_lock
from app.services.summarization import _parse_and_validate


MAX_BUNDLE_BYTES = 2 * 1024 * 1024
MAX_EXPANDED_BYTES = 4 * 1024 * 1024
Filename = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_. -]{0,119}\.txt$")]


class SourceFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: Filename
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class SourcePassage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")
    filename: Filename
    text: str = Field(min_length=1, max_length=100_000)


class DemoCase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(min_length=1, max_length=120)
    documents: list[SourceFile] = Field(min_length=1, max_length=12)
    evidence: list[SourcePassage] = Field(min_length=1, max_length=48)
    summary: StructuredSummary
    generated_at: AwareDatetime
    generation_model: str = Field(min_length=1, max_length=120)
    generation_provider: str = Field(min_length=1, max_length=40)
    embedding_model: str = Field(min_length=1, max_length=120)
    prompt_version: str = Field(min_length=1, max_length=40)
    is_mock: Literal[False]


class DemoBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1]
    synthetic: Literal[True]
    cases: list[DemoCase] = Field(min_length=1, max_length=8)


def read_demo_bundle(payload: bytes) -> list[tuple[DemoCase, dict[str, tuple[bytes, str]]]]:
    settings = get_settings()
    try:
        with ZipFile(BytesIO(payload)) as archive:
            members = archive.infolist()
            filenames = {member.filename for member in members}
            if (
                len(members) > 97
                or len(filenames) != len(members)
                or sum(member.file_size for member in members) > MAX_EXPANDED_BYTES
            ):
                raise AppError(status_code=422, detail="The demo ZIP exceeds the size or entry limits.")
            manifest = DemoBundle.model_validate_json(archive.read("bundle.json"))
            expected = {"bundle.json"}
            prepared = []
            for index, case in enumerate(manifest.cases, start=1):
                documents = {}
                for source in case.documents:
                    entry = f"sources/{index}/{source.filename}"
                    if entry in expected:
                        raise AppError(status_code=422, detail="A source filename is repeated in a case.")
                    expected.add(entry)
                    raw = archive.read(entry)
                    if sha256(raw).hexdigest() != source.sha256:
                        raise AppError(status_code=422, detail="A source file does not match its saved summary.")
                    if len(raw) > min(settings.max_text_bytes, settings.max_upload_bytes):
                        raise AppError(status_code=413, detail="A demo source file is too large.")
                    if sniff_header(raw[:16]) or b"\x00" in raw:
                        raise AppError(status_code=422, detail="Demo sources must be UTF-8 text files.")
                    text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
                    if not text.strip():
                        raise AppError(status_code=422, detail="A demo source file is empty.")
                    documents[source.filename] = (raw, text)

                if len({item.id for item in case.evidence}) != len(case.evidence) or any(
                    item.filename not in documents or not item.text.strip() or item.text not in documents[item.filename][1]
                    for item in case.evidence
                ):
                    raise AppError(status_code=422, detail="A saved citation does not match the included source text.")
                prepared.append((case, documents))
            if filenames != expected:
                raise AppError(status_code=422, detail="The demo ZIP contains entries outside its manifest.")
            return prepared
    except (BadZipFile, CompressionError, KeyError, UnicodeError, ValidationError, NotImplementedError, RuntimeError) as error:
        raise AppError(status_code=422, detail="Choose a valid MediSummarize demo ZIP with its complete source files.") from error


def import_demo_bundle(db: Session, owner_id: UUID, payload: bytes) -> list[RecordResponse]:
    prepared = read_demo_bundle(payload)
    records: list[PatientRecord] = []
    written: list[Path] = []
    settings = get_settings()
    with record_write_lock(owner_id):
        try:
            for case, original_files in prepared:
                fingerprint = sha256(case.model_dump_json().encode("utf-8")).hexdigest()
                record_id = uuid5(owner_id, f"medisummarize-demo-v1:{fingerprint}")
                existing = db.get(PatientRecord, record_id)
                if existing is not None:
                    saved = db.scalar(select(Summary.id).where(Summary.record_id == record_id, Summary.origin == "imported"))
                    if saved is None:
                        raise AppError(status_code=409, detail="A demo record has changed. Remove it before restoring the original bundle.")
                    if existing not in records:
                        records.append(existing)
                    continue

                record = PatientRecord(id=record_id, owner_id=owner_id, display_label=case.label)
                db.add(record)
                db.flush()
                folder = record_dir(settings, owner_id, record_id)
                document_ids = {}
                for filename, (raw, text) in original_files.items():
                    document_id = uuid4()
                    document_ids[filename] = document_id
                    stored_name = f"{document_id}.txt"
                    path = folder / stored_name
                    written.append(path)
                    path.write_bytes(raw)
                    db.add(Document(
                        id=document_id, owner_id=owner_id, record_id=record_id,
                        original_filename=filename, stored_name=stored_name, file_kind=FileKind.text.value,
                        detected_media_type=MEDIA_TYPES["txt"], size_bytes=len(raw), sha256=sha256(raw).hexdigest(),
                        status=DocumentStatus.extracted.value, page_count=1,
                    ))
                    db.flush()
                    db.add(ExtractedPage(
                        owner_id=owner_id, record_id=record_id, document_id=document_id,
                        page_number=1, text=text, extraction_method="utf8_text",
                    ))

                passages = [
                    EvidencePassage(
                        id=item.id, document_id=str(document_ids[item.filename]), original_filename=item.filename,
                        page=1, method="utf8_text", text=item.text,
                    )
                    for item in case.evidence
                ]
                summary, warnings = _parse_and_validate(case.summary.model_dump_json(), {p.id for p in passages}, False)
                summary.disclaimer = DISCLAIMER
                db.add(Summary(
                    owner_id=owner_id, record_id=record_id, summary_json=summary.model_dump_json(),
                    evidence_json=json.dumps([p.model_dump() for p in passages]),
                    prompt_version=case.prompt_version, generation_provider=case.generation_provider,
                    generation_model=case.generation_model, embedding_model=case.embedding_model, is_mock=False,
                    origin="imported", validation_warnings_json=json.dumps(warnings),
                    created_at=case.generated_at.astimezone(timezone.utc),
                ))
                records.append(record)
            db.flush()
            result = [RecordResponse.model_validate(record) for record in records]
            db.commit()
        except Exception:
            db.rollback()
            for path in written:
                path.unlink(missing_ok=True)
            raise
    return result

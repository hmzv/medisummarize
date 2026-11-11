"""A saved demo ZIP restores owned summaries without invoking a model."""

import io
from pathlib import Path
from zipfile import ZipFile

from app.services import summarization
from tests.test_documents import _auth
from tests.test_extraction import _upload


DEMO_ZIP = Path(__file__).resolve().parents[2] / "output/fyp-i/MediSummarize_Saved_Demo.zip"


def test_demo_zip_restores_source_links_and_can_be_retried(client, register_user, monkeypatch):
    def unexpected_generation(*args, **kwargs):
        raise AssertionError("Opening a saved summary should not call a provider")

    monkeypatch.setattr(summarization, "get_generation_provider", unexpected_generation)
    alice = register_user("offline-demo@example.test")
    bob = register_user("other-demo@example.test")
    payload = DEMO_ZIP.read_bytes()
    url = "/api/v1/records/import-demo"

    assert client.post(url, content=payload).status_code == 401
    imported = client.post(url, headers=_auth(alice), content=payload)
    assert imported.status_code == 201, imported.text
    records = imported.json()["items"]
    assert len(records) == 3
    assert client.post(url, headers=_auth(alice), content=payload).json()["items"] == records
    for record in records:
        record_url = f"/api/v1/records/{record['id']}"
        response = client.get(f"{record_url}/summary", headers=_auth(alice))
        assert response.status_code == 200, response.text
        summary = response.json()
        assert summary["origin"] == "imported" and summary["is_mock"] is False
        assert summary["generation_model"] == "qwen2.5:7b"
        assert summary["created_at"].startswith("2026-11-30")
        for evidence in summary["evidence"]:
            target = f"{record_url}/documents/{evidence['document_id']}"
            original = client.get(f"{target}/file", headers=_auth(alice))
            assert original.status_code == 200
            assert evidence["text"] in original.content.decode("utf-8").replace("\r\n", "\n")
            page = client.get(f"{target}/extracted", headers=_auth(alice)).json()["items"][0]
            assert evidence["text"] in page["text"] and evidence["page"] == page["page_number"]
        assert client.get(f"{record_url}/summary", headers=_auth(bob)).status_code == 404

    record_id = records[0]["id"]
    _upload(client, alice, record_id, "new.txt", b"SYNTHETIC. Source added after import.")
    assert client.get(f"/api/v1/records/{record_id}/summary", headers=_auth(alice)).status_code == 404
    assert client.post(url, headers=_auth(alice), content=payload).status_code == 409


def test_demo_zip_rejects_a_changed_source_without_creating_records(client, register_user):
    headers = _auth(register_user("changed-source@example.test"))
    buffer = io.BytesIO()
    with ZipFile(DEMO_ZIP) as source, ZipFile(buffer, "w") as output:
        for name in source.namelist():
            contents = source.read(name)
            if name.endswith("note_mar.txt"):
                contents += b"\nExtra text."
            output.writestr(name, contents)
    assert client.post("/api/v1/records/import-demo", headers=headers, content=buffer.getvalue()).status_code == 422
    assert client.get("/api/v1/records", headers=headers).json()["items"] == []

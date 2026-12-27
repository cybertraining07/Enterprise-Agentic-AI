import pytest

from fastapi.testclient import TestClient

from app.main import app
import app.api.procurement as procurement_api


client = TestClient(app)


class MockProcurementAgent:
    async def analyze(self, supplier_name, requirements, proposal_text):
        assert supplier_name
        assert requirements
        assert proposal_text

        return "## Executive Summary\nMock procurement assessment."


@pytest.fixture(autouse=True)
def mock_agent(monkeypatch):
    monkeypatch.setattr(
        procurement_api,
        "ProcurementAgent",
        MockProcurementAgent,
    )


def test_upload_txt_document():
    response = client.post(
        "/api/v1/procurement/analyze-document",
        data={
            "supplier_name": "Example Supplier",
            "requirements": "Reliable delivery and consistent quality",
        },
        files={
            "file": (
                "proposal.txt",
                b"We provide weekly deliveries to our customers.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["supplier_name"] == "Example Supplier"
    assert result["filename"] == "proposal.txt"
    assert result["file_type"] == "txt"
    assert result["analysis"].startswith("## Executive Summary")


def test_reject_unsupported_upload():
    response = client.post(
        "/api/v1/procurement/analyze-document",
        data={
            "supplier_name": "Example Supplier",
            "requirements": "Reliable delivery",
        },
        files={
            "file": (
                "proposal.exe",
                b"sample content",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 400


def test_reject_oversized_upload():
    response = client.post(
        "/api/v1/procurement/analyze-document",
        data={
            "supplier_name": "Example Supplier",
            "requirements": "Reliable delivery",
        },
        files={
            "file": (
                "proposal.txt",
                b"a" * (10 * 1024 * 1024 + 1),
                "text/plain",
            )
        },
    )

    assert response.status_code == 413


def test_reject_extracted_text_over_analysis_limit():
    response = client.post(
        "/api/v1/procurement/analyze-document",
        data={
            "supplier_name": "Example Supplier",
            "requirements": "Reliable delivery",
        },
        files={
            "file": (
                "proposal.txt",
                b"a" * 15001,
                "text/plain",
            )
        },
    )

    assert response.status_code == 413


def test_existing_json_procurement_endpoint_still_works():
    response = client.post(
        "/api/v1/procurement/analyze",
        json={
            "supplier_name": "Example Supplier",
            "requirements": "Reliable delivery",
            "proposal_text": "We provide weekly deliveries.",
        },
    )

    assert response.status_code == 200
    assert response.json()["supplier_name"] == "Example Supplier"
    assert "Mock procurement assessment" in response.json()["analysis"]

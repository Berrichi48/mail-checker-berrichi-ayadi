"""
Tests unitaires et fonctionnels pour l'application Mail Checker.
"""

from __future__ import annotations

import csv
import io
from unittest.mock import patch

import pytest

from app import app
from services.email_validator import (
    DomainCheckResult,
    check_domain_and_mx,
    is_disposable_domain,
    is_role_address,
    parse_bulk_emails,
    validate_syntax,
)


@pytest.fixture(autouse=True)
def clear_dns_cache():
    check_domain_and_mx.cache_clear()
    yield
    check_domain_and_mx.cache_clear()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _fake_dns(domain: str) -> DomainCheckResult:
    """Deterministic DNS mock for offline/sandbox unit testing."""
    domain = domain.lower()
    if domain in {"gmail.com", "outlook.com", "entreprise.fr"}:
        return DomainCheckResult(
            domain_exists=True,
            mx_valid=True,
            mx_records=[{"priority": 5, "exchange": f"mx1.{domain}"}],
            dns_reachable=True,
        )
    if domain in {"yopmail.com", "mailinator.com"}:
        return DomainCheckResult(
            domain_exists=True,
            mx_valid=True,
            mx_records=[{"priority": 10, "exchange": f"smtp.{domain}"}],
            dns_reachable=True,
        )
    if domain == "sans-mx.fr":
        return DomainCheckResult(
            domain_exists=True,
            mx_valid=False,
            mx_records=[],
            dns_reachable=True,
            dns_note="Le domaine existe mais ne possède aucun enregistrement MX.",
        )
    return DomainCheckResult(
        domain_exists=False,
        mx_valid=False,
        mx_records=[],
        dns_reachable=True,
        dns_note="Domaine inexistant (NXDOMAIN).",
    )


def test_home_and_health_routes(client):
    res_home = client.get("/")
    assert res_home.status_code == 200
    assert b"Mail Checker" in res_home.data
    assert b"Fatima BERRICHI" in res_home.data
    assert b"Salma AYADI" in res_home.data

    res_health = client.get("/health")
    assert res_health.status_code == 200
    assert res_health.get_json()["status"] == "ok"


def test_syntax_validation():
    assert validate_syntax("fatima.berrichi@gmail.com")[0] is True
    assert validate_syntax("salma+test@entreprise.fr")[0] is True
    assert validate_syntax("invalide")[0] is False
    assert validate_syntax("a@@b.com")[0] is False
    assert validate_syntax(".debut@gmail.com")[0] is False
    assert validate_syntax("double..point@gmail.com")[0] is False
    assert validate_syntax("user@domaine_invalide")[0] is False


def test_disposable_and_role_detection():
    assert is_disposable_domain("yopmail.com") is True
    assert is_disposable_domain("sub.mailinator.com") is True
    assert is_disposable_domain("gmail.com") is False

    assert is_role_address("contact") is True
    assert is_role_address("info") is True
    assert is_role_address("admin") is True
    assert is_role_address("support+vip") is True
    assert is_role_address("fatima.berrichi") is False


@patch("services.email_validator.check_domain_and_mx", side_effect=_fake_dns)
def test_api_verify_valid_invalid_disposable_role(mock_dns, client):
    # 1. Valid personal email -> green (100%)
    r1 = client.post("/api/verify", json={"email": "fatima.berrichi@gmail.com"})
    assert r1.status_code == 200
    d1 = r1.get_json()
    assert d1["syntax_valid"] is True
    assert d1["domain_exists"] is True
    assert d1["mx_valid"] is True
    assert d1["is_disposable"] is False
    assert d1["is_role_based"] is False
    assert d1["score"] == 100
    assert d1["status"] == "Valide"
    assert d1["color"] == "green"

    # 2. Invalid syntax -> red (0%)
    r2 = client.post("/api/verify", json={"email": "adresse@@invalide"})
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["syntax_valid"] is False
    assert d2["score"] == 0
    assert d2["status"] == "Invalide"
    assert d2["color"] == "red"

    # 3. Nonexistent domain -> red (25%)
    r3 = client.post("/api/verify", json={"email": "test@domaine-inexistant.xyz"})
    assert r3.status_code == 200
    d3 = r3.get_json()
    assert d3["syntax_valid"] is True
    assert d3["domain_exists"] is False
    assert d3["mx_valid"] is False
    assert d3["status"] == "Invalide"
    assert d3["color"] == "red"

    # 4. Disposable email -> orange / Risqué (50%)
    r4 = client.post("/api/verify", json={"email": "temp@yopmail.com"})
    assert r4.status_code == 200
    d4 = r4.get_json()
    assert d4["is_disposable"] is True
    assert d4["status"] == "Risqué"
    assert d4["color"] == "orange"

    # 5. Role-based email -> orange / Risqué (75%)
    r5 = client.post("/api/verify", json={"email": "contact@gmail.com"})
    assert r5.status_code == 200
    d5 = r5.get_json()
    assert d5["is_role_based"] is True
    assert d5["status"] == "Risqué"
    assert d5["color"] == "orange"


@patch("services.email_validator.check_domain_and_mx", side_effect=_fake_dns)
def test_api_verify_bulk_and_export_csv(mock_dns, client):
    raw_list = (
        "fatima.berrichi@gmail.com\n"
        "contact@gmail.com\n"
        "temp@mailinator.com\n"
        "invalide@@test"
    )
    res_bulk = client.post("/api/verify-bulk", json={"emails": raw_list})
    assert res_bulk.status_code == 200
    payload = res_bulk.get_json()
    assert payload["summary"]["total"] == 4
    assert payload["summary"]["valid"] == 1
    assert payload["summary"]["risky"] == 2
    assert payload["summary"]["invalid"] == 1
    assert payload["summary"]["disposable"] == 1
    assert payload["summary"]["role_based"] == 1

    # Export CSV endpoint
    res_csv = client.post("/api/export-csv", json={"results": payload["results"]})
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.content_type
    assert "attachment" in res_csv.headers.get("Content-Disposition", "")

    text = res_csv.data.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert len(rows) == 5  # Header + 4 rows
    assert rows[0][0] == "Email"
    assert rows[1][0] == "fatima.berrichi@gmail.com"
    assert rows[1][1] == "Valide"
    assert rows[3][0] == "temp@mailinator.com"
    assert rows[3][7] == "Oui"  # Email Jetable


def test_parse_bulk_emails_deduplicates():
    parsed = parse_bulk_emails("a@test.com, B@test.com;\na@test.com\n\nc@test.com")
    assert parsed == ["a@test.com", "B@test.com", "c@test.com"]

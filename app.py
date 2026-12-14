"""
Mail Checker - Application Web Flask
Projet réalisé par Fatima BERRICHI & Salma AYADI (2026/2027) - Module Python Avancé.
"""

from __future__ import annotations

import csv
import io
import os
from typing import Any

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request

from services.email_validator import (
    parse_bulk_emails,
    verify_bulk_emails,
    verify_email,
)

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32)
app.config["JSON_AS_ASCII"] = False

MAX_BULK_EMAILS = int(os.environ.get("MAX_BULK_EMAILS", "200"))


@app.route("/")
def index() -> str:
    """Render the main Mail Checker web interface."""
    return render_template("index.html")


@app.route("/health")
def health() -> Response:
    """Health check endpoint for cloud hosting platforms (Render, etc.)."""
    return jsonify({"status": "ok", "service": "mail-checker"})


@app.route("/api/verify", methods=["POST"])
def api_verify() -> tuple[Response, int] | Response:
    """Verify a single email address submitted as JSON."""
    payload = request.get_json(silent=True) or {}
    email = payload.get("email")

    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "Veuillez saisir une adresse email."}), 400

    result = verify_email(email)
    return jsonify(result.to_dict())


@app.route("/api/verify-bulk", methods=["POST"])
def api_verify_bulk() -> tuple[Response, int] | Response:
    """Verify a batch of email addresses submitted as text or list."""
    payload = request.get_json(silent=True) or {}
    raw_emails = payload.get("emails")

    if isinstance(raw_emails, list):
        emails = parse_bulk_emails("\n".join(str(x) for x in raw_emails))
    elif isinstance(raw_emails, str):
        emails = parse_bulk_emails(raw_emails)
    else:
        return jsonify({"error": "Veuillez fournir au moins une adresse email."}), 400

    if not emails:
        return jsonify({"error": "Aucune adresse email détectée."}), 400

    truncated = False
    if len(emails) > MAX_BULK_EMAILS:
        emails = emails[:MAX_BULK_EMAILS]
        truncated = True

    results = verify_bulk_emails(emails)
    serialized = [item.to_dict() for item in results]

    summary = {
        "total": len(serialized),
        "valid": sum(1 for r in serialized if r["status"] == "Valide"),
        "risky": sum(1 for r in serialized if r["status"] == "Risqué"),
        "invalid": sum(1 for r in serialized if r["status"] == "Invalide"),
        "disposable": sum(1 for r in serialized if r["is_disposable"]),
        "role_based": sum(1 for r in serialized if r["is_role_based"]),
        "truncated": truncated,
        "max_limit": MAX_BULK_EMAILS,
    }

    return jsonify({"results": serialized, "summary": summary})


@app.route("/api/export-csv", methods=["POST"])
def api_export_csv() -> tuple[Response, int] | Response:
    """Generate and return a downloadable CSV file from verification results."""
    payload = request.get_json(silent=True) or {}
    results: list[dict[str, Any]] = payload.get("results") or []

    if not isinstance(results, list) or not results:
        return jsonify({"error": "Aucun résultat à exporter."}), 400

    buffer = io.StringIO()
    # UTF-8 BOM so Excel opens French accents properly
    buffer.write("\ufeff")
    writer = csv.writer(buffer, lineterminator="\n")

    writer.writerow(
        [
            "Email",
            "Statut",
            "Score (%)",
            "Syntaxe Valide",
            "Domaine Existe",
            "MX Valide",
            "Serveurs MX",
            "Email Jetable",
            "Email de Rôle",
            "Détails",
        ]
    )

    for item in results:
        mx_list = item.get("mx_records") or []
        mx_str = "; ".join(
            f"{m.get('exchange', '')} (prio {m.get('priority', '')})"
            for m in mx_list
            if isinstance(m, dict)
        )
        reasons = item.get("reasons") or []
        reasons_str = " | ".join(str(r) for r in reasons)

        writer.writerow(
            [
                item.get("email", ""),
                item.get("status", ""),
                item.get("score", 0),
                "Oui" if item.get("syntax_valid") else "Non",
                "Oui" if item.get("domain_exists") else "Non",
                "Oui" if item.get("mx_valid") else "Non",
                mx_str or "Aucun",
                "Oui" if item.get("is_disposable") else "Non",
                "Oui" if item.get("is_role_based") else "Non",
                reasons_str,
            ]
        )

    csv_content = buffer.getvalue()
    return Response(
        csv_content,
        status=200,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=mail_checker_resultats.csv",
            "Cache-Control": "no-store",
        },
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

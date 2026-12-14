"""
Email validation service for Mail Checker.
Provides syntax, DNS domain existence, MX record, disposable domain,
role-based prefix checks, and quality scoring.
"""

from __future__ import annotations

import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from typing import Any

import dns.exception
import dns.resolver

# Strict RFC-compatible email regex (forbids leading/trailing/consecutive dots in local part)
EMAIL_LOCAL_REGEX = re.compile(
    r"^(?!\.)(?!.*\.\.)[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+(?<!\.)$"
)
EMAIL_DOMAIN_REGEX = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$"
)

# Common disposable / temporary email domains
DISPOSABLE_DOMAINS: frozenset[str] = frozenset(
    {
        "10minutemail.com",
        "10minutemail.net",
        "10minutemail.org",
        "20minutemail.com",
        "anonymbox.com",
        "binkmail.com",
        "bobmail.info",
        "burnermail.io",
        "byom.de",
        "crazymailing.com",
        "discard.email",
        "discardmail.com",
        "discardmail.de",
        "disposableaddress.com",
        "disposableemailaddresses.com",
        "disposableinbox.com",
        "dispostable.com",
        "dropmail.me",
        "emailfake.com",
        "emailondeck.com",
        "fakeinbox.com",
        "fakemailgenerator.com",
        "filzmail.com",
        "generator.email",
        "getairmail.com",
        "getnada.com",
        "grr.la",
        "guerrillamail.biz",
        "guerrillamail.com",
        "guerrillamail.de",
        "guerrillamail.info",
        "guerrillamail.net",
        "guerrillamail.org",
        "guerrillamailblock.com",
        "harakirimail.com",
        "incognitomail.org",
        "inboxalias.com",
        "instant-mail.de",
        "jetable.com",
        "jetable.fr.nf",
        "jetable.net",
        "jetable.org",
        "kasmail.com",
        "koszmail.pl",
        "kurzepost.de",
        "mailcatch.com",
        "maildrop.cc",
        "mailforspam.com",
        "mailinator.com",
        "mailinator.net",
        "mailinator.org",
        "mailinator2.com",
        "mailnesia.com",
        "mailnull.com",
        "mailshell.com",
        "mailsiphon.com",
        "mailtemp.info",
        "mintemail.com",
        "moakt.com",
        "mohmal.com",
        "mytemp.email",
        "nada.email",
        "nada.ltd",
        "no-spam.ws",
        "nospam.ze.tc",
        "nowmymail.com",
        "owlpic.com",
        "pokemail.net",
        "proxymail.eu",
        "rcpt.at",
        "sharklasers.com",
        "spam4.me",
        "spambog.com",
        "spambog.de",
        "spambog.ru",
        "spambox.us",
        "spamex.com",
        "spamfree24.org",
        "spamgourmet.com",
        "spamhole.com",
        "spamify.com",
        "spammotel.com",
        "temp-mail.io",
        "temp-mail.org",
        "tempail.com",
        "tempalias.com",
        "tempe-mail.com",
        "tempemail.biz",
        "tempemail.com",
        "tempemail.net",
        "tempinbox.co.uk",
        "tempinbox.com",
        "tempmail.com",
        "tempmail.de",
        "tempmail.eu",
        "tempmail.net",
        "tempmail.org",
        "tempmailo.com",
        "throwawayemailaddress.com",
        "throwawaymail.com",
        "tmpmail.net",
        "tmpmail.org",
        "trash-mail.at",
        "trash-mail.com",
        "trash-mail.de",
        "trashmail.at",
        "trashmail.com",
        "trashmail.de",
        "trashmail.me",
        "trashmail.net",
        "trashmail.org",
        "wegwerfmail.de",
        "wegwerfmail.net",
        "wegwerfmail.org",
        "yopmail.com",
        "yopmail.fr",
        "yopmail.net",
        "zehnminuten.de",
    }
)

# Role-based email local prefixes
ROLE_PREFIXES: frozenset[str] = frozenset(
    {
        "abuse",
        "accueil",
        "admin",
        "administrateur",
        "administration",
        "administrator",
        "aide",
        "alert",
        "alerts",
        "billing",
        "bonjour",
        "bureau",
        "careers",
        "commandes",
        "commercial",
        "comptabilite",
        "contact",
        "contacts",
        "direction",
        "devops",
        "equipe",
        "facturation",
        "feedback",
        "hello",
        "help",
        "helpdesk",
        "hostmaster",
        "hr",
        "info",
        "infos",
        "information",
        "jobs",
        "legal",
        "mailer-daemon",
        "marketing",
        "media",
        "ne-pas-repondre",
        "newsletter",
        "no-reply",
        "noreply",
        "notifications",
        "office",
        "orders",
        "postmaster",
        "press",
        "presse",
        "privacy",
        "recrutement",
        "rh",
        "root",
        "sales",
        "sav",
        "securite",
        "security",
        "service",
        "service-client",
        "services",
        "support",
        "sysadmin",
        "team",
        "tech",
        "vente",
        "ventes",
        "webmaster",
    }
)

# Common domain typos for helpful suggestions
DOMAIN_TYPO_SUGGESTIONS: dict[str, str] = {
    "gamil.com": "gmail.com",
    "gmial.com": "gmail.com",
    "gmai.com": "gmail.com",
    "gmail.con": "gmail.com",
    "gmail.fr": "gmail.com",
    "hotmal.com": "hotmail.com",
    "hotmial.com": "hotmail.com",
    "hotmail.con": "hotmail.com",
    "outlok.com": "outlook.com",
    "outloo.com": "outlook.com",
    "outlook.con": "outlook.com",
    "yaho.com": "yahoo.com",
    "yahooo.com": "yahoo.com",
    "yahho.com": "yahoo.com",
    "yhoo.com": "yahoo.com",
}


@dataclass
class DomainCheckResult:
    """Result of DNS domain and MX lookup."""

    domain_exists: bool
    mx_valid: bool
    mx_records: list[dict[str, Any]] = field(default_factory=list)
    dns_reachable: bool = True
    dns_note: str = ""


@dataclass
class EmailCheckResult:
    """Complete verification report for a single email address."""

    email: str
    normalized_email: str
    local_part: str
    domain: str
    syntax_valid: bool
    domain_exists: bool
    mx_valid: bool
    mx_records: list[dict[str, Any]]
    is_disposable: bool
    is_role_based: bool
    dns_reachable: bool
    score: int
    status: str  # "Valide" | "Risqué" | "Invalide"
    color: str   # "green" | "orange" | "red"
    reasons: list[str]
    suggestion: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_syntax(email: str) -> tuple[bool, str, str, str]:
    """
    Validate email syntax and return (is_valid, local_part, domain, reason).
    """
    if not email or len(email) > 254:
        return False, "", "", "Adresse vide ou dépassant 254 caractères."

    if email.count("@") != 1:
        return False, "", "", "L'adresse doit contenir exactement un symbole '@'."

    local_part, domain = email.split("@", 1)
    domain_lower = domain.lower()

    if not local_part or len(local_part) > 64:
        return False, local_part, domain_lower, "Partie locale absente ou > 64 caractères."

    if not EMAIL_LOCAL_REGEX.match(local_part):
        return False, local_part, domain_lower, "Caractères ou points invalides dans la partie locale."

    if not domain_lower or len(domain_lower) > 253 or not EMAIL_DOMAIN_REGEX.match(domain_lower):
        return False, local_part, domain_lower, "Nom de domaine syntaxiquement invalide."

    return True, local_part, domain_lower, "Syntaxe conforme au format email."


def is_disposable_domain(domain: str) -> bool:
    """Check if domain or any of its parent domains is a known disposable provider."""
    domain = domain.lower().strip(".")
    if domain in DISPOSABLE_DOMAINS:
        return True
    parts = domain.split(".")
    for idx in range(1, len(parts) - 1):
        parent = ".".join(parts[idx:])
        if parent in DISPOSABLE_DOMAINS:
            return True
    return False


def is_role_address(local_part: str) -> bool:
    """Check if local part corresponds to a generic role-based address."""
    base_local = local_part.lower().split("+", 1)[0].strip()
    return base_local in ROLE_PREFIXES


def _build_resolver() -> dns.resolver.Resolver:
    timeout = float(os.environ.get("DNS_TIMEOUT", "3.0"))
    resolver = dns.resolver.Resolver()
    resolver.timeout = timeout
    resolver.lifetime = timeout + 1.0
    return resolver


@lru_cache(maxsize=512)
def check_domain_and_mx(domain: str) -> DomainCheckResult:
    """
    Query DNS records for domain existence and MX mail exchange servers.
    Results are cached in-memory to accelerate bulk checks.
    """
    resolver = _build_resolver()
    mx_records: list[dict[str, Any]] = []
    mx_valid = False
    domain_exists = False
    dns_reachable = True
    dns_note = ""

    # 1. Check MX records first
    try:
        answers = resolver.resolve(domain, "MX")
        parsed_mx = []
        for rdata in answers:
            exchange = str(rdata.exchange).rstrip(".")
            if exchange:
                parsed_mx.append(
                    {"priority": int(rdata.preference), "exchange": exchange}
                )
        parsed_mx.sort(key=lambda item: item["priority"])
        if parsed_mx:
            mx_records = parsed_mx
            mx_valid = True
            domain_exists = True
    except dns.resolver.NXDOMAIN:
        return DomainCheckResult(
            domain_exists=False,
            mx_valid=False,
            mx_records=[],
            dns_reachable=True,
            dns_note="Domaine inexistant (NXDOMAIN).",
        )
    except dns.resolver.NoAnswer:
        mx_valid = False
    except (dns.resolver.NoNameservers, dns.exception.Timeout) as exc:
        dns_reachable = False
        dns_note = f"Résolution DNS indisponible ou expirée ({type(exc).__name__})."
    except dns.exception.DNSException as exc:
        dns_reachable = False
        dns_note = f"Erreur DNS ({type(exc).__name__})."

    # 2. If MX didn't already prove domain existence, probe A / AAAA / NS
    if not domain_exists and dns_reachable:
        for record_type in ("A", "AAAA", "NS"):
            try:
                ans = resolver.resolve(domain, record_type)
                if len(ans) > 0:
                    domain_exists = True
                    break
            except dns.resolver.NXDOMAIN:
                return DomainCheckResult(
                    domain_exists=False,
                    mx_valid=False,
                    mx_records=[],
                    dns_reachable=True,
                    dns_note="Domaine inexistant (NXDOMAIN).",
                )
            except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
                continue
            except dns.exception.Timeout:
                dns_reachable = False
                dns_note = "Délai de résolution DNS dépassé."
                break
            except dns.exception.DNSException:
                continue

    if not domain_exists and dns_reachable and not dns_note:
        dns_note = "Aucun enregistrement DNS (A/AAAA/NS/MX) trouvé pour ce domaine."
    elif domain_exists and not mx_valid and not dns_note:
        dns_note = "Le domaine existe mais ne possède aucun enregistrement MX."

    return DomainCheckResult(
        domain_exists=domain_exists,
        mx_valid=mx_valid,
        mx_records=mx_records,
        dns_reachable=dns_reachable,
        dns_note=dns_note,
    )


def compute_quality_score(
    syntax_valid: bool,
    domain_exists: bool,
    mx_valid: bool,
    is_disposable: bool,
    is_role_based: bool,
    dns_reachable: bool = True,
) -> tuple[int, str, str]:
    """
    Calculate email quality score (0-100), status label, and color code.
    Thresholds: >= 80 -> Valide (green), 40-79 -> Risqué (orange), < 40 -> Invalide (red).
    """
    if not syntax_valid:
        return 0, "Invalide", "red"

    if not dns_reachable:
        # Network/DNS unavailable: score reflects syntax + local heuristics only
        score = 45 if not is_disposable else 15
        if is_role_based:
            score = max(10, score - 15)
    else:
        score = 25  # Valid syntax
        if domain_exists:
            score += 25
            if not is_disposable:
                score += 15
        if mx_valid:
            score += 35
        if is_disposable:
            score -= 35

        if is_role_based:
            score -= 25

        if domain_exists and not mx_valid:
            score -= 15

    score = max(0, min(100, score))

    if score >= 80:
        return score, "Valide", "green"
    if score >= 40:
        return score, "Risqué", "orange"
    return score, "Invalide", "red"


def verify_email(raw_email: str) -> EmailCheckResult:
    """Perform full verification pipeline on a single email address."""
    cleaned = (raw_email or "").strip()
    syntax_valid, local_part, domain, syntax_reason = validate_syntax(cleaned)
    reasons: list[str] = [syntax_reason]

    if not syntax_valid:
        score, status, color = compute_quality_score(
            syntax_valid=False,
            domain_exists=False,
            mx_valid=False,
            is_disposable=False,
            is_role_based=False,
        )
        return EmailCheckResult(
            email=cleaned,
            normalized_email=cleaned.lower(),
            local_part=local_part,
            domain=domain,
            syntax_valid=False,
            domain_exists=False,
            mx_valid=False,
            mx_records=[],
            is_disposable=False,
            is_role_based=False,
            dns_reachable=True,
            score=score,
            status=status,
            color=color,
            reasons=reasons,
            suggestion=None,
        )

    normalized = f"{local_part}@{domain}"
    disposable = is_disposable_domain(domain)
    role_based = is_role_address(local_part)
    dns_result = check_domain_and_mx(domain)

    if not dns_result.dns_reachable:
        reasons.append(dns_result.dns_note)
    else:
        if dns_result.domain_exists:
            reasons.append(f"Domaine '{domain}' actif.")
        else:
            reasons.append(dns_result.dns_note or f"Domaine '{domain}' introuvable.")

        if dns_result.mx_valid:
            top_mx = dns_result.mx_records[0]["exchange"]
            reasons.append(
                f"{len(dns_result.mx_records)} serveur(s) MX détecté(s) (principal : {top_mx})."
            )
        elif dns_result.domain_exists:
            reasons.append("Aucun enregistrement MX : réception d'emails non garantie.")

    if disposable:
        reasons.append("Fournisseur d'email jetable / temporaire détecté.")
    if role_based:
        reasons.append("Adresse générique de rôle détectée (ex: info@, contact@, admin@).")

    typo_target = DOMAIN_TYPO_SUGGESTIONS.get(domain)
    suggestion = f"{local_part}@{typo_target}" if typo_target else None
    if suggestion:
        reasons.append(f"Faute de frappe possible : vouliez-vous dire {suggestion} ?")

    score, status, color = compute_quality_score(
        syntax_valid=True,
        domain_exists=dns_result.domain_exists,
        mx_valid=dns_result.mx_valid,
        is_disposable=disposable,
        is_role_based=role_based,
        dns_reachable=dns_result.dns_reachable,
    )

    return EmailCheckResult(
        email=cleaned,
        normalized_email=normalized,
        local_part=local_part,
        domain=domain,
        syntax_valid=True,
        domain_exists=dns_result.domain_exists,
        mx_valid=dns_result.mx_valid,
        mx_records=dns_result.mx_records,
        is_disposable=disposable,
        is_role_based=role_based,
        dns_reachable=dns_result.dns_reachable,
        score=score,
        status=status,
        color=color,
        reasons=reasons,
        suggestion=suggestion,
    )


def parse_bulk_emails(raw_text: str) -> list[str]:
    """Split raw bulk input by newlines, commas, or semicolons and deduplicate preserving order."""
    tokens = re.split(r"[\r\n,;]+", raw_text or "")
    seen: set[str] = set()
    emails: list[str] = []
    for token in tokens:
        item = token.strip()
        if not item:
            continue
        key = item.lower()
        if key not in seen:
            seen.add(key)
            emails.append(item)
    return emails


def verify_bulk_emails(emails: list[str], max_workers: int = 10) -> list[EmailCheckResult]:
    """Verify a list of emails concurrently while preserving input order."""
    if not emails:
        return []
    workers = min(max_workers, max(1, len(emails)))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(verify_email, emails))

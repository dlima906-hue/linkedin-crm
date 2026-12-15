"""Parse a LinkedIn CSV export into normalized lead rows.

LinkedIn exports vary by source (connections, Sales Navigator leads, saved leads) and by locale, so
column matching is case-insensitive over a set of candidate names, never positional.
"""

import csv
import io
from typing import Any

NAME_COLUMNS = ("full name", "name", "nome completo", "nome")
FIRST_NAME_COLUMNS = ("first name", "nome", "primer nombre")
LAST_NAME_COLUMNS = ("last name", "last name ", "sobrenome", "apellido")
EMAIL_COLUMNS = ("email address", "email", "e-mail", "correo electronico")
TITLE_COLUMNS = ("position", "title", "job title", "cargo", "headline", "ocupacao")
COMPANY_COLUMNS = ("company", "company name", "current company", "empresa")
URL_COLUMNS = ("profile url", "url", "linkedin url", "profile-url", "perfil")
LOCATION_COLUMNS = ("location", "localizacao", "ubicacion")


def _match(row: dict[str, Any], candidates: tuple[str, ...]) -> str | None:
    for column, value in row.items():
        if column is None or value is None:
            continue
        normalized = column.strip().lower().lstrip("\ufeff")
        if normalized in candidates:
            text = str(value).strip()
            return text or None
    return None


def _email_from_any_column(row: dict[str, Any]) -> str | None:
    for column, value in row.items():
        if value and "@" in str(value) and " " not in str(value).strip():
            candidate = str(value).strip()
            if candidate.count("@") == 1 and "." in candidate.split("@")[1]:
                return candidate
    return None


def normalize_row(row: dict[str, Any]) -> dict[str, Any] | None:
    first = _match(row, FIRST_NAME_COLUMNS)
    last = _match(row, LAST_NAME_COLUMNS)
    name = (
        _match(row, NAME_COLUMNS)
        or " ".join(part for part in (first, last) if part)
        or None
    )
    email = _match(row, EMAIL_COLUMNS) or _email_from_any_column(row)
    linkedin_url = _match(row, URL_COLUMNS)
    if linkedin_url and "linkedin.com" not in linkedin_url.lower():
        linkedin_url = None
    if not name and not email and not linkedin_url:
        return None
    return {
        "name": name
        or (email.split("@")[0].replace(".", " ").title() if email else "Sem nome"),
        "title": _match(row, TITLE_COLUMNS),
        "company": _match(row, COMPANY_COLUMNS),
        "email": email,
        "linkedin_url": linkedin_url,
        "location": _match(row, LOCATION_COLUMNS),
        "raw": {key.strip(): value for key, value in row.items() if key and value},
    }


def parse_linkedin_csv(text: str) -> list[dict[str, Any]]:
    """Return one normalized row per CSV line with at least a name, an email or a profile URL."""
    sample = text.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(sample))
    if reader.fieldnames is None:
        return []
    rows: list[dict[str, Any]] = []
    for row in reader:
        normalized = normalize_row(row)
        if normalized is not None:
            rows.append(normalized)
    return rows

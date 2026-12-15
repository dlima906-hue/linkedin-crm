"""Unit tests for the LinkedIn CSV import parser."""

from api.importing import parse_linkedin_csv

SALES_NAVIGATOR_CSV = """First Name,Last Name,URL,Email Address,Company,Position,Location
Ana,Maria,https://www.linkedin.com/in/ana-maria,ana@exemplo.com,Acme,CTO,São Paulo
Bruno,Souza,https://www.linkedin.com/in/bruno-souza,,Beta,Dev Manager,Rio de Janeiro
"""

CONNECTIONS_CSV = """Name,URL,Email Address,Company,Position
Carla Dias,https://www.linkedin.com/in/carla-dias,carla@gama.com,Gama,Gerente
"""

DUPLICATE_EMAIL_ROWS = """First Name,Email Address
Ana,ana@exemplo.com
Ana,ana@exemplo.com
"""

JUNK_CSV = """Foo,Bar
um,dois
"""


def test_sales_navigator_export() -> None:
    rows = parse_linkedin_csv(SALES_NAVIGATOR_CSV)
    assert len(rows) == 2
    first = rows[0]
    assert first["name"] == "Ana Maria"
    assert first["email"] == "ana@exemplo.com"
    assert first["company"] == "Acme"
    assert first["title"] == "CTO"
    assert first["location"] == "São Paulo"
    assert first["linkedin_url"] == "https://www.linkedin.com/in/ana-maria"


def test_connections_export_uses_full_name_column() -> None:
    rows = parse_linkedin_csv(CONNECTIONS_CSV)
    assert len(rows) == 1
    assert rows[0]["name"] == "Carla Dias"
    assert rows[0]["email"] == "carla@gama.com"


def test_name_is_derived_from_email_when_missing() -> None:
    rows = parse_linkedin_csv("Email Address\nrita.silva@exemplo.com\n")
    assert len(rows) == 1
    assert rows[0]["name"] == "Rita Silva"


def test_rows_without_name_email_or_url_are_dropped() -> None:
    assert parse_linkedin_csv(JUNK_CSV) == []


def test_email_with_at_but_not_an_address_is_ignored() -> None:
    rows = parse_linkedin_csv("First Name,Note\nAna,'veja @equipe no canal'\n")
    assert rows[0]["email"] is None


def test_non_linkedin_url_is_not_taken_as_profile() -> None:
    rows = parse_linkedin_csv(
        "First Name,URL,Email Address\nAna,https://exemplo.com/ana,ana@exemplo.com\n"
    )
    assert rows[0]["linkedin_url"] is None


def test_duplicate_rows_are_returned_and_deduped_by_the_database() -> None:
    rows = parse_linkedin_csv(DUPLICATE_EMAIL_ROWS)
    assert len(rows) == 2
    assert rows[0]["email"] == rows[1]["email"]


def test_empty_input() -> None:
    assert parse_linkedin_csv("") == []

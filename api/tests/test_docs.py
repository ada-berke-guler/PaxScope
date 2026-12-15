"""The data dictionary must describe every table, view and column that exists."""

import re

from sqlalchemy import text

from etl.settings import REPO_ROOT


def test_data_dictionary_is_complete(db):
    documented = {}
    content = (REPO_ROOT / "docs/data_dictionary.md").read_text(encoding="utf-8")
    for section in re.split(r"^### ", content, flags=re.M)[1:]:
        name = re.match(r"`([\w.]+)`", section).group(1)
        cells = re.findall(r"^\| (`.*?) \|", section, flags=re.M)
        documented[name] = {column for cell in cells for column in re.findall(r"`(\w+)`", cell)}

    existing = {}
    for schema, table, column in db.execute(
        text(
            "SELECT table_schema, table_name, column_name FROM information_schema.columns "
            "WHERE table_schema IN ('public', 'bi') AND table_name <> 'alembic_version'"
        )
    ):
        name = table if schema == "public" else f"{schema}.{table}"
        existing.setdefault(name, set()).add(column)

    assert documented == existing

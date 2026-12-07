"""frontend/src/types/accounts.ts must list the same roles and activity actions as the backend."""

import re
from enum import StrEnum
from pathlib import Path

import pytest

from app.domain.enums import ActivityAction, UserRole

ACCOUNTS_TS = Path(__file__).parents[3] / "frontend" / "src" / "types" / "accounts.ts"


def union_values(source: str, type_name: str) -> set[str]:
    """String literals of `export type <type_name> = "a" | "b" ...;`."""
    found = re.search(rf"export type {type_name} =(.*?);", source, re.DOTALL)
    assert found, f"{type_name} not found in accounts.ts"
    return set(re.findall(r'"([a-z_]+)"', found.group(1)))


@pytest.mark.parametrize(
    ("type_name", "enum_cls"), [("UserRole", UserRole), ("ActivityAction", ActivityAction)]
)
def test_typescript_unions_match_enums(type_name: str, enum_cls: type[StrEnum]) -> None:
    source = ACCOUNTS_TS.read_text(encoding="utf-8")
    assert union_values(source, type_name) == {member.value for member in enum_cls}

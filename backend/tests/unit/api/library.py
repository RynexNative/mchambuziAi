"""Thesis-library helpers shared by API tests: every library document needs a category."""

from fastapi.testclient import TestClient

DEFAULT_CATEGORY = "Elimu"


def category_id(client: TestClient, headers: dict[str, str], name: str = DEFAULT_CATEGORY) -> str:
    """The id of the institution's category `name`, created on first use."""
    existing = client.get("/repository/categories", headers=headers)
    assert existing.status_code == 200, existing.text
    for category in existing.json():
        if category["name"] == name:
            return str(category["id"])
    created = client.post("/repository/categories", json={"name": name}, headers=headers)
    assert created.status_code == 201, created.text
    return str(created.json()["id"])

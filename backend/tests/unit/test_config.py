import pytest
from pydantic import ValidationError

from app.core.config import Settings
from tests.conftest import BASE_SETTINGS, build_settings


def test_builds_from_valid_values(settings: Settings) -> None:
    assert settings.embedding_model == "test-embedding-model"
    assert settings.shingle_size == 5


@pytest.mark.parametrize("field", ["embedding_model", "llm_model", "exact_jaccard_threshold"])
def test_model_names_and_thresholds_have_no_code_defaults(
    field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(field.upper(), raising=False)
    values = {k: v for k, v in BASE_SETTINGS.items() if k != field}
    with pytest.raises(ValidationError, match=field):
        Settings(_env_file=None, **values)


@pytest.mark.parametrize("value", [-0.1, 1.5])
def test_thresholds_must_be_probabilities(value: float) -> None:
    with pytest.raises(ValidationError):
        build_settings(semantic_candidate_threshold=value)


def test_unknown_llm_provider_is_rejected() -> None:
    with pytest.raises(ValidationError):
        build_settings(llm_provider="openai")


def test_cors_origins_parse_from_json_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:3000"]')
    assert build_settings().cors_origins == ["http://localhost:3000"]


def test_secrets_are_masked_in_repr() -> None:
    settings = build_settings(anthropic_api_key="sk-very-secret")
    assert "sk-very-secret" not in repr(settings)

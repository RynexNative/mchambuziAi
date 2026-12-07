import json

import httpx2 as httpx
import pytest
from pydantic import SecretStr

from app.domain.enums import Language, MatchType
from app.llm import get_llm
from app.llm.base import LLMError, ask_json, json_schema
from app.llm.ollama import OllamaLLM
from app.llm.verify import CUT_MARK, MAX_PASSAGE_CHARS, Verification, clip, verify_match
from tests.unit.fakes import FakeLLM

GOOD = {"explanation": "Both report the same finding.", "verdict": "plagiarism", "confidence": 0.9}
SW = "Walimu wa shule za vijijini waliripoti uhaba mkubwa wa vifaa vya kufundishia."
EN = "Teachers in rural schools reported a severe shortage of teaching materials."


def verify(llm):
    return verify_match(
        llm,
        SW,
        EN,
        match_type=MatchType.TRANSLATION,
        similarity=0.91,
        suspect_language=Language.SW,
        source_language=Language.EN,
        explanation_language="sw",
    )


def test_valid_answer_is_parsed() -> None:
    llm = FakeLLM(lambda _s, _u: GOOD)
    result = verify(llm)
    assert result == Verification(**GOOD)
    [(system, user)] = llm.calls
    assert "human reviewer" in system
    assert SW in user
    assert EN in user
    assert "translation" in user
    assert "0.91" in user
    assert "Kiswahili" in user  # explanation language and the suspect's language


def test_invalid_output_is_retried_once_then_given_up() -> None:
    answers = iter(["not json", json.dumps(GOOD)])
    llm = FakeLLM(lambda _s, _u: next(answers))
    assert verify(llm) == Verification(**GOOD)
    assert len(llm.calls) == 2

    always_bad = FakeLLM(lambda _s, _u: {**GOOD, "verdict": "guilty"})
    assert verify(always_bad) is None
    assert len(always_bad.calls) == 2


def test_code_fences_are_tolerated() -> None:
    llm = FakeLLM(lambda _s, _u: f"```json\n{json.dumps(GOOD)}\n```")
    assert verify(llm) == Verification(**GOOD)


def test_provider_failure_propagates() -> None:
    with pytest.raises(LLMError):
        verify(FakeLLM(fail=True))


def test_schema_is_closed_and_complete() -> None:
    schema = json_schema(Verification)
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["explanation", "verdict", "confidence"]
    assert ask_json  # the shared entry point used by every LLM task


def test_long_passages_are_clipped_at_a_word() -> None:
    text = "neno " * 1000
    clipped = clip(text)
    assert clipped.endswith(CUT_MARK)
    assert len(clipped) <= MAX_PASSAGE_CHARS + len(CUT_MARK)
    assert clip(SW) == SW


def test_ollama_request_and_errors() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": json.dumps(GOOD)}})

    client = httpx.Client(base_url="http://ollama", transport=httpx.MockTransport(handler))
    llm = OllamaLLM("qwen-test", "http://ollama", client=client)
    assert verify(llm) == Verification(**GOOD)
    assert seen["model"] == "qwen-test"
    assert seen["stream"] is False
    assert seen["format"]["required"] == ["explanation", "verdict", "confidence"]
    assert [m["role"] for m in seen["messages"]] == ["system", "user"]

    down = httpx.Client(
        base_url="http://ollama",
        transport=httpx.MockTransport(lambda _r: httpx.Response(404, json={"error": "no model"})),
    )
    with pytest.raises(LLMError):
        verify(OllamaLLM("missing", "http://ollama", client=down))


def test_factory_follows_settings(settings) -> None:
    ollama = get_llm(settings.model_copy(update={"llm_provider": "ollama"}))
    assert (ollama.provider, ollama.model) == ("ollama", settings.llm_model)
    claude = get_llm(
        settings.model_copy(
            update={"llm_provider": "anthropic", "anthropic_api_key": SecretStr("sk-test")}
        ),
        model="claude-sonnet-5-5",
    )
    assert (claude.provider, claude.model) == ("anthropic", "claude-sonnet-5-5")

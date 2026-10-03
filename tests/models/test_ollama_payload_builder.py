# tests/models/test_ollama_payload_builder.py

from __future__ import annotations

from forgecode.models.backends.ollama.payload_builder import (
    OllamaPayloadBuilder,
)
from forgecode.models.core.base import CompletionRequest, LLMConfig


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------


def _make_request(
    messages=None,
    system_prompt=None,
    tools=None,
    tool_choice=None,
    **cfg_kwargs,
):
    """Helper pour construire une CompletionRequest."""
    cfg = LLMConfig(model_name="m", **cfg_kwargs)
    return CompletionRequest(
        config=cfg,
        messages=messages or [{"role": "user", "content": "hi"}],
        system_prompt=system_prompt,
        tools=tools,
        tool_choice=tool_choice,
    )


# ---------------------------------------------------------------------------
# EXISTANT (inchangé)
# ---------------------------------------------------------------------------


def test_payload_builder_chat():
    cfg = LLMConfig(model_name="m")
    req = CompletionRequest(
        config=cfg,
        messages=[{"role": "user", "content": "hi"}],
    )
    b = OllamaPayloadBuilder()

    p = b.build_chat_payload(req)
    assert p["model"] == "m"
    assert p["messages"][0]["role"] == "user"


# ---------------------------------------------------------------------------
# STRUCTURE DE BASE
# ---------------------------------------------------------------------------


def test_payload_has_required_keys():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())

    assert "model" in p
    assert "messages" in p
    assert "stream" in p
    assert "options" in p


def test_stream_default_false():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())
    assert p["stream"] is False


def test_stream_true():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request(), stream=True)
    assert p["stream"] is True


# ---------------------------------------------------------------------------
# MESSAGES
# ---------------------------------------------------------------------------


def test_messages_content_preserved():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(messages=[{"role": "user", "content": "hello"}])
    )
    assert p["messages"][0]["content"] == "hello"


def test_messages_default_role():
    """Si pas de role, on met 'user'."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(messages=[{"content": "hi"}])
    )
    assert p["messages"][0]["role"] == "user"


def test_messages_default_content():
    """Si pas de content, on met ''."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(messages=[{"role": "user"}])
    )
    assert p["messages"][0]["content"] == ""


def test_messages_multiple():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(
            messages=[
                {"role": "user", "content": "q1"},
                {"role": "assistant", "content": "a1"},
                {"role": "user", "content": "q2"},
            ]
        )
    )
    assert len(p["messages"]) == 3


# ---------------------------------------------------------------------------
# SYSTEM PROMPT
# ---------------------------------------------------------------------------


def test_system_prompt_prepended():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(
            system_prompt="you are helpful",
            messages=[{"role": "user", "content": "hi"}],
        )
    )

    assert p["messages"][0]["role"] == "system"
    assert p["messages"][0]["content"] == "you are helpful"
    assert p["messages"][1]["role"] == "user"


def test_no_system_prompt():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(
            system_prompt=None,
            messages=[{"role": "user", "content": "hi"}],
        )
    )
    assert p["messages"][0]["role"] == "user"


# ---------------------------------------------------------------------------
# OPTIONS
# ---------------------------------------------------------------------------


def test_options_contain_temperature():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())
    assert "temperature" in p["options"]


def test_options_contain_num_predict():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())
    assert "num_predict" in p["options"]


def test_options_contain_top_p():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())
    assert "top_p" in p["options"]


# ---------------------------------------------------------------------------
# STOP TOKENS
# ---------------------------------------------------------------------------


def test_default_stop_tokens_added():
    """Si pas de stop configurés, les SPECIAL_STOP_TOKENS sont ajoutés."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())

    stop = p["options"]["stop"]
    assert "<|im_end|>" in stop
    assert "<|eot_id|>" in stop
    assert "<|endoftext|>" in stop


def test_custom_stop_list_with_specials():
    """Un stop configuré en liste est conservé + on ajoute les speciaux."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request(stop=["STOP"]))

    stop = p["options"]["stop"]
    assert "STOP" in stop
    assert "<|im_end|>" in stop

def test_custom_stop_empty_list():
    """Une liste vide → seuls les specials sont présents."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request(stop=[]))

    stop = p["options"]["stop"]
    assert "<|im_end|>" in stop
    assert len(stop) == 3  # les 3 SPECIAL_STOP_TOKENS

def test_custom_stop_list():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(stop=["A", "B"])
    )

    stop = p["options"]["stop"]
    assert "A" in stop
    assert "B" in stop


def test_no_duplicate_stop_tokens():
    """Si un SPECIAL_STOP_TOKEN est déjà dans stop, il n'est pas dupliqué."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(stop=["<|im_end|>"])
    )

    stop = p["options"]["stop"]
    assert stop.count("<|im_end|>") == 1


# ---------------------------------------------------------------------------
# JSON MODE
# ---------------------------------------------------------------------------


def test_no_format_by_default():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())
    assert "format" not in p


def test_json_format_when_requested():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(response_format="json")
    )
    assert p.get("format") == "json"


def test_other_format_ignored():
    """Seul 'json' active le format."""
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(response_format="text")
    )
    assert "format" not in p


# ---------------------------------------------------------------------------
# TOOLS
# ---------------------------------------------------------------------------


def test_no_tools_by_default():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(_make_request())
    assert "tools" not in p
    assert "tool_choice" not in p


def test_tool_choice_only_when_set():
    b = OllamaPayloadBuilder()
    p = b.build_chat_payload(
        _make_request(tool_choice="auto")
    )
    assert p.get("tool_choice") == "auto"


# ---------------------------------------------------------------------------
# EMBEDDINGS
# ---------------------------------------------------------------------------


def test_embedding_payload_structure():
    b = OllamaPayloadBuilder()
    req = _make_request()
    p = b.build_embedding_payload(req, "some text")

    assert p["model"] == "m"
    assert p["prompt"] == "some text"


def test_embedding_payload_uses_config_model():
    cfg = LLMConfig(model_name="custom-model")
    req = CompletionRequest(
        config=cfg,
        messages=[{"role": "user", "content": "hi"}],
    )
    b = OllamaPayloadBuilder()
    p = b.build_embedding_payload(req, "text")

    assert p["model"] == "custom-model"

"""Tests for the Story Brain orchestration + stub provider."""

import pytest

from toonforge.llm import StubProvider, choose_provider
from toonforge.story_brain import generate_storyboard
from toonforge.validate import is_renderable


def test_stub_generates_valid_storyboard():
    sb, warnings = generate_storyboard(
        "a shy robot and a loud cat run a noodle shop",
        provider=StubProvider(),
        n_shots=8,
    )
    assert len(sb.shots) == 8
    assert len(sb.characters) == 2
    assert is_renderable(sb)
    # every dialogue line references a real character
    ids = {c.id for c in sb.characters}
    assert all(ln.who in ids for s in sb.shots for ln in s.dialogue)


def test_stub_image_prompts_include_style():
    sb, _ = generate_storyboard(
        "a dragon bakes bread",
        provider=StubProvider(),
        style="watercolor storybook",
        n_shots=5,
    )
    assert all("watercolor storybook" in s.image_prompt for s in sb.shots)


def test_premise_required():
    with pytest.raises(ValueError):
        generate_storyboard("   ", provider=StubProvider())


def test_choose_provider_auto_without_key_is_stub(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    prov, notice = choose_provider(provider="auto", api_key=None, model=None)
    assert prov.name == "stub"
    assert notice  # warned about missing key


def test_choose_provider_gemini_with_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    prov, notice = choose_provider(provider="auto", api_key=None, model=None)
    assert prov.name == "gemini"


def test_choose_provider_gemini_explicit_no_key_errors(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    from toonforge.llm import LLMError

    with pytest.raises(LLMError):
        choose_provider(provider="gemini", api_key=None, model=None)

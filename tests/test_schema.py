"""Tests for storyboard schema + validation."""

from toonforge.schema import Storyboard, storyboard_from_dict
from toonforge.validate import is_renderable, normalize

GOOD = {
    "title": "Noodle Bot",
    "logline": "A robot and a cat run a stall.",
    "style": "flat 2D cartoon",
    "characters": [
        {"id": "Rin", "name": "Rin", "look": "teal round robot", "voice": "soft"},
        {"id": "kit", "name": "Kit", "look": "orange tabby cat", "voice": "loud"},
    ],
    "shots": [
        {
            "n": 1,
            "location": "stall",
            "action": "Rin stirs a pot",
            "image_prompt": "teal robot stirring pot, flat 2D",
            "camera": "push-in",
            "seconds": 4,
            "dialogue": [{"who": "rin", "line": "table for one?"}],
        },
        {
            "n": 2,
            "location": "stall",
            "action": "Kit knocks over sauce",
            "image_prompt": "orange cat knocking sauce, flat 2D",
            "seconds": 30,
            "dialogue": [{"who": "ghost", "line": "boo"}],
        },
    ],
}


def test_round_trip():
    sb = storyboard_from_dict(GOOD)
    d = sb.to_dict()
    sb2 = storyboard_from_dict(d)
    assert sb2.title == "Noodle Bot"
    assert len(sb2.shots) == 2
    assert sb2.characters[0].id == "rin"  # slugified/lowercased


def test_normalize_clamps_seconds():
    sb = storyboard_from_dict(GOOD)
    sb, warnings = normalize(sb)
    assert sb.shots[1].seconds == 8.0  # 30 clamped to max


def test_normalize_drops_dangling_dialogue():
    sb = storyboard_from_dict(GOOD)
    sb, warnings = normalize(sb)
    # 'ghost' is not a character -> dropped
    assert all(ln.who in {"rin", "kit"} for s in sb.shots for ln in s.dialogue)
    assert any("ghost" in w for w in warnings)


def test_normalize_renumbers_shots():
    data = dict(GOOD)
    data["shots"] = [dict(GOOD["shots"][0], n=99), dict(GOOD["shots"][1], n=5)]
    sb = storyboard_from_dict(data)
    sb, _ = normalize(sb)
    assert [s.n for s in sb.shots] == [1, 2]


def test_is_renderable():
    sb = storyboard_from_dict(GOOD)
    sb, _ = normalize(sb)
    assert is_renderable(sb)


def test_empty_image_prompt_falls_back_to_action():
    data = dict(GOOD)
    data["shots"] = [dict(GOOD["shots"][0], image_prompt="")]
    sb = storyboard_from_dict(data)
    sb, warnings = normalize(sb)
    assert sb.shots[0].image_prompt  # filled
    assert any("image_prompt" in w for w in warnings)

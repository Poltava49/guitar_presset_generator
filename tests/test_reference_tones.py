import pytest

from guitar_preset.reference_tones import resolve_reference


@pytest.mark.parametrize(
    "prompt",
    [
        "как у metallica-master of puppets",
        "Хочу звук гитары Metallica — Master of Puppets",
        "MASTER OF PUPPETS",
        "Metallica MOP",
        "Металлика, мастер оф паппетс",
    ],
)
def test_exact_reference_defaults_to_distorted_rhythm(prompt: str) -> None:
    reference = resolve_reference(prompt)
    assert reference is not None
    assert reference.part == "rhythm"
    assert "генерация продолжается" in reference.assumption
    assert "curated_reference_hints" in str(reference.as_context()["provenance"])


@pytest.mark.parametrize(
    "prompt,part",
    [
        ("Master of Puppets clean interlude", "clean"),
        ("Чистая середина как в Master of Puppets", "clean"),
        ("Metallica Master of Puppets соло", "lead"),
        ("Master of Puppets lead с delay", "lead"),
        ("Master of Puppets чистое соло", "clean"),
        ("Master of Puppets не clean, ритм", "rhythm"),
        ("Master of Puppets no solo", "rhythm"),
    ],
)
def test_explicit_part_overrides_rhythm_without_stopping(prompt: str, part: str) -> None:
    reference = resolve_reference(prompt)
    assert reference is not None
    assert reference.part == part
    assert reference.starting_hints


@pytest.mark.parametrize(
    "prompt",
    [
        "Metallica",
        "MOP",
        "Enter Sandman",
        "generic metal",
        "puppets in a theatre",
    ],
)
def test_unknown_reference_does_not_invent_song(prompt: str) -> None:
    assert resolve_reference(prompt) is None


def test_sources_and_hints_are_separated_and_user_constraints_win() -> None:
    reference = resolve_reference("Master of Puppets с большим delay на neck pickup")
    assert reference is not None
    context = reference.as_context()
    assert "override starting hints" in str(context["instruction"])
    assert context["verified_facts"]
    assert context["starting_hints_not_historical_settings"]
    assert len(context["sources"]) == 2
    assert "surrogate" in " ".join(reference.limitations)
    assert "not an exact Mark IIC+" in " ".join(reference.limitations)


def test_clean_does_not_inherit_distorted_rhythm_target() -> None:
    reference = resolve_reference("Master of Puppets clean")
    assert reference is not None
    assert "low gain" in " ".join(reference.starting_hints)
    assert "tight high gain" not in " ".join(reference.starting_hints)

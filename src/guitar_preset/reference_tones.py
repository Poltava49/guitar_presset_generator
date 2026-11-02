"""Small curated reference resolver; no training, audio analysis, or native preset IDs.

Use returned context as guidance for an AI provider. Never overwrite user controls or
an already generated intent. Unknown songs remain unresolved instead of being guessed.
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

Part = Literal["rhythm", "clean", "lead"]


@dataclass(frozen=True)
class Source:
    title: str
    url: str


@dataclass(frozen=True)
class ReferenceTone:
    reference_id: str
    title: str
    part: Part
    assumption: str
    verified_facts: tuple[str, ...]
    starting_hints: tuple[str, ...]
    limitations: tuple[str, ...]
    sources: tuple[Source, ...]

    def as_context(self) -> dict[str, object]:
        return {
            "reference_id": self.reference_id,
            "title": self.title,
            "selected_part": self.part,
            "assumption": self.assumption,
            "provenance": "curated_reference_hints_not_training_or_audio_analysis",
            "verified_facts": list(self.verified_facts),
            "starting_hints_not_historical_settings": list(self.starting_hints),
            "limitations": list(self.limitations),
            "instruction": (
                "Use this bounded reference context to interpret the requested sound. "
                "Explicit user sound, pickup, output and effect requests override starting hints. "
                "Do not invent recording gear or claim exact reproduction. Never call hints "
                "historical amp settings, measured values, a trained model, or an audio analysis."
            ),
            "sources": [{"title": source.title, "url": source.url} for source in self.sources],
        }


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    return re.sub(r"[^\w]+", " ", text).strip()


def _positive_part(text: str, pattern: str) -> bool:
    """Recognize explicit part words with simple nearby negation; not general language parsing."""
    for match in re.finditer(pattern, text):
        prefix = text[: match.start()].split()
        if prefix and prefix[-1] in {"не", "без", "not", "no"}:
            continue
        return True
    return False


def resolve_reference(prompt: str) -> ReferenceTone | None:
    text = _normalize(prompt)
    song_named = bool(re.search(r"\bmaster\s+of\s+puppets\b", text)) or bool(
        re.search(r"\bмастер\s+оф\s+п[ауа]пп?етс\b", text)
    )
    artist_named = bool(re.search(r"\b(?:metallica|металлик[аи])\b", text))
    if not song_named and not (artist_named and re.search(r"\bmop\b", text)):
        return None

    clean = _positive_part(text, r"\b(?:clean|чист\w*|интерлюди\w*)\b")
    lead = _positive_part(text, r"\b(?:solo|lead|соло|лид\w*)\b")
    part: Part = "clean" if clean else "lead" if lead else "rhythm"
    assumption = {
        "rhythm": (
            "Выбран основной перегруженный ритм Master of Puppets. "
            "Для чистой середины или соло добавьте это в запрос; генерация продолжается."
        ),
        "clean": "Выбрана чистая партия/интерлюдия по явному запросу; ритм-профиль отменён.",
        "lead": (
            "Выбрана сольная партия по явному запросу; конкретное соло не уточнено. "
            "Ритм-профиль отменён."
        ),
    }[part]
    hints = {
        "rhythm": (
            "Our starting sound target: tight high gain with a fast percussive palm-muted attack.",
            "Recommend bridge humbucker for GRG170DX unless the user selects another pickup.",
            "Try restrained low-end drive and a moderate mid scoop; avoid bass/max-gain mud.",
            "Keep delay off and reverb off or very low unless explicitly requested otherwise.",
            "Use little extra compression; set only enough noise gating to control actual noise.",
        ),
        "clean": (
            "Our starting sound target: a genuinely clean, articulate, dynamic interlude sound.",
            "Use low gain and low gate; do not inherit rhythm high gain or a strong mid scoop.",
            "Follow the requested pickup and ambience; "
            "do not invent historical clean amp settings.",
        ),
        "lead": (
            "Our starting sound target: sustained articulate lead; retain useful mids and sustain.",
            "Do not inherit dry rhythm settings as a requirement; "
            "follow requested delay and reverb.",
            "Do not automatically enable wah: the exact solo/passage was not identified.",
        ),
    }[part]
    return ReferenceTone(
        reference_id=f"metallica_master_of_puppets_{part}",
        title="Metallica — Master of Puppets",
        part=part,
        assumption=assumption,
        verified_facts=(
            "Rasmussen describes layered rhythm performances "
            "and studio EQ shaping in the sessions.",
            "Rasmussen and Wagener describe a relatively dry, upfront production aesthetic.",
            "Hammett describes Boogie and Marshall equipment combined during album recording.",
            "The title track includes contrasting movements and melodic/lead passages.",
        ),
        starting_hints=hints,
        limitations=(
            "Один пресет не воспроизводит многодорожечную запись, игру, микрофоны и полный микс.",
            (
                "Bridge humbucker, tightness and mid scoop are our practical starting hints, "
                "not measured historical settings or a claim about the exact guitar on each take."
            ),
            (
                "Mess4 LD, if selected by the GP-100 adapter, "
                "is an approximate Mesa-family surrogate; "
                "it is not an exact Mark IIC+ model or proof of matching the album rig."
            ),
            "References condition generation; "
            "they do not prove audible similarity or train the model.",
        ),
        sources=(
            Source(
                "Mix: Rasmussen and Wagener interview — Master of Puppets sessions",
                "https://www.mixonline.com/recording/classic-track-master-of-puppets-metallica",
            ),
            Source(
                "Guitar World: Rasmussen and Hammett on making Master of Puppets",
                "https://www.guitarworld.com/features/metallica-master-of-puppets",
            ),
        ),
    )

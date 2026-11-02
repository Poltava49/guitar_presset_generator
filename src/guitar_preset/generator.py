from .domain import EffectBlock, GenerateRequest, ToneIntent, TonePlan
from .reference_tones import resolve_reference


def demo_intent(prompt: str) -> ToneIntent:
    """Explicit, deterministic illustration, not an AI substitute."""
    text = prompt.casefold()
    heavy = any(word in text for word in ("metal", "метал", "heavy", "тяж", "distort"))
    clean = any(word in text for word in ("clean", "чист", "jazz", "джаз"))
    reference = resolve_reference(prompt)
    if reference is not None and reference.part == "clean":
        clean, heavy = True, False
    gain = 78 if heavy else 16 if clean else 48
    ambient = any(word in text for word in ("ambient", "эмбиент", "простран", "космос"))
    return ToneIntent(
        name="Demo tone",
        gain=gain,
        bass=48,
        mids=55,
        treble=55,
        presence=45,
        compression=25 if clean else 10,
        gate=55 if heavy else 15,
        delay_mix=28 if ambient else 12,
        delay_ms=420,
        reverb_mix=35 if ambient else 15,
        character="high_gain" if heavy else "clean" if clean else "crunch",
        explanation="Демонстрационная эвристика по ключевым словам. Нейросеть не вызывалась.",
    )


def build_plan(request: GenerateRequest, intent: ToneIntent) -> TonePlan:
    """Translate intent into semantic recommendations, never fabricated hardware IDs."""

    def block(kind: str, enabled: bool, recommendation: str, **controls: int) -> EffectBlock:
        return EffectBlock.model_validate(
            {
                "kind": kind,
                "enabled": enabled,
                "recommendation": recommendation,
                "controls": controls,
            }
        )

    amp_character = {
        "clean": "Чистый усилитель с запасом по динамике",
        "crunch": "Усилитель с умеренным британским кранчем",
        "high_gain": "Современный усилитель с высоким перегрузом",
    }[intent.character]
    warnings = [
        "План содержит относительные настройки; native .prst создаётся отдельным экспортёром.",
        "Числа 0–100 описывают относительный характер звука; это не подтверждённые шкалы GP-100.",
        "Модели эффектов и значения следует сопоставить с редактором и версией прошивки.",
        "Начните с низкой громкости: уровень и отсутствие клиппинга проверяются на слух.",
        "Профиль GRG170DX предполагает штатную HSH-конфигурацию; год и замены не определены.",
    ]
    reference = resolve_reference(request.prompt)
    if reference is not None:
        warnings.insert(0, reference.assumption)
        warnings.insert(1, reference.limitations[0])
        if reference.part == "rhythm":
            amp_character = (
                "Mess4 LD — стартовый Mesa-подобный вариант для этого референса; "
                "не точная модель студийного усилителя"
            )
            warnings.append(
                "Для основного ритма рекомендуем bridge humbucker; "
                "ваш выбранный звукосниматель сохраняется."
            )
    if request.mode == "demo":
        warnings.insert(0, "Демо: результат создан эвристикой, а не нейросетью.")
    if request.output == "amp_input":
        warnings.append(
            "Перед входом комбо начинайте с отключённых AMP/CAB; настройте под усилитель."
        )
    chain = [
        block(
            "gate",
            intent.gate > 0,
            "Шумоподавитель: порог подстройте под затухание нот",
            amount=intent.gate,
        ),
        block(
            "compressor", intent.compression > 0, "Умеренная компрессия", amount=intent.compression
        ),
        block("drive", False, "Дополнительный drive выключен; сначала настройте AMP"),
        block(
            "amp",
            request.output != "amp_input",
            amp_character,
            gain=intent.gain,
            bass=intent.bass,
            mids=intent.mids,
            treble=intent.treble,
            presence=intent.presence,
        ),
        block(
            "cabinet",
            request.output == "headphones_line",
            "Кабинет включать для наушников/линейного выхода; подберите на слух",
        ),
        block(
            "delay",
            intent.delay_mix > 0,
            "Цифровая задержка",
            mix=intent.delay_mix,
            time_ms=intent.delay_ms,
        ),
        block(
            "reverb",
            intent.reverb_mix > 0,
            "Комнатная или зальная реверберация",
            mix=intent.reverb_mix,
        ),
    ]
    return TonePlan(
        pickup=request.pickup,
        output=request.output,
        source=request.mode,
        intent=intent,
        chain=chain,
        warnings=warnings,
    )

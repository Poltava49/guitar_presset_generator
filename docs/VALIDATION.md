# Local validation

## Environment

- Apple M2, 16 GiB unified memory; Python 3.14.7.
- Ollama 0.40.13, model `qwen3.5:4b`, MLX runner, NVFP4 artifact selected by Ollama.
- Model manifest digest: `7f3251fa6878a78a606bcb3c074283306e5ad2ea411a7774a9dd98a4bc7f2d13`.
- Runtime reports 100% GPU; observed model memory peak about 4.61 GiB.

## Real inference smoke checks

Three prompts were sent through the running application's actual Ollama provider,
without cloud access or mocked AI responses. Each returned HTTP 200 and passed
ToneIntent validation. After improving control descriptions:

| Prompt | Time | Observed controls |
| --- | --- | --- |
| Warm clean jazz, almost no distortion/delay | 56.21 s | clean, gain 15, gate 5, delay mix 0 |
| Heavy metal rhythm, dry attack | 37.59 s | crunch, gain 65, delay mix 0, reverb 5 |
| Atmospheric lead, noticeable delay/reverb | 34.07 s | crunch, gain 45, delay mix 15, reverb 12 |

These are functional smoke checks, not a scored tone benchmark. The model can
produce debatable choices: e.g. the heavy-metal request was classified as crunch.
An earlier prompt version confused gate with delay in its explanation; schema
descriptions and system instructions were improved. Local validity checks cannot
prove musical accuracy. Song-reference grounding and actual listening remain needed.

## Automated and manual boundaries

93 automated tests passed, with approximately 94% branch-aware coverage. Ruff,
formatting, strict mypy, Bandit, dotenv-linter and pip-audit passed. GitHub CI ran
tests on Python 3.12, 3.13 and 3.14, plus quality/security/Markdown checks.

Frontend JavaScript syntax and HTTP delivery were checked. Browser visual and
interactive QA was unavailable because this session exposed no browser surface.
No native file was imported into the official GP-100 Editor or physical processor.
Synthetic XML tests do not replace that acceptance check.

## Standalone export update

The exact prompt “Хочу звук гитары как у metallica-master of puppets” returned
HTTP200 after70.2seconds using local Qwen, with character high_gain, gain65,
delay_mix0 and reverb_mix5. This is an inspired suggestion, not a listening score.

The original standalone native serializer was independently cross-checked against
the official catalogue across27 character/output/extreme-control combinations and
864 parameter values. The user no longer needs to supply a base preset.
Acceptance by official Editor and actual hardware remains unverified.

## Ten-second audio preview (#11)

Local `make check` passed on Node24.22.2 and Python3.14.7:93 Python tests
(94.05% coverage),19 Node test entries, Ruff, formatting, mypy, dotenv-linter,
Bandit and pip-audit. Audio tests exercise bounded WAV parsing, deterministic
source generation, graph construction, route bypass, finite samples, ten-second
buffer contracts and player cancellation/recovery using fake Web Audio contexts.
They do not simulate the browser DSP or prove perceptual tone quality.
Independent review identified and fixed stale playback, malformed RIFF inputs,
failed source-start cleanup and closed-context reuse after page restoration.

No browser surface was available in this session, so real browser audio rendering,
listening, autoplay-policy behavior and visual layout remain unverified.
Approximate preview is explicitly labelled; native GP-100 compatibility and sound
still require the official editor and hardware.

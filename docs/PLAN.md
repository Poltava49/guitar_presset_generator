# Implementation plan

Tracked in GitHub issue #1.

1. Research official hardware specifications and community GP-100 preset XML.
2. Build a local FastAPI app with a static Russian interface and isolated Python environment.
3. Use local Qwen3.5-4B via Ollama; separate tone intent and processor-specific export.
4. Add a server-side AI provider; expose an explicitly labelled offline demonstration.
5. Export only verified fields of a user-supplied GP-100 template, preserving unknown fields.
6. Adapt applicable CI checks from best-offer-bot; validate locally and in a pull request.
7. Merge only after passing automated checks and review.

## Completion boundary

The first release supports tone generation and conservative template editing. A full
preset generated without a template requires a verified factory catalogue and native
serialization contract. Real GP-100 Editor import and hardware listening tests require
the device/editor and cannot be replaced by automated XML tests.

## Follow-up milestones

- Collect original exported templates for each supported firmware/editor version.
- Verify algorithm parameter order, ranges, cabinet/IR references and pedal routing.
- Add golden files and editor-import acceptance checks per firmware.
- Expand complete chain generation and add saved presets and listening comparisons.

## Song-reference scenario

Issue #4 adds bounded, sourced context for Metallica — Master of Puppets.
Main distorted rhythm is assumed unless clean/interlude/lead is requested explicitly.
The local model receives reference context while explicit user requests keep priority.
Full native generation without a template remains tracked in issue #3; see
[standalone feasibility](standalone-feasibility.md) for the exact missing evidence.

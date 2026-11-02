# Implementation plan

Tracked in GitHub issue #1.

1. Research official hardware specifications and community GP-100 preset XML.
2. Build a local FastAPI app with a static Russian interface and isolated Python environment.
3. Use local Qwen3.5-4B via Ollama; separate tone intent and processor-specific export.
4. Add a server-side AI provider; expose an explicitly labelled offline demonstration.
5. Generate original native XML from verified schema/catalogue facts; keep template editing optional.
6. Adapt applicable CI checks from best-offer-bot; validate locally and in a pull request.
7. Merge only after passing automated checks and review.

## Current release boundary

Tone generation, clean/crunch/high-gain native downloads without user files and
optional conservative template editing are implemented. Public exported patches
with stock effects supplied the missing envelope evidence. Hardware/editor import
and listening acceptance remain unverified; they cannot be replaced by XML tests.

## Follow-up milestones

- Collect original exported templates for each supported firmware/editor version.
- Verify algorithm parameter order, ranges, cabinet/IR references and pedal routing.
- Add golden files and editor-import acceptance checks per firmware.
- Expand complete chain generation and add saved presets and listening comparisons.

## Song-reference scenario

Issue #4 adds bounded, sourced context for Metallica — Master of Puppets.
Main distorted rhythm is assumed unless clean/interlude/lead is requested explicitly.
The local model receives reference context while explicit user requests keep priority.
Native generation without a template is now implemented; hardware/editor acceptance
remains tracked in issue #3. See [standalone export](standalone-feasibility.md).

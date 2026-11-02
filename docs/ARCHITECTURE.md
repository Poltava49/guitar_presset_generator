# Architecture

```text
Browser (static HTML/CSS/JS)
  → FastAPI /api/generate
  → local Ollama /api/chat + constrained JSON Schema
  → Pydantic ToneIntent
  → semantic TonePlan
  → original native compiler (verified IDs, native bounds, nine modules)
  → GP-100 .prst download without a template
  → optional JSON plan download

User-owned GP-100 XML + validated ToneIntent
  → inspect_template
  → compile_edits (explicit partial mapping)
  → preview applied controls and retained fields
  → export_prst (whitelist, preserve unknown metadata)
  → download .prst → manual official Editor import
```

## Boundaries

AI generates semantic controls, never XML, hardware IDs or executable code.
The default provider is local Ollama, `qwen3.5:4b`, thinking disabled, context 4096,
output limit 1600 tokens, 120-second timeout. Ollama selected its MLX/NVFP4 artifact on this Mac. The model choice targets an Apple M2
with 16 GiB memory. A model's general benchmarks do not establish guitar-tone quality;
validate representative Russian prompts and compare actual listening results.

No fine-tuning is required for the MVP. Grounding a future model in a complete
verified GP-100 catalogue is more important than increasing model size.

Strict Pydantic bounds reject malformed outputs. Provider errors do not cause cloud
or demo fallback. The optional OpenAI adapter requires explicit configuration.
API keys remain in process environment and are absent from browser responses.
The app and bundled Ollama runtime bind to loopback, not the LAN.

Uploaded presets stay in memory and are not persisted. XML is size-limited to
256 KiB, UTF-8 only, rejects DTD/entity declarations and uses defusedxml. The
single-preset root, product and nine modules must match GP-100. Unknown attributes
and elements are retained semantically; XML whitespace and attribute order may change.

The primary native export path constructs an original nine-module patch with
factory algorithms and a factory cabinet. Model values cannot inject native IDs,
XML or controller assignments. It selects Dark Twin / UK 800 / Mess4 LD by
character and scales bounded semantic controls into native parameters. Sparse
serialization and the unassigned controller envelope are grounded in several
independently downloaded exports. The metadata identifies the observed XML target
profile, not the user's device. See [evidence](standalone-native-evidence.md).

The advanced template-editing path retains its narrower contract: existing
UK800/Mess4LD, crunch/high-gain and line/return. It preserves the user's algorithms,
IRs and unknown fields. It does not limit the independent primary download path.

Both paths remain experimental until accepted by official Editor and physical
GP-100. No USB writes or automatic device-slot overwrites are implemented.

## Next milestones

1. Import acceptance using a real editor-exported preset for each firmware version.
2. Verify full factory catalogue, parameter scaling and gain/output normalization.
3. Expand native choices beyond the verified initial clean/crunch/high-gain catalogue.
4. Evaluate 20–30 prompts: clean, crunch, high gain, lead, ambient, contradictory requests.
5. Optional reference-audio analysis only after a separately specified audio workflow.

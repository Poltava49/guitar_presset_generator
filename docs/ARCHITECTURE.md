# Architecture

```text
Browser (static HTML/CSS/JS)
  → FastAPI /api/generate
  → local Ollama /api/chat + constrained JSON Schema
  → Pydantic ToneIntent
  → semantic TonePlan + JSON download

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

The native export path requires a supported existing AMP and rejects clean/native
or amp-input plans. It preserves algorithm IDs and IR references. Scalar mappings
are conservative starting values, not an audio-accurate transcription of a recording.
No USB writes or automatic overwrite of device slots are implemented.

## Next milestones

1. Import acceptance using a real editor-exported preset for each firmware version.
2. Verify full factory catalogue, parameter scaling and gain/output normalization.
3. Support algorithm changes, clean chains and full presets generated without templates.
4. Evaluate 20–30 prompts: clean, crunch, high gain, lead, ambient, contradictory requests.
5. Optional reference-audio analysis only after a separately specified audio workflow.

# Standalone GP-100 generation: evidence audit

Audit date: 2026-11-02.

## Confirmed

- Original editor catalog backup: <https://github.com/joseloc300/GP-100-App-Fix/blob/main/v1.2.0/backup.xml> ; app v1.2.0 / firmware v1.5.0 according to repository README. `algorithm.xml` is its modified crash-range fix. Inspected both; used backup for facts, not a copied implementation.
- Current adapter whitelist IDs and knob indices all agree with the original backup: UK800 `0x07000035`, Mess4 LD `0x07000055`, GreenOD `0x03000000`, M-Echo `0x0B000002`, Room `0x0C000000`. The numerical bounds agree too.
- A full nine-module factory-only algorithm selection can be specified from catalog facts: COMP `0x00000000`; GreenOD `0x03000000`; Mess4LD `0x07000055`; Gate1 `0x0000001B`; Mess-D4x12 `0x0A000024`; EQ1 `0x01000035`; A-Chorus `0x04000000`; M-Echo `0x0B000002`; Room `0x0C000000`. The cabinet is factory algorithm, not custom IR.
- Actual GP-100 XML sample: <https://github.com/vpcmps/prstdecoder/blob/main/examples/V1.prst> . Has firmware1.8/software1.2.0, 9 effects, params0..14, routing, ppCtrl and ppEXP1.

## What prevents evidence-based full standalone export today

The sole independently accessible GP-100 XML fixture contains a **custom IR** cabinet, code `0x0A100003`, with `ppIRNum="27"`. The original catalog places this custom IR at algorithm index43, so `ppIRNum` cannot simply be assumed to equal catalog index. The selected cabinet's factory ID is known, but the corresponding factory-only preset metadata is not established.

The catalog also does not define all serialized slots: the sample's UK800 has a seventh populated parameter (index6=99), while the original catalog declares only indices0..5. PRE and NR also have populated slots beyond catalog-declared controls. These could be ignored remnants, later-firmware controls, or shared gain values. Their correct defaults cannot be determined from one exported patch and an older catalog. Replacing them with 65535 or zero is an assumption, not a confirmed serialization rule.

Controller/EXP structure is observed only once. Copying its values establishes that the values occurred, but not that those assignments form a neutral default for a newly constructed patch.

There is no demonstrated acceptance by official Editor of a from-scratch file built from these incomplete facts. A parseable XML file is insufficient proof of a usable native preset. A generator could offer an explicitly speculative XML draft, but should not label it an importable GP-100 preset without this additional evidence.

## Additional searches checked

- <https://github.com/lucascantarelli/gp-100-patch-architect> appears in stale search-index topic results but repository/API return404. No implementation or license could be inspected. Do not cite its advertised 97 native patches as verified evidence.
- <https://github.com/Susovan292/Valeton-GP-100-Preset-Generator> (default branch master) is accessible. Its script does not contain GP-100 XML export tags (`preset_info`, `effectCode`, `ppIRNum`, `ppEXP`) and does not resolve native serialization.
- <https://github.com/SerHum4no/Presets> currently contains LICENSE only.
- <https://github.com/Amish-03/Patch-Switcher> provides MIDI switching/packet analysis, not a complete native file exporter.
- <https://github.com/navytuner/gp100-editor> is a live MIDI editor, not a native XML serializer. Its broad catalog is not universal firmware proof.

## Minimum evidence to unblock template-free UX

One **factory-only GP-100 patch exported from the user's installed official Editor**, preferably AMP **Mess4 LD** and a factory CAB such as **Mess-D 4x12**, with the user's firmware and editor versions. No custom IR, SnapTone or downloadable capture should be referenced. Ideally also one export of the same patch after changing AMP type and one parameter, plus one after changing CAB between two factory cabinets. This resolves `ppIRNum`, hidden parameter defaults, routing and control envelope, while maintaining the user's actual version contract.

This need not become a per-generation workflow. After that one-time engineering calibration, an independently implemented original baseline can be created and validated against editor acceptance; users of the same supported firmware can generate new files without uploading a template each time. To cover firmware variants, collect one baseline per supported format version.

No unlicensed creative preset or algorithm catalog is proposed for redistribution. Temporary downloaded third-party files in this audit directory are research material, not project artifacts.

# GP-100 file adapter: evidence and limits

The Valeton GP-100 `.prst` export is UTF-8 XML. It must not use the GP-200 binary codec. The XML has a `GP-100` root, `preset_info` metadata and `presets` elements. A patch holds nine `Effect` elements with algorithm IDs, on/off flags, `params_0`–`params_14`, routing coordinates, plus controller/expression configuration. Unused parameters can be `65535`; they are not ordinary knob values.

## Sources checked

- [Valeton GP-100 firmware 2.0 official manual download](https://www.valeton.net/wpfd_file/gp-100_online-manual_en_firmware-v2-0-pdf/): manufacturer manual exists for firmware 2.0. This does not establish cross-firmware parameter compatibility.
- [Manufacturer manual for firmware 1.8, hosted by Thomann](https://images.thomann.de/pics/atg/atgdata/document/manual/488027_en.pdf): nine modules and official Windows/macOS editor transfer workflow. Output setup affects AMP/CAB choices.
- [GP-100 XML format notes](https://github.com/vpcmps/prstdecoder/blob/main/docs/V1%20Notes.md) and [actual V1 XML sample](https://github.com/vpcmps/prstdecoder/blob/main/examples/V1.prst): metadata software 1.2.0 / firmware 1.8; contains routing, `ppCtrl` and `ppEXP1`. The sample uses a custom IR, so it is unsuitable as a portable factory preset.
- [Independent XML sorter implementation](https://github.com/ciyi/Valeton-GP-Preset-Sorter/blob/master/GP%20Preset%20Sorter/Form1.cs): edits existing XML, preserves other nodes and exports `.prst`; README reports testing GP-100 firmware 1.7.
- [Community editor factual catalog](https://github.com/navytuner/gp100-editor/blob/main/constants.py): algorithm IDs and ordered controls, reportedly generated from official editor `algorithm.xml` V1.5.1. This repository is GPL-3.0; its implementation was not copied. The adapter independently implements a small whitelist of catalog facts.

- [Independent editor catalogue backup.xml](https://github.com/joseloc300/GP-100-App-Fix/blob/main/v1.2.0/backup.xml): editor 1.2.0 / firmware 1.5 catalogue independently confirms the five whitelisted algorithm IDs, ordered controls and bounds. It does not prove compatibility with every later firmware.

## Supported edits

The adapter accepts one **user-owned exported patch**, preserves metadata and unknown XML fields, and changes its name, patch volume, BPM, module on/off flags, or a limited set of parameters **of the algorithm already in that patch**. It never substitutes algorithms, IR slots, expression assignments, firmware or routing. Unknown requested parameters cause an error, rather than a guessed output.

| Module | Existing algorithm | Decimal ID | Parameter order |
| --- | --- | --- | --- |
| AMP | UK 800 | 117440565 | Gain, PRES, Master, Bass, Middle, Treble |
| AMP | Mess4 LD | 117440597 | Gain, PRES, Master, Bass, Middle, Treble |
| DST | Green OD | 50331648 | Gain, Tone, VOL |
| DLY | M-Echo | 184549378 | Mix, **Time preserved, not editable**, FdBk, Sync, Tail |
| RVB | Room | 201326592 | Mix, PreDly, Decay, Trail |

Ordinary controls use 0–99. The community catalog describes delay Time as 20–4000 ms, but XML-specific scaling has not been independently established; Time editing is therefore disabled. Reverb PreDly uses 0–100 ms; boolean controls accept 0/1. These are community-documented mappings, **not certified hardware compatibility**. Export requires matching algorithm IDs and existing non-sentinel parameter fields. Trailing undocumented fields are retained.

## Validation and release boundary

Input is limited to 256 KiB, UTF-8, one patch with all nine unique modules. DTD/entity declarations and other processor roots are rejected. XML escaping is performed by the serializer. Synthetic tests verify preservation, bounds, malformed inputs and blocked unsupported edits; no third-party patch is bundled.

Files remain experimental until imported in the matching official editor and auditioned on the user's processor/firmware. A generated edit plan that requests a different algorithm cannot be exported from an incompatible template. A name-only edit does not implement the requested tone. The UI must describe that limitation explicitly and show applied edits. The next milestone needs user exports, firmware-specific catalog verification and editor/device acceptance testing. The application does not write to the pedal over USB.

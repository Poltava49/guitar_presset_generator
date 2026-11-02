# Original experimental native GP-100 export

The application can generate a complete `.prst` file without requiring a user-provided template. This is an independently constructed XML patch using manufacturer algorithm facts and structural fields observed in multiple public native exports. It does not bundle foreign patches, their creative tone settings, manufacturer software, or the manufacturer's complete catalog.

## Sources actually downloaded and inspected

1. [Manufacturer Mac Editor 1.5.0 download](https://www.valeton.net/wpfd_file/gp-100-setup-v1-5-0-for-mac-zip/). Its official ZIP was downloaded, SHA256 `84c35aee56fb84a2b8861308bafea240006e2a8f3c38cb762bcb8c449193d4cf`, size104180645bytes. `pkgutil --expand-full` extracted it; no package script or application was executed.
2. The extracted `Resource.pkg/Payload/Valeton/GP-100/File/algorithm.xml` is the primary source for chosen algorithm IDs, names, control IDs, bounds and defaults. SHA256 `add42f1b5daf8b20cf285ef35cce88cc1ed7193d2465492e05cad18ffa747bff`. This resource is not redistributed. `preset.xml` in that package is an unrelated old `PluginProperties` demo, not a native `.prst` bank; no full99-patch factory bank was found in the inspected Mac package.
3. [Public native user patch ID12615](https://guitarpatches.com/patches.php?mode=show&unit=GP100&ID=12615), firmware1.5; factory UK-GN4x12. [Direct download](https://guitarpatches.com/download.php?unit=GP100&mode=download&ID=12615).
4. [Public native user patch ID12762](https://guitarpatches.com/patches.php?mode=show&unit=GP100&ID=12762), firmware1.6; factory Solo4x12. [Direct download](https://guitarpatches.com/download.php?unit=GP100&mode=download&ID=12762).
5. [Public native user patch ID13844](https://guitarpatches.com/patches.php?mode=show&unit=GP100&ID=13844), firmware1.8; factory Dizz4x12. [Direct download](https://guitarpatches.com/download.php?unit=GP100&mode=download&ID=13844).
6. [Public native user patch ID14303](https://guitarpatches.com/patches.php?mode=show&unit=GP100&ID=14303), firmware1.9; factory UK-GN4x12. [Direct download](https://guitarpatches.com/download.php?unit=GP100&mode=download&ID=14303).

These are **user patches with factory algorithms**, not certified factory presets. They are used as structural evidence only. The implementation's chosen tones and control values are original starting settings.

## Native envelope facts

- UTF-8 XML root `GP-100`, one `preset_info` and one `presets`, nine `Effect` entries. `x` determines routing, `y=0`; reverse XML element order does not determine the audio chain.
- `ppIRNum=27` occurs independently with different factory CAB algorithms on firmware1.5,1.6,1.8,1.9. Its complete semantics are not claimed, and it is not derived from catalog index. No custom IR effectCode or `ppIRName/ppIRCRC` is generated.
- All6 `ppCtrl` fields equal65535 in ID13844. All3 EXP targets are unassigned in ID12762: expMId65535, expCode524295, expIndex0, expMin0, expMax99; parent expTarget0/expVolume0/expVolumeMin0/expVolumeMax99. This gives an observed unassigned envelope.
- Unused serialized slots are not compulsory in every observed file. ID14303 PRE COMP contains only params0–1; ID13844 AMP has only params0–5, CAB only params1. The generator deliberately serializes declared controls and omits undocumented leftovers, rather than copying random-looking padded slots from another patch. Acceptance of the newly combined sparse structure remains untested.
- XML `params_N` follows control **ID−1** in the observed cases. This matters for CAB: catalog Volume has ID2 despite idx0. Native exports store it as params1. Other selected controls have sequential IDs1 onward.
- Delay XML stores milliseconds directly in observed exports:319/500/420. The manufacturer M-Echo control ID2 has range20–4000ms. The application narrows accepted delay time to20–1000ms. Reverb PreDly ID2 range0–100 is separate.

## Chosen algorithms and control mapping

| Module | Algorithm | Decimal code | Serialized controls |
| --- | --- | --- | --- |
| PRE | COMP (with two trailing spaces) | 0 | Sustain0,Output1 |
| DST | Green OD | 50331648 | Gain0,Tone1,VOL2 |
| AMP clean | Dark Twin | 117440516 | VOL0,Output1,Bass2,Middle3,Treble4,Bright5 |
| AMP crunch | UK 800 | 117440565 | Gain0,PRES1,Master2,Bass3,Middle4,Treble5 |
| AMP high gain | Mess4 LD | 117440597 | Gain0,PRES1,Master2,Bass3,Middle4,Treble5 |
| NR | Gate 1 | 27 | Thre0 |
| CAB | UK-GN 4x12 | 167772194 | Volume1 (ID2) |
| EQ | EQ 1 | 16777269 | 125Hz0,400Hz1,800Hz2,1.6kHz3,4kHz4,VOL5 |
| MOD | A-Chorus | 67108864 | Depth0,Rate1,Tone2,Sync3 |
| DLY | M-Echo | 184549378 | Mix0,Time1,FdBk2,Sync3,Tail4 |
| RVB | Room | 201326592 | Mix0,PreDly1,Decay2,Trail3 |

Normalized0–100 intent controls scale to native0–99. Delay time stays milliseconds. All model input controls are validated before serialization. The model cannot supply XML, arbitrary algorithm IDs, IR slots or controller assignments.

Compression, gate, delay and reverb enable only when their requested intensity/mix is positive. A-Chorus and the extra EQ are disabled; AMP EQ applies the requested bass/mids/treble. GreenOD stays disabled for every character because the intent does not request a separate boost; original inactive slot values are Gain5,Tone50,VOL60. High-gain distortion is supplied by Mess4LD alone. Master40 and patch volume35 are original moderate starting levels, not measured output calibration. DarkTwin lacks a separate Gain/PRES control: VOL20 and Output50 stay fixed, and this limitation is returned to the caller.

Headphones/line enables AMP+CAB; amplifier input disables both; amplifier return enables AMP and disables CAB. Unassigned stomps/EXP prevent unexplained imported controller mappings. Native names use printable ASCII up to16characters, fallback `Tonecraft`, until firmware Unicode support is verified. The original name remains in the JSON plan.

## Metadata and limits

Header software1.2.0 / firmware1.8 / platformWINDOWS identifies the **observed target XML envelope**. It is not hardware detection, a claim that the user's editor is installed, or a statement about the user's OS. Timestamp is the generator's current timestamp. The returned warnings explicitly state the target envelope and lack of editor/hardware verification.

Tests verify golden native field/algorithm expectations, nine unique routing positions, native bounds, zero-wet disabling, amplifier routing, XML injection escaping, clean/crunch choices, and no external IR. These are structural/software checks; they do not prove import acceptance, DSP safety on every firmware, or measured similarity to an artist recording. Next validation is opening the generated original file in the official Editor and auditioning it on GP-100. No USB write functionality exists.

# Standalone GP-100 export

Standalone export is now implemented: users do not need to create or upload a base
preset. The application constructs its own original XML using verified algorithm
facts and an envelope observed in multiple downloadable GP-100 user patches.
Those public patches use factory effects/cabinets; they are not certified factory
bank files. No foreign creative preset or vendor resource is bundled.

The additional examples established factory cabinet handling, sparse parameter
serialization and unassigned controller/EXP fields. A single custom-IR example
was insufficient; the independently checked factory-only examples resolved that
limitation. See [native evidence](standalone-native-evidence.md) for exact sources,
IDs, field mappings, provenance and assumptions.

The primary download is experimental `.prst`; editing a user-uploaded template is
an optional advanced feature. The remaining acceptance check is importing the
newly generated file into the official Editor and testing it on the processor.
Automated XML/parameter checks do not establish audible similarity or compatibility
with every firmware version. Hardware acceptance remains tracked in issue #3.

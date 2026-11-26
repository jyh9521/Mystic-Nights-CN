# Research, Format, and Diagnostic Records

This document defines how to record reverse-engineering findings, binary formats, and lessons learned. Project-specific findings live in [TECHNICAL.md](../TECHNICAL.md), format specifications in [FILE_FORMATS.md](FILE_FORMATS.md), and failure postmortems in [PITFALLS.md](PITFALLS.md).

## Resource inventory

| Resource / ID | Visible content | Encoding / format | Dependencies | Scope | Evidence |
|---|---|---|---|---|---|
| Example entry (template) | Content role | Known format or unknown | Linked resources | `included` / `excluded` / `undetermined` | Evidence locator |

Cover menus, dialogue, subtitles, HUD, items, tutorials, system messages, credits, image text, executable constants, and dynamic/fallback text. Link [ACCEPTANCE.md](ACCEPTANCE.md) for coverage totals rather than maintaining conflicting counts.

## Finding record template

```text
Finding ID and claim:
Confidence: verified / high_confidence_deduction / unverified_hypothesis
Tested input/build:
Method and exact reproduction:
Observed evidence and locator:
Alternative explanations / unknowns:
Implementation and regression-test references:
Affected versions and revalidation trigger:
```

## Engine investigation checklist

| Area | Details to capture |
|---|---|
| Encoding | Lead/trail bytes, terminators, invalid sequences, decoder and conversion |
| Extraction | Source map, parser/heuristics, stable IDs, ordering, missed resources |
| Reinsertion | Strategy, pointer/length updates, overflow handling, unrelated-byte preservation |
| Tokens | Grammar, meaning/confidence, width/timing/portrait/variable effects |
| Rendering | Decoder → token parser → glyph mapping/metrics → layout → draw |
| Font / layout | Maps, metrics, fallback, logical vs. physical coordinates, wrapping/clipping |
| Runtime hook | Module/function, ABI, lifecycle, initialization, recursion, threading |
| Archives | TOC, compression, alignment, checksums, secondary manifests |
| Linked data | Mirrored text, filenames, item/script/save/audio identifiers |
| Compatibility | Endianness/paths, emulator version/backend, mod/loader conflicts |

Always separate visible text from internal keys, check save compatibility before translating shared identifiers, and rebuild resource files alongside any secondary manifests the engine checks.

## Executable patch record

Record target manifest entry, address kind (file offset, RVA, or runtime VA), expected original bytes, replacement bytes/algorithm, purpose, ABI/control-flow assumptions, verification method, failure behavior, and rollback reference. Validate instruction boundaries, branch displacements, calling conventions, and cache/loader behavior. Keep supported builds explicit with no silent offset fallback.

## Tool and upstream inventory

For each external tool or reference, record purpose, source URL, pinned version/commit, reused code or findings, independent verification, license, and build/config steps. Keep undocumented binaries out of the required toolchain.

## Binary format record template

```text
Format ID, purpose and known files:
Platform/region/version and input hashes:
Confidence and supporting evidence:
Parser / builder / validator / tests:
Magic, version and endianness:
Header, entry count, record sizes:
Sections, offsets and their exact bases:
Integer signedness/width, fixed-point representation:
Lengths: bytes/code units/glyphs; terminator/padding inclusion:
String encoding, null/empty/duplicate representation:
String-table indexing/sorting and archive entry ordering:
Variable-record boundaries, final-record exceptions and bit-level flag meanings:
Compression algorithm/header/flags and recompression constraints:
Alignment and padding-byte preservation:
Checksums: range, stored location, byte order, initialization, final XOR:
Filename hashes: normalization, encoding, slash/case behavior, collisions:
External manifests and linked resources:
Unknown fields and how they are preserved:
Rebuild strategy and allowed differences:
Round-trip comparison and evidence:
Malformed-input behavior and negative fixtures:
Variant differences and unresolved questions:
```

Document headers and entries in tables with offset, size, type (`u8`/`s8`/`u16`/`s16`/`u32`/`s32`/`u64`/`s64`/`f32`/`f64`/`bytes[n]`, explicit endianness), meaning, and confidence. Clarify whether pointer-like fields are indexes, file offsets, sector numbers, RVAs, or runtime addresses, and specify exact offset bases (absolute vs. entry-, table-, archive-, or block-relative).

### Specialized format details

- **Scripts:** opcode/argument grammar, labels/jumps, variables, display-text boundaries.
- **Fonts:** atlas layout, character map, metrics, fallback, maximum glyph count.
- **Textures:** pixel format, palette, alpha semantics, mipmaps, swizzle, container layers.
- **Subtitles:** time base, frame rate, cue/style/speaker fields, line limits.
- **Video / audio:** container vs. codec, muxing, sample rate/channels, event IDs, asset lookup.
- **Saves:** identifiers, serialization limits, checksums, version/locale compatibility.
- **Executables:** sections, relocations, address-kind mapping.
- **Disc / sector formats:** sector size, base, alignment, filesystem structure.

## Parser and builder requirements

- Validate bounds, entry counts, truncation, integer overflows, invalid overlaps, lengths, offsets, and output sizes.
- Preserve unknown fields and reject inputs that require guessing boundaries or integrity fields.
- Guard against archive path traversal and extraction collisions inside the chosen output root.
- Run a no-edit extraction → rebuild → comparison round trip before translating, then test single edits, maximum lengths, duplicates, and linked metadata under [ACCEPTANCE.md](ACCEPTANCE.md).
- Label extraction-only tools clearly; use invented minimal fixtures for public tests and keep private-input integration tests separate.

## Lesson / pitfall template

```text
Lesson ID / affected version and component:
Initial assumption:
Method and exact input:
Observed result and evidence:
Cause and confidence:
Failed approaches and why they failed:
Working solution and side effects:
Detection / regression test:
Related implementation, format and issue records:
```

Keep meaningful failed experiments with stable evidence references (not every disposable scratch file), and never promote an inferred cause to `verified` merely because a workaround helped.

## Common traps checklist

| Area | Trap to watch for |
|---|---|
| Binary patches | Wrong address kind/build, instruction boundary, branch displacement, or ABI |
| Encoding | Confusing byte length with characters/glyphs; normalization or trimming breaking syntax |
| Font | Updating atlas without map/metrics; glyph-order shifts; missed dynamic/fallback glyphs |
| UI | Measurement vs. draw scale mismatch; replacement running after line wrapping |
| Archive | Updating TOC while secondary size/index/checksum metadata stays stale |
| Linked data | Display name double-duty as save, script, audio, or resource key |
| Spreadsheets | Stripped leading zeros, auto-formatted dates/formulas, mangled tabs/quotes/newlines |
| Build | Stale outputs masking failure; undeclared `PATH`/font/tool dependencies |
| Runtime hook | Early/late init races, recursion, threading, proxy-loader collisions |
| Emulator | Renderer/timing quirks mistaken for proven game-format behavior |
| Media | Re-encoding shifting timing or breaking platform-compatible muxing |
| Filesystem | Unicode/spaces/long paths, case-only collisions, symlink/reparse escapes |
| Git | Ignored shared docs/fixtures; lost line endings or executable bits |
| Release | Shipped archive diverging from tested dev output; private inputs/logs leaked |

Specify and test spreadsheet import/export settings explicitly (switching CSV to TSV alone does not stop auto-conversion). Back every consequential fix with a synthetic regression test where feasible.

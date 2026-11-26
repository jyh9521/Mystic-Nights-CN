# Translation Data Contract

Version 1 defines a minimal reference data contract rather than requiring projects to abandon working PO, TSV, or game-specific formats. An adapter may use any serialization as long as it preserves and validates these semantics.

> [!NOTE]
> The schema below describes the 2.1 baseline reference model. This repository keeps its existing catalog format and validators defined in [TRANSLATING.md](../TRANSLATING.md); map equivalent fields rather than renaming stable IDs or converting catalogs just to match the reference table.

## Reference JSON schema

Use UTF-8 JSON with duplicate object keys rejected as errors. IDs are opaque strings (preserving leading zeros).

| Root field | Meaning |
|---|---|
| `schema_version` | Integer `1` (incremented on breaking changes) |
| `locale` | Explicit hyphenated locale tag (2–8 ASCII letters + optional 1–8 alphanumeric subtags; no underscores or whitespace) |
| `source_revision` | Non-empty source extraction or build reference |
| `strings` | Array of entries with unique `id` values within the catalog |

| Entry field | Meaning |
|---|---|
| `id` | Stable opaque string (resource-qualified if needed) |
| `resource` | Source resource/locator (never an unstable row number alone) |
| `context` | Screen, speaker/scene, and usage notes |
| `text_role` | `story`, `dialogue`, `other`, or `unknown` |
| `source` | Exact decoded source text |
| `source_sha256` | SHA-256 of exact UTF-8 `source` bytes (no trimming or normalization) |
| `target` | String, or JSON `null` only when `untranslated` |
| `disposition` | `translated`, `intentional_empty`, `keep_source`, or `untranslated` |
| `review` | `draft`, `needs_review`, `reviewed`, or `in_game_verified` |
| `review_source_sha256` | Reviewed source fingerprint (`null` permitted before review) |
| `reason` | String explaining empty, keep-source, or uncertain decisions |

The reference validator rejects unknown keys to catch typos; project extensions should version and document their adapters instead of silently dropping fields. `context` may start empty during initial extraction but should be populated before approving ambiguous strings.

## Disposition and review invariants

- `untranslated`: `target` is `null`; `review` is `draft` or `needs_review`.
- `translated`: `target` is non-empty and not whitespace-only. (Unchanged text normally uses `keep_source`.)
- `intentional_empty`: `target` is `""` and `reason` is non-empty; verify runtime behavior.
- `keep_source`: `target` equals `source` verbatim and `reason` is non-empty.
- `reviewed` / `in_game_verified`: `review_source_sha256` matches current `source_sha256`.
- `in_game_verified` additionally requires an external G3 evidence record—the catalog flag alone is not proof.
- Release-ready catalogs must be non-empty, with a reviewed disposition and known `text_role` for every included entry. Report unused modules as `not_applicable` instead of passing an empty release catalog.

> [!NOTE]
> The baseline reference `--release` check validates data eligibility only (not G2–G4 completion or external evidence) and is not an installed CLI flag in this repository. Never conflate copied source text, missing records, `null`, and intentionally empty targets.

## Stable IDs and re-extraction

Prefer engine resource IDs with a namespace; if the engine lacks IDs, maintain an explicit stable mapping and document how moves or duplicates are reconciled. Never derive identity solely from the current translation, source text, or row index.

On re-extraction:

- Merge by stable ID, then compare `source_sha256` and relevant context/constraints.
- On source changes, preserve existing translations as drafts, set `needs_review`, and retain the old review fingerprint for history.
- Context, speaker, token grammar, or layout-constraint changes also invalidate review even when `source` is unchanged.
- Editing a target or changing its language policy resets affected review and runtime evidence.
- New IDs start `untranslated`; removed IDs move to retired history rather than being silently reassigned.
- Flag ambiguous matches for review, preserve duplicates with distinct meanings, and document intentional linked groups. Extraction timestamps are provenance, not a replacement for content hashes.

## Serialization and game adapters

Document CSV/TSV quoting, embedded tabs/newlines, BOM, line endings, and spreadsheet round-trip rules if used. Keep catalog encoding separate from runtime encoding, and reject unencodable characters strictly instead of substituting `?` or dropping glyphs.

Game adapters define byte/code-unit/glyph/pixel limits, terminator inclusion, markup grammar, escapes, and placeholder ordering. Validate syntax against the real engine grammar rather than a generic regex, preserve literal whitespace unless proven non-semantic, represent plural/gender/select variants and linked resources explicitly, and track cross-catalog ID namespaces.

## Language policies

Generic validation dispatches language rules separately from engine logic. The reference implementation applies [locales/zh-CN/STYLE.md](../locales/zh-CN/STYLE.md) to primary language `zh` and hyphenated `zh-*` tags case-insensitively (`zh-CN`, `zh-TW`, `zh-HK`, `zh-Hans-CN`). This rule is a maintainer preference, not a universal property of Chinese software.

- `text_role` follows content meaning, not filename (a subtitle may be dialogue, narration, or a system message).
- For markup/control-code strings, adapters must supply verified visible-text spans before punctuation checks. The plain-text reference validator emits `zh_style_review` findings (never a silent pass) for markup-like syntax, ambiguous numeric/ASCII-word terminal dots, or unbalanced quotes.
- Split mixed narrative/UI records into role-specific spans rather than marking an entire mixed resource `story` to exempt UI lines. Separate independent newline-delimited messages into distinct spans, while treating visual line wrapping as part of the same logical sentence.

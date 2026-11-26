# Translation Workflow Standard

Use [DATA_CONTRACT.md](DATA_CONTRACT.md) for catalog fields and invariants, and [ACCEPTANCE.md](ACCEPTANCE.md) for completion claims. Language-specific rules live under `locales/<locale>/` (the maintainer's Chinese punctuation preference in [locales/zh-CN/STYLE.md](../locales/zh-CN/STYLE.md) is locale-specific, not generic engine behavior). Concrete catalogs, terminology, and project constraints live in [TRANSLATING.md](../TRANSLATING.md).

## Translator workflow

1. Confirm the source revision and resource ID, inspecting scene, speaker, and UI context where available.
2. Classify `text_role` by content (`story`, `dialogue`, or `other`); leave uncertain entries `unknown` until reviewed.
3. Follow the locale glossary and style guide while preserving character voice, intent, ambiguity, and register.
4. Translate display text only—preserve control codes, placeholders, internal identifiers, and meaningful whitespace.
5. Record an explicit disposition and reason for intentionally empty or unchanged strings.
6. Run contract and game-adapter validators, resolving errors and reviewing warnings.
7. Review translations against the current source and context, recording the reviewed source fingerprint.
8. Inspect actual in-game presentation and link runtime evidence separately.

Keep automated or machine-translated drafts marked `draft` until reviewed, and document unresolved ambiguities rather than inventing a speaker or meaning. Review all included content—not just headline dialogue—before claiming scope completion. Solve technical limits through approved wording, layout, or engine fixes; never drop meaning, hide strings, or mark entries excluded merely to pass validation.

## Locale package contents

Keep translations, glossary, style guide, and locale config together, documenting:

- terminology, name transliteration, character voice, and handling of honorifics/profanity;
- punctuation, quotation marks, numerals, spacing, units, and line-breaking rules;
- required fonts, runtime encoding adapter, fallback policy, and subtitle limits;
- handling of proper names, player-generated text, and intentionally retained originals.

Glossary entries should specify concept/context, preferred translation, disallowed variants, and decision rationale. Keep distinct meanings separate even when source words match, and generate verified mirrored strings from a single source. Adding a new locale should add data/config rather than rewriting generic tools.

## Technical review checklist

- Token count, type, syntax, and allowed reordering match engine grammar.
- Escapes, tags, line breaks, and null terminators remain valid.
- Encoded byte length respects terminator, header, and padding rules.
- Actual font metrics fit layout bounds (byte length alone is insufficient).
- Static, fallback, and dynamic glyph coverage satisfies [ASSET_LOCALIZATION.md](ASSET_LOCALIZATION.md).
- UI text, save keys, voice events, script identifiers, and network strings stay properly separated.
- Source or context changes invalidate prior review and affected runtime tests.

Treat Unicode normalization as an explicit, verified project choice—never normalize machine syntax blindly. Prefer natural wrapping where the engine supports it; manual line breaks require verified layout/timing reasons. Keep subtitle text and timing independently editable, and retain editable sources plus comparison media for localized artwork.

## Review records

Record string IDs, source revision, reviewer, terminology/context decisions, and open questions. Report translation, review, and runtime coverage independently—a clean catalog lint never substitutes for linguistic or in-game display approval.

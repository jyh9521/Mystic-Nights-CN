# Localization Engineering Standard

Revision **2.1**, adopted by this repository on 2026-11-17. This document defines cross-project engineering principles; specialized documents own detailed rules. See [MIGRATION.md](MIGRATION.md) for how this baseline maps onto existing project artifacts and historical records.

## 1. Requirement levels and applicability

- **MUST:** required for the relevant operation or acceptance claim.
- **SHOULD:** default expectation; exceptions record reason, risk, reviewer, and evidence.
- **MAY:** optional technique, not a mandatory feature.

Apply only the modules this game actually uses. An unused runtime hook is `not_applicable`; an implemented but untested hook is `not_run`. Project-specific rules may be stricter than this baseline; any deviation must be explicit and must not silently keep a claim whose prerequisites it skips.

## 2. Single source of truth

| Rule family | Owning document |
|---|---|
| Cross-project principles and input identity | This document |
| Acceptance, coverage, and release gates | [ACCEPTANCE.md](ACCEPTANCE.md) |
| Translation data contract and merge semantics | [DATA_CONTRACT.md](DATA_CONTRACT.md) |
| Translator workflow | [TRANSLATION_STANDARD.md](TRANSLATION_STANDARD.md); project details in [TRANSLATING.md](../TRANSLATING.md) |
| Language-specific style | `locales/<locale>/STYLE.md` |
| Build requirements and reproducibility | [BUILD_STANDARD.md](BUILD_STANDARD.md); actual commands in [BUILDING.md](../BUILDING.md) |
| Installation, upgrade, and recovery | [INSTALLATION_STANDARD.md](INSTALLATION_STANDARD.md) |
| Fonts, artwork, and media | [ASSET_LOCALIZATION.md](ASSET_LOCALIZATION.md) |
| Research, formats, and pitfalls | [RESEARCH_STANDARD.md](RESEARCH_STANDARD.md); project facts in [TECHNICAL.md](../TECHNICAL.md), [FILE_FORMATS.md](FILE_FORMATS.md), [PITFALLS.md](PITFALLS.md) |
| Issue lifecycle and diagnostics | [ISSUE_STANDARD.md](ISSUE_STANDARD.md); actual issues in [KNOWN_ISSUES.md](KNOWN_ISSUES.md) |
| README structure and claims | [README_STANDARD.md](README_STANDARD.md) |
| Licensing and component inventory | [LICENSING_STANDARD.md](LICENSING_STANDARD.md); actual notices in [LICENSING.md](../LICENSING.md) |

Other documents should link to the owning authority and record concrete project values instead of duplicating rules.

## 3. Reusable engineering principles

1. Separate generic tools, game/engine adapters, and language data; pass locale selection via configuration.
2. Store language assets under `locales/<locale>/` and avoid hardcoding language-specific behavior in generic code unless the engine requires it.
3. Adding a new locale should primarily add data and configuration; distinguish genuine engine constraints from framework limitations.
4. Keep extractors, builders, validators, font generators, and technical notes reusable.
5. Support clean-checkout rebuilds from documented inputs and pinned dependencies, documenting any unavoidable manual steps.
6. Preserve stable source IDs, context, and protected syntax; separate display text from script, save, audio, and resource identifiers.
7. Keep original inputs read-only; modify isolated working copies and validate outputs.
8. Separate build artifacts from authored source files; track shared specs and synthetic fixtures in Git.
9. Preserve upstream attribution and meaningful failed experiments in durable docs rather than chat history.
10. Generalize pragmatically—avoid speculative abstractions that serve no real need.

For forks, preserve useful upstream history where practical, update code and owning docs together, and catch drift with regression tests.

## 4. Supported input identity

Every release MUST ship with an input manifest recording relative path, byte size, SHA-256, game/platform/region/build, and role for every consumed original file (discs, regional donor files, optional DLC).

- **Exact-hash default:** size, filename, magic bytes, or version strings alone do not prove identity.
- **Clean source builds:** reject unknown/missing inputs, unlisted mixed-version sets, and already-patched originals before writing (explicitly listed regional donor files are allowed).
- **Installation state machine:** recognized installed states are valid inputs for verified repeat install, repair, or upgrade under [INSTALLATION_STANDARD.md](INSTALLATION_STANDARD.md); reject unrecognized modifications rather than every prior patch.
- **Executable patches:** verify expected original bytes at every patch site before writing, record expected output ranges, and reject overlapping or unexpected diffs.

If exact input hashes legitimately vary, define a versioned adapter profile with a documented rationale, bounded variant list, multiple structural checks and region hashes, expected bytes at every patch site, positive/negative fixtures, explicit failure behavior, and per-variant tests. Approximate scans or lone signatures are not release-ready substitutes.

## 5. Project lifecycle

| Stage | Required exit evidence |
|---|---|
| **Reconnaissance** | Supported-input record, resource inventory, open unknowns |
| **Minimal proof of concept** | Small representative text set extracted, rebuilt, and observed in-game |
| **Toolchain** | Automated validation, no-edit round trip, negative fixtures, reproducible commands |
| **Translation** | Source-bound data, glossary, protected tokens, reviewed context |
| **QA** | Applicable acceptance gates and regression checks on the candidate build |
| **Release** | Independently tested package, checksums, and accurate limitation notes |

Bulk translation begins after the PoC. Experimental prototypes may be shared if their actual verification level is stated clearly. Offline checks never replace runtime evidence; completion claims follow [ACCEPTANCE.md](ACCEPTANCE.md).

## 6. Evidence and technical knowledge

Classify technical findings as `verified`, `high_confidence_deduction`, or `unverified_hypothesis`. A `verified` finding cites the tested build, method, observations, and evidence location (confidence is distinct from execution status). Keep unknowns and failed approaches documented, preserve opaque bytes unless a verified transformation requires changing them, and always specify whether addresses are file offsets, RVAs, or runtime virtual addresses (and for which build).

## 7. Repository and delivery boundaries

Keep original inputs, generated payloads, and public synthetic fixtures in distinct directories. Inspect the actual file list before committing or packaging—`.gitignore` is a convenience, not a release audit. Never publish complete proprietary game inputs without explicit redistribution rights; prefer reproducible transformations, sparse patches, and properly licensed assets. Generated outputs inherit their input licensing constraints (see [LICENSING.md](../LICENSING.md)).

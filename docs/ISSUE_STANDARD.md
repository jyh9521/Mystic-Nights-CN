# Issue Lifecycle and Evidence Standard

Actual open and historical issues for this project live in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Independent tracking fields

Keep lifecycle status, severity, attribution, and workarounds separate:

- **Status:** `open`, `investigating`, `partially_fixed`, `fix_pending_verification`, `fixed_in_development`, `fixed_in_release`, `deferred`, `wont_fix`
- **Severity:** `critical`, `high`, `medium`, `low`, `cosmetic` (reflects player impact, not fix effort)
- **Attribution:** `localization`, `original_game`, `emulator`, `other_mod`, `unknown`
- **Attribution confidence:** `verified`, `high_confidence_deduction`, `unverified_hypothesis`
- **Workaround:** separate field, not a status
- **Affected scope:** explicit sets of builds, platforms, locales, and scenes

An issue can simultaneously be `open`, `high` severity, and `emulator`-attributed. Data corruption and progression blockers always block a supported release under [ACCEPTANCE.md](ACCEPTANCE.md).

## Issue record template

```text
Issue ID and title:
Status / severity:
Attribution / confidence / evidence:
Affected game builds, patch versions, locales and environments:
Content/resource IDs and scene:
Reproduction steps and baseline comparison:
Expected / actual result:
Logs/screenshots and tested candidate hash:
Workaround and side effects:
Owner / next action / deferral rationale:
Fix revision / regression case / verification result:
First release containing the verified fix:
```

Status promotion rules:

- Use `fix_pending_verification` when code is written but no regression check has passed yet.
- Use `fixed_in_development` only after candidate-bound regression verification passes.
- Use `fixed_in_release` only once that verified fix ships in an identified release.
- Label untested versions as `untested`, never `supported`, and keep a brief resolution history.

## What to check and record

Watch for untranslated or miscontextualized text, missing glyphs, clipping, wrapping errors, subtitle sync, audio references, script progression, saves, regional variants, loader/mod conflicts, installer edge cases, performance, and memory issues—including packaging-only bugs distinct from developer builds.

Record concrete resolutions, UI scales, emulator backends, settings, and OS/driver/GPU/CPU factors instead of assuming every environment behaves identically. For crashes, retain trigger steps, reproducibility, stack/address if available, and unpatched-baseline behavior. For antivirus/binary detections, log exact file hash, build provenance, and investigation findings before calling anything a false positive. For proxy-loader conflicts, record the colliding DLL/module and whether chaining is verified.

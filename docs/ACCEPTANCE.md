# Acceptance and Completion Claims

> [!NOTE]
> This specification governs new test results and completion claims. Existing dated results retain their original scope under [MIGRATION.md](MIGRATION.md); adopting this document does not retroactively rerun or upgrade prior evidence.

## 1. Test states and minimum evidence

Every test case has exactly one state: `pass`, `fail`, `not_run`, `blocked`, or `not_applicable`.

- `blocked` names the missing input or environment.
- `not_applicable` explains why the feature is absent and names the reviewer.
- Neither `blocked` nor `not_applicable` counts as `pass`. A test that ran and did not succeed is `fail`, not `blocked`.
- Approved exceptions record owner, rationale, affected scope, expiry/retest trigger, and release impact.
- Unknown input identity, data corruption, progression blockers, and failed required checks block a supported release.

Minimum evidence record:

| Field | Required content |
|---|---|
| Identity | Case ID, gate, locale, content/resource IDs |
| Inputs | Original-input manifest hash; source revision |
| Candidate | Commit or source-tree digest; payload/package SHA-256 |
| Environment | OS, tool versions; emulator/hardware, renderer, and settings where relevant |
| Procedure | Exact command and input, or reproducible scene/save/navigation steps |
| Expected | Observable expected result and pre-defined thresholds |
| Actual | Literal stdout/stderr and exit status, or observed runtime behavior |
| Evidence | Log, report, or screenshot/video with scene/timestamp (and hash where practical) |
| Decision | State, tester/reviewer, date, and issue/deviation reference |

For manual tests, record `not_applicable` for command exit status rather than inventing `0`. Evidence MUST bind to the exact candidate, not a similarly named build. Keep shareable reports in the repo and store restricted screenshots/saves locally with reproducible locators. Rerun affected cases after changes; carrying forward prior evidence requires a documented dependency check.

## 2. Verification gates

| Gate | Minimum pass criteria | Permitted claim |
|---|---|---|
| **G0 Input** | Supported clean-input manifest matches; unsupported or unknown inputs rejected without writes | Inputs verified |
| **G1 Data** | Contract, source freshness, required entries, encoding, tokens, lengths, and terminology pass | Data validation passed |
| **G2 Resource** | No-edit round trip at declared equivalence; edits read back accurately; unrelated data preserved | Resources validated offline |
| **G3 Runtime** | Candidate boots; target text/layout/scenes, saves, and transitions pass on named environments | Listed scenarios verified in-game |
| **G4 Distribution** | Downloaded/extracted package installs, upgrades, recovers, and uninstalls cleanly; manifest matches tested payload | Listed release package verified |

Gates are cumulative for a supported release, but their records stay separate—unit-test counts never substitute for runtime coverage. Where byte-for-byte identity is not achievable, define canonical structural equivalence, list allowed differences, and verify runtime behavior. G1 must run game-specific token/encoding checks alongside any schema validator and compare IDs against the source inventory so a self-consistent partial catalog is not mistaken for full coverage.

## 3. Minimum test matrix

- **G0 (clean build):** supported manifest (including listed donor sets), wrong region/version, single-byte tamper, missing file, unlisted mixed discs, already-patched input. (G4 separately covers recognized installed states for repeat/repair/upgrade.)
- **G1:** missing/duplicate IDs, stale source review, `null` vs. intentional empty, token count/type/order, encoding failures, byte-length limits including terminators.
- **G2:** zero edits, single edit, multiple edits, shared strings, unknown bytes, offset/alignment/checksum consistency, truncated and malformed inputs.
- **G3:** cold boot, menus, dialogue/branching, long/multiline text, combat/HUD, loading and scene transitions, subtitles, old/new save reload, long-session and memory behavior.
- **G4:** clean install, repeated install, supported upgrade, conflict, interrupted install, insufficient disk space, uninstall, restore verification.

Choose representative contexts and critical paths from the resource inventory rather than convenience alone. Record each advertised build, locale, and runtime environment, keeping hardware and emulator evidence distinct. Derive numeric memory/performance limits from project measurements rather than universal guesses, and attribute a defect to the original game or emulator only after a baseline comparison (or mark attribution uncertain).

## 4. Coverage accounting

Maintain a versioned inventory covering text tables, executable constants, scripts, image text, video subtitles, dynamic/fallback text, and remaining unknown sources. Each unit carries a stable ID, type, location, scope (`included`, `excluded`, `undetermined`), exclusion reason, review state, and runtime evidence reference. Choose natural units per content type (strings for catalogs, assets/regions for images, cues/scenes for video) and report them separately.

For a frozen `included` inventory of `N` units:

- **Translation coverage** = units with intentional `translated` / `intentional_empty` / `keep_source` disposition / `N`
- **Review coverage** = units reviewed against the current source / `N`
- **Runtime coverage** = units observed on the candidate (including verified generated variants) / `N`

Report raw counts alongside percentages; `N = 0` is `not_applicable`, not `100%`. Always list `excluded` and `undetermined` counts next to the denominator. Keep-source and intentionally empty decisions require a reason and review, and do not count as missing translations. Residual source-language greps are heuristics only—they have false positives and miss image/dynamic text.

## 5. Release classifications

| Label | Required evidence |
|---|---|
| **Research / prototype** | Actual gate states and limitations; no claim of general playability |
| **Test release** | G0–G2 for changed resources, named G3 smoke cases, applicable installer checks; remaining gaps disclosed |
| **Supported release** | All required G0–G4 cases pass; critical/high-impact defects resolved; accepted lower-impact issues listed |
| **Complete for declared scope** | Supported release plus 100% translation and review coverage of included units; full declared runtime plan completed (with observed-unit coverage stated separately); exclusions and unknown discovery limits disclosed |

Known corruption or progression blockers disqualify a build from being described as usable, even as a test release. Completing a sampled runtime plan is not 100% observed-unit coverage, and "complete for declared scope" does not guarantee undiscovered resources do not exist. For standalone tools or doc baselines without game inputs/runtime, report document/tool checks separately (`G0–G4` are `not_applicable`). Closing a known issue requires a candidate-bound regression pass, not just a code commit.

## 6. Completion report template

```text
Candidate/source revision:
Package/payload SHA-256:
Supported inputs and runtime environments:
Changed resources and locales:
G0 / G1 / G2 / G3 / G4: state + evidence reference
Translation / review / runtime: numerator / denominator by content type
Excluded and undetermined inventory:
Open issues and accepted deviations:
Install/upgrade/recovery/uninstall result:
Exact completion claim justified by this evidence:
```

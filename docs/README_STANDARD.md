# README Authoring Standard

A good `README.md` is the shortest reliable entry point for its readers—not a development diary or a copy of every technical specification.

## 1. Establish facts first

Before drafting or revising `README.md`:

- Inspect the actual repository, release artifacts, build entry points, dependency locks, and test evidence.
- Identify the project state (`template`, `research`, `test release`, or `supported release`) and primary audience (players first for a released patch; developers first for a template or toolkit).
- Separate observed facts, untested behavior, and planned work. Never infer completion from a directory name, chat history, string count, or unit-test pass.
- Write in the repository's chosen language while keeping the engineering architecture locale-neutral.

## 2. Recommended section order

1. **Identity and status:** what the project is, target game/platform/locale, current release state, and key caveats.
2. **Player quick start:** exact supported inputs, real download location, backup/prerequisites, and numbered install/launch steps.
3. **Coverage and compatibility:** what is included, excluded, or untested; supported builds and runtime environments.
4. **Uninstall / upgrade:** concise tested recovery path and link to details.
5. **Build from source:** prerequisites, working directory, minimal verified commands, and expected output.
6. **Contribute:** translation/data entry point, tests, and required bug-report fields.
7. **Documentation map:** brief links to owning documents instead of duplicating detailed rules.
8. **Licensing and credits:** actual license split, asset boundaries, and upstream acknowledgements.

Omit sections that do not apply (e.g., replace player download instructions with adoption/check steps in a template). Keep critical caveats close to the affected quick-start step instead of burying them at the bottom.

## 3. Claims, commands, and links

- Anchor support and completion claims to [ACCEPTANCE.md](ACCEPTANCE.md) (or document/tool checks for templates and standalone tools). Avoid vague "fully supports" claims.
- Put every copyable command in a fenced code block with shell, working directory, and prerequisites stated.
- Run commands in a clean/disposable environment where practical and record inputs, outputs, and exit status. Clearly label any unexecuted or example command—never present it as verified, and never run destructive/install commands against live player data just to test prose.
- Remove template placeholders from player-ready instructions.
- Use relative links for repo docs and real URLs for releases/issues. Verify exact filename case, anchors, reference links, and image paths; note external links as unverified if unchecked.
- Match exact capitalization (`README.md`). Only publish badges whose targets exist and whose meanings are accurate.
- Ensure screenshots come from the described candidate; label mockups and reference images explicitly.
- Keep developer-machine absolute paths, secrets, transient logs, and empty marketing slogans out of `README.md`.

## 4. Keep it maintainable

- Keep commands owned by the build docs and detailed rules in their specialized documents; link rather than duplicate.
- Keep release history in release notes or a changelog, not above the quick start.
- Update instructions in the same change as behavior. Use concise headings, small tables, and numbered steps.
- The maintainer's in-game Chinese punctuation rule ([locales/zh-CN/STYLE.md](../locales/zh-CN/STYLE.md)) does **not** apply to ordinary README prose, though quoted game translations and translation examples must still follow it (with before/incorrect examples clearly labeled).
- Distinguish source archives from installable patches, link [KNOWN_ISSUES.md](KNOWN_ISSUES.md), and ask bug reporters for game version, patch version, locale, scene, reproduction steps, evidence, and unpatched-baseline behavior.

## 5. README acceptance checklist

- [ ] A new reader can tell immediately what the project is and whether it is playable now.
- [ ] Supported, untested, and unsupported inputs are clearly distinguished.
- [ ] Quick-start steps match current files and tested packages.
- [ ] Installation and recovery assumptions are explicit.
- [ ] Coverage statements match the inventory and verification level.
- [ ] All local links, exact path case, anchors, and images resolve; external links are verified or labeled.
- [ ] Recorded command outcomes include exit status; examples and unexecuted commands are labeled.
- [ ] Examples, placeholders, plans, and screenshots are accurately labeled.
- [ ] Detailed rules are linked instead of inconsistently duplicated.
- [ ] Licensing, credits, and bug-report guidance reflect actual contents.

> [!NOTE]
> This repository does not install the baseline `tools/check_docs.py` script; run a repo-appropriate link/case checker or record a manual review covering inline/reference links, images, exact case, and anchors.

## 6. Reusable AI prompt

```text
Write or revise this repository's README.md for its actual current state.
First inspect the repository instructions, build entry points, dependency files,
release artifacts and acceptance evidence. Follow docs/README_STANDARD.md.
Identify the reader and distinguish template/research/test-release/supported-release.
Keep verified facts, untested behavior and plans visibly separate.
Use the recommended reader-first order, omit irrelevant sections, and link to
the owning documents instead of copying their detailed rules.
Use only real commands, paths and URLs. Check exact path case, anchors and images.
Run relevant commands in disposable copies and record inputs, outputs and exit status;
label examples and untested steps. Do not invent releases, badges or game QA.
Use tool/document evidence for a template; use game acceptance evidence for a patch.
Keep ordinary README prose separate from the in-game punctuation policy; follow
that policy in quoted game translations and label incorrect/before examples.
Describe translation, review and runtime coverage separately with known scope.
Include tested installation, upgrade/recovery and developer entry points as applicable.
Preserve locale-neutral engineering and actual license/credit boundaries.
Check the README acceptance list, then report the changed sections, checks run,
literal results and remaining unknowns. Preserve unrelated user work.
```

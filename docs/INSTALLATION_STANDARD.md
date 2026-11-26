# Installation, Upgrade, and Recovery

This specification applies to installers, patch scripts, and documented manual installation workflows. Acceptance is governed by gate **G4** in [ACCEPTANCE.md](ACCEPTANCE.md).

## 1. Installation manifest

Record package version, locale, supported-input manifest, payload digests, and every relative target path. For each path, record:

- operation (`add`, `replace`, `remove`), expected before/after SHA-256, ownership, backup locator, and restore action;
- relevant settings changes, generated runtime files, and save-format/locale compatibility notes.

Keep per-installation backups so the only clean original is never overwritten by an already-patched file. Never modify player saves by default; any explicit migration requires its own backup and compatibility tests.

## 2. Transaction sequence

1. **Preflight:** resolve the installation root, validate all paths and supported input identities, check disk space and permissions, and confirm the game is closed if required.
2. **Plan:** surface intended changes and detect other mods, unknown versions, or partial installs before writing.
3. **Stage:** assemble payloads in an isolated location, verify outputs, and create verified backups.
4. **Commit:** apply the verified plan with a durable operation journal (a single-file atomic rename does not make a multi-file install atomic).
5. **Verify:** hash/read back installed files and run appropriate launch or resource checks.
6. **Recover:** on failure, resume or reverse only journaled operations, verify the restored state, and keep diagnostic logs.

Reject path traversal, absolute/drive-qualified target paths, symlink/reparse escapes, and case-colliding manifest entries. Confine every filesystem write to the resolved root or an explicitly chosen backup directory. Make repeat installs a verified no-op or explicit repair—never a blind second patch over unknown bytes—and stop with a clear report on unknown conflicts.

## 3. Upgrade and uninstall

- **Upgrades** validate the installed-version manifest and accept only documented source versions. Recognized patched hashes belong in the installed-state manifest (not the clean-original manifest), and regional donor files are permitted only as declared in the build profile. Verify compatibility of saves, custom glyph maps, and resource IDs across versions and locales.
- **Uninstalls** remove only owned added files and restore only owned replacements from verified backups. If a user or another mod modified a file after installation, report the conflict and preserve it instead of overwriting. Leave unrelated files, saves, and settings untouched, and restore individual settings rather than clobbering an entire config file.
- Record hashes before install, after install, and after recovery, and confirm restored baseline behavior with a smoke test.

## 4. Required test matrix

| Scenario | Expected outcome |
|---|---|
| Clean supported input | Payload installed and verified |
| Wrong input, unlisted mix, or unknown modification | Rejected before any writes |
| Repeated installation | Verified no-op or documented repair |
| Supported upgrade | New payload verified; backups remain valid |
| Unsupported upgrade / mod conflict | Explicit failure; existing state preserved |
| Missing or corrupt payload/backup | Preflight failure with no partial writes |
| Disk-full or permission error | Failure reported; journal supports recovery |
| Interruption after each commit step | Restart recovery reaches a consistent old or new state |
| Uninstall | Owned changes reversed; user/unrelated files preserved |
| File modified before uninstall | Conflict flagged without destructive overwrite |

Inject failures at multi-file write boundaries in disposable copies, record exact restored hashes and baseline behavior, and document recovery steps that work even if the installer itself is interrupted. Manual install guides must provide an equivalent backup/restore procedure and disclose limitations clearly.

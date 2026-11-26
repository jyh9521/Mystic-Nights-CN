# Build and Reproducibility Standard

This specification defines shared build requirements. Actual project inputs, commands, and outputs live in [BUILDING.md](../BUILDING.md); input-identity rules live in [LOCALIZATION_STANDARD.md](LOCALIZATION_STANDARD.md); verification gates live in [ACCEPTANCE.md](ACCEPTANCE.md).

## Project build metadata

[BUILDING.md](../BUILDING.md) owns the concrete game/platform/region/disc/build identities, supported-input manifest, locales/adapters, dependency locks, working directory, locked fonts (with hashes and licenses), CLI entry points, output filenames, and reproducibility comparator. Keep those values verified and clearly separate historical commands from current ones.

- Pin external tools by exact version, source, digest, and options—including font rasterizers or encoders that affect output bytes.
- Keep machine-local paths in an ignored config file (with a tracked example) and support quoted Unicode paths and spaces.
- Document OS/architecture prerequisites and any unavoidable manual steps with exact inputs and outputs.

## Build pipeline

1. Validate dependencies and the supported-input manifest, then create an isolated working copy.
2. Extract resources deterministically, recording extraction source and stable IDs.
3. Merge and validate translations against [DATA_CONTRACT.md](DATA_CONTRACT.md).
4. Generate fonts and localized assets per [ASSET_LOCALIZATION.md](ASSET_LOCALIZATION.md).
5. Rebuild resources, apply version-bound executable patches, and update dependent metadata.
6. Read outputs back and compare intended vs. unintended changes.
7. Assemble only allowlisted release files, notices, and install instructions.
8. Emit content hashes and a build manifest, then test the actual package through G4.

Always validate translations before writing runtime assets, fail fast on fatal errors, and never let stale outputs masquerade as a fresh build. Prefer one clear documented entry point; never put hypothetical CLI commands into player instructions.

## Reproducibility

Keep ordering, locale, normalization, timestamps, random seeds, compression, and font settings deterministic wherever practical. Pin dependencies and declare every external or manual input. Before any supported release, rebuild in a fresh directory from documented inputs only—and build twice when claiming deterministic output. Declare byte-identical, normalized-structural, or scenario-tested functional equivalence with an actual comparison; if timestamps differ, isolate those exact bytes instead of ignoring all binary diffs.

## Build and release records

Record source revision/tree hash, input manifest, locale/config digest, dependency versions, exact command, exit status, validation report, and output hashes.

- Separate public synthetic-fixture tests from private-input integration tests.
- CI may run synthetic tests publicly, but must never upload game assets or restricted artifacts as logs or build outputs.
- Never report private-input or runtime checks as passed when CI only executed fixtures.
- Always test the extracted release archive, not just the developer's build directory. (See [INSTALLATION_STANDARD.md](INSTALLATION_STANDARD.md) for installation requirements.)

## Troubleshooting

Link recurring build failures to [PITFALLS.md](PITFALLS.md) with the failing command, concrete diagnostic (expected vs. actual identity, missing dependency, encoding error, failing resource/ID, or output mismatch), and verified fix.

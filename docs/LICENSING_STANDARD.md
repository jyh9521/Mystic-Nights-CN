# Component Inventory and Attribution Standard

Actual licensing terms and attribution notices for this repository live in [LICENSING.md](../LICENSING.md), `LICENSE`, and [LICENSE-translations.md](../LICENSE-translations.md).

## Component and release inventory

For every bundled or referenced component, record path, source URL, author, pinned version/commit, license identifier, notice location, local modifications, and redistribution decision:

- Track code, fonts, tools, documentation, translations, image layers, and generated media separately.
- In mixed translation files, distinguish original game text from contributor translations—a project license never grants rights over the underlying game content.
- For generated outputs, inspect both the output contents and input terms; running a build script does not automatically confer redistribution rights.
- Prefer reproducible transformations and locally generated payloads whenever original game assets must remain user-supplied.
- Never commit complete proprietary executables, archives, media, or fonts without explicit permission.
- Apply the same inventory audit to release packages and CI artifacts, not just the Git tree.
- Ship required attribution notices with releases, and document uncertain components rather than treating them as freely redistributable.

## Upstream attribution and contributions

- Preserve upstream notices and compatible licensing, including source-available or EULA terms where applicable.
- Document what was reused vs. independently verified, crediting reverse-engineering discoveries as well as code.
- Contributors submit work under the governing license for the relevant material.
- Record project-specific overrides by path/material and governing notice without implying that local wording overrides third-party rights.

# Fonts, Artwork, and Media Localization

These guidelines supplement [DATA_CONTRACT.md](DATA_CONTRACT.md) and [ACCEPTANCE.md](ACCEPTANCE.md). Apply only the modules relevant to the game.

## 1. Font and dynamic-character coverage

Required glyph coverage is the union of:

- translated display text, verified control-code expansions, and formatted UI values;
- intentionally retained source text and reachable fallback strings;
- numerals, signs, units, runtime substitutions, and supported player-input characters;
- text loaded from compatible saves, optional resources, and supported locale switching.

Distinguish static and dynamic character sources. For open input spaces, document supported ranges, fallback/rejection behavior, and tests rather than claiming exhaustive coverage from a static corpus. Collect glyph needs from parsed display text (not raw markup syntax alone), and verify decoding, character map, glyph generation, metrics, measurement, wrapping, and rendering together.

Record font file, hash, license, weight/size, rasterizer version/options, atlas layout, glyph-map order, baseline, line height, advance widths, side bearings, kerning, proportional/fixed-width behavior, and measurement/rendering scales. Preserve stable custom glyph IDs across updates whenever saves or external resources depend on them; otherwise document and test a migration. Test fallback selection, combining sequences, and missing-glyph handling; enable script-specific shaping, BiDi layout, or grapheme-aware logic only where required. Chinese line breaking and the maintainer's sentence-ending rule ([locales/zh-CN/STYLE.md](../locales/zh-CN/STYLE.md)) are separate concerns.

### Font acceptance

Check required characters before packaging, then inspect actual runtime glyphs, spacing, clipping, and legibility at supported scales—covering long strings, punctuation, fallback text, dynamic counters, and player/save names. Measure atlas, memory, and performance impact against project thresholds; static glyph presence never proves correct runtime rendering.

## 2. Image text and texture replacements

Inventory every image-text region by stable asset ID, source hash, text meaning/role, and target locale. Preserve editable layers, vector/text sources, or a reproducible generation recipe along with fonts and dependencies. Where original game artwork is needed as a base, generate outputs locally from documented inputs instead of relying on unexplained edited bitmaps.

The **design brief** captures:

- lettering family/weight, outline, shadow, texture, and decorative effects;
- position, alignment, scale, perspective, and relationship to surrounding art;
- background reconstruction and preservation of non-text elements;
- native vs. HD replacement relationships, naming/hash lookup, and scaling strategy;
- approved deviations where strict style matching hurts readability.

The **technical recipe** captures dimensions, pixel/palette format, alpha semantics, color space, mipmaps, compression, swizzle, and container metadata. Verify every modified mip level and alpha edge—a clean preview PNG does not prove valid in-game texture output. Treat AI-generated imagery as an editable draft requiring explicit review of spelling, glyph shapes, and non-text integrity.

### Image acceptance

Keep native-scale source/target side-by-side comparisons alongside an in-game screenshot of the final candidate. Review brief fidelity, spelling, legibility, placement, transparency, seams, and unchanged surrounding art. Track asset/region coverage separately from string coverage; OCR aids discovery but cannot prove complete coverage.

## 3. Subtitles, video, and audio references

Keep editable text, timing, and styling independent from rendered video wherever practical. Record cue IDs, frame/time base, frame rate, duration, speaker, text role, max lines, safe area, and reading-speed limits. Verify actual playback for onset/offset, overlaps, clipping, and A/V sync (including after remuxing or re-encoding).

Record codec/container, encoder version/options, bitrate, dimensions, sample rate, channel layout, and platform limits; verify duration, frame count, and sync. Preserve audio/event IDs unless their mapping is verified so display-name changes never break voice lookup. Narrative subtitles and dialogue follow their language style; system-message subtitles remain `other`.

## 4. Evidence record

For each module, record source hash, editable source/recipe, tool versions, output hash, affected IDs, comparison media, runtime configuration, reviewer, and gate result. Follow [LICENSING.md](../LICENSING.md) for redistribution decisions and keep restricted comparison media out of public release packages.

# Changelog

## [Unreleased]

## [0.2.8] - 2026-12-04

### Changed

- Publish the TypeScript package through GitHub Actions using npm Trusted Publishing.
- Document how to trigger, verify, and retry an automated release.

## [0.2.7] - 2026-12-03

### Changed

- Rebrand: `aiperceivable` → `apstack` (updated package metadata and repository URLs).

## [0.2.6] - 2026-12-01

### Added

- `release.sh --account NAME` / `GITHUB_ACCOUNT` / `"apdev".github_account`
  selects the `gh` login that publishes the GitHub release; the token is used
  for that run only and the header prints `GitHub user: NAME`.
- An account that is not logged in aborts before any step, instead of skipping
  the release silently.
- `release.sh` auto-derives the git tag prefix from the package's relative path
  under the repository root (e.g. `typescript/vX.Y.Z` in `apcore`/`apdev`,
  `cli/typescript/vX.Y.Z` in `apcore-surfaces`), falling back to `typescript` at
  the repository root.
- Override tag prefix via `TAG_PREFIX` env var (including `TAG_PREFIX=""` for
  bare `vX.Y.Z` tags) or `"apdev".tag_prefix` in `package.json`; override
  GitHub release title via `RELEASE_TITLE`.

### Changed

- Default GitHub release title and annotated git tag message changed from
  `Release <version>` to `<project> (TypeScript) v<version>` for clear
  identification in multi-package and multi-language monorepos.
- `release.sh` header banner now prints the resolved `Tag` and `Release` title.

### Fixed

- `owner/repo` is parsed from any remote form, including per-account SSH
  aliases such as `git@github-work:owner/repo.git`; the old parser only stripped
  a `github.com` prefix and handed `gh release create` an unusable value.

## [0.2.5] - 2026-11-18

### Changed

- Refresh the development toolchain to `vitest` 5.1.0. No public API changes.

## [0.2.3] - 2026-03-22

### Changed
- Rebrand: aipartnerup → aiperceivable

## [0.2.0] - 2026-02-25

### Added

- Custom charset support via shared JSON definition files (`shared/charsets/`)
- `loadCharset(nameOrPath)` — load a bundled preset (e.g. `chinese`) or custom JSON file
- `resolveCharsets(charsetNames, charsetFiles)` — merge base + extra charsets with deduplication
- Bundled charset presets: `base`, `chinese`, `japanese`, `korean`
- CLI `--charset` flag (repeatable) to enable preset charsets
- CLI `--charset-file` flag (repeatable) to load custom charset JSON files
- `APDEV_EXTRA_CHARS` environment variable — comma-separated charset names or file paths, used as fallback when no CLI args provided
- `check-chars`: Block Elements (U+2580-U+259F) and Braille Patterns (U+2800-U+28FF) to default allowed ranges
- Exported `isDangerousChar` from public API (`index.ts`)
- Exported `RangeEntry`, `DangerousEntry`, `CharsetData` interfaces

### Changed

- Character ranges and dangerous codepoints now loaded from `charsets/base.json` instead of hardcoded constants
- `checkFile()` and `checkPaths()` accept optional `extraRanges` and `dangerousMap` params for custom charset support
- `isAllowedChar()` now excludes dangerous codepoints (Trojan Source vectors) even though they fall within the General Punctuation allowed range
- `typescript` moved from `dependencies` to optional `peerDependencies` — build output reduced from 9.50 MB to 17.88 KB
- Commander.js `--yes` option syntax fixed to `-y, --yes`

### Fixed

- `isAllowedChar()` previously returned `true` for dangerous codepoints (U+200B, U+202E, etc.) because they fall within the General Punctuation range (U+2000-U+206F)
- `checkFile()` now uses lazy-loaded cache instead of re-parsing `base.json` on every call
- Error details now included in file read failure messages

## [0.1.0] - 2026-02-16

### Added
- Initial TypeScript port of apdev development tools
- `check-chars` - Validate files contain only allowed characters (ASCII + emoji + technical symbols)
- `check-imports` - Detect circular imports in JS/TS packages using TypeScript compiler API
- `release` - Interactive release automation (build, tag, GitHub release, npm publish)
- Configuration loading from `package.json` `"apdev"` field
- CLI with Commander.js
- Full test suite with Vitest

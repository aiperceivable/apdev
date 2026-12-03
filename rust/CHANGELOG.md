# Changelog

All notable changes to apdev-rs will be documented in this file.

## [Unreleased]

## [0.2.4] - 2026-12-03

### Changed

- Rebrand: `aiperceivable` → `apstack` (updated package metadata and repository URL).

## [0.2.3] - 2026-12-01

### Added

- `release.sh` Step 7 now detects Cargo workspaces (`[workspace]` in
  `Cargo.toml`) and publishes all workspace crates in dependency order via
  `cargo publish --workspace` (Cargo 1.90+), with a fallback for older Cargo
  versions that publishes workspace members before the root crate.

## [0.2.2] - 2026-12-01

### Added

- `release.sh --account NAME` / `GITHUB_ACCOUNT` /
  `[package.metadata.apdev] github_account` selects the `gh` login that
  publishes the GitHub release; the token is used for that run only and the
  header prints `GitHub user: NAME`.
- An account that is not logged in aborts before any step, instead of letting
  `gh` fail later.
- `release.sh` auto-derives the git tag prefix from the crate's relative path
  under the repository root (e.g. `rust/vX.Y.Z` in `apcore`/`apdev`,
  `a2a/rust/vX.Y.Z` in `apcore-surfaces`), falling back to `rust` at the
  repository root (compatible with `apexe`).
- Override tag prefix via `TAG_PREFIX` env var (including `TAG_PREFIX=""` for
  bare `vX.Y.Z` tags) or `[package.metadata.apdev] tag_prefix` in `Cargo.toml`;
  override GitHub release title via `RELEASE_TITLE`.

### Changed

- Default GitHub release title and annotated git tag message changed from
  `Release <version>` to `<project> (Rust) v<version>` for clear
  identification in multi-package and multi-language monorepos.
- `release.sh` header banner now prints the resolved `Tag` and `Release` title.
- `Cargo.lock` is committed: `apdev-rs` is a binary crate, so the lockfile is
  what makes CI builds reproducible.
- `resolve_charsets` returns a named `Charsets` type, clearing the
  `clippy::type_complexity` warning; `cargo fmt` applied across the crate.

### Fixed

- `owner/repo` is parsed from any remote form, including per-account SSH
  aliases such as `git@github-work:owner/repo.git`; the old parser only stripped
  a `github.com` prefix and handed `gh release create` an unusable value.
- Removed an unused `TAG_URL_ENCODED` variable (shellcheck SC2034).

## [0.2.1] - 2026-03-22

### Changed
- Rebrand: aipartnerup → aiperceivable

## [0.1.0] - 2026-03-13

### Added

- **check-chars**: Character validation for source files
  - ASCII + emoji + technical symbols (arrows, box-drawing, math operators)
  - Dangerous invisible/bidi character detection (Trojan Source - CVE-2021-42574)
  - Comment-aware checking for `.rs`, `.py`, `.js`, `.ts`, `.tsx`, `.jsx` files
  - Built-in charset presets: `chinese`, `japanese`, `korean`
  - Custom charset JSON file support
  - `APDEV_EXTRA_CHARS` environment variable fallback
  - Automatic directory walking with configurable skip lists
  - Default project paths: `src/`, `tests/`, `examples/`, and config files
- **release**: Interactive release automation for crates.io
  - Auto-detect project name from `Cargo.toml` and GitHub repo from git remote
  - Step-by-step menu: version verify, test, build, tag, GitHub release, publish
  - Silent mode (`--yes`) for CI/CD
- Pre-commit hook integration via `language: system`

### Removed

- `check-imports` command (Python-specific, not applicable to Rust projects)
- `config.rs` / `pyproject.toml` config loader (no longer needed)
- `toml` dependency

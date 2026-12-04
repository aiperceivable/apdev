# apdev

General-purpose development tools for TypeScript/JavaScript projects - character validation, circular import detection, and more.

## Installation

```bash
pnpm add -D apdev-js
# or
npm install --save-dev apdev-js
```

## Available Tools

### check-chars

Validate files contain only allowed characters (ASCII + emoji + technical symbols).

```bash
npx apdev check-chars src/**/*.ts
```

### check-imports

Detect circular imports in a JS/TS package.

```bash
npx apdev check-imports --package mylib --src-dir src
```

### release

Interactive release automation (build, tag, GitHub release, npm publish).

```bash
npx apdev release
npx apdev release 1.0.0
```

## Configuration

Add an `"apdev"` field to your `package.json`:

```json
{
  "apdev": {
    "base_package": "mylib",
    "src_dir": "src",
    "github_account": "work-account"
  }
}
```

With configuration, you can run `check-imports` without flags:

```bash
npx apdev check-imports
```

`github_account` is the `gh` login that publishes the GitHub release. Leave it
out to use whichever account `gh` has active. See [Releasing as a second GitHub
account](#releasing-as-a-second-github-account).

## Integration with lint-staged / Husky

Add character checking as a pre-commit hook:

```json
{
  "lint-staged": {
    "*.{ts,tsx,js,jsx}": ["apdev check-chars"]
  }
}
```

## Programmatic API

```typescript
import {
  isAllowedChar,
  checkFile,
  checkPaths,
  checkCircularImports,
  loadConfig,
} from "apdev-js";

// Check a single character
isAllowedChar("A"); // true
isAllowedChar("\u4E2D"); // false (CJK)

// Check a file
const problems = checkFile("src/index.ts");

// Detect circular imports
const exitCode = checkCircularImports("src", "mylib");
```

## Development

Prerequisites: Node.js >= 18, pnpm.

```bash
cd typescript
pnpm install              # Install dependencies
pnpm build                # Build (ESM + CJS + types)
pnpm test                 # Run tests
pnpm lint                 # Lint
pnpm format               # Format
```

### Publish apdev-js from GitHub Actions

Update the version in `typescript/package.json` and add its changelog entry. Push the
commit to `main`, then open **Actions → Publish apdev-js → Run workflow**. Select
`main` and enter the stable version and full commit SHA. To publish on merge, open a
PR from the same repository's `release/apdev-js` branch into `main` with the version
change. Ordinary pushes to `main` run CI.

The workflow tests and packs the selected commit, uploads the tested tarball to npm,
and compares npm's integrity with the tarball digest. It installs the exact published
version and checks the CLI before creating `typescript/vX.Y.Z` and a GitHub Release.
Stable versions are published under npm `latest`.

#### Set up npm Trusted Publishing once

1. Put `.github/workflows/publish-apdev-js.yml` on `main`. In GitHub, open
   **Settings → Environments** and create `npm`. Allow deployments from `main`
   and leave required reviewers disabled for unattended publishing.
2. In the npm settings for `apdev-js`, add a GitHub Actions Trusted Publisher.
   Set the organization to `apstack`, repository to `apdev`, workflow filename to
   `publish-apdev-js.yml`, and environment to `npm`. Enable **Allow npm publish**.
3. Complete the first successful publish within two days of creating the binding.
   Keep account 2FA enabled. The workflow uses OIDC, so each release runs without
   an npm web approval or an `NPM_TOKEN` secret.

See [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/) for the
binding requirements.

#### Retry a release

Use **Re-run failed jobs** on the original Actions run. If npm already has the version
with matching integrity, the workflow skips the upload and continues. If you start a
new run, enter the same version and original commit. When that commit differs from
the run's event commit, the workflow omits npm's automatic provenance to avoid linking
the tarball to the wrong source. A registry digest mismatch or a tag pointing to a
different commit stops the release.

### Release from a local checkout

Requires npm authentication (`~/.npmrc`) and GitHub CLI (`gh`).

```bash
./release.sh              # Use version from package.json
./release.sh 0.2.0        # Specify version
./release.sh --yes        # Silent mode (CI/CD)
./release.sh --account work-account   # Publish the GitHub release as that gh login
```

The script will: verify version → clean → build → pack check → git tag → GitHub release → npm publish.

### Releasing as a second GitHub account

`git push` follows the remote (for example a per-account SSH alias), but `gh`
has a single active login. `--account NAME` / `GITHUB_ACCOUNT` /
`"apdev".github_account` in `package.json` select the login that creates the
release:

```bash
gh auth login --git-protocol ssh     # once per account, gh keeps both
gh auth status                       # both listed, one active
```

The token is resolved with `gh auth token --user NAME` and exported for that run
only, so the machine-wide active account is never switched. An account that is
not logged in aborts before any step runs, and the header prints
`GitHub user: NAME` next to the repository.

## License

Apache-2.0

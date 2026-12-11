# F0 — Repository setup

**Purpose:** a repository in which later features can be tested and published safely.

**User workflow:** none (developer-facing). **Controls:** none. **API:** none.

**Contents:** `backend/` Python package, `.gitignore`, `.gitattributes`, GitHub Actions workflow
(lint, type check, tests on Ubuntu and Windows), project logs under `docs/`.

**Errors to prevent:** committing secrets, virtual environments, `node_modules` or build output.

**Acceptance criteria**
1. `git check-ignore` matches every secret and build path listed in the test.
2. The package imports and declares a version.
3. Lint, type check and tests pass locally; the CI workflow runs on push.

**Not included:** a `LICENSE` file. Granting a licence is the owner's decision and is still open.

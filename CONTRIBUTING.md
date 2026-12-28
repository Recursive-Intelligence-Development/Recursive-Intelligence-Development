# Contributing to RID

Thank you for your interest in Recursive Intelligence Development (RID). Contributions are welcome for documentation, tests, bug fixes, research prototypes, tooling, and implementation work.

RID Architecture is the research identity; RIDPy is its Python implementation. Keep those concepts distinct, and keep experimental work clearly separated from supported package surfaces.

## Before opening an issue

- Search existing issues and pull requests to avoid duplicates.
- For defects, include the affected version or commit, Python version, operating system, expected behaviour, actual behaviour, and a minimal reproduction.
- Do not publish credentials, private data, unpublished vulnerability details, or copyrighted datasets you do not have permission to share.

## Development setup

Use Python 3.10–3.14 for the supported qualification matrix. From the repository root:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --disable-pip-version-check -r packages/rid-v3-core/tools/requirements.txt
```

Install the V3 package locally when working on it:

```bash
python -m pip install ./packages/rid-v3-core
```

## Tests and checks

Run the checks relevant to the files you changed. For V3 package changes:

```bash
python packages/rid-v3-core/tools/check_source_parity.py
python packages/rid-v3-core/tools/audit_dependencies.py
python packages/rid-v3-core/tools/release_readiness.py .
cd packages/rid-v3-core
python -m pytest -q tests
```

For packaging changes, also build and inspect both distribution artifacts using the package's documented release-audit tools. Do not report a check as passing unless it was actually run and its result is available.

CI is the source of truth for the supported Python matrix. Local environments need not have every supported interpreter installed.

## Engineering expectations

- Prefer small, focused changes with tests that reproduce the intended behaviour.
- Preserve backwards compatibility unless the change explicitly updates a documented contract.
- Do not introduce mandatory third-party numerical, autodiff, or ML runtimes into the RID V3 core.
- Keep optional dependencies optional and document the feature boundary.
- Avoid unrelated refactors, generated files, vendored dependencies, and changes to frozen V2 sources unless the task explicitly requires them.
- Document limitations and failure modes; do not overstate performance, security, scientific validity, or production readiness.
- Use clear names, type annotations where useful, deterministic tests, and actionable error messages.
- Never commit secrets, tokens, local environment files, build outputs, or user data.

## Pull requests

1. Create a focused branch from the current `main`.
2. Explain the problem, approach, scope, and any compatibility impact.
3. Link related issues and include tests or reproducible evidence.
4. Update documentation and changelog entries when user-visible behaviour or release contracts change.
5. Keep CI green and resolve merge conflicts before requesting integration.
6. Clearly label experimental or incomplete work; do not imply it is stable.

A maintainer may request changes or additional evidence. No contribution is guaranteed to be accepted or merged. The repository does not impose a blanket requirement for a separate human-review gate in automated qualification; project-specific governance and branch-protection settings still apply.

## Commit messages

Use concise, imperative messages. Conventional Commit prefixes are welcome, for example:

- `fix: handle empty tensor views`
- `feat: add provider metadata validation`
- `test: qualify clean-install coexistence`
- `docs: clarify experimental API boundaries`

## Licensing

By submitting a contribution, you agree that it may be distributed under the repository's Apache License 2.0, subject to the license terms. You retain copyright in your contribution. Do not submit material that you cannot legally contribute.

## Security reports

Do not file security vulnerabilities as public issues. Follow [SECURITY.md](SECURITY.md) and use GitHub's private vulnerability reporting when available.

## Questions

For project questions, use GitHub Issues with the appropriate question label when available. Keep discussions technical, respectful, and relevant to RID.

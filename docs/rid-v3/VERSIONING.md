# RID V3 Core Versioning Policy

## Identity

RID V3 is the third major generation of the RID architecture. The `ridpy` distribution provides the version manager (`import ridpy` for exact installed-version selection) and the V3 implementation through the public `rid.*` namespace. The separately named `ridpy-v2` distribution supplies the preserved V2 compatibility provider. Model APIs, examples, and application imports use `rid.*`, not internal versioned namespaces.

## Stable version line

Stable RID V3 Core releases use semantic versions in the `3.x.y` line:

- `3.0.0`: first stable RID V3 Core release.
- `3.0.y`: backward-compatible fixes to the 3.0 feature line.
- `3.1.0`: compatible feature release adding the validated application-facing `rid.tools` function-tool API and the public `rid.tools` package surface.
- `3.2.0`: previously published stable release; its package artifact predates the public V3 module migration to `rid.*`.
- `3.3.0`: release candidate aligning the published distribution with the unified public `rid.*` module namespace.
- `3.x.0`: subsequent backward-compatible feature releases.
- `4.0.0`: a future major release with an intentional compatibility break.

The major component communicates the RID generation. The minor component communicates compatible feature evolution. The patch component communicates compatible fixes.

## Historical experimental releases

The published `0.1.0` and `0.1.1` artifacts remain historical experimental releases. They are not aliases for `3.0.0`, and their version metadata must not be rewritten. The active stable release target is the V3 `3.x.y` line. The V2 `2.0.0` compatibility provider remains separately installable and is not part of the V3 3.x release line.

Historical PyPI artifacts are separate from repository cleanup. PyPI yanking is a non-destructive alternative and currently applies to whole releases; deletion is permanent, irreversible, and can break downstream pinned installs. GitHub repository changes do not delete, yank, or otherwise alter PyPI releases. No PyPI action is performed by this release-preparation PR. See the [PyPI yanking policy](https://docs.pypi.org/project-management/yanking/) and [PyPI deletion guidance](https://docs.pypi.org/project-management/troubleshooting/).

## Stable release qualification contract

Every stable `3.x.y` release must complete and verify the stable-release qualification contract before publication. At minimum, release preparation must:

1. Verify the V3 provider, public version dispatcher, and separately packaged V2 compatibility provider retain their documented package boundaries.
2. Define and freeze the supported top-level public API and compatibility contract.
3. Document advanced experimental APIs and all known implementation/security/performance exclusions.
4. Pass the supported Python 3.10–3.14 qualification matrix and the full V3 prototype/storage integration tests.
5. Verify clean installation and operation from built wheel and source distribution.
6. Complete dependency, artifact, provenance, license inventory, and SBOM checks.
7. Verify release notes, package metadata, tag, and protected publisher workflow all agree on the exact `3.x.y` release version.

A candidate release must not be tagged or published as stable until those conditions are met. This gate applies to the candidate version and does not retroactively change the status of previously published releases.

## Release naming

The first stable RID V3 Core release used the Git tag `v3.0.0` and PyPI version `3.0.0`. Every subsequent stable feature or patch release uses a matching `v3.x.y` tag and PyPI version. The 3.3.0 release candidate targets `ridpy==3.3.0` and tag `v3.3.0`; it is not yet tagged or published. The canonical user installation command is version-agnostic and always targets the latest stable release:

```bash
pip install ridpy
```

Use an exact pin such as `pip install "ridpy==3.2.0"` only when a specific published version is intentionally required for reproducibility or compatibility. Future release documentation must keep `pip install ridpy` as the default command.

The protected publisher accepts only stable `v3.x.y` tags. The version dispatcher selects the newest installed stable provider by default; users may select an exact installed provider with `ridpy.use("2.0.0")` before accessing the API. No tag, GitHub Release, or PyPI publication is created as part of release preparation without explicit authorization.

# RID V3 Core Versioning Policy

## Identity

RID V3 is the third major generation of the RID architecture. Its separately installable Python distribution is named `rid-v3-core` and uses the `rid_v3` import namespace. RIDPy V2 remains a separate distribution (`ridpy`) with the `rid` namespace.

## Stable version line

Stable RID V3 Core releases use semantic versions in the `3.x.y` line:

- `3.0.0`: first stable RID V3 Core release.
- `3.0.y`: backward-compatible fixes to the 3.0 feature line.
- `3.x.0`: backward-compatible feature releases.
- `4.0.0`: a future major release with an intentional compatibility break.

The major component communicates the RID generation. The minor component communicates compatible feature evolution. The patch component communicates compatible fixes.

## Historical experimental releases

The already-published `0.1.0` and `0.1.1` releases remain historical experimental releases. Their tags, package artifacts, and metadata must not be renamed or rewritten. They are not aliases for `3.0.0`.

The current `0.1.1` package remains experimental. Adopting this policy does not automatically make the implementation stable and does not authorize a stable release.

## Conditions for 3.0.0

The `3.0.0` release must be created only after the project has explicitly completed and verified its stable-release qualification. At minimum, release preparation must:

1. Define and freeze the supported public API and compatibility contract.
2. Complete the intended RID V3 core functionality and document known exclusions.
3. Pass the required supported-Python test matrix and package-boundary tests.
4. Verify clean installation and operation from built wheel and source distribution.
5. Complete dependency, artifact, provenance, and SBOM checks.
6. Verify release notes, package metadata, tag, and publisher workflow all agree on `3.0.0`.
7. Keep RIDPy V2 packaging, dependencies, manifests, and publisher workflow isolated and unchanged.

Until those conditions are met, the repository may continue to publish experimental development versions only under an explicitly documented pre-stable policy. No `3.0.0` tag or PyPI artifact should be created merely to reflect the generation name.

## Release naming

The Git tag and GitHub Release for the first stable RID V3 Core release will be `v3.0.0`. The PyPI distribution version will be `3.0.0`, installed as:

```bash
python -m pip install "rid-v3-core==3.0.0"
```

RIDPy V2 remains independently versioned and is not renamed or upgraded as part of this policy.

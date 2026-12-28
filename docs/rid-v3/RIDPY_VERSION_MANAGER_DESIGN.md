# RIDPy Version Manager Design

**Status:** Approved interface; implementation design
**Target:** RIDPy 3.x and subsequent releases

## Public interface

The default import selects the newest stable RIDPy implementation installed in the active Python environment:

```python
import ridpy

print(ridpy.__version__)
```

An application may select an exact installed release before using RIDPy APIs:

```python
import ridpy

ridpy.use("2.0.0")
print(ridpy.__version__)  # 2.0.0
```

The version string is exact. An unavailable version raises `VersionNotInstalledError`; it must never silently fall back to another version. An invalid version string raises `ValueError`.

## Packaging constraint

Python environments normally allow only one installed distribution with a given distribution name. Installing `ridpy==2.0.0` and `ridpy==3.0.0` with pip does not provide two coexisting installations: one installation replaces the other. Therefore, the version manager must not pretend that multiple releases can coexist merely because multiple wheel files were downloaded.

The supported coexistence model is:

- `ridpy`: the public dispatcher and default implementation provider (initially the 3.x line).
- Additional version-provider distributions use distinct distribution names, for example `ridpy-v2`, and distinct import packages, for example `ridpy_v2`.
- Each provider registers an entry point in the `ridpy.versions` group. The entry-point value identifies its implementation package and its exact PEP 440 version.
- The dispatcher discovers only installed providers through `importlib.metadata`. It does not access the network or install packages at import time.

The exact provider-distribution naming and migration plan for historical releases must be completed before claiming that 2.x and 3.x can coexist. The 2.0.0 provider must be packaged and tested separately; it must not be inferred from the old `ridpy` distribution metadata.

## Resolution rules

1. Bare `import ridpy` discovers installed, stable providers and selects the highest version according to PEP 440 ordering.
2. `ridpy.use("x.y.z")` selects only an exact installed provider version.
3. Pre-releases and development releases are excluded from default selection unless a future explicit opt-in API is approved.
4. No network requests, automatic pip operations, or background downloads occur during import or selection.
5. If no provider is available, raise a clear installation error.
6. Selection must happen before importing RIDPy submodules or creating RIDPy objects. Once the public API has been used, changing implementations is rejected with a clear `VersionSelectionLockedError`. This prevents mixed classes, modules, and runtime state.
7. Version-specific submodule imports must resolve inside the selected provider, not a different installed provider.
8. The selected version is exposed as `ridpy.__version__`; the selected provider's documented public API is re-exported from `ridpy`.

## Required errors

- `VersionNotInstalledError`: exact requested version is not installed.
- `VersionSelectionLockedError`: a switch is attempted after the active implementation has been used.
- `NoInstalledVersionError`: no eligible stable provider is installed.

## Required qualification

- Default selection chooses the highest installed stable provider.
- Exact selection chooses the requested installed provider.
- Missing versions fail without changing the active provider.
- Pre-releases are not selected by default.
- Conflicting or duplicate provider registrations fail deterministically.
- Switching after API use is rejected.
- Public submodules resolve from the selected provider.
- Importing and selecting versions never invokes pip, opens network connections, or downloads code.
- Test isolated environments containing one provider, multiple providers, and no providers.
- Test the supported Python matrix and wheel/sdist installation paths.

## Release boundary

This design does not change the current `ridpy==3.0.0` release candidate or PR #363. The existing public namespace work should qualify independently. Version-manager implementation and side-by-side provider packaging require a separate implementation PR and complete test evidence. Do not claim `ridpy.use("2.0.0")` works until a real 2.0.0 provider package is built, installed alongside the dispatcher, and tested.

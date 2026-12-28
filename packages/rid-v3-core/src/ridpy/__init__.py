"""RIDPy public version dispatcher.

Only installed provider entry points are considered. Importing this module never
performs network access, package installation, or code downloads.
"""
from __future__ import annotations

from importlib import import_module, metadata, util
import re
import sys
from types import ModuleType
from typing import Any


class VersionManagerError(RuntimeError):
    """Base class for RIDPy version-manager errors."""


class VersionNotInstalledError(VersionManagerError):
    """Raised when an exact RIDPy version is not installed."""


class VersionSelectionLockedError(VersionManagerError):
    """Raised when switching after the selected implementation has been used."""


class NoInstalledVersionError(VersionManagerError):
    """Raised when no eligible stable RIDPy provider is installed."""


class ProviderRegistrationError(VersionManagerError):
    """Raised for duplicate, malformed, or inconsistent provider metadata."""


_VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*)){1,3}$")
_PROVIDER_GROUP = "ridpy.versions"
_provider: ModuleType | None = None
_selected_version: str | None = None
_locked = False


def _stable_key(value: str) -> tuple[int, ...] | None:
    """Return a numeric stable-version key; reject prereleases and local labels."""
    if not isinstance(value, str) or not _VERSION_RE.fullmatch(value):
        return None
    return tuple(int(part) for part in value.split("."))


def _discover() -> dict[str, Any]:
    entries = metadata.entry_points()
    selected = entries.select(group=_PROVIDER_GROUP) if hasattr(entries, "select") else entries.get(_PROVIDER_GROUP, ())
    providers: dict[str, Any] = {}
    for entry in selected:
        if entry.name in providers:
            raise ProviderRegistrationError(
                f"Multiple installed RIDPy providers register version {entry.name!r}."
            )
        if _stable_key(entry.name) is not None:
            providers[entry.name] = entry
    return providers


def _load(version: str, entry: Any) -> ModuleType:
    try:
        module = entry.load()
    except Exception as exc:
        raise ProviderRegistrationError(
            f"RIDPy {version} is registered but its provider could not be imported: {exc}"
        ) from exc
    actual = getattr(module, "__version__", None)
    if actual != version:
        raise ProviderRegistrationError(
            f"RIDPy provider metadata says {version}, but {entry.value} reports {actual!r}."
        )
    if not hasattr(module, "__path__"):
        raise ProviderRegistrationError(
            f"RIDPy {version} provider {entry.value!r} is not a package."
        )
    return module


def _select(version: str) -> None:
    global _provider, _selected_version, __path__, __all__, __version__
    providers = _discover()
    entry = providers.get(version)
    if entry is None:
        available = ", ".join(sorted(providers, key=_stable_key)) or "none"
        raise VersionNotInstalledError(
            f"RIDPy {version!r} is not installed. Installed stable versions: {available}."
        )
    module = _load(version, entry)
    _provider = module
    _selected_version = version
    __version__ = version
    __path__ = module.__path__
    __all__ = tuple(getattr(module, "__all__", ())) + (
        "use",
        "VersionManagerError",
        "VersionNotInstalledError",
        "VersionSelectionLockedError",
        "NoInstalledVersionError",
        "ProviderRegistrationError",
    )


def use(version: str) -> None:
    """Select an exact installed RIDPy version before using its public API."""
    global _locked
    if not isinstance(version, str) or not version.strip():
        raise ValueError("version must be a non-empty exact version string")
    _lock_if_submodule_imported()
    if _locked:
        raise VersionSelectionLockedError(
            "RIDPy version selection is locked after its API or a submodule has been used."
        )
    if version == _selected_version:
        return
    _select(version)


def __getattr__(name: str) -> Any:
    global _locked
    if name.startswith("_"):
        raise AttributeError(name)
    if _provider is None:
        raise NoInstalledVersionError("No RIDPy provider has been selected.")
    _locked = True
    try:
        return getattr(_provider, name)
    except AttributeError:
        raise AttributeError(f"module 'ridpy' has no attribute {name!r}") from None


def __dir__() -> list[str]:
    names = set(globals())
    if _provider is not None:
        names.update(dir(_provider))
    return sorted(names)


class _ProviderSubmoduleLoader:
    def __init__(self, module: ModuleType):
        self.module = module

    def create_module(self, spec):
        return self.module

    def exec_module(self, module):
        return None


class _ProviderSubmoduleFinder:
    def find_spec(self, fullname, path=None, target=None):
        global _locked
        if not fullname.startswith("ridpy.") or _provider is None:
            return None
        implementation = getattr(_provider, "__ridpy_implementation__", _provider)
        suffix = fullname[len("ridpy."):]
        try:
            module = import_module(implementation.__name__ + "." + suffix)
        except ModuleNotFoundError as exc:
            if exc.name in {implementation.__name__ + "." + suffix, implementation.__name__}:
                return None
            raise
        _locked = True
        return util.spec_from_loader(fullname, _ProviderSubmoduleLoader(module))


def _lock_if_submodule_imported() -> None:
    global _locked
    if any(name.startswith("ridpy.") for name in sys.modules):
        _locked = True


# Route public submodule imports through the selected provider.
if not any(isinstance(finder, _ProviderSubmoduleFinder) for finder in sys.meta_path):
    sys.meta_path.insert(0, _ProviderSubmoduleFinder())

# Resolve the default once, at import time. Prerelease/dev providers are excluded.
try:
    _available = _discover()
    if not _available:
        raise NoInstalledVersionError(
            "No stable RIDPy provider is installed. Install the ridpy distribution."
        )
    _default = max(_available, key=_stable_key)
    _select(_default)
except NoInstalledVersionError:
    raise
except ProviderRegistrationError:
    raise


__version__ = _selected_version

# RIDPy V2 provider

This separately named distribution installs the frozen RIDPy 2.0.0 implementation under its historical `rid` import package and registers it with the `ridpy.versions` provider group. Install it alongside the RIDPy dispatcher distribution to enable `ridpy.use("2.0.0")`.

The packaged V2 source is preserved from repository commit `68a7b70119a80dbec6dffe1025a9ff6376538f98ffc36a0557d165bd357b2cff`. This provenance statement identifies the source commit; it does not assert that a stable `v2.0.0` Git tag exists. The API remains available through the `ridpy` dispatcher after exact version selection.

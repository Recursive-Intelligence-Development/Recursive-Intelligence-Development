# RIDPy V2 provider

This separately named distribution installs the frozen RIDPy 2.0.0 implementation under its historical `rid` import package and registers it with the `ridpy.versions` provider group. Install it alongside the RIDPy dispatcher distribution to enable `ridpy.use("2.0.0")`.

The V2 implementation is preserved from the RIDPy 2.0.0 source tag. Its API remains available through the `ridpy` dispatcher after exact version selection.

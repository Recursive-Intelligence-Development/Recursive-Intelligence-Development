from setuptools import Extension, setup

setup(
    ext_modules=[
        Extension(
            "rid._native_cpu",
            ["src/rid/_native_cpu.c"],
            optional=True,
        )
    ]
)

from setuptools import setup, Extension
import pybind11

ext_modules = [
    Extension(
        "gnss_crpa._crpa_cpp",
        ["cpp/crpa_fast.cpp"],
        include_dirs=[pybind11.get_include()],
        language="c++",
        extra_compile_args=["-O3", "-std=c++17", "-fPIC"],
    )
]
setup(name="gnss-anti-jam-crpa-spoofing-forensics-bench", version="1.0.0", packages=["gnss_crpa"], ext_modules=ext_modules)

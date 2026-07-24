from setuptools import setup, find_packages

setup(
    name="Haql-insight",
    version="0.2.0",
    description="Pipeline Data Intelligence — Anomaly Detection & Pattern Recognition",
    long_description="Haql-insight: Pipeline Data Intelligence with anomaly detection, pattern recognition, forecasting, and secure multi-provider AI routing.",
    author="haql",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "numpy",
        "pandas",
        "pyarrow",
        "duckdb",
        "scipy",
        "click",
        "rich",
        "pyyaml",
        "httpx",
        "cryptography",
        "aiofiles",
        "aiosqlite",
        "zstandard",
        "xxhash",
        "textual>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "haql=haql_cli.cli:main",
            "haql-insight=haql_insight.__main__:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Topic :: Scientific/Engineering",
    ],
)

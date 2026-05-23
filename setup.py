from setuptools import setup, find_packages

setup(
    name="docforge",
    version="1.0.0",
    description="AI-powered documentation generation from codebases",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="Bulubulu1230",
    url="https://github.com/Bulubulu1230/docforge",
    license="MIT",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "httpx>=0.24.0",
        "pyyaml>=6.0",
        "pydantic>=2.0",
    ],
    entry_points={
        "console_scripts": [
            "docforge=src.engines.doc_engine:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Documentation",
        "Topic :: Software Development :: Documentation",
    ],
)

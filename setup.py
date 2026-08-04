"""Install metadata for the bazi-ziwei skill package.

This is a content skill (rule tables + procedures, plus one optional
standalone card renderer under scripts/): there is no importable Python
package and nothing to pip-install for normal use. Chart derivation itself
runs with no dependencies at all. This
file exists because restrictive skill-store uploaders keep only
.py/.json/.md/.txt files and strip pyproject.toml and extension-less files,
so install metadata must live here to survive the upload filter.

Normal installation = place this whole directory under your agent's skills
path (e.g. ~/.claude/skills/bazi-ziwei/). See USAGE.md.
"""

from setuptools import setup

setup(
    name="bazi-ziwei",
    version="10.2.0",
    description=(
        "Auditable step-by-step BaZi (Four Pillars) and Zi Wei Dou Shu "
        "chart derivation driven by self-contained rule tables, plus an "
        "optional one-per-person chart card, for study and self-reflection."
    ),
    author="onebluecloud",
    license="MIT",
    py_modules=[],
    packages=[],
)

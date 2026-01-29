"""Hot-patch adding SVG support to python-docx.

Based on https://github.com/python-openxml/python-docx/pull/1386.
"""

__author__ = """Rasmus Pank Roulund"""
__email__ = "python@pank.eu"

from importlib.metadata import PackageNotFoundError as _PackageNotFoundError
from importlib.metadata import version as _version

from . import svg
from .patch import patch

__all__ = ["patch", "svg"]

try:
    __version__ = _version("python_docx_svg")
except _PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"

# TODO: Not sure this should be called on import....
patch()

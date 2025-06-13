"""Hot-patch adding SVG support to python-docx.

Based on https://github.com/python-openxml/python-docx/pull/1386.
"""

__author__ = """Rasmus Pank Roulund"""
__email__ = "python@pank.eu"
__version__ = "0.1.0"

from . import svg
from .patch import patch

__all__ = ["patch", "svg"]

patch()

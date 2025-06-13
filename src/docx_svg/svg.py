"""SVG image support for python-docx."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING, Literal

from docx.image.constants import MIME_TYPE
from docx.image.image import BaseImageHeader

if TYPE_CHECKING:
    from typing import IO, AnyStr

BASE_PX = 72


class Svg(BaseImageHeader):
    """Image header parser for SVG images."""

    @classmethod
    def from_stream(cls, stream: IO[AnyStr]) -> Svg:
        """Return |Svg| instance with header properties from SVG image in *stream*."""
        px_width, px_height = cls._dimensions_from_stream(stream)
        return cls(px_width, px_height, 72, 72)

    @property
    def content_type(self) -> MIME_TYPE:
        """MIME content type for this image.

        Always `image/svg+xml` for SVG images.
        """
        return MIME_TYPE.SVG

    @property
    def default_ext(self) -> Literal["svg"]:
        """Default filename extension, always 'svg' for SVG images."""
        return "svg"

    @classmethod
    def _dimensions_from_stream(cls, stream: IO[AnyStr]) -> tuple[float, float]:
        stream.seek(0)
        data = stream.read()
        root = ET.fromstring(data)
        if root.attrib.get("width") is None:
            return cls._calculate_scaled_dimensions(root.attrib["viewBox"])
        return tuple(cls._dimension_to_px(root.attrib[s])
                     for s in ("width", "height"))

    @classmethod
    def _dimension_to_px(cls, s: str | int) -> int:
        """Convert SVG unit *s* to pixels.

        Based on the `table`_ on absolute length in W3 CSS Values 3.

        .. table: https://www.w3.org/TR/css-values-3/#absolute-lengths
        """
        s = str(s)
        unit = s.lstrip("0123456789.").casefold()
        snumber = s[:-len(unit)] if len(unit) > 0 else s
        number = float(snumber)
        inch = 96
        cm = inch/2.54
        units = {"cm": cm,
                 "mm": cm/10,
                 "q": cm/40,  # 'Q' in W3 table
                 "in": inch,
                 "pc": inch/6,
                 "pt": inch/72,
                 "px": 1}
        # Unitless is pixels
        number_px = number * units.get(unit, 1)
        return int(number_px)

    @classmethod
    def _calculate_scaled_dimensions(
        cls, viewbox: str, base_px: int = BASE_PX,
    ) -> tuple[int, int]:
        _, _, s_width, s_height = viewbox.split()
        logical_width, logical_height = (cls._dimension_to_px(s)
                                         for s in (s_width, s_height))
        aspect_ratio = logical_width / logical_height

        if aspect_ratio >= 1:
            final_width = base_px
            final_height = base_px / aspect_ratio
        else:
            final_height = base_px
            final_width = base_px * aspect_ratio

        return int(final_width), int(final_height)

"""Patch python-docx to support SVGs."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.oxml.xmlchemy import BaseOxmlElement, OptionalAttribute, ZeroOrOne

if TYPE_CHECKING:
    from docx.oxml.shape import CT_Inline
    from docx.shared import Length

from .svg import Svg


def _add_new_nsdecls(*args, fun: Callable) -> Callable:
    def inner(cls: BaseOxmlElement) -> str:
        _ = cls
        ns = fun()
        ns = ns.splitlines()
        ns0 = ns[0].split()
        ns0.insert(len(ns0)-1, nsdecls(*args))
        ns[0] = " ".join(ns0)
        return "\n".join(ns)
    return inner


def _pic_xml_svg(cls: BaseOxmlElement) -> str:  # noqa: ARG001
    return (
        f"<pic:pic {nsdecls("pic", "a", "r", "asvg")}>\n"
        "  <pic:nvPicPr>\n"
        '    <pic:cNvPr id="666" name="unnamed"/>\n'
        "    <pic:cNvPicPr/>\n"
        "  </pic:nvPicPr>\n"
        "  <pic:blipFill>\n"
        "    <a:blip>\n"
        "      <a:extLst>\n"
        '        <a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">\n'
        "          <asvg:svgBlip/>\n"
        "        </a:ext>\n"
        "      </a:extLst>\n"
        "    </a:blip>\n"
        "    <a:stretch>\n"
        "      <a:fillRect/>\n"
        "    </a:stretch>\n"
        "  </pic:blipFill>\n"
        "  <pic:spPr>\n"
        "    <a:xfrm>\n"
        '      <a:off x="0" y="0"/>\n'
        '      <a:ext cx="914400" cy="914400"/>\n'
        "    </a:xfrm>\n"
        '    <a:prstGeom prst="rect"/>\n'
        "  </pic:spPr>\n"
        "</pic:pic>"
    )


def ct_picture_new_svg(cls: BaseOxmlElement,
                       pic_id: int,
                       filename: str,
                       rId: str,
                       cx: Length,
                       cy: Length) -> CT_Inline:
    """A new minimum viable `<pic:pic>` (picture) element with SVG support."""
    if filename.endswith(".svg"):
        pic = parse_xml(cls._pic_xml_svg())
        pic.blipFill.blip.extLst.ext.svgBlip.embed = rId
        pic.nvPicPr.cNvPr.id = pic_id
        pic.nvPicPr.cNvPr.name = filename
        pic.spPr.cx = cx
        pic.spPr.cy = cy
        return pic
    return docx.oxml.shape.CT_Picture.new_orig(
        cls, pic_id, filename, rId, cx, cy)


def patch() -> None:
    """Patch python-docx to support SVGs."""
    docx.image.SIGNATURES = (*docx.image.SIGNATURES,
                             (Svg, 0, b"<svg "),
                             (Svg, 0, b"<?xml version="),
                             )

    docx.image.constants.MIME_TYPE.SVG = "image/svg+xml"
    k, v = "asvg", "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
    docx.oxml.ns.nsmap[k] = v
    docx.oxml.ns.pfxmap[v] = k

    for (name, loc, elm) in (
            ("svgBlip", docx.oxml.shape.CT_PositiveSize2D, ZeroOrOne("asvg:svgBlip")),
            ("embed", docx.oxml.shape.CT_Transform2D,
             OptionalAttribute("r:embed", docx.oxml.simpletypes.ST_RelationshipId)),
            ("extLst", docx.oxml.shape.CT_Blip, ZeroOrOne("a:extLst"))):
        elm.populate_class_members(loc, name)

    # Hot patch some shape functions
    # https://stackoverflow.com/a/64071963
    docx.oxml.shape.CT_Picture._pic_xml_svg = classmethod(_pic_xml_svg)

    for method in (docx.oxml.shape.CT_Inline._inline_xml,
                   docx.oxml.shape.CT_Picture._pic_xml):
        old_name = f"{method.__name__}_orig"
        setattr(method.__self__, f"{method.__name__}_orig", method)
        old_method = getattr(method.__self__, old_name)
        setattr(method.__self__,
                method.__name__,
                classmethod(_add_new_nsdecls("asvg", fun=old_method)))


    docx.oxml.shape.CT_Picture.new_orig = docx.oxml.shape.CT_Picture.new
    docx.oxml.shape.CT_Picture.new = classmethod(ct_picture_new_svg)

    docx.oxml.register_element_cls("a:extLst",
                                   docx.oxml.shape.CT_Transform2D)
    docx.oxml.register_element_cls("asvg:svgBlip", docx.oxml.shape.CT_Transform2D)


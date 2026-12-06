"""Load either the approved static headline face or its variable source."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HEADLINE_AXES = {"wght": 900, "wdth": 50, "GRAD": 70, "opsz": 72}


def load_headline_font(path):
    """Return a TTFont; static fonts must already be the approved face.

    The Drive typography contract supplies a ready-made static font as well as
    its variable source. Only the latter has an fvar table and needs axes.
    No file is overwritten and no static face is synthetically condensed.
    """
    font = TTFont(path)
    if "fvar" in font:
        available = {axis.axisTag for axis in font["fvar"].axes}
        missing = set(HEADLINE_AXES) - available
        if missing:
            raise ValueError(f"Missing headline font axes: {sorted(missing)}")
        font = instantiateVariableFont(font, HEADLINE_AXES, inplace=False)
    if not font.getBestCmap() or font["head"].unitsPerEm <= 0:
        raise ValueError("Headline font has no usable glyph map or units")
    return font

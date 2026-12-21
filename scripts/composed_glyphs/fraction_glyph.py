from composed_glyphs.composed_glyph import Composed_Glyph
from logger import configure_logging
from pathlib import Path
import sys
from ufo_utils import add_component, clean_glyph, get_glif_from_name, get_glyph_metrics
import xml.etree.ElementTree as ET

sys.path.append('..')

logger = configure_logging()

class Fraction_Glyph(Composed_Glyph):
    '''Fraction. With current implementation, both numerator and denominator can be only 1 digit.
    Glyphs order: 1. Fraction bar, 2. Numerator `.numr`, 3. Denominator `.dnom`.'''

    def __init__(self, name: str, weight: str | None, styles: int, numr_value: int | None, dnom_value: int | None, glyphs: list[str]):
        super().__init__(name, weight, styles, glyphs)
        self.numr_value = numr_value
        self.dnom_value = dnom_value

    
    def generate_glif(self, weight: str, style: int, ufo_dir: Path) -> int:
        # Parameters check
        super().generate_glif(weight, style, ufo_dir)
        if len(self.glyphs) == 0:
            logger.warning(f'No glyph for "{self.name}"')
            return 0
        
        # Constants
        DIGIT_SCALING: float = 0.8

        # Open XML file and clean it
        glif_filename: Path | None = get_glif_from_name(self.name, ufo_dir)
        if glif_filename is None:
            return 1
        xml_tree: ET.ElementTree[ET.Element[str]] = ET.parse(glif_filename)
        xml_root: ET.Element[str] = xml_tree.getroot()
        if xml_root.find('advance') is None:
            xml_root.append(ET.Element('advance'))
        xml_advance: ET.Element[str] = xml_root.find('advance')  # pyright: ignore[reportAssignmentType]
        xml_tree = clean_glyph(xml_tree)  # pyright: ignore[reportAssignmentType, reportArgumentType]
        
        # Read glyphs name and get their metrics
        frac_bar_gn: str = self.glyphs[0]
        numr_gn: str | None = self.glyphs[1] if len(self.glyphs) >= 2 else None
        dnom_gn: str | None = self.glyphs[2] if len(self.glyphs) == 3 else None
        dnom_10_gn: str | None = None  # tens for denominator (if defined)
        if self.dnom_value is not None and self.dnom_value >= 10:
            dnom_10_gn = self.glyphs[2]
            dnom_gn = self.glyphs[3]
        fraction_bar_metrics: dict[str, int] = get_glyph_metrics(frac_bar_gn, ufo_dir)
        #numr_metrics: dict[str, int] = get_glyph_metrics(numr_gn, ufo_dir) if numr_gn is not None else {}
        #dnom_metrics: dict[str, int] = get_glyph_metrics(dnom_gn, ufo_dir) if dnom_gn is not None else {}

        # Set advance
        xml_advance.attrib['width'] = str(fraction_bar_metrics['glyph_width'])

        # Place the elements
        xml_tree = add_component(xml_tree, frac_bar_gn)  # pyright: ignore[reportArgumentType, reportAssignmentType]
        if numr_gn is not None:  # x_offset : estimated to have kern of 20 of both sides @ weight 1000 with 8/8 (kern right = 0 for 1/10)
            xml_tree = add_component(xml_tree, numr_gn, x_offset=-175, y_offset=1480*(1-DIGIT_SCALING), x_scale=DIGIT_SCALING, y_scale=DIGIT_SCALING)  # pyright: ignore[reportArgumentType, reportAssignmentType]
        if dnom_10_gn is not None and dnom_gn is not None:  # 10-99 (not good if denominator > 19)
            xml_tree = add_component(xml_tree, dnom_10_gn, x_offset=399, y_offset=0, x_scale=DIGIT_SCALING*2/3, y_scale=DIGIT_SCALING)  # pyright: ignore[reportArgumentType, reportAssignmentType] 
            xml_tree = add_component(xml_tree, dnom_gn, x_offset=710, y_offset=0, x_scale=DIGIT_SCALING*2/3, y_scale=DIGIT_SCALING)  # pyright: ignore[reportArgumentType, reportAssignmentType] 
        if dnom_10_gn is None and dnom_gn is not None:  # 0-9
            xml_tree = add_component(xml_tree, dnom_gn, x_offset=421, y_offset=0, x_scale=DIGIT_SCALING, y_scale=DIGIT_SCALING)  # pyright: ignore[reportArgumentType, reportAssignmentType]
        
        # Save the file
        try:
            xml_tree.write(glif_filename, encoding='utf-8', xml_declaration=True)
        except Exception as err:
            logger.error(f'Failed to write into "{glif_filename}": {err}')
            return 1
        
        return 0

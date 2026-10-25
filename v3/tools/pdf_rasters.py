"""Content-independent PDF raster outputs, written atomically and validated."""
from pathlib import Path
import os
import fitz
from PIL import Image, ImageOps

def raster_outputs(pdf_path, output_dir, dpi=300):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    if doc.is_repaired or not len(doc):
        raise ValueError('Empty or repaired PDF')
    def atomic_pixmap(pixmap, target):
        target = Path(target)
        temporary = target.with_name(target.stem + '.pending' + target.suffix)
        pixmap.save(temporary)
        with Image.open(temporary) as image:
            image.verify()
        if not temporary.stat().st_size:
            raise ValueError('Empty raster output')
        os.replace(temporary, target)
    for index, page in enumerate(doc):
        atomic_pixmap(page.get_pixmap(matrix=fitz.Matrix(dpi/72, dpi/72), colorspace=fitz.csGRAY), output_dir / f'STRONA_{index+1}.png')
        atomic_pixmap(page.get_pixmap(matrix=fitz.Matrix(1.25, 1.25)), output_dir / f'page-{index+1}.jpg')
        if index == 0:
            atomic_pixmap(page.get_pixmap(matrix=fitz.Matrix(.6, .6)), output_dir / 'cover.jpg')
    return len(doc)

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from rembg import new_session, remove


def prepare_photo(source: Path) -> Image.Image:
    with Image.open(source) as input_image:
        photo = ImageOps.exif_transpose(input_image).convert("RGB")
    photo.thumbnail((1400, 1400))

    cutout = remove(photo, session=new_session("isnet-general-use"))
    alpha = cutout.getchannel("A")
    bounds = alpha.point(lambda value: 255 if value > 48 else 0).getbbox()
    if bounds is None:
        raise ValueError("Nenhum retrato foi encontrado na foto.")

    gray = ImageOps.grayscale(cutout)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    adjusted = Image.fromarray(clahe.apply(np.asarray(gray)))
    foreground = Image.blend(gray, adjusted, 0.60)
    background = Image.new("L", gray.size, 255)
    return Image.composite(foreground, background, alpha).crop(bounds)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara uma foto para o retrato em ASCII.")
    parser.add_argument("foto", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    prepare_photo(args.foto).save(args.saida)


if __name__ == "__main__":
    main()

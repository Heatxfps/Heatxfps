import argparse
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

import cv2
import numpy as np
from PIL import Image, ImageOps
from rembg import new_session, remove

FACE_MODEL_URL = (
    "https://media.githubusercontent.com/media/opencv/opencv_zoo/"
    "48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/"
    "face_detection_yunet_2023mar.onnx"
)
FACE_MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"


def crop_bounds(photo: Image.Image, subject: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    with urlopen(FACE_MODEL_URL, timeout=20) as response:
        model = response.read()
    if sha256(model).hexdigest() != FACE_MODEL_SHA256:
        raise ValueError("O modelo de detecção de rosto recebido não corresponde à versão esperada.")

    detector = cv2.FaceDetectorYN.create("onnx", model, b"", photo.size, 0.85)
    _, faces = detector.detect(cv2.cvtColor(np.asarray(photo), cv2.COLOR_RGB2BGR))
    if faces is None or len(faces) != 1:
        return subject

    x, y, width, height = faces[0, :4]
    left, top, right, bottom = subject
    crop = (
        max(left, round(float(x - width * 0.55))),
        max(top, round(float(y - height * 0.55))),
        min(right, round(float(x + width * 1.55))),
        min(bottom, round(float(y + height * 1.26))),
    )
    return crop if crop[0] < crop[2] and crop[1] < crop[3] else subject


def prepare_photo(source: Path) -> Image.Image:
    with Image.open(source) as input_image:
        avatar = ImageOps.exif_transpose(input_image).convert("RGBA")
    avatar.thumbnail((1200, 1200))

    photo = avatar.convert("RGB")
    original_alpha = avatar.getchannel("A")
    alpha = original_alpha
    if original_alpha.getextrema() == (255, 255):
        cutout = remove(photo, session=new_session("isnet-general-use"))
        alpha = cutout.getchannel("A")
    subject = alpha.point(lambda value: 255 if value > 48 else 0).getbbox()
    if subject is None:
        alpha = original_alpha
        subject = alpha.getbbox()
        if subject is None:
            raise ValueError("O avatar não contém uma imagem visível.")

    gray = ImageOps.grayscale(photo)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    adjusted = Image.fromarray(clahe.apply(np.asarray(gray)))
    foreground = ImageOps.autocontrast(
        Image.blend(gray, adjusted, 0.36),
        cutoff=(0.4, 1.2),
        mask=alpha.point(lambda value: 255 if value >= 128 else 0),
    )
    return Image.merge("RGBA", (foreground, foreground, foreground, alpha)).crop(crop_bounds(photo, subject))


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepara uma foto para o retrato em ASCII.")
    parser.add_argument("foto", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    prepare_photo(args.foto).save(args.saida)


if __name__ == "__main__":
    main()

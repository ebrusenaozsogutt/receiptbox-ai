"""Development only: draw the pictures that are read live in the demo (docs/DEMO.md).

    uv run --with pillow python -m scripts.demo_images

Run it on the day of the demo: the dates are yesterday's. Everything is made up and every picture
says so. Pillow is only fetched for this command, it is not a dependency of the backend. Output:
ai/datasets/demo/ (git-ignored):

    1_banka_ekrani.png   card rows of a made-up bank screen (share it or pick it from the gallery)
    2_migros_fisi.png    the receipt of the first bank row (print it, or pick it)
    3_mediamarkt_fisi.png   headphones, for the product and its warranty
"""

from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.services.extraction_service import business_today
from scripts.demo_data import (
    LIVE_BANK,
    LIVE_MEDIAMARKT,
    LIVE_MIGROS,
    bank_lines,
    live_day,
)

OUT = Path(__file__).resolve().parents[2] / "ai" / "datasets" / "demo"
FONTS = Path("C:/Windows/Fonts")


def draw_rows(
    lines: list[str], path: Path, *, width: int, face: str, bold: str, size: int, gap: int
) -> None:
    """One line per row; the part after the tab stands at the right edge."""
    # Twice the size: the app warns about pictures with a long edge under 1200 pixels.
    width, size, gap = width * 2, size * 2, gap * 2
    margin = size * 2
    image = Image.new("RGB", (width, margin * 2 + len(lines) * (size + gap)), "white")
    draw = ImageDraw.Draw(image)
    y = margin
    for number, line in enumerate(lines):
        left, _, right = line.partition("\t")
        strong = number == 0 or left == "TOPLAM"
        font = ImageFont.truetype(str(FONTS / (bold if strong else face)), size)
        draw.text((margin, y), left, font=font, fill="black")
        draw.text((width - margin, y), right, font=font, fill="black", anchor="ra")
        y += size + gap
    image.save(path)


def main(today: date) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    day = live_day(today)
    draw_rows(
        bank_lines([(day, row) for row in LIVE_BANK]),
        OUT / "1_banka_ekrani.png",
        width=1080,
        face="segoeui.ttf",
        bold="segoeuib.ttf",
        size=38,
        gap=34,
    )
    for name, receipt in (("2_migros_fisi", LIVE_MIGROS), ("3_mediamarkt_fisi", LIVE_MEDIAMARKT)):
        draw_rows(
            receipt.lines(day),
            OUT / f"{name}.png",
            width=1000,
            face="consola.ttf",
            bold="consolab.ttf",
            size=34,
            gap=20,
        )
    print(f"3 pictures dated {day:%d.%m.%Y} in {OUT}")  # noqa: T201


if __name__ == "__main__":
    main(business_today())

"""Extract searchable text and prepare scanned classification sheets for local OCR."""
import argparse
from pathlib import Path

import pypdfium2 as pdfium


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    for path in sorted(args.cache.glob("*.pdf")):
        document = pdfium.PdfDocument(path)
        for index, page in enumerate(document):
            stem = f"{path.stem}.page{index + 1}"
            output = args.work / f"{stem}.txt"
            text = page.get_textpage().get_text_range().replace("\r\n", "\n")
            output.write_text(text, encoding="utf-8")
            if len(text.strip()) < 160:
                # The left columns establish rank, driver and entrant. The remaining
                # columns are unnecessary for scanned classification reconciliation.
                width, height = page.get_size()
                image = page.render(scale=3, crop=(0, height * .32, width * .50, height * .08))
                image.to_pil().save(args.work / f"{stem}.png")


if __name__ == "__main__":
    main()

"""Compile the approved 1024x1536 version sheet into HOME Menu textures."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import pngio
from title_logo import _scale_area_rgba

# Region bounds include a transparent gutter for bilinear filtering.
REGIONS = {"boundless": (48, 119, 976, 563),
           "black2": (40, 631, 988, 986),
           "white2": (40, 1056, 988, 1419)}


def compile_sheet(path):
    w, h, sheet = pngio.read(path)
    if (w, h) != (1024, 1536):
        raise ValueError("Expected the 1024x1536 compact numeral sheet")
    for name, (left, top, right, bottom) in REGIONS.items():
        width, height = right-left, bottom-top
        region = bytearray()
        for y in range(top, bottom):
            region.extend(sheet[4*(y*w+left):4*(y*w+right)])
        # Only key the connected neutral matte. Silver bevels, letters and
        # the ball contain the same values but are inside the dark outline.
        pending = [0]
        while pending:
            i = pending.pop()
            r, g, b, a = region[i:i+4]
            if a and 191 <= g <= 235 and max(r,g,b)-min(r,g,b) <= 13:
                region[i+3] = 0
                if i >= 4:
                    pending.append(i-4)
                if i+4 < len(region):
                    pending.append(i+4)
                if i >= 4*width:
                    pending.append(i-4*width)
                if i+4*width < len(region):
                    pending.append(i+4*width)
        texture = _scale_area_rgba(width, height, region, 256, 128)
        pngio.write(HERE / "art" / f"emblem_{name}.png", 256, 128, texture)


if __name__ == "__main__":
    compile_sheet(sys.argv[1])

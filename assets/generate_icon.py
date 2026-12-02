"""Rebuild original MetricBox PNG/ICO assets; Pillow needed only for rebuilding."""
from pathlib import Path
from PIL import Image, ImageDraw


def main():
    scale = 4
    image = Image.new("RGBA", (256 * scale, 256 * scale))
    draw = ImageDraw.Draw(image)
    def rounded(box, radius, color):
        draw.rounded_rectangle(tuple(int(v * scale) for v in box), radius * scale, fill=color)
    rounded((0, 0, 256, 256), 56, "#172338")
    # Draw the handle as an outer rounded shape with the background cutout.
    rounded((81, 47, 175, 101), 19, "#91ACFF")
    rounded((95, 61, 161, 102), 7, "#172338")
    rounded((44, 82, 212, 214), 22, "#426BEF")
    rounded((44, 82, 212, 138), 22, "#6B8FFF")
    draw.rectangle((44 * scale, 104 * scale, 212 * scale, 122 * scale), fill="#6B8FFF")
    draw.rectangle((44 * scale, 122 * scale, 212 * scale, 141 * scale), fill="#426BEF")
    draw.line((44 * scale, 122 * scale, 212 * scale, 122 * scale), fill="#172338", width=5 * scale)
    rounded((115, 112, 141, 132), 5, "#EAF0FF")
    for box, color in (((76, 169, 98, 196), "#FFFFFF"), ((117, 154, 139, 196), "#FFFFFF"),
                       ((158, 139, 180, 196), "#73E8C0")):
        rounded(box, 4, color)
    destination = Path(__file__).resolve().parent
    for size in (32, 256):
        image.resize((size, size), Image.Resampling.LANCZOS).save(destination / f"metricbox-{size}.png")
    image.resize((256, 256), Image.Resampling.LANCZOS).save(destination / "metricbox.ico",
        sizes=[(size, size) for size in (16, 20, 24, 32, 48, 64, 128, 256)])


if __name__ == "__main__":
    main()

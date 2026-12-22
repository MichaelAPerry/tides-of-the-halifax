from fish import ROSTER, fish
from river import STATS, LIMITS
from PIL import Image, ImageDraw, ImageFont


def guide():
    out = Image.new("RGB", (1120, 4200), "#082934")
    d = ImageDraw.Draw(out)

    def label(x, y, s, size=18, color="#eee9d8", font="DejaVuSans"):
        d.text(
            (x, y),
            s,
            font=ImageFont.truetype(font + ".ttf", size),
            fill=color,
            anchor="lm",
        )

    label(48, 55, "Halifax River catches", 42, "#ffd494", "DejaVuSerif")
    label(48, 105, "Port Orange to Ponce Inlet, Florida", 19, "#a9cec7")
    label(48, 164, "Species", 16)
    label(292, 164, "Usual catch length in inches (rays: wing to wing)", 16)
    label(929, 164, "Game range", 16)
    for tick in range(0, 61, 12):
        x = 294 + tick * 10
        d.line((x, 215, x, 4100), fill="#17424b")
        label(x - 5, 195, str(tick), 15, "#a9cec7")
    offset = 215
    for i, k in enumerate(sorted(STATS, key=lambda k: STATS[k][0])):
        length = STATS[k][0]
        lo, hi, *_ = LIMITS[k]
        d.line((48, offset, 1070, offset), fill="#1c4650")

        tile = fish(k, 160, 160)
        tile = tile.crop(tile.getbbox())
        art = tile.resize(
            (length * 10, round(tile.height * length * 10 / tile.width)),
            Image.Resampling.NEAREST,
        )
        step = max(95, art.height + 32)
        y = offset + step // 2
        offset += step
        label(48, y, ROSTER[k], 17)
        out.paste(art, (294, y - art.height // 2), art)
        label(310 + art.width, y, str(length), 16, "#ffda95")
        label(929, y, f"{lo:g}–{hi:.0f} in", 17)
    d.rectangle((0, offset, 1119, 4199), fill="#082934")
    label(
        48,
        offset + 34,
        "All at one scale. Limits from published records, usual sizes chosen for the game. Not fishing regulations.",
        16,
        "#a9cec7",
    )
    return out.crop((0, 0, 1120, offset + 72))


if __name__ == "__main__":
    guide().save("../River fish.png")

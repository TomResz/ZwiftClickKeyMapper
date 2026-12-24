from PIL import Image, ImageDraw

ORANGE = (252, 103, 25, 255)
BLUE = (31, 181, 214, 255)
BODY = (24, 27, 34, 255)
RIM = (70, 76, 92, 255)


def draw_click_icon(size: int = 64, status_color: str | None = None) -> Image.Image:
    s = size * 4
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((s * .03, s * .03, s * .97, s * .97), fill=BODY, outline=RIM, width=max(1, s // 40))
    draw.rounded_rectangle((s * .25, s * .17, s * .75, s * .48), radius=s * .14, fill=ORANGE)
    draw.rounded_rectangle((s * .25, s * .52, s * .75, s * .83), radius=s * .14, fill=BLUE)
    thick, half = s * .045, s * .11
    cx, plus_y, minus_y = s * .5, s * .325, s * .675
    draw.rectangle((cx - thick, plus_y - half, cx + thick, plus_y + half), fill="white")
    draw.rectangle((cx - half, plus_y - thick, cx + half, plus_y + thick), fill="white")
    draw.rectangle((cx - half, minus_y - thick, cx + half, minus_y + thick), fill="white")
    if status_color:
        edge = s * .62
        draw.ellipse((edge - s * .04, edge - s * .04, s, s), fill=(15, 17, 21, 255))
        draw.ellipse((edge + s * .02, edge + s * .02, s * .96, s * .96), fill=status_color)
    return image.resize((size, size), Image.LANCZOS)


def save_ico(path: str) -> None:
    sizes = [16, 24, 32, 48, 64, 128, 256]
    draw_click_icon(256).save(path, sizes=[(n, n) for n in sizes])

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "assets" / "app.ico"
SOURCE_SIZE = 1024
PURPLE = (145, 70, 255, 255)
WHITE = (255, 255, 255, 255)
WHITE_POLYGON = [
    (370, 301), (275, 391), (275, 715), (389, 715),
    (389, 805), (484, 715), (560, 715), (731, 553), (731, 301)
]
PURPLE_POLYGON = [
    (693, 535), (617, 607), (541, 607), (474, 670),
    (474, 607), (389, 607), (389, 337), (693, 337)
]


def inside_polygon(x, y, polygon):
    inside = False
    previous = polygon[-1]
    for current in polygon:
        x1, y1 = current
        x2, y2 = previous
        if (y1 > y) != (y2 > y):
            crossing = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < crossing:
                inside = not inside
        previous = current
    return inside


def inside_rounded_square(x, y):
    left, top, right, bottom, radius = 64, 64, 960, 960, 220
    nearest_x = min(max(x, left + radius), right - radius)
    nearest_y = min(max(y, top + radius), bottom - radius)
    return (x - nearest_x) ** 2 + (y - nearest_y) ** 2 <= radius ** 2


def make_source_image():
    image = bytearray(SOURCE_SIZE * SOURCE_SIZE * 4)
    for y in range(SOURCE_SIZE):
        py = y + 0.5
        for x in range(SOURCE_SIZE):
            px = x + 0.5
            color = (0, 0, 0, 0)
            if inside_rounded_square(px, py):
                color = PURPLE
                if inside_polygon(px, py, WHITE_POLYGON):
                    color = WHITE
                if inside_polygon(px, py, PURPLE_POLYGON):
                    color = PURPLE
                if 598 <= px < 636 and 403 <= py < 511:
                    color = PURPLE
                if 493 <= px < 532 and 403 <= py < 511:
                    color = PURPLE
            index = (y * SOURCE_SIZE + x) * 4
            image[index:index + 4] = bytes(color)
    return image


def downsample(source, size):
    scale = SOURCE_SIZE // size
    output = bytearray(size * size * 4)
    divisor = scale * scale
    for y in range(size):
        for x in range(size):
            totals = [0, 0, 0, 0]
            for sy in range(y * scale, (y + 1) * scale):
                start = (sy * SOURCE_SIZE + x * scale) * 4
                for sx in range(scale):
                    i = start + sx * 4
                    totals[0] += source[i]
                    totals[1] += source[i + 1]
                    totals[2] += source[i + 2]
                    totals[3] += source[i + 3]
            index = (y * size + x) * 4
            alpha = totals[3]
            if alpha:
                red = (totals[0] * 255 + alpha // 2) // alpha
                green = (totals[1] * 255 + alpha // 2) // alpha
                blue = (totals[2] * 255 + alpha // 2) // alpha
            else:
                red = green = blue = 0
            output[index:index + 4] = bytes((
                red, green, blue, (alpha + divisor // 2) // divisor
            ))
    return output


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def make_png(size, pixels):
    rows = bytearray()
    stride = size * 4
    for y in range(size):
        rows.append(0)
        rows.extend(pixels[y * stride:(y + 1) * stride])
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", header)
        + png_chunk(b"IDAT", zlib.compress(bytes(rows), 9))
        + png_chunk(b"IEND", b"")
    )


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    source = make_source_image()
    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = [make_png(size, downsample(source, size)) for size in sizes]
    count = len(images)
    offset = 6 + count * 16
    directory = bytearray(struct.pack("<HHH", 0, 1, count))
    for size, image in zip(sizes, images):
        dimension = 0 if size == 256 else size
        directory.extend(struct.pack(
            "<BBBBHHII",
            dimension, dimension, 0, 0, 1, 32, len(image), offset
        ))
        offset += len(image)
    with OUTPUT.open("wb") as file:
        file.write(directory)
        for image in images:
            file.write(image)


if __name__ == "__main__":
    main()

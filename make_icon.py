import struct
import sys
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QGuiApplication
from app.tray import render_brand_pixmap


def generate_ico(output_path: str = "icon.ico"):
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    sizes = [16, 32, 48, 256]
    png_frames = []

    for sz in sizes:
        pixmap = render_brand_pixmap(sz, label="Q")
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buf, "PNG")
        png_frames.append((sz, bytes(buf.data())))
        buf.close()

    # Write standard Windows ICO header + directory + PNG payloads
    header = struct.pack("<HHH", 0, 1, len(png_frames))
    directory = bytearray()
    payload = bytearray()
    offset = 6 + 16 * len(png_frames)

    for sz, png_bytes in png_frames:
        dim = 0 if sz >= 256 else sz
        directory += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png_bytes), offset)
        payload += png_bytes
        offset += len(png_bytes)

    with open(output_path, "wb") as f:
        f.write(header + directory + payload)

    print(f"Saved multi-resolution {output_path} ({', '.join(f'{s}x{s}' for s in sizes)}).")


if __name__ == "__main__":
    generate_ico()

"""Save every page of a PDF as <pdf>-p1.png, -p2.png ... so an agent can look at the layout (Guides/visual-reports.md).

  ./pa pdf_pages "<file.pdf>"

Needs pypdfium2 (in requirements.txt; update.sh / update.cmd install it). No Pillow needed. Delete the PNGs after
looking at them.
"""
import os, sys, zlib, struct

try:
    import pypdfium2 as pdfium
except ImportError:
    sys.exit("pypdfium2 is not installed. Run the update (Mac ./update.sh, Windows .\\update.cmd) or: "
             "pip install pypdfium2")


def _chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)


def save_png(bitmap, path):
    w, h, stride, n = bitmap.width, bitmap.height, bitmap.stride, bitmap.n_channels
    buf = bytes(bitmap.buffer)
    rows = []
    for y in range(h):
        r = buf[y * stride:y * stride + w * n]
        if n == 4:                                   # drop the alpha/padding byte
            r = b"".join(r[k:k + 3] for k in range(0, len(r), 4))
        rows.append(b"\x00" + r)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + _chunk(b"IDAT", zlib.compress(b"".join(rows), 6)) + _chunk(b"IEND", b""))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    pdf = sys.argv[1]
    if not os.path.exists(pdf):
        sys.exit(f"No such file: {pdf}")
    doc = pdfium.PdfDocument(pdf)
    base = os.path.splitext(pdf)[0]
    print("pages", len(doc))
    for i in range(len(doc)):
        out = f"{base}-p{i + 1}.png"
        save_png(doc[i].render(scale=1.5, rev_byteorder=True), out)
        print(out)


if __name__ == "__main__":
    main()

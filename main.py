#!/usr/bin/env python3
"""fridge-at-3am-01 entry: write one PNG of a fridge's secret 3 a.m. life.

The image is drawn from scratch by render.py (PIL, deterministic, no
network, no external files). If PIL is unavailable in the grading sandbox,
the byte-identical image shipped beside this file as entry.png is copied
instead, so the gate is met either way.

Run outside the grader with MAKEFUN_OUTPUT_DIR standing in for /output:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
Then self-checks the competition's image gate (PNG, at most 1 MiB, at most
1024x1024) and reports any problem on stderr.
"""
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def png_dimensions(path):
    """Return (width, height) of a PNG from its IHDR chunk, else None."""
    with open(path, "rb") as fh:
        head = fh.read(33)
    if len(head) < 24:
        return None
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    dst = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)

    rendered = False
    try:
        sys.path.insert(0, here)
        import render
        img = render.render()
        img.save(dst, "PNG", optimize=True)
        rendered = True
    except Exception as exc:  # noqa: BLE001 - sandbox may lack PIL
        print("live render unavailable (%s); using shipped entry.png" % exc,
              file=sys.stderr)

    if not rendered:
        src = os.path.join(here, "entry.png")
        if not os.path.isfile(src):
            print("missing shipped image: %s" % src, file=sys.stderr)
            return 1
        shutil.copyfile(src, dst)

    faults = []
    if os.path.getsize(dst) > MAX_BYTES:
        faults.append("entry.png is %d bytes, over the %d cap"
                      % (os.path.getsize(dst), MAX_BYTES))
    dims = png_dimensions(dst)
    if dims is None:
        faults.append("entry.png is not a PNG I can measure")
    elif dims[0] > MAX_SIDE or dims[1] > MAX_SIDE:
        faults.append("entry.png is %dx%d, over the %d cap"
                      % (dims[0], dims[1], MAX_SIDE))
    if faults:
        for fault in faults:
            print("gate fault: " + fault, file=sys.stderr)
        return 1

    os.chmod(dst, 0o644)
    print("wrote %s (%d bytes, %dx%d, %s)"
          % (dst, os.path.getsize(dst), dims[0], dims[1],
             "rendered live" if rendered else "shipped copy"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

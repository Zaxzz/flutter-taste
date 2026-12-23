#!/usr/bin/env python3
"""Pixel-diff two PNGs for the figma-verify loop. Zero dependencies.

Compares a Figma frame export against a Flutter golden/screenshot
at the same pixel size and reports, as JSON:

- similarity: % of pixels within per-channel tolerance
- foreground_similarity: same, but only over pixels that are not
  background in either image — a mostly-white screen cannot inflate
  this number the way it inflates plain similarity
- worst_regions: 4x4 grid cells with the most differing pixels, so
  the agent fixes the largest diff first instead of eyeballing
- mean_channel_delta over differing pixels
- ssim: windowed (8x8) structural similarity on grayscale, 0..1 —
  perceptual-ish, so anti-aliasing noise scores higher than a moved
  element does. Reported alongside, not a gate by itself.

Supports non-interlaced 8-bit PNGs (gray, RGB, RGBA, palette) —
what Figma exports and Flutter goldens produce. Interlaced or
16-bit files get a clear error, not a wrong score.

Usage:
    python3 figma_diff.py figma.png golden.png [--tolerance 12]
                          [--target 98] [--json]

Exit code: 0 if the gated score(s) meet the target, 1 if below,
2 on error (size mismatch, unsupported PNG). Default gate is both
similarity and foreground_similarity; `--gate similarity` exists
for golden-vs-golden regression checks (same render, committed
baseline), where foreground gating would double-count text
anti-aliasing noise — it is not a weaker Figma gate and the output
flags it as non-default.
A passing score is necessary, not sufficient: structural diffs
(swapped sections, wrong text) still gate the result — see the
figma-verify skill.
"""
import argparse
import hashlib
import json
import struct
import sys
import zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
MAX_SIDE = 8192
MAX_PIXELS = 25_000_000
MAX_FILE_BYTES = 64_000_000


def read_png(path):
    """Return (width, height, rows, non_opaque) RGB rows."""
    with open(path, "rb") as f:
        data = f.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"{path}: PNG larger than "
                         f"{MAX_FILE_BYTES // 1_000_000} MB; refusing")
    if not data.startswith(PNG_SIG):
        raise ValueError(f"{path}: not a PNG file")
    pos = len(PNG_SIG)
    width = height = bit_depth = color_type = interlace = None
    palette = None
    trns = None
    idat = bytearray()
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if len(chunk) < length:
            raise ValueError(f"{path}: truncated PNG chunk {ctype!r}")
        pos += 12 + length
        if ctype == b"IHDR":
            if length < 13:
                raise ValueError(f"{path}: malformed IHDR chunk")
            (width, height, bit_depth, color_type,
             _comp, _filt, interlace) = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"PLTE":
            if len(chunk) % 3:
                raise ValueError(f"{path}: malformed PLTE chunk")
            palette = [tuple(chunk[i:i + 3])
                       for i in range(0, len(chunk), 3)]
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if width is None:
        raise ValueError(f"{path}: missing IHDR")
    if width == 0 or height == 0:
        raise ValueError(f"{path}: zero-size PNG ({width}x{height})")
    if width > MAX_SIDE or height > MAX_SIDE or \
            width * height > MAX_PIXELS:
        raise ValueError(
            f"{path}: PNG {width}x{height} exceeds the diff cap "
            f"({MAX_SIDE}px/side, {MAX_PIXELS // 1_000_000} Mpx); "
            "export at a sane scale instead of allocating gigabytes")
    if bit_depth != 8:
        raise ValueError(
            f"{path}: {bit_depth}-bit PNG not supported; export 8-bit "
            "(Figma: PNG at 1x/2x; golden: default)")
    if interlace:
        raise ValueError(f"{path}: interlaced PNG not supported; re-export")
    if color_type not in CHANNELS:
        raise ValueError(f"{path}: unsupported PNG color type {color_type}")
    channels = CHANNELS[color_type]
    stride = width * channels
    # Cap decompression at the exact expected size (+1 to detect
    # overflow): a hostile/corrupt PNG must not expand unboundedly.
    expected = height * (stride + 1)
    decomp = zlib.decompressobj()
    raw = decomp.decompress(bytes(idat), expected + 1)
    if len(raw) > expected:
        raise ValueError(
            f"{path}: PNG image data larger than {width}x{height} "
            "declares; refusing to score a malformed file")
    if len(raw) < expected:
        raise ValueError(f"{path}: truncated PNG image data")
    rows = []
    prev = bytearray(stride)
    offset = 0
    for _y in range(height):
        ftype = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        if ftype == 1:      # Sub
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:    # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:    # Average
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:    # Paeth
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        elif ftype != 0:
            raise ValueError(f"{path}: unknown PNG filter {ftype}")
        rows.append(bytes(line))
        prev = line
    # Normalise every row to RGB bytes.
    rgb_rows = []
    non_opaque = 0
    for line in rows:
        if color_type == 2:
            if trns and len(trns) >= 6:
                tr, tg, tb = (v & 0xFF for v in struct.unpack(">HHH", trns[:6]))
                out = bytearray(line)
                for x in range(width):
                    if (out[x * 3], out[x * 3 + 1], out[x * 3 + 2]) == (tr, tg, tb):
                        out[x * 3:x * 3 + 3] = b"\xff\xff\xff"
                rgb_rows.append(bytes(out))
            else:
                rgb_rows.append(line)
        elif color_type == 6:
            out = bytearray(width * 3)
            for x in range(width):
                r, g, b, a = line[x * 4:x * 4 + 4]
                non_opaque += a < 255
                # Composite over white: Figma exports are usually
                # opaque; transparent pixels in a golden mean
                # "whatever is behind", which the design shows white.
                out[x * 3] = (r * a + 255 * (255 - a)) // 255
                out[x * 3 + 1] = (g * a + 255 * (255 - a)) // 255
                out[x * 3 + 2] = (b * a + 255 * (255 - a)) // 255
            rgb_rows.append(bytes(out))
        elif color_type == 0:
            transparent = None
            if trns and len(trns) >= 2:
                transparent = struct.unpack(">H", trns[:2])[0] & 0xFF
            out = bytearray(width * 3)
            for x, v in enumerate(line):
                c = 255 if v == transparent else v
                out[x * 3:x * 3 + 3] = bytes((c, c, c))
            rgb_rows.append(bytes(out))
        elif color_type == 4:
            out = bytearray(width * 3)
            for x in range(width):
                v, a = line[x * 2], line[x * 2 + 1]
                non_opaque += a < 255
                c = (v * a + 255 * (255 - a)) // 255
                out[x * 3:x * 3 + 3] = bytes((c, c, c))
            rgb_rows.append(bytes(out))
        elif color_type == 3:
            if palette is None:
                raise ValueError(f"{path}: palette PNG without PLTE")
            out = bytearray(width * 3)
            for x, idx in enumerate(line):
                if idx >= len(palette):
                    raise ValueError(
                        f"{path}: palette index {idx} out of range")
                r, g, b = palette[idx]
                a = trns[idx] if trns and idx < len(trns) else 255
                non_opaque += a < 255
                out[x * 3] = (r * a + 255 * (255 - a)) // 255
                out[x * 3 + 1] = (g * a + 255 * (255 - a)) // 255
                out[x * 3 + 2] = (b * a + 255 * (255 - a)) // 255
            rgb_rows.append(bytes(out))
    return width, height, rgb_rows, non_opaque


def _background(rows, width, height):
    """Exact mode color = presumed background.

    Corner sampling fails on colored-header screens, and strided
    sampling aliases on periodic content (hairlines/dot grids can
    become the sampled mode and invert foreground). Count every
    pixel; the per-pixel compare loop already pays O(n)."""
    from collections import Counter
    counts = Counter()
    for row in rows:
        for x in range(width):
            counts[row[x * 3:x * 3 + 3]] += 1
    return counts.most_common(1)[0][0]


def compare(a_path, b_path, tolerance=12):
    if not 0 <= tolerance <= 255:
        raise ValueError("tolerance must be 0..255")
    wa, ha, rows_a, alpha_a = read_png(a_path)
    wb, hb, rows_b, alpha_b = read_png(b_path)
    if (wa, ha) != (wb, hb):
        raise ValueError(
            f"size mismatch: {a_path} is {wa}x{ha}, {b_path} is "
            f"{wb}x{hb}. Export the Figma frame and render the golden "
            "at the same pixel size (watch @2x/@3x exports vs "
            "devicePixelRatio) — comparing different sizes produces "
            "a meaningless score.")
    bg_a = _background(rows_a, wa, ha)
    total = wa * ha
    differing = 0
    fg_total = 0
    fg_differing = 0
    delta_sum = 0
    grid = [[0] * 4 for _ in range(4)]
    grid_total = [[0] * 4 for _ in range(4)]
    # 8x8 windowed SSIM accumulators (grayscale).
    bw, bh = (wa + 7) // 8, (ha + 7) // 8
    ssim_blocks = [[0.0] * 6 for _ in range(bw * bh)]
    for y in range(ha):
        ra, rb = rows_a[y], rows_b[y]
        gy = min(3, y * 4 // ha)
        for x in range(wa):
            i = x * 3
            pa, pb = ra[i:i + 3], rb[i:i + 3]
            d = max(abs(pa[0] - pb[0]), abs(pa[1] - pb[1]),
                    abs(pa[2] - pb[2]))
            gx = min(3, x * 4 // wa)
            grid_total[gy][gx] += 1
            # Foreground = visibly different from its own background,
            # so a 1-step background tint difference between design
            # and build does not mark the whole screen foreground.
            # Foreground is defined against the DESIGN background
            # for both images (design is ground truth). Using each
            # image's own background lets a solid-color swap or an
            # all-header build score 100% foreground.
            is_fg = (
                max(abs(pa[0] - bg_a[0]), abs(pa[1] - bg_a[1]),
                    abs(pa[2] - bg_a[2])) > tolerance
                or max(abs(pb[0] - bg_a[0]), abs(pb[1] - bg_a[1]),
                       abs(pb[2] - bg_a[2])) > tolerance)
            ga = (pa[0] * 299 + pa[1] * 587 + pa[2] * 114) / 1000
            gb = (pb[0] * 299 + pb[1] * 587 + pb[2] * 114) / 1000
            blk = ssim_blocks[(y // 8) * bw + (x // 8)]
            blk[0] += ga
            blk[1] += gb
            blk[2] += ga * ga
            blk[3] += gb * gb
            blk[4] += ga * gb
            blk[5] += 1
            if is_fg:
                fg_total += 1
            if d > tolerance:
                differing += 1
                delta_sum += d
                grid[gy][gx] += 1
                if is_fg:
                    fg_differing += 1
    regions = []
    for gy in range(4):
        for gx in range(4):
            if grid[gy][gx]:
                regions.append({
                    "row": gy, "col": gx,
                    "differing_pct": round(
                        100 * grid[gy][gx] / grid_total[gy][gx], 2),
                })
    regions.sort(key=lambda r: -r["differing_pct"])
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ssim_total = 0.0
    for sx, sy, sxx, syy, sxy, n in ssim_blocks:
        if not n:
            continue
        mux, muy = sx / n, sy / n
        varx = max(sxx / n - mux * mux, 0.0)
        vary = max(syy / n - muy * muy, 0.0)
        cov = sxy / n - mux * muy
        ssim_total += ((2 * mux * muy + c1) * (2 * cov + c2)
                       / ((mux * mux + muy * muy + c1)
                          * (varx + vary + c2)))
    ssim = ssim_total / max(len(ssim_blocks), 1)
    def _sha(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        return h.hexdigest()[:16]
    sim_raw = 100 * (total - differing) / total
    fg_raw = (100 * (fg_total - fg_differing) / fg_total
              if fg_total else 100.0)
    return {
        "_sim_raw": sim_raw,
        "_fg_raw": fg_raw,
        "design_sha256_16": _sha(a_path),
        "build_sha256_16": _sha(b_path),
        "non_opaque_pixels": {"design": alpha_a, "build": alpha_b},
        "ssim_gray": round(ssim, 4),
        "size": f"{wa}x{ha}",
        "tolerance": tolerance,
        "similarity": round(sim_raw, 3),
"foreground_similarity": round(fg_raw, 3),
        "differing_pixels": differing,
        "total_pixels": total,
        "foreground_pixels": fg_total,
        "mean_delta_on_differing": round(delta_sum / differing, 1)
        if differing else 0,
        "worst_regions": regions[:5],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("design", help="Figma frame export PNG")
    ap.add_argument("build", help="Flutter golden/screenshot PNG")
    ap.add_argument("--tolerance", type=int, default=12,
                    help="per-channel delta allowed (default 12)")
    ap.add_argument("--target", type=float, default=98.0,
                    help="similarity %% required (default 98)")
    ap.add_argument("--gate", choices=("both", "similarity",
                                        "foreground"),
                    default="both",
                    help="which score(s) must meet --target "
                         "(default both; similarity-only is for "
                         "golden regression checks)")
    ap.add_argument("--json", action="store_true", help="JSON output")
    args = ap.parse_args(argv)
    if not 0 <= args.tolerance <= 255:
        ap.error("--tolerance must be 0..255")
    if not 0 <= args.target <= 100:
        ap.error("--target must be 0..100")
    try:
        result = compare(args.design, args.build, args.tolerance)
    except (OSError, ValueError, zlib.error, struct.error,
            OverflowError, MemoryError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    sim_raw = result.pop("_sim_raw")
    fg_raw = result.pop("_fg_raw")
    passed = {"both": sim_raw >= args.target and fg_raw >= args.target,
              "similarity": sim_raw >= args.target,
              "foreground": fg_raw >= args.target}[args.gate]
    result["target"] = args.target
    result["gate"] = args.gate
    result["passed"] = passed
    warnings = []
    if args.tolerance != 12 or args.target != 98 or args.gate != "both":
        warnings.append(
            f"NON-DEFAULT PARAMETERS (tolerance {args.tolerance}, "
            f"target {args.target:g}, gate {args.gate}) — not "
            "comparable to the standard 98% @ tolerance 12 both-gate")
    if any(result["non_opaque_pixels"].values()):
        warnings.append(
            "non-opaque pixels composited over white "
            f"{result['non_opaque_pixels']} — verify the export "
            "background is really white")
    result["warnings"] = warnings
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"FIGMA DIFF {result['size']} tolerance {args.tolerance}")
        print(f"similarity:            {result['similarity']:.2f}% "
              f"(target {args.target:g}%)")
        print(f"foreground similarity: "
              f"{result['foreground_similarity']:.2f}%")
        print(f"ssim (grayscale):      {result['ssim_gray']:.4f}")
        print(f"design sha256[:16]:    {result['design_sha256_16']}")
        print(f"build sha256[:16]:     {result['build_sha256_16']}")
        for w in result["warnings"]:
            print(f"WARNING: {w}")
        print(f"differing pixels: {result['differing_pixels']} / "
              f"{result['total_pixels']} "
              f"(mean delta {result['mean_delta_on_differing']})")
        for r in result["worst_regions"]:
            print(f"  worst region row {r['row']} col {r['col']}: "
                  f"{r['differing_pct']}% differing")
        print("PASS" if passed else "BELOW TARGET")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""量一张图的明暗、冷暖和主要颜色，用来填画风卡。需要 Pillow，不联网，不改图。

python -B scripts/palette.py 图片路径 [更多图片]

金箔、刷痕这类材质量不出来，要放大了用眼睛看。
"""
import colorsys
import sys


def measure(path, colours=8):
    from PIL import Image
    small = Image.open(path).convert('RGB').resize((320, 180))
    pixels = list(small.get_flattened_data() if hasattr(small, 'get_flattened_data') else small.getdata())
    n = len(pixels)
    tone = dict(深=0, 中=0, 亮=0)
    heat = dict(暖=0, 冷=0, 灰=0)
    for r, g, b in pixels:
        light = 0.299 * r + 0.587 * g + 0.114 * b
        tone['深' if light < 72 else '中' if light < 170 else '亮'] += 1
        h, _, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if max(r, g, b) - min(r, g, b) < 18:
            heat['灰'] += 1
        else:
            heat['冷' if 0.22 < h < 0.80 else '暖'] += 1
    flat = small.quantize(colours, kmeans=4)
    table = flat.getpalette()
    main = [('#%02x%02x%02x' % tuple(table[i * 3:i * 3 + 3]), round(100 * c / n))
            for c, i in sorted(flat.getcolors(), reverse=True)]
    share = lambda d: {k: round(100 * v / n) for k, v in d.items()}
    return share(tone), share(heat), main


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    try:
        import PIL  # noqa: F401
    except ImportError:
        print('没有装 Pillow，量不了。直接用眼睛估深、中、亮各占几成。')
        return 1
    for path in sys.argv[1:]:
        tone, heat, colours = measure(path)
        print(path)
        print('  明暗%', tone, ' 冷暖%', heat)
        print('  主要颜色', '  '.join(f'{c} {p}%' for c, p in colours))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())

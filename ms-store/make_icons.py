#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""위험물 전문가 키우기 — PWA / MS 스토어 아이콘 생성기.

    python3 ms-store/make_icons.py

아트: 남색 배경 + 호박색 경고 삼각형(느낌표). 위험물·안전 테마.
출력: icons/            (manifest 아이콘·maskable·파비콘·애플터치)
      ms-store/icon-1024.png        (원본)
      ms-store/listing/app-icon-300x300.png (파트너 센터 스토어 로고)
      ms-store/listing/package-logo-1024.png (MSIX 패키지 로고 원본)
"""
import math
import pathlib

from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent          # <repo>/ms-store
ROOT = HERE.parent                                      # <repo>
OUT = ROOT / 'icons'
LISTING = HERE / 'listing'

S = 1024                    # 최종 크기
SS = 2                      # 슈퍼샘플 배수
W = S * SS

BG_TOP = (27, 42, 69)       # #1B2A45
BG_BOTTOM = (9, 14, 26)     # #090E1A


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def background(size=W):
    """세로 그라데이션 + 중앙 은은한 호박색 글로우."""
    img = Image.new('RGB', (size, size), BG_BOTTOM)
    d = ImageDraw.Draw(img)
    for y in range(size):
        d.line([(0, y), (size, y)], fill=_lerp(BG_TOP, BG_BOTTOM, y / (size - 1)))
    glow = Image.new('L', (size, size), 0)
    gd = ImageDraw.Draw(glow)
    r = int(size * 0.34)
    gd.ellipse([size // 2 - r, int(size * 0.46) - r, size // 2 + r, int(size * 0.46) + r], fill=55)
    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.09))
    img.paste(Image.new('RGB', (size, size), (245, 158, 11)), (0, 0), glow)
    return img


def rounded_polygon_mask(size, points, radius, blur=None):
    """꼭짓점을 둥글게 깎은 폴리곤 마스크(블러→임계값 방식)."""
    m = Image.new('L', (size, size), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    b = radius if blur is None else blur
    m = m.filter(ImageFilter.GaussianBlur(b))
    return m.point(lambda v: 255 if v > 127 else 0)


def gradient_fill(size, top, bottom):
    img = Image.new('RGB', (size, size), bottom)
    d = ImageDraw.Draw(img)
    for y in range(size):
        d.line([(0, y), (size, y)], fill=_lerp(top, bottom, y / (size - 1)))
    return img


def triangle_points(size):
    """위로 뾰족한 경고 삼각형(약간 아래로 치우친 무게중심)."""
    top = (size * 0.5, size * 0.215)
    left = (size * 0.145, size * 0.775)
    right = (size * 0.855, size * 0.775)
    return [top, right, left]


def exclamation(draw, size, fill):
    """삼각형 안의 느낌표: 둥근 막대 + 점."""
    cx = size * 0.5
    bar_w = size * 0.072
    bar_top = size * 0.400
    bar_bot = size * 0.585
    draw.rounded_rectangle(
        [cx - bar_w / 2, bar_top, cx + bar_w / 2, bar_bot],
        radius=bar_w / 2, fill=fill)
    r = size * 0.042
    cy = size * 0.663
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)


def art(size=S):
    """1024 기준 아트를 그려 RGB 이미지를 돌려준다."""
    k = size / S
    img = background(size)

    tri = [(x * k, y * k) for x, y in triangle_points(S)]
    tri_mask = rounded_polygon_mask(size, tri, size * 0.035)

    # 그림자
    sh = tri_mask.filter(ImageFilter.GaussianBlur(size * 0.03))
    shadow = Image.new('RGB', (size, size), (0, 0, 0))
    img.paste(shadow, (0, int(size * 0.012)), sh.point(lambda v: int(v * 0.55)))

    # 호박색 삼각형(위→아래 그라데이션)
    fill = gradient_fill(size, (252, 211, 77), (234, 88, 12))
    img.paste(fill, (0, 0), tri_mask)

    # 안쪽 남색 삼각형 → 띠 형태 외곽선
    inner = [(size * 0.5 + (x - size * 0.5) * 0.795,
              size * 0.545 + (y - size * 0.545) * 0.795) for x, y in tri]
    inner_mask = rounded_polygon_mask(size, inner, size * 0.02)
    dark = gradient_fill(size, (16, 25, 43), (8, 12, 22))
    img.paste(dark, (0, 0), inner_mask)

    d = ImageDraw.Draw(img)
    exclamation(d, size, (251, 191, 36))
    return img


def square(img: Image.Image, size: int, scale: float = 1.0) -> Image.Image:
    """배경색 정사각 캔버스 가운데에 아트를 scale 비율로 얹는다(maskable 대응)."""
    canvas = img.resize((size, size), Image.LANCZOS)
    if scale >= 0.999:
        return canvas
    bg = canvas.getpixel((1, 1))
    out = Image.new('RGB', (size, size), bg)
    inner = int(round(size * scale))
    off = (size - inner) // 2
    out.paste(canvas.resize((inner, inner), Image.LANCZOS), (off, off))
    return out


def main() -> None:
    base = art(S)
    OUT.mkdir(parents=True, exist_ok=True)
    LISTING.mkdir(parents=True, exist_ok=True)

    base.save(HERE / 'icon-1024.png', optimize=True)
    for size in (192, 512, 1024):
        square(base, size).save(OUT / f'icon-{size}.png', optimize=True)
    for size in (192, 512):
        square(base, size, 0.78).save(OUT / f'icon-maskable-{size}.png', optimize=True)
    square(base, 180).save(OUT / 'apple-touch-icon-180.png', optimize=True)
    for size in (16, 32, 48):
        square(base, size).save(OUT / f'favicon-{size}.png', optimize=True)

    square(base, 300).save(LISTING / 'app-icon-300x300.png', optimize=True)
    square(base, 1024).save(LISTING / 'package-logo-1024.png', optimize=True)

    for p in sorted(OUT.iterdir()):
        print(p.name, Image.open(p).size, p.stat().st_size)
    print('listing:', sorted(x.name for x in LISTING.iterdir()))


if __name__ == '__main__':
    main()

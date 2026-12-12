#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""원스토어 판매정보용 이미지 — 아이콘 512×512 · 그래픽 1024×578."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

# 1) 아이콘: 이미 있는 512 아이콘을 그대로 쓴다
icon_src = os.path.join(ROOT, "icons", "icon-512.png")
icon = Image.open(icon_src).convert("RGB")
if icon.size != (512, 512):
    icon = icon.resize((512, 512), Image.LANCZOS)
icon.save(os.path.join(HERE, "icon-512x512.png"), optimize=True)

# 2) 그래픽 1024×578: 아이콘 + 제목/부제
W, H = 1024, 578
bg = Image.new("RGB", (W, H), (15, 23, 42))
d = ImageDraw.Draw(bg)
# 배경 그라데이션 (좌상 15,23,42 → 우하 30,41,59)
for y in range(H):
    t = y / (H - 1)
    d.line([(0, y), (W, y)], fill=(int(15 + 15 * t), int(23 + 18 * t), int(42 + 17 * t)))
# 아이콘은 가장자리를 방사형으로 풀어 배경과 이어지게 얹는다
ic = icon.crop((86, 86, 426, 426)).resize((340, 340), Image.LANCZOS).convert("RGBA")
mask = Image.new("L", (340, 340), 0)
md = ImageDraw.Draw(mask)
cx = cy = 169
for r in range(170, 0, -1):
    # 중심 60%는 불투명, 바깥 40%는 부드럽게 사라짐
    a = 255 if r <= 102 else int(255 * ((170 - r) / 68.0) ** 1.2)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=max(0, min(255, a)))
ic.putalpha(mask)
bg.paste(ic, (80, 109), ic)

f_big = ImageFont.truetype(FONT, 52)
f_mid = ImageFont.truetype(FONT, 34)
f_small = ImageFont.truetype(FONT, 26)

x = 500
d.text((x, 140), "위험물 전문가 키우기", font=f_big, fill=(255, 255, 255), stroke_width=2, stroke_fill=(255, 255, 255))
d.text((x, 215), "현장 안전지킴이", font=f_mid, fill=(251, 191, 36), stroke_width=1, stroke_fill=(251, 191, 36))
d.text((x, 285), "무자격 수습 → 화공안전기술사", font=f_small, fill=(203, 213, 225))
d.text((x, 327), "→ 국가안전대진단 총괄수석", font=f_small, fill=(203, 213, 225))
d.text((x, 395), "위험물 제1~6류 기출·법령 퀴즈", font=f_small, fill=(148, 163, 184))
d.text((x, 437), "무료 · 광고 시청은 선택", font=f_small, fill=(148, 163, 184))

bg.save(os.path.join(HERE, "graphic-1024x578.png"), optimize=True)

for name in ("icon-512x512.png", "graphic-1024x578.png"):
    p = os.path.join(HERE, name)
    im = Image.open(p)
    print(name, im.size, os.path.getsize(p), "bytes")

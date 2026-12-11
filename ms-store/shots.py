#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MS 스토어 목록용 스크린샷 3장(1920×1080) — 라이브 페이지에서 캡처.

    python3 ms-store/shots.py

1) 뷰포트 1280×720 · device_scale_factor 1.5 로 라이브 게임을 전체 페이지 캡처(ms-store/raw/)
2) 1920×1080 캔버스에 배경(같은 화면 흐림) + 본문(높이 1080에 맞춰 축소)을 합성 → screenshots/
   (스토어 규격 1920×1080 · 한 화면에 UI 전체가 보이도록)
"""
import asyncio
import os
import pathlib

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/tmp/pwlibs2/root/usr/lib/x86_64-linux-gnu:/workspace/tmp/pwlibs2/root/lib/x86_64-linux-gnu",
)
from PIL import Image, ImageEnhance, ImageFilter
from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / 'screenshots'
RAW = HERE / 'raw'
URL = 'https://mkkplus1-star.github.io/hazmat-expert-game/'
W, H = 1920, 1080


def compose(raw_path: pathlib.Path, out_path: pathlib.Path) -> None:
    src = Image.open(raw_path).convert('RGB')
    # 배경: 화면을 1920×1080에 꽉 채워 자르고 흐리게 + 어둡게
    scale = max(W / src.width, H / src.height)
    bg = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
    left = (bg.width - W) // 2
    top = (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(48))
    bg = ImageEnhance.Brightness(bg).enhance(0.45)

    # 본문: 높이 1080에 맞춰 축소해 가운데
    fg = src.resize((round(src.width * H / src.height), H), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, 0))
    bg.save(out_path, optimize=True)


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    shots = []

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={'width': 1280, 'height': 720},
                                        device_scale_factor=1.5)
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until='load')
        await pg.wait_for_timeout(1800)
        # 스토어 스크린샷에서는 빈 광고 자리표시(승인 전)와 하단 사이트 안내만 숨긴다. 게임 내용은 그대로.
        await pg.add_style_tag(content='#ad-top,#ad-bottom,nav[aria-label="사이트 안내"]{display:none !important;}')
        await pg.wait_for_timeout(300)

        await pg.screenshot(path=str(RAW / '01-main.png'), full_page=True)
        shots.append(('01-main.png', 'screenshot-01-main-1920x1080.png'))

        await pg.click('#btn-patrol')
        await pg.wait_for_timeout(1200)
        await pg.evaluate("window.scrollTo(0,0)")
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=str(RAW / '02-quiz.png'), full_page=True)
        shots.append(('02-quiz.png', 'screenshot-02-quiz-1920x1080.png'))

        await pg.evaluate("openCareerModal()")
        await pg.wait_for_timeout(900)
        await pg.evaluate("window.scrollTo(0,0)")
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=str(RAW / '03-career.png'), full_page=True)
        shots.append(('03-career.png', 'screenshot-03-career-1920x1080.png'))

        sw = await pg.evaluate("""async () => {
            const r = await navigator.serviceWorker.getRegistration();
            return r ? (r.active ? r.active.state : r.installing ? 'installing' : 'waiting') : 'none';
        }""")
        print('serviceWorker:', sw)
        await ctx.close()
        await browser.close()

    for raw_name, out_name in shots:
        compose(RAW / raw_name, OUT / out_name)
    for f in sorted(OUT.glob('*.png')):
        print(f.name, Image.open(f).size, f.stat().st_size)


asyncio.run(main())

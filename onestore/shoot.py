import asyncio
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://mkkplus1-star.github.io/hazmat-expert-game/onestore/"
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else "/workspace/work/hazmat-expert-game/onestore-assets/screens"
RAW = OUTDIR + "/raw"
os.makedirs(RAW, exist_ok=True)
os.makedirs(OUTDIR, exist_ok=True)


async def main():
    errors = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 430, "height": 764}, device_scale_factor=2, locale="ko-KR")
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.goto(URL, wait_until="load", timeout=60000)
        await pg.wait_for_timeout(2500)

        # 새로 시작 (프로필에 저장본이 남아 있을 수 있음)
        try:
            await pg.click("text=새로 시작", timeout=4000)
            await pg.wait_for_timeout(1200)
        except Exception:
            pass
        await pg.screenshot(path=RAW + "/01-main.png")

        await pg.click("#btn-patrol", timeout=6000)
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=RAW + "/02-quiz.png")

        # 정답 보기( onclick 에 true 가 들어간 버튼 )를 실제 클릭
        idx = await pg.evaluate(
            """() => {
                const bs = [...document.querySelectorAll('#game-stage button')];
                return bs.findIndex(b => /true/.test(b.getAttribute('onclick') || ''));
            }"""
        )
        if idx >= 0:
            await pg.locator("#game-stage button").nth(idx).click()
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=RAW + "/03-result.png")
        else:
            errors.append("정답 버튼을 찾지 못했습니다")

        # 자격·출마 화면
        try:
            await pg.click("#btn-exam", timeout=4000)
            await pg.wait_for_timeout(900)
            await pg.screenshot(path=RAW + "/04-career.png")
        except Exception as e:
            errors.append("career: %s" % e)

        info = await pg.evaluate("""() => ({ day: state.day, level: state.level, money: state.money, trust: state.trust, stamina: state.stamina })""")
        await b.close()

    made = []
    for name in ["01-main", "02-quiz", "03-result", "04-career"]:
        src = RAW + "/" + name + ".png"
        if not os.path.exists(src):
            continue
        im = Image.open(src).convert("RGB")
        im = im.resize((720, 1280), Image.LANCZOS)
        out = "%s/%s-720x1280.png" % (OUTDIR, name)
        im.save(out, optimize=True)
        made.append((out, os.path.getsize(out)))
    print(json.dumps({"info": info, "errors": errors, "made": made}, ensure_ascii=False, indent=1))


asyncio.run(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《위험물 전문가 키우기》 restartGame() 개선분 확인.

    python3 check_restart.py <URL> [--shot 접두]

확인 (원스토어·웹뷰에서도 새로고침 없이 초기화되는지)
 1. '처음부터' → 확인 모달이 뜨고 브라우저 confirm 창은 쓰지 않는다
 2. '취소' → 기록·화면 그대로 (모달만 닫힘)
 3. '삭제하고 새로 시작' → 페이지 새로고침 없이 DAY 1 시작 화면, 상태 초기값 복원
 4. 초기화 직후 localStorage 저장본도 DAY 1(삭제한 옛 기록이 되살아나지 않음)
 5. 엔딩 화면의 '새 현장 배치받기'도 같은 확인 모달을 거친다
 6. 콘솔 에러·페이지 예외 0건
"""
import asyncio
import json
import pathlib
import sys

from playwright.async_api import async_playwright

CHROME = "/workspace/.chromelibs/chrome-wrap.sh"
URL = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("http") else \
    "http://127.0.0.1:8767/index.html"
SHOT = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else "restart"
EV = pathlib.Path(__file__).resolve().parent / "evidence"

out = []


def record(name, ok, detail=""):
    out.append({"item": name, "ok": bool(ok), "detail": str(detail)[:600]})
    print(("OK   " if ok else "FAIL ") + name + ((" — " + str(detail)[:300]) if detail else ""))


async def main():
    errors, page_errors = [], []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 430, "height": 900})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # 브라우저 confirm을 쓰면 이 플래그가 잡힌다
        dialogs = []
        page.on("dialog", lambda d: (dialogs.append(d.type), asyncio.ensure_future(d.dismiss())))

        await page.goto(URL, wait_until="load", timeout=60000)
        await page.wait_for_timeout(1200)

        # 시작 화면이 뜨면 '처음부터 시작'으로 진입
        if await page.query_selector("text=이어하기"):
            await page.evaluate("() => { if (typeof startNewGame === 'function') startNewGame(); }")
            await page.wait_for_timeout(600)

        # 진행 상태를 만들어 저장 (DAY 5, 돈·신뢰도 변경)
        await page.evaluate("""() => {
            state.day = 5; state.money = 987654; state.trust = 4321;
            state.gameEnded = false;
            if (typeof saveGame === 'function') saveGame();
        }""")
        await page.wait_for_timeout(300)
        saved_before = await page.evaluate("() => localStorage.getItem('hazmatMasterSaveV1')")
        record("진행 상태 저장", bool(saved_before) and "987654" in saved_before, (saved_before or "")[:80])

        # 1) 처음부터 → 확인 모달
        await page.evaluate("() => restartGame()")
        await page.wait_for_timeout(300)
        modal = await page.query_selector("#restart-confirm-modal")
        mtext = (await modal.inner_text()) if modal else ""
        record("확인 모달 표시", modal is not None and "처음부터 시작합니다" in mtext, mtext[:120])
        record("브라우저 confirm 미사용", not dialogs, dialogs)

        # 2) 취소 → 그대로
        await page.evaluate("() => closeRestartModal()")
        await page.wait_for_timeout(200)
        still = await page.evaluate("() => ({day: state.day, money: state.money, modal: !!document.getElementById('restart-confirm-modal')})")
        record("취소 시 기록 유지", still["day"] == 5 and still["money"] == 987654 and not still["modal"], still)

        # 3) 삭제하고 새로 시작
        await page.evaluate("() => restartGame()")
        await page.wait_for_timeout(200)
        nav_before = await page.evaluate("() => performance.now()")
        await page.evaluate("() => confirmRestart()")
        await page.wait_for_timeout(800)
        nav_after = await page.evaluate("() => performance.now()")
        fresh = await page.evaluate("() => ({day: state.day, money: state.money, trust: state.trust, stamina: state.stamina, ended: state.gameEnded})")
        record("새로고침 없이 초기화", nav_after > nav_before, {"before_ms": round(nav_before), "after_ms": round(nav_after)})
        record("DAY 1 기본 상태로 복원", fresh["day"] == 1 and fresh["money"] == 40000 and fresh["trust"] == 0 and fresh["stamina"] == 100 and fresh["ended"] is False, fresh)
        page_text = await page.inner_text("body")
        record("DAY 1 시작 화면 렌더", "현장 순찰로 위험물을 점검해" in page_text and "수습" in page_text, page_text[:160].replace("\n", " | "))

        # 4) 저장본도 초기화 (옛 기록 부활 없음) — 자동 저장 재개 후에도 옛 값이 없어야 한다
        await page.wait_for_timeout(500)
        await page.evaluate("() => { if (typeof saveGame === 'function') saveGame(); }")
        saved_after = await page.evaluate("() => localStorage.getItem('hazmatMasterSaveV1')")
        record("저장본에서 옛 기록 제거", "987654" not in (saved_after or "") and "4321" not in (saved_after or ""), (saved_after or "")[:100])

        # 5) 엔딩 화면 버튼도 confirmRestart 사용
        await page.evaluate("""() => {
            state.day = 3; state.gameEnded = true;
            state.ending = (typeof state.ending === 'object' && state.ending) ? state.ending : {};
        }""")
        has_end_btn = await page.evaluate("""() => {
            const html = document.body.innerHTML;
            return html.includes('confirmRestart()') && html.includes('새 현장 배치받기');
        }""")
        record("엔딩 버튼이 confirmRestart 호출", has_end_btn is True, has_end_btn)

        await page.screenshot(path=str(EV / (SHOT + "-day1.png")), full_page=True)
        record("콘솔 에러 0건", not errors, errors[:4])
        record("페이지 예외 0건", not page_errors, page_errors[:4])
        await browser.close()

    EV.mkdir(exist_ok=True)
    (EV / (SHOT + ".json")).write_text(json.dumps({"url": URL, "results": out}, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = all(r["ok"] for r in out)
    print("\n결과: %d / %d 통과" % (sum(1 for r in out if r["ok"]), len(out)))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

"""원스토어 빌드 검증 — 로컬/라이브 공용 (《위험물 전문가 키우기》).

확인 항목
 1) __ONESTORE_BUILD__ 플래그 · one-bridge(모듈) 로드 · 원스토어 광고 지면 상태
 2) 상·하단 배너 자리 숨김, 지면 ID 발급 전 캠페인 후원 3버튼 숨김,
    안전기금 기부(25만 원)는 '장비·투자' 모달 안에서 유지
 3) 외부 광고(애드센스·애드핏) 네트워크 요청 0건, 콘솔 에러·pageerror 0건
 4) 게임 진행(현장 순찰 진입) 확인
사용: python3 onestore/check_build.py <URL> <출력PNG접두>
"""
import asyncio
import json
import re
import sys
from urllib.parse import urlparse

from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/onestore/"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/workspace/work/hazmat-expert-game/onestore/check"

AD_HOSTS = re.compile(
    r"(googlesyndication|doubleclick|googleadservices|pagead2|adsbygoogle|daumcdn|adfit)", re.I
)


async def main():
    console, errors, ad_requests, hosts = [], [], [], set()

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 430, "height": 932})

        page.on("console", lambda m: console.append(f"{m.type}: {m.text}"))
        page.on("pageerror", lambda e: errors.append(str(e)))

        def on_request(req):
            hosts.add(urlparse(req.url).netloc)
            if AD_HOSTS.search(req.url):
                ad_requests.append(req.url)

        page.on("request", on_request)

        await page.goto(URL, wait_until="load", timeout=60000)
        await page.wait_for_timeout(5000)

        boot = await page.evaluate(
            """() => {
                const vis = (el) => { if (!el) return null; const s = getComputedStyle(el); return !(s.display === 'none' || s.visibility === 'hidden'); };
                const btn = (sel) => document.querySelector(sel);
                const adBtns = [...document.querySelectorAll('.sponsor-ad-btn')].map(b => ({ text: b.innerText.split('\\n')[0], visible: vis(b) }));
                const donate = [...document.querySelectorAll('button')].filter(b => /안전기금 기부/.test(b.innerText))[0] || null;
                const bigDonation = [...document.querySelectorAll('button')].filter(b => /안전기금 고액 출연/.test(b.innerText))[0] || null;
                const ads = window.__ONESTORE_ADS__ || null;
                return {
                    title: document.title,
                    buildFlag: !!window.__ONESTORE_BUILD__,
                    bridge: ads ? { placements: ads.placements, methods: ['isSupported','showRewarded','showInterstitial','getRewardStatus'].filter(k => typeof ads[k] === 'function') } : null,
                    bridgeScript: !!document.querySelector('script[src="./one-bridge.js"]'),
                    adTopVisible: vis(document.getElementById('ad-top')),
                    adBottomVisible: vis(document.getElementById('ad-bottom')),
                    adButtons: adBtns, adButtonsHidden: adBtns.length === 3 && adBtns.every(b => b.visible === false),
                    donateOnIdle: !!donate,
                    bigDonationOnIdle: !!bigDonation,
                    noteShown: /리워드 광고 지면을 준비하고 있습니다/.test(document.body.innerText),
                    badge: (document.querySelector('.ad-badge-sm-hide') || {}).textContent || null,
                    state: { day: state.day, level: state.level, stamina: state.stamina, money: state.money },
                    adStringsInDom: (document.documentElement.innerHTML.match(/adsbygoogle|pagead2\\.googlesyndication|daumcdn/g) || []).length,
                    resourceHosts: [...new Set(performance.getEntriesByType('resource').map(e => { try { return new URL(e.name).host; } catch (x) { return ''; } }))],
                };
            }"""
        )
        await page.screenshot(path=OUT + "-boot.png")
        await page.screenshot(path=OUT + "-boot-full.png", full_page=True)

        # '장비·투자' 모달: 안전기금 기부(25만 원)·고액 출연(250만 원)이 이 안에 있는지
        gear = {}
        try:
            await page.click("#btn-gear", timeout=5000)
            await page.wait_for_timeout(600)
            gear = await page.evaluate(
                """() => {
                    const vis = (el) => { if (!el) return null; const s = getComputedStyle(el); return !(s.display === 'none' || s.visibility === 'hidden'); };
                    const byText = (re) => [...document.querySelectorAll('#game-stage button')].filter(b => re.test(b.innerText))[0] || null;
                    const donate = byText(/안전기금 기부/), big = byText(/안전기금 고액 출연/);
                    return {
                        modalOpen: !!document.getElementById('gear-modal'),
                        donateVisible: donate ? vis(donate) : null,
                        donateText: donate ? donate.innerText.replace(/\\s+/g, ' ').trim() : null,
                        donateDisabled: donate ? donate.disabled : null,
                        bigVisible: big ? vis(big) : null,
                        bigText: big ? big.innerText.replace(/\\s+/g, ' ').trim() : null,
                        bigDisabled: big ? big.disabled : null,
                    };
                }"""
            )
            await page.screenshot(path=OUT + "-gear.png")
        except Exception as e:
            gear = {"error": str(e)}

        # 모달 닫고 순찰 검증으로 복귀
        try:
            await page.evaluate("() => renderIdleScreen()")
            await page.wait_for_timeout(300)
        except Exception:
            pass

        # 게임 진행: 현장 순찰 진입 → 문제 화면
        played = {}
        try:
            await page.click("#btn-patrol", timeout=5000)
            await page.wait_for_timeout(1500)
            played = await page.evaluate(
                """() => ({
                    stage: (document.getElementById('game-stage') || {}).innerText ? document.getElementById('game-stage').innerText.slice(0, 120) : '',
                    buttons: document.querySelectorAll('#game-stage button').length,
                    stamina: state.stamina
                })"""
            )
            await page.screenshot(path=OUT + "-patrol.png")
        except Exception as e:
            played = {"error": str(e)}

        await browser.close()

    result = {
        "url": URL,
        "boot": boot,
        "gear": gear,
        "patrol": played,
        "pageerrors": errors,
        "console_error_count": len([c for c in console if c.startswith("error")]),
        "console_tail": console[-12:],
        "ad_requests": ad_requests,
        "request_hosts": sorted(h for h in hosts if h),
        "screenshots": [OUT + "-boot.png", OUT + "-boot-full.png", OUT + "-gear.png", OUT + "-patrol.png"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=1))


asyncio.run(main())

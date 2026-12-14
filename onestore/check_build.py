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

        # 스토리 팝업(프롤로그·마일스톤)이 떠 있으면 모두 닫는다 — 광고 카드·순찰 클릭을 가로막는다
        for _ in range(12):
            closed = await page.evaluate(
                """() => {
                    const el = document.getElementById('story-modal') || document.getElementById('story-popup-overlay');
                    if (!el) return false;
                    const btn = [...el.querySelectorAll('button')].find(b => /closeStoryPopup/.test(b.getAttribute('onclick') || ''));
                    if (!btn) return false;
                    btn.click();
                    return true;
                }"""
            )
            if not closed:
                break
            await page.wait_for_timeout(250)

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

        # SSV 없이 동작하는지 — 가짜 브리지로 보상 흐름만 검사(앱 웹뷰 밖에서는 실제 SDK가 응답하지 않음)
        flow = {}
        try:
            flow = await page.evaluate(
                """async () => {
                    const real = window.__ONESTORE_ADS__;
                    const mk = (shown) => ({
                        placements: real.placements,
                        isSupported: () => true,
                        showRewarded: async () => ({ status: shown, reason: shown === 'rewarded' ? '' : 'user_canceled' }),
                        showInterstitial: async () => ({ status: 'shown' }),
                        getRewardStatus: async () => ({ status: 'received' })
                    });
                    const out = {};
                    try {
                        window.__ONESTORE_ADS__ = mk('rewarded');
                        out.rewarded = await AdBridge.showRewarded('exp');
                        window.__ONESTORE_ADS__ = mk('dismissed');
                        out.dismissed = await AdBridge.showRewarded('money');
                        window.__ONESTORE_ADS__ = real;
                    } catch (e) { out.error = String(e); }
                    return out;
                }"""
            )
        except Exception as e:
            flow = {"error": str(e)}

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

    EXPECT = {
        "exp": "xEKY2-SB2N-HLYJ-R4DH",
        "stamina": "xEKY2-SB2N-HLYJ-R4DH",
        "money": "xEKY2-SB2N-HLYJ-R4DH",
        "interstitial": "xMDMU-ERF4-L774-GHBW",
    }
    checks = [
        ("원스토어 빌드 플래그", boot.get("buildFlag") is True),
        ("one-bridge 로드", boot.get("bridgeScript") is True),
        ("지면 ID 4종 주입", (boot.get("bridge") or {}).get("placements") == EXPECT, (boot.get("bridge") or {}).get("placements")),
        ("배너 자리 숨김", boot.get("adTopVisible") is False and boot.get("adBottomVisible") is False),
        ("캠페인 후원 3버튼 노출(지면 반영)", boot.get("adButtonsHidden") is False,
         [(b.get("text"), b.get("visible")) for b in (boot.get("adButtons") or [])]),
        ("지면 대기 안내 미표시", boot.get("noteShown") is False),
        ("광고 SDK 호스트 접속(h5sdk.onestore.net)", "h5sdk.onestore.net" in (boot.get("resourceHosts") or [])),
        ("가짜 브리지: 시청 완료 → 보상 지급(ok)", (flow.get("rewarded") or {}).get("ok") is True, flow.get("rewarded")),
        ("가짜 브리지: 중도 이탈 → 보상 거부", (flow.get("dismissed") or {}).get("ok") is False, flow.get("dismissed")),
        ("외부 광고 요청 0건", len(ad_requests) == 0, ad_requests),
        ("콘솔 에러 0건", len([c for c in console if c.startswith("error")]) == 0),
        ("페이지 예외 0건", len(errors) == 0, errors[:3]),
        ("게임 진행(현장 순찰 진입)", bool(played.get("buttons"))),
        ("안전기금 기부(모달) 유지", gear.get("donateVisible") is True),
    ]
    for name, ok, *rest in checks:
        print(("OK   " if ok else "FAIL ") + name + ((" — " + str(rest[0])) if rest else ""))
    passed = sum(1 for c in checks if c[1])
    print("\n결과: %d / %d 통과" % (passed, len(checks)))

    result = {
        "url": URL,
        "boot": boot,
        "flow": flow,
        "checks": [{"name": c[0], "ok": c[1], "detail": (c[2] if len(c) > 2 else "")} for c in checks],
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
    sys.exit(0 if passed == len(checks) else 1)


asyncio.run(main())

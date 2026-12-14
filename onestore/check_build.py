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
import os
import re
import sys
from urllib.parse import urlparse

from playwright.async_api import async_playwright

# 실행 브라우저: 환경변수 CHROME > 래퍼 스크립트 > 플레이라이트 기본값
CHROME = os.environ.get("CHROME", "/workspace/.chromelibs/chrome-wrap.sh")
LAUNCH = {"args": ["--no-sandbox", "--disable-gpu"]}
if not os.path.exists(CHROME):
    CHROME = None

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/onestore/"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/workspace/work/hazmat-expert-game/onestore/check"

AD_HOSTS = re.compile(
    r"(googlesyndication|doubleclick|googleadservices|pagead2|adsbygoogle|daumcdn|adfit)", re.I
)


async def main():
    console, errors, ad_requests, hosts = [], [], [], set()

    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME, **LAUNCH)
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
                        getRewardStatus: async () => ({ status: 'pending' })   // SSV 콜백 서버가 없는 정적 웹 — 영영 received 가 아니다
                    });
                    const out = {};
                    try {
                        window.__ONESTORE_ADS__ = mk('rewarded');
                        const t0 = Date.now();
                        out.rewarded = await AdBridge.showRewarded('exp');
                        out.ms = Date.now() - t0;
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

        # ---------- 원스토어 전면(인터스티셜) 광고 노출 타이밍 ----------
        # 가짜 브리지(호출 기록)로 3일 주기·초반 보호·90초 쿨다운·일 4회 상한·실패 무영향을 확인한다.
        ad = {}
        try:
            ad = await page.evaluate(
                """() => {
      const real = window.__ONESTORE_ADS__;
      const KEY = 'hazmatMasterInt.v1';
      const calls = [];
      const today = (() => { const d = new Date(); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); })();
      const setSt = (o) => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} };
      const clearSt = () => { try { localStorage.removeItem(KEY); } catch (e) {} };
      const mk = (opt) => {
        opt = opt || {};
        return {
          placements: Object.assign({}, real.placements, opt.placements || {}),
          isSupported: () => opt.supported === false ? false : true,
          showRewarded: async () => ({ status: 'rewarded' }),
          getRewardStatus: async () => ({ status: 'received' }),
          showInterstitial: (o) => {
            calls.push(o);
            if (opt.fail) return Promise.reject(new Error('sdk fail'));
            if (opt.throw) throw new Error('sdk throw');
            return Promise.resolve({ status: 'shown' });
          }
        };
      };
      const out = { phase: {} };
      try {
        // A) 초반 보호 + 교대마감 3일 주기
        window.__ONESTORE_ADS__ = mk();
        clearSt();
        out.phase.day1 = AdBridge.interstitialOnDayEnd(1);
        out.phase.day2 = AdBridge.interstitialOnDayEnd(2);
        out.phase.day4 = AdBridge.interstitialOnDayEnd(4);
        out.phase.day5 = AdBridge.interstitialOnDayEnd(5);
        out.phase.beforeAny = calls.length;
        out.phase.day3 = AdBridge.interstitialOnDayEnd(3);
        out.phase.afterDay3 = calls.length;
        out.phase.first = calls[0] ? { placementId: calls[0].placementId, tag: calls[0].tag } : null;
        // B) 90초 쿨다운
        out.phase.again = AdBridge.interstitialShow('again');
        out.phase.day6 = AdBridge.interstitialOnDayEnd(6);
        out.phase.afterCooldown = calls.length;
        // C) 쿨다운 91초 경과 → DAY 6 노출
        setSt({ date: today, count: 1, last: Date.now() - 91000 });
        out.phase.day6b = AdBridge.interstitialOnDayEnd(6);
        out.phase.afterElapsed = calls.length;
        // D) 로컬 날짜 하루 4회 상한
        setSt({ date: today, count: 4, last: Date.now() - 200000 });
        out.phase.capped = AdBridge.interstitialShow('capped');
        out.phase.afterCap = calls.length;
        // E) 전면 지면 ID 없음 / F) SDK 미지원 → 요청하지 않는다
        clearSt();
        window.__ONESTORE_ADS__ = mk({ placements: { interstitial: '' } });
        out.phase.noPlacement = AdBridge.interstitialShow('noplace');
        window.__ONESTORE_ADS__ = mk({ supported: false });
        out.phase.unsupported = AdBridge.interstitialShow('unsupported');
        // G) SDK 거부·예외 — 요청해도 진행은 그대로
        clearSt();
        window.__ONESTORE_ADS__ = mk({ fail: true });
        out.phase.failRequested = AdBridge.interstitialOnDayEnd(9);
        clearSt();
        window.__ONESTORE_ADS__ = mk({ throw: true });
        out.phase.throwRequested = AdBridge.interstitialOnDayEnd(12);
        // H) 웹 모드에서는 요청하지 않는다
        clearSt();
        window.__ONESTORE_ADS__ = mk();
        const mode = AD_CONFIG.mode;
        AD_CONFIG.mode = 'web';
        out.phase.webMode = AdBridge.interstitialShow('web');
        AD_CONFIG.mode = mode;
        // I) 호출 지점 배선 — 교대마감으로 DAY 3 도달 시 1회
        clearSt();
        const before = calls.length;
        state.money = 999999999;
        state.day = 2;
        state.gameEnded = false;
        state.seenOffers = CAREER_OFFERS.map(o => o.id);   // 이직·공직 제안 팝업이 먼저 뜨는 경로 차단
        nextDay();
        out.phase.afterNextDay = {
          day: state.day,
          calls: calls.length - before,
          last: calls[calls.length - 1] || null,
          stage: ((document.getElementById('game-stage') || {}).innerText || '').slice(0, 40)
        };
      } catch (e) { out.error = String(e); }
      window.__ONESTORE_ADS__ = real;
      out.calls = calls.length;
      return out;
                }"""
            )
        except Exception as e:
            ad = {"error": str(e)}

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
        ("가짜 브리지: SSV 없이 지연 없이 지급(<3s)",
         (flow.get("rewarded") or {}).get("reason") == "rewarded" and (flow.get("ms") if flow.get("ms") is not None else 99999) < 3000,
         {"reason": (flow.get("rewarded") or {}).get("reason"), "ms": flow.get("ms")}),
        ("가짜 브리지: 중도 이탈 → 보상 거부", (flow.get("dismissed") or {}).get("ok") is False, flow.get("dismissed")),
        ("외부 광고 요청 0건", len(ad_requests) == 0, ad_requests),
        ("콘솔 에러 0건", len([c for c in console if c.startswith("error")]) == 0),
        ("페이지 예외 0건", len(errors) == 0, errors[:3]),
        ("게임 진행(현장 순찰 진입)", bool(played.get("buttons"))),
        ("안전기금 기부(모달) 유지", gear.get("donateVisible") is True),
    ]
    ph = (ad or {}).get("phase", {}) or {}
    nd = ph.get("afterNextDay") or {}
    checks += [
        ("전면: 초반 2일·버3일 호출 안 함", ph.get("beforeAny") == 0 and ph.get("day1") is False and ph.get("day2") is False
         and ph.get("day4") is False and ph.get("day5") is False,
         {"day1": ph.get("day1"), "day2": ph.get("day2"), "day4": ph.get("day4"), "day5": ph.get("day5"), "calls": ph.get("beforeAny")}),
        ("전면: DAY 3에 1회 호출", ph.get("day3") is True and ph.get("afterDay3") == 1,
         {"day3": ph.get("day3"), "n": ph.get("afterDay3")}),
        ("전면: 지면 ID = xMDMU-ERF4-L774-GHBW", (ph.get("first") or {}).get("placementId") == "xMDMU-ERF4-L774-GHBW", ph.get("first")),
        ("전면: 90초 쿨다운 차단", ph.get("again") is False and ph.get("day6") is False and ph.get("afterCooldown") == 1,
         {"again": ph.get("again"), "day6": ph.get("day6"), "n": ph.get("afterCooldown")}),
        ("전면: 쿨다운 경과 후 DAY 6 노출", ph.get("day6b") is True and ph.get("afterElapsed") == 2, ph.get("afterElapsed")),
        ("전면: 하루 4회 상한", ph.get("capped") is False and ph.get("afterCap") == 2,
         {"capped": ph.get("capped"), "n": ph.get("afterCap")}),
        ("전면: 지면 ID 없으면 요청 안 함", ph.get("noPlacement") is False, ph.get("noPlacement")),
        ("전면: SDK 미지원이면 요청 안 함", ph.get("unsupported") is False, ph.get("unsupported")),
        ("전면: SDK 거부·예외에도 진행", ph.get("failRequested") is True and ph.get("throwRequested") is False,
         {"reject": ph.get("failRequested"), "throw": ph.get("throwRequested")}),
        ("전면: 웹 모드 미노출", ph.get("webMode") is False, ph.get("webMode")),
        ("전면: 교대마감(DAY 3) 배선 1회", nd.get("day") == 3 and nd.get("calls") == 1, nd),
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
        "interstitial": ad,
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

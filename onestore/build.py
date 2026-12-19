#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""원스토어(ONE store) Web 상품용 실행 페이지 생성 — 《위험물 전문가 키우기》.

- 원본: ../index.html (웹판. 게임 로직·문항·밸런스는 건드리지 않는다)
- 하는 일:
  1. window.__ONESTORE_BUILD__ = true 를 head 초입에 넣어 광고 어댑터가 원스토어 분기를 타게 한다.
  2. AD_CONFIG.mode 를 'onestore' 로 고정하고 지면 ID 자리(빈 값)를 만든다.
  3. 외부 광고(구글 애드센스) 로더·배너 렌더를 제거한다(원스토어는 인앱 광고만 허용).
  4. 상단·하단 배너 자리를 숨기고, 지면 ID가 없으면 캠페인 후원 3버튼을 숨긴다
     (광고 없는 보상 지급 방지). 안전기금 기부는 광고와 무관한 자금 선택지라
     '장비·투자' 모달 안에 있어 이 빌드에서도 그대로 둔다(광고 지면과 무관).
  5. 원스토어 브리지(one-bridge.js) 태그를 넣고 PWA(매니페스트·서비스워커) 배선을 뺀다.
- 실행 URL: https://mkkplus1-star.github.io/hazmat-expert-game/onestore/
- 전면광고: 교대마감 후반부 마일스톤 DAY 62·80(전체 87일의 71%·92%, 만 52세·61세)에만
  요청한다. 초반·중반에는 부르지 않는다(180초 쿨다운·하루 3회 상한은 안전장치로 유지).
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "index.html")
OUT_DIR = HERE

FLAG = (
    '    <meta charset="UTF-8">\n'
    '    <script>window.__ONESTORE_BUILD__ = true;</script>\n'
)
BRIDGE = (
    "    <!-- 원스토어 Web 상품 전용 브리지 (원스토어 빌드에서만 로드) -->\n"
    '    <script type="module" src="./one-bridge.js"></script>\n'
)

HELPERS = '''        // 원스토어 빌드: 배너 자리 숨김 · 지면 제한 상태 (광고 없는 보상 지급 방지)
        let adsLimited = false;
        function hideAdArea(id) {
            try {
                const el = document.getElementById(id);
                if (!el) return;
                if (el.classList) el.classList.add('hidden');
                if (el.style) el.style.display = 'none';
            } catch (e) {}
        }
        function hideAllAdAreas() { hideAdArea('ad-top'); hideAdArea('ad-bottom'); }

'''

ONESTORE_ADS = '''            // ---------- 원스토어 H5 Game SDK (리워드) ----------
            function isOnestore() {
                const mode = (AD_CONFIG && AD_CONFIG.mode) || '';
                if (mode === 'onestore') return true;
                if (mode === 'web' || mode === 'toss') return false;
                return !!(window.__ONESTORE_BUILD__ || window.__ONESTORE_ADS__);
            }

            // 지면 ID는 브리지(one-bridge.js)가 주입한 값을 우선 쓰고, 없으면 AD_CONFIG 값을 쓴다.
            function onestorePlacement(type) {
                const b = window.__ONESTORE_ADS__ || {};
                const bridge = b.placements || {};
                const conf = (AD_CONFIG.onestore && AD_CONFIG.onestore.placements) || {};
                const pick = (k) => bridge[k] || conf[k] || '';
                return (type && pick(type)) || '';
            }

            function onestoreHasPlacements() {
                return !!(onestorePlacement('exp') || onestorePlacement('stamina') || onestorePlacement('money'));
            }

            async function onestoreRewarded(type) {
                const b = window.__ONESTORE_ADS__;
                if (!b || !b.showRewarded) return { ok: false, reason: 'unsupported' };
                if (b.isSupported && !b.isSupported('rewarded')) return { ok: false, reason: 'unsupported' };
                const placementId = onestorePlacement(type);
                if (!placementId) return { ok: false, reason: 'no-placement' };

                // requestId: 광고 요청마다 새로 발급. 보상 수신 조회(getRewardStatus)의 대조 키.
                const requestId = 'hz-' + Date.now() + '-' + Math.random().toString(36).slice(2, 10);
                let res;
                try { res = await b.showRewarded({ placementId: placementId, requestId: requestId }); }
                catch (e) { return { ok: false, reason: 'error' }; }
                if (!res || res.status !== 'rewarded') {
                    const r = (res && res.reason) || '';
                    if (res && res.status === 'dismissed') return { ok: false, reason: 'dismissed' };
                    if (r === 'no_fill') return { ok: false, reason: 'no-fill' };
                    if (r === 'ad_opt_out' || r === 'platform_not_supported') return { ok: false, reason: 'unsupported' };
                    if (r === 'already_showing') return { ok: false, reason: 'error' };
                    return { ok: false, reason: 'failed' };
                }

                // 정적 웹 게임이라 SSV 콜백 서버가 없다 — 시청 완료(rewarded)를 받으면 그대로 지급한다.
                // (예전에는 getRewardStatus(SSV)를 30초 폴링해, 콜백 서버가 없으면 영영 received 가 되지 않아
                //  끝까지 본 사람에게 '보상 확인 지연' 실패가 났다. 지금은 폴링하지 않는다.)
                gtagEvent('ad_impression', { reward_type: type, env: 'onestore' });
                return { ok: true, reason: 'rewarded' };
            }

            function markLimited() {
                adsLimited = true;
                hideAllAdAreas();
                try {
                    if (!document.getElementById('onestore-limited-style')) {
                        const st = document.createElement('style');
                        st.id = 'onestore-limited-style';
                        st.textContent = '.sponsor-ad-btn{display:none!important}';
                        document.head.appendChild(st);
                    }
                } catch (e) {}
            }
            function isLimited() { return adsLimited; }

            // ---------- 원스토어 전면(인터스티셜) 광고 — 후반부 전용 노출 가드 ----------
            // 2026-12-15 사용자 결정: 전면광고가 길고 닫기 불편해 초반에 뜨면 이탈이 크다 →
            //   초반·중반에는 절대 띄우지 않고 게임 후반 30% 구간에서 최대 2회뿐 노출한다.
            //   · 원스토어 빌드 + 전면 지면 ID가 있을 때만 — 웹판은 요청 자체를 하지 않는다
            //   · 마일스톤: 교대마감 DAY 62(전체 87일의 71% · 만 52세) · DAY 80(92% · 만 61세)
            //     (만 22세 시작 → 2일에 1살 → 만 65세 은퇴 엔딩 = DAY 87이 끝)
            //   · 180초(3분) 쿨다운 · 로컬 날짜 기준 하루 3회 상한 — 안전장치로 유지
            //   · SDK 미지원/에러/타임아웃은 게임 진행에 영향이 없다(비차단)
            const INT_GATE = { milestones: [62, 80], minGapMs: 180000, dailyCap: 3, key: 'hazmatMasterInt.v1' };
            const intMem = { last: 0, date: '', count: 0 };   // localStorage가 막힌 웹뷰에서 쓰는 세션 기억

            function intLoad() {
                let raw = null, usable = false;
                try { raw = localStorage.getItem(INT_GATE.key); usable = true; } catch (e) { usable = false; }
                let st = null;
                if (usable && raw) { try { st = JSON.parse(raw); } catch (e) { st = null; } }
                if (!usable) st = intMem;   // localStorage 자체가 막힌 웹뷰에서만 세션 기억을 쓴다
                if (!st || typeof st !== 'object') st = { last: 0, date: '', count: 0 };
                return {
                    last: Number(st.last) || 0,
                    date: typeof st.date === 'string' ? st.date : '',
                    count: Number(st.count) || 0
                };
            }
            function intSave(st) {
                intMem.last = st.last; intMem.date = st.date; intMem.count = st.count;
                try { localStorage.setItem(INT_GATE.key, JSON.stringify(st)); } catch (e) {}
            }
            function intDayKey() {
                const d = new Date();
                return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate();
            }

            function interstitialCan() {
                try {
                    if (!isOnestore()) return false;                                    // 원스토어 빌드에서만
                    const b = window.__ONESTORE_ADS__;
                    if (!b || typeof b.showInterstitial !== 'function') return false;     // SDK 미탑재
                    if (b.isSupported && !b.isSupported('interstitial')) return false;    // 미지원 → 조용히 넘어간다
                    if (!onestorePlacement('interstitial')) return false;                // 지면 ID 없으면 요청하지 않는다
                    const st = intLoad();
                    if (st.date !== intDayKey()) st.count = 0;                           // 로컬 날짜가 바뀌면 일일 상한 초기화
                    if (st.count >= INT_GATE.dailyCap) return false;
                    if (Date.now() - st.last < INT_GATE.minGapMs) return false;          // 쿨다운
                    return true;
                } catch (e) { return false; }
            }

            function interstitialShow(tag) {
                try {
                    if (!interstitialCan()) return false;
                    const st = intLoad();
                    const today = intDayKey();
                    if (st.date !== today) st.count = 0;
                    st.date = today;
                    st.last = Date.now();
                    st.count += 1;
                    intSave(st);   // 요청 전에 기록 — 응답이 없어도 쿨다운·상한이 지켜진다
                    const b = window.__ONESTORE_ADS__;
                    const p = b.showInterstitial({ placementId: onestorePlacement('interstitial'), tag: tag || 'turn' });
                    if (p && typeof p.catch === 'function') p.catch(function () {});      // 실패·타임아웃은 게임에 전달하지 않는다
                    gtagEvent('ad_impression', { reward_type: 'interstitial', env: 'onestore' });
                    return true;
                } catch (e) { return false; }   // 광고가 안 떠도 교대마감은 그대로 끝난 상태로 진행
            }

            // 교대마감 후반부 마일스톤 — DAY 62·80 에만 요청한다(초반·중반은 부르지 않는다).
            function interstitialOnDayEnd(day) {
                try {
                    const d = Math.floor(Number(day));
                    if (!isFinite(d)) return false;
                    if (INT_GATE.milestones.indexOf(d) < 0) return false;
                    return interstitialShow('day' + d);
                } catch (e) { return false; }
            }

'''

INIT_OLD = """            function init() {
                loadAdSense();
                renderWebBanner('top');
                renderWebBanner('bottom');
            }
"""

INIT_NEW = """            function init() {
                if (isOnestore()) {
                    // 원스토어 Web SDK에는 배너 지면이 없다 — 상·하단 배너 자리를 숨긴다.
                    hideAllAdAreas();
                    if (!onestoreHasPlacements()) markLimited(); // 지면 발급 전: 광고 없는 보상 지급 금지
                    return;
                }
                loadAdSense();
                renderWebBanner('top');
                renderWebBanner('bottom');
            }
"""

SHOW_OLD = """            async function showRewarded(type) {
                gtagEvent('ad_reward_click', { reward_type: type, env: 'web', ad_status: adConfigured() ? 'live' : 'pending' });
                // 승인 전(adsenseClient === '')에는 광고를 부르지 않고 즉시 지급 → 플레이가 막히지 않는다
                if (!adConfigured()) return { ok: true, reason: 'pending' };
                if (AD_CONFIG.h5Rewarded && typeof window.adBreak === 'function') {
                    const r = await h5Rewarded(type);
                    if (r.ok) { gtagEvent('ad_impression', { reward_type: type, env: 'web' }); return r; }
                    if (r.reason === 'frequencyCapped') return r;
                }
                return demoRewarded(type);
            }
"""

SHOW_NEW = """            async function showRewarded(type) {
                const env = isOnestore() ? 'onestore' : 'web';
                const live = env === 'onestore' ? onestoreHasPlacements() : adConfigured();
                gtagEvent('ad_reward_click', { reward_type: type, env: env, ad_status: live ? 'live' : 'pending' });
                if (env === 'onestore') {
                    if (!onestoreHasPlacements()) return { ok: false, reason: 'no-placement' };
                    return onestoreRewarded(type);
                }
                // 승인 전(adsenseClient === '')에는 광고를 부르지 않고 즉시 지급 → 플레이가 막히지 않는다
                if (!adConfigured()) return { ok: true, reason: 'pending' };
                if (AD_CONFIG.h5Rewarded && typeof window.adBreak === 'function') {
                    const r = await h5Rewarded(type);
                    if (r.ok) { gtagEvent('ad_impression', { reward_type: type, env: 'web' }); return r; }
                    if (r.reason === 'frequencyCapped') return r;
                }
                return demoRewarded(type);
            }
"""

# 웹 외부 광고 로더 — 이름만 남기고 본문을 비운다(호출부는 그대로 둔다).
EXTERNAL_AD_FUNCS = {
    "loadAdSense": "원스토어 빌드: 구글 애드센스 스크립트 로드 제거",
    "renderWebBanner": "원스토어 빌드: 웹 배너(애드센스) 렌더 제거",
}


def strip_function_body(src, name, note):
    """`function name(...) { ... }` 의 본문을 빈 스텁으로 바꾼다. 찾지 못하면 None."""
    marker = "function %s(" % name
    i = src.find(marker)
    if i < 0:
        return None
    line_start = src.rfind("\n", 0, i) + 1
    indent = src[line_start:i]
    j = src.find("{", i)
    depth = 0
    k = j
    quote = None
    while k < len(src):
        c = src[k]
        if quote:
            if c == "\\":
                k += 2
                continue
            if c == quote:
                quote = None
            k += 1
            continue
        if c in "\"'`":
            quote = c
        elif c == "/" and src[k:k + 2] == "//":
            nl = src.find("\n", k)
            if nl < 0:
                return None
            k = nl + 1
            continue
        elif c == "/" and src[k:k + 2] == "/*":
            endc = src.find("*/", k)
            if endc < 0:
                return None
            k = endc + 2
            continue
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                break
        k += 1
    else:
        return None
    body_end = src.find("\n", k)
    if body_end < 0:
        body_end = len(src)
    stub = "%sfunction %s() { /* %s */ }" % (indent, name, note)
    return src[:line_start] + stub + src[body_end:]


def cut_block(src, begin, end, label):
    i = src.find(begin)
    if i < 0:
        sys.exit("%s 블록을 찾지 못했습니다" % label)
    line_start = src.rfind("\n", 0, i) + 1
    j = src.find(end, i)
    if j < 0:
        sys.exit("%s 블록 끝을 찾지 못했습니다" % label)
    j = src.find("\n", j) + 1
    return src[:line_start] + src[j:]


html = open(SRC, encoding="utf-8").read()

if "window.__ONESTORE_BUILD__ = true" in html:
    sys.exit("이미 생성된 파일입니다. ../index.html(웹판 원문)에서 다시 생성하세요.")
if "위험물 전문가 키우기" not in html:
    sys.exit("원본이 위험물 게임이 아닙니다: %s" % SRC)

# 1) 환경 플래그 — 게임 코드보다 먼저
if html.count('    <meta charset="UTF-8">\n') != 1:
    sys.exit("charset 앵커를 찾지 못했습니다")
html = html.replace('    <meta charset="UTF-8">\n', FLAG, 1)

# 2) 광고 모드 고정 + 지면 ID 자리
mode_anchor = "        const AD_CONFIG = {\n            adsenseClient: '',"
if html.count(mode_anchor) != 1:
    sys.exit("AD_CONFIG 앵커를 찾지 못했습니다")
html = html.replace(
    mode_anchor,
    "        const AD_CONFIG = {\n"
    "            mode: 'onestore',                         // 원스토어 빌드 고정 — 웹 외부 광고 분기 차단\n"
    "            onestore: { placements: { exp: '', stamina: '', money: '', interstitial: '' } },\n"
    "            adsenseClient: '',",
    1,
)

# 3) 숨김 헬퍼
helper_anchor = "        const AdBridge = (function () {\n"
if html.count(helper_anchor) != 1:
    sys.exit("AdBridge 앵커를 찾지 못했습니다")
html = html.replace(helper_anchor, HELPERS + helper_anchor, 1)

# 4) 원스토어 광고 분기 (h5Rewarded 앞)
ad_anchor = "            // H5 보상형 광고 (adBreak type:'reward') — 끝까지 본 경우에만 reward\n            function h5Rewarded(type) {"
if html.count(ad_anchor) != 1:
    sys.exit("h5Rewarded 앵커를 찾지 못했습니다")
html = html.replace(ad_anchor, ONESTORE_ADS + ad_anchor, 1)

# 5) init / showRewarded / 공개 API
if html.count(INIT_OLD) != 1:
    sys.exit("init 블록을 찾지 못했습니다")
html = html.replace(INIT_OLD, INIT_NEW, 1)
if html.count(SHOW_OLD) != 1:
    sys.exit("showRewarded 블록을 찾지 못했습니다")
html = html.replace(SHOW_OLD, SHOW_NEW, 1)
ret_old = "            return { init, showRewarded };"
if html.count(ret_old) != 1:
    sys.exit("AdBridge return 앵커를 찾지 못했습니다")
html = html.replace(
    ret_old,
    "            return { init, showRewarded, isLimited, markLimited, isOnestore,\n                     interstitialCan, interstitialShow, interstitialOnDayEnd };",
    1,
)

# 5-b) 교대마감(다음 날 진행) 끝에 전면광고 호출 — 저장·렌더 뒤, 기다리지 않는다
nextday_old = """            renderIdleScreen();
        }

        // ==========================================
        // 8. 9종 멀티 엔딩 & 전용 SVG 일러스트"""
if html.count(nextday_old) != 1:
    sys.exit("nextDay 종료 앵커를 찾지 못했습니다")
html = html.replace(
    nextday_old,
    """            renderIdleScreen();
            AdBridge.interstitialOnDayEnd(state.day);   // 원스토어 전면광고 (후반부 DAY 62·80 · 가드가 재확인)
        }

        // ==========================================
        // 8. 9종 멀티 엔딩 & 전용 SVG 일러스트""",
    1,
)

# 6) 외부 광고 로더 본문 제거
for name, note in EXTERNAL_AD_FUNCS.items():
    out = strip_function_body(html, name, note)
    if out is None:
        sys.exit("%s 함수를 찾지 못했습니다" % name)
    html = out

# 7) 후원 카드: 지면 발급 전에는 광고 버튼 3종 숨김 + 안내 한 줄
#    (안전기금 기부는 '장비·투자' 모달 안으로 옮겨져 후원 카드 레이아웃과 무관하다)
badge_old = "            const adBadgeText = adConfigured() ? '광고 연결됨' : '광고 자리(승인 전)';"
if html.count(badge_old) != 1:
    sys.exit("후원 카드 배지 앵커를 찾지 못했습니다")
html = html.replace(
    badge_old,
    "            const adBadgeText = adsLimited ? '원스토어 · 광고 준비 중' : ((AD_CONFIG.mode === 'onestore') ? '원스토어 · 리워드 광고' : (adConfigured() ? '광고 연결됨' : '광고 자리(승인 전)'));\n"
    "            const adNote = adsLimited ? '<div class=\"col-span-3 text-[11px] text-slate-400 bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-2\">원스토어 리워드 광고 지면을 준비하고 있습니다. 지금은 캠페인 후원 없이 플레이합니다.</div>' : '';",
    1,
)
for kind, cls in (("exp", "bg-emerald-700"), ("stamina", "bg-sky-700"), ("money", "bg-amber-700")):
    old = '<button onclick="claimSponsor(\'%s\')" ${dis(\'%s\')} class="btn-game %s' % (kind, kind, cls)
    if html.count(old) != 1:
        sys.exit("후원 버튼(%s) 앵커를 찾지 못했습니다" % kind)
    html = html.replace(old, '<button onclick="claimSponsor(\'%s\')" ${dis(\'%s\')} class="sponsor-ad-btn btn-game %s' % (kind, kind, cls), 1)
# 안내 문구는 숨겨진 3버튼 자리(3칸 그리드)에 한 줄로 들어간다
note_anchor = "지원금 +20,000원${used('money') ? ' · 완료' : ''}</span></button>"
if html.count(note_anchor) != 1:
    sys.exit("후원 카드 안내 문구 앵커를 찾지 못했습니다")
html = html.replace(note_anchor, note_anchor + "\n                            ${adNote}", 1)

# 8) claimSponsor 가드 — 지면 발급 전에는 광고 보상 요청 자체를 막는다
guard_anchor = """            if (type !== 'exp' && type !== 'stamina' && type !== 'money') return;
"""
if html.count(guard_anchor) != 1:
    sys.exit("claimSponsor 앵커를 찾지 못했습니다")
html = html.replace(
    guard_anchor,
    guard_anchor
    + """            if (AdBridge.isLimited && AdBridge.isLimited()) {
                addLog(`📺 <b>[광고]</b> 원스토어 리워드 광고 지면을 준비하고 있습니다. 지금은 캠페인 후원을 받을 수 없습니다.`, "text-slate-400 font-bold");
                renderIdleScreen();
                return;
            }
""",
    1,
)

# 9) 광고 실패 문구
fail_old = """            const map = {
                'dismissed': '광고를 끝까지 보지 않아 보상이 지급되지 않았습니다.',"""
if html.count(fail_old) != 1:
    sys.exit("adFailMessage 앵커를 찾지 못했습니다")
html = html.replace(
    fail_old,
    """            const map = {
                'no-placement': '아직 광고 지면이 준비되지 않았습니다. 잠시 후 다시 시도해 주세요.',
                'not-confirmed': '광고 보상 확인이 지연되고 있습니다. 조금 뒤에 다시 시도해 주세요.',
                'no-fill': '지금은 보여줄 광고가 없습니다. 잠시 후 다시 시도해 주세요.',
                'unsupported': '이 환경에서는 아직 광고를 사용할 수 없습니다.',
                'dismissed': '광고를 끝까지 보지 않아 보상이 지급되지 않았습니다.',""",
    1,
)

# 10) PWA 배선 제거 (웹뷰 안에서는 매니페스트·서비스워커가 필요 없다)
html = cut_block(html, "<!-- PWA-STORE-HEAD:BEGIN", "<!-- PWA-STORE-HEAD:END", "PWA head")
html = cut_block(html, "<!-- PWA-STORE:BEGIN", "<!-- PWA-STORE:END", "PWA script")

# 11) 브리지 태그
if 'src="./one-bridge.js"' in html:
    sys.exit("one-bridge 태그가 이미 있습니다")
if html.count("</body>") != 1:
    sys.exit("</body> 앵커를 찾지 못했습니다")
html = html.replace("</body>", BRIDGE + "</body>", 1)

# 12) canonical 은 실행 URL 로
html = html.replace(
    '<link rel="canonical" href="https://mkkplus1-star.github.io/hazmat-expert-game/">',
    '<link rel="canonical" href="https://mkkplus1-star.github.io/hazmat-expert-game/onestore/">',
    1,
)

# 검색 색인 제외(2026-12-20): 원스토어 Web 상품 실행 페이지는 본체 웹판과 같은 내용이라 중복 색인을 막는다.
_ROBOTS_INDEX = '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">'
if _ROBOTS_INDEX in html:
    html = html.replace(_ROBOTS_INDEX, '<meta name="robots" content="noindex,follow">', 1)
else:
    html = html.replace('</head>', '    <meta name="robots" content="noindex,follow">\n</head>', 1)

open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8").write(html)

os.makedirs(os.path.join(OUT_DIR, "assets"), exist_ok=True)
shutil.copy(os.path.join(HERE, "..", "assets", "tailwind.js"), os.path.join(OUT_DIR, "assets", "tailwind.js"))

checks = [
    ("환경 플래그", "window.__ONESTORE_BUILD__ = true" in html),
    ("one-bridge 태그", 'src="./one-bridge.js"' in html),
    ("광고 모드 고정", "mode: 'onestore'" in html),
    ("원스토어 지면 배선", "onestorePlacement" in html),
    ("전면광고 가드", "function interstitialOnDayEnd(day)" in html and "INT_GATE" in html),
    ("전면광고 후반부 마일스톤", "milestones: [62, 80]" in html and "earlyDay" not in html),
    ("전면광고 호출 지점(교대마감)", "AdBridge.interstitialOnDayEnd(state.day)" in html),
    ("보상 즉시 지급(SSV 폴링 없음)", "getRewardStatus(requestId)" not in html),
    ("리워드 호출 경로", "async function onestoreRewarded(type)" in html),
    ("배너 자리 숨김", "function hideAllAdAreas()" in html),
    ("보상 버튼 숨김", "sponsor-ad-btn" in html),
    ("기부 버튼 유지(장비·투자 모달)", "claimSponsor('donate')" in html and 'id="gear-modal"' in html),
    ("애드센스 제거", "adsbygoogle" not in html and "pagead2.googlesyndication" not in html),
    ("광고 호스트 문자열 0", "googlesyndication" not in html and "daumcdn" not in html),
    ("PWA 배선 제거", "PWA-STORE" not in html and "manifest.webmanifest" not in html),
    ("canonical", "hazmat-expert-game/onestore/" in html),
]
for name, ok in checks:
    print(("OK   " if ok else "FAIL ") + name)
print("index.html:", len(html), "bytes")
sys.exit(0 if all(ok for _, ok in checks) else 1)

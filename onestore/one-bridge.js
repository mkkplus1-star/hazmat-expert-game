// 원스토어(ONE store) Web 상품 전용 브리지 — 《위험물 전문가 키우기》.
// - 원스토어 앱 웹뷰에서 로드되는 페이지에만 포함된다(일반 웹에서는 initializeAsync 가
//   { err: "Platform Not Supported" } 를 돌려주고 아무 것도 하지 않는다).
// - 게임 코드는 window.__ONESTORE_ADS__ 를 발견하면 원스토어 광고 경로로 분기한다.
// - 광고 지면 ID(placementId)는 ONEconsole > 앱 수익화 > 인앱 광고 에서 게임별로 발급된 값.
//   발급 전에는 비워 둔다 — 값이 없으면 게임이 캠페인 후원 버튼을 숨기고 광고를 요청하지 않는다.
import { createSDK } from "https://h5sdk.onestore.net/lib/v1.2.0/onestore-h5-sdk.min.js";

// 지면 ID — ONEconsole > 앱 수익화 > 인앱 광고 에서 발급된 상용 ID (2026-12-14 발급분).
// 리워드 지면 1개를 EXP·체력·지원금 3버튼이 공용으로 쓴다(시청 1회 = 노출 1회).
const PLACEMENTS = {
  exp: "xEKY2-SB2N-HLYJ-R4DH",
  stamina: "xEKY2-SB2N-HLYJ-R4DH",
  money: "xEKY2-SB2N-HLYJ-R4DH",
  interstitial: "xMDMU-ERF4-L774-GHBW"
};

const sdk = createSDK();

// 이벤트 리스너는 initializeAsync() 이전에 등록한다.
sdk.on("pause", function () {
  // 광고·백그라운드 전환: 게임 저장 훅을 한 번 흔들어 준다.
  try { window.dispatchEvent(new Event("pagehide")); } catch (e) {}
});
sdk.on("resume", function () {});
sdk.on("exit", function () {
  // 앱이 게임 화면을 닫기 직전 — 저장은 0.5초 안에 동기로 끝나야 한다.
  try { window.dispatchEvent(new Event("pagehide")); } catch (e) {}
  try { document.dispatchEvent(new Event("visibilitychange")); } catch (e) {}
});
try {
  // 인게임 팝업이 열려 있으면 백키를 게임이 소비한다. 기본은 앱 종료 확인 팝업에 맡긴다.
  sdk.onBackPressed(function () {
    return !!(window.__ONESTORE_BACK_CONSUME__ && window.__ONESTORE_BACK_CONSUME__());
  });
} catch (e) {}

window.__ONESTORE_ADS__ = {
  placements: PLACEMENTS,
  isSupported: function (type) {
    try { return type ? sdk.ads.isSupported(type) : sdk.ads.isSupported(); } catch (e) { return false; }
  },
  showRewarded: function (opt) {
    try {
      return sdk.ads.showRewardedAsync({ placementId: opt.placementId, requestId: opt.requestId })
        .catch(function (e) { return { status: "failed", reason: (e && e.reason) || "error" }; });
    } catch (e) { return Promise.resolve({ status: "failed", reason: "error" }); }
  },
  showInterstitial: function (opt) {
    try {
      return sdk.ads.showInterstitialAsync({ placementId: opt.placementId })
        .catch(function (e) { return { status: "failed", reason: (e && e.reason) || "error" }; });
    } catch (e) { return Promise.resolve({ status: "failed", reason: "error" }); }
  },
  getRewardStatus: function (requestId) {
    try {
      return sdk.ads.getRewardStatusAsync({ requestId })
        .catch(function (e) { return { status: "failed", reason: (e && e.reason) || "error" }; });
    } catch (e) { return Promise.resolve({ status: "failed", reason: "error" }); }
  }
};

function applySafeArea(area) {
  if (!area) return;
  try {
    const root = document.documentElement;
    if (area.top) root.style.setProperty("--ost-safe-top", area.top + "px");
    if (area.bottom) root.style.setProperty("--ost-safe-bottom", area.bottom + "px");
    root.style.setProperty("padding-bottom", (area.bottom || 0) + "px");
  } catch (e) {}
}

sdk.initializeAsync()
  .then(function (info) {
    if (info && info.err) return;           // 일반 브라우저 — 웹 동작 그대로
    applySafeArea(info && info.safeArea);
    sdk.setLoadingProgress(100);            // 단일 HTML — 로딩은 즉시 끝난다
    return sdk.startGameAsync().catch(function () {});
  })
  .catch(function (e) {
    // 초기화 실패(앱 응답 없음 등)해도 게임은 계속 돈다. 광고만 비활성.
    console.warn("[onestore] initializeAsync 실패", e && e.reason);
  });

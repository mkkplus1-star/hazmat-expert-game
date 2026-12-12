# 《위험물 전문가 키우기》 원스토어(ONE store) Web 상품 등록 — 진행 현황

최종 갱신 2026-12-13 06:36 (KST) · 담당: 핸드오프 `🧪-위험물-80-90-시뮬-및-원스토어-출시`

## 1. 결과 요약

| 단계 | 상태 |
| --- | --- |
| 실행 페이지 | **배포 완료** — `https://mkkplus1-star.github.io/hazmat-expert-game/onestore/` (HTTP 200, 367,608B, 커밋 `3e215f5`·`b656a5f`) |
| URL 유효성 | **통과 — 등록 가능** (게임 문서 로드·SDK v1.2.0 탑재·SDK 초기화·로딩 100%·게임 실행·오리진 검증·브릿지 응답 전부 성공) |
| 상품 등록 | **완료** — PID `0001014939` · **Web AID `OH01014939`** · 정식 출시 · AI 게임 `예` · AI Tool Gemini · 카테고리 시뮬레이션 · 외부결제 사용안함 |
| 기본정보 | 실행 URL(위) · 유효성 검사 완료(버튼 비활성) · 화면 방향 **세로** · 광고 적용 **예** |
| 판매정보 | 상품제목 `위험물 전문가 키우기`(11/50) · 한줄설명 64자 · 상품설명 989자(3,000 한도) · 그래픽 1024×578 · 아이콘 512² · 스크린샷 3장(720×1280, 9:16) · 키워드 7개 · 판매자명 **데일리심 랩** · mkkplus1@gmail.com · 010-6485-2527 · 웹사이트 |
| 배포정보 | 대한민국 |
| 공통정보 | 정보 수집·공유 **예** — 앱 활동(분석)·기기 또는 기타 ID(분석), 나머지 유형(개인정보·위치·금융·건강·사진·오디오·파일·메시지·앱 정보/성능) **아니오** · 국외 이전 미국 · 확률형 아이템 **미포함** |
| 앱 가격 | 무료 / KRW 0 |
| 연령등급 | **MS 스토어 IARC 인증서 `9be63b1f-a8e8-83c3-8c90-3fd77a8dc6fb`** 등록 → **GRAC 전체이용가** (ESRB E, IARC 3+) |
| 검증 | **2026-12-13 06:35:33 요청 → 06:35:38 승인** (배포 옵션 `직접 적용`, 참고사항 300자) |
| 판매 상태 | **판매대기** — 상태 버튼에서 `판매중`을 눌러야 노출 시작. **사용자 승인 전이라 누르지 않았다.** |
| 인앱 광고 지면 | **발급 처리중** — 전면광고·리워드 비디오 광고 둘 다 2026-12-13 06:34 요청 |

상태 흐름: `등록중` → (검증요청) `검증중` → (5초 뒤 승인) `판매대기` → (상태 버튼) `판매중`.

## 2. IARC 등급 (MS 스토어 연동)

- IARC Live Rating Notice 메일(2026-12-12 19:50, `from: IARC Content Ratings <noreply@globalratings.com>`, 제목 `IARC Live Rating Notice: 위험물 전문가 키우기`)로 **Global Rating ID `9be63b1f-a8e8-83c3-8c90-3fd77a8dc6fb`** 확인.
- Rating Date 2026-12-11, Storefront Microsoft, Product Title `위험물 전문가 키우기`, Company `이정재`.
- 원스토어 `공통정보 > 연령등급 > 인증하기 > 기존 인증서 사용하기`에 위 ID를 넣으면 IARC가 상품명까지 대조해 **GRAC 전체이용가**로 적용된다(직접 입력·자체 설문 불필요).
- MS 스토어《위험물 전문가 키우기》는 이 메일이 왔다는 점에서 IARC 등급이 확정(Live)된 상태다.

## 3. 배포 페이지 (`work/hazmat-expert-game/onestore/`)

- `index.html` — 웹판 원문(`../index.html`, 217문항·노화·총괄수석 14,000)에서 생성. `build.py`가 만든 산출물(커밋 대상).
- `build.py` — 변환 내용:
  1. `<head>`에 `window.__ONESTORE_BUILD__ = true`
  2. `AD_CONFIG.mode='onestore'` + `AD_CONFIG.onestore.placements`(빈 값) 추가
  3. `loadAdSense`·`renderWebBanner` 본문 제거 → 산출물에 `adsbygoogle`·`pagead2.googlesyndication`·`daumcdn` 문자열 **0건**
  4. 상·하단 배너 자리(`#ad-top`·`#ad-bottom`) `display:none`
  5. 지면 ID가 없으면 `markLimited()` → `.sponsor-ad-btn` 3개 숨김 + 안내 문구, `claimSponsor`도 가드. **안전기금 기부는 광고와 무관해 유지**(한 줄 전체 폭)
  6. PWA 배선(매니페스트·서비스워커) 제거, canonical을 `/onestore/`로, `one-bridge.js` 모듈 태그 삽입
- `one-bridge.js` — 원스토어 H5 SDK v1.2.0 로드·초기화(`createSDK → initializeAsync → setLoadingProgress(100) → startGameAsync`), pause/resume/exit에서 `pagehide` 저장 훅, `onBackPressed`, `window.__ONESTORE_ADS__` 노출. **`PLACEMENTS`가 지면 ID 자리**.
- `check_build.py` — 로컬/라이브 공용 브라우저 검증(플래그·브리지·배너 숨김·보상 버튼 숨김·기부 유지·외부 광고 요청 0·콘솔 에러 0·순찰 진입).
- `shoot.py` — 스토어 스크린샷 촬영(430×764 → 720×1280).
- 재생성: `python3 onestore/build.py`

### 이번 검증 결과 (2026-12-13 06:17, 라이브)

```
buildFlag: true / bridgeScript: true / placements: {exp:"",stamina:"",money:"",interstitial:""}
adTopVisible: false / adBottomVisible: false
adButtonsHidden: true / donateVisible: true / noteShown: true / badge: "원스토어 · 광고 준비 중"
adStringsInDom: 0 / ad_requests: [] / pageerrors: [] / console_error_count: 0
요청 호스트: mkkplus1-star.github.io, fonts.googleapis.com, fonts.gstatic.com,
           www.googletagmanager.com, www.google-analytics.com, h5sdk.onestore.net
순찰 진입: 문제 3보기 렌더, 체력 100 → 65
```

## 4. 판매 자산 (`work/hazmat-expert-game/onestore-assets/`)

| 항목 | 규격 | 파일 | 크기 |
| --- | --- | --- | --- |
| 대표 아이콘 | 512×512 | `icon-512x512.png` | 57KB |
| 그래픽 | 1024×578 | `graphic-1024x578.png` | 80KB |
| 스크린샷 1 | 720×1280 | `screens/01-main-720x1280.png` | 278KB |
| 스크린샷 2 | 720×1280 | `screens/02-quiz-720x1280.png` | 313KB |
| 스크린샷 3 | 720×1280 | `screens/03-result-720x1280.png` | 313KB |

- 재생성: `python3 onestore-assets/make_assets.py`(아이콘·그래픽), `python3 onestore/shoot.py`(스크린샷)
- 판매정보 입력값·문구: `onestore-assets/listing-copy-ko.md`
- 스크린샷은 실제 `/onestore/` 빌드를 모바일 화면(430×764)으로 띄워 촬영. 광고 배너 없음, 지면 ID 발급 전이라 캠페인 후원 3버튼 숨김 상태.

## 5. 남은 일

1. **판매중 전환(사용자 승인)** — 상품 헤더 상태 버튼 `판매대기` → `판매중`. 공개 노출이 시작된다.
2. **지면 ID 발급 → 반영** — 발급되면 `one-bridge.js`의 `PLACEMENTS`(exp/stamina/money=리워드, interstitial=전면) 채우고 `build.py` → 커밋·푸시 → URL 유효성 재확인. 지면 ID가 없을 때는 보상 버튼이 숨겨져 광고 없는 보상이 지급되지 않는다.
3. **공개 URL 노출 확인** — 판매중 전환 뒤 `https://m.onestore.co.kr/v2/ko-kr/app/0001014939`(추정 형식) 반영·판매자명 `데일리심 랩` 노출 확인.
4. 《화학 전공 커리어 키우기》도 같은 절차로 `onestore/` 빌드 + 자산 준비 후 등록(이 문서가 템플릿).

## 6. 재현용 계정 메모

- 콘솔 아이디: `mkkplus1@naver.com` (vault `dev.onestore.net`)
- 2단계 인증 메일: `mkkplus1@gmail.com` (10분 유효, `gog gmail`로 판독)
- 정산정보는 계정 공통으로 이미 등록됨(우리은행/예금주 이정재) — 상품별 재입력 불필요
- 판매자명은 상품 판매정보에서 `데일리심 랩`으로 입력(계정 기본값은 `mkkplus1@naver.com`)

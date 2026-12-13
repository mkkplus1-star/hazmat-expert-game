# 《위험물 전문가 키우기》 원스토어(ONE store) Web 상품 등록 — 진행 현황

최종 갱신 2026-12-13 10:20 (KST) · 담당: 핸드오프 `🎯-위험물-자격경력전용-서열재편-도감문제확대`

## 1. 결과 요약

| 단계 | 상태 |
| --- | --- |
| 실행 페이지 | **배포 완료** — `https://mkkplus1-star.github.io/hazmat-expert-game/onestore/` (HTTP 200, 367,608B, 커밋 `3e215f5`·`b656a5f`) |
| URL 유효성 | **통과 — 등록 가능** (게임 문서 로드·SDK v1.2.0 탑재·SDK 초기화·로딩 100%·게임 실행·오리진 검증·브릿지 응답 전부 성공) |
| 상품 등록 | **완료** — PID `0001014939` · **Web AID `OH01014939`** · 정식 출시 · AI 게임 `예` · AI Tool Gemini · 카테고리 시뮬레이션 · 외부결제 사용안함 |
| 기본정보 | 실행 URL(위) · 유효성 검사 완료(버튼 비활성) · 화면 방향 **세로** · 광고 적용 **예** |
| 판매정보 | 상품제목 `위험물 전문가 키우기`(11/50) · 한줄설명 **63자** · 상품설명 **1,260자**(3,000 한도) · 그래픽 1024×578 · 아이콘 512² · 스크린샷 3장(720×1280, 9:16) · 키워드 7개 · 판매자명 **데일리심 랩** · mkkplus1@gmail.com · 010-6485-2527 · 웹사이트 |
| 배포정보 | 대한민국 |
| 공통정보 | 정보 수집·공유 **예** — 앱 활동(분석)·기기 또는 기타 ID(분석), 나머지 유형(개인정보·위치·금융·건강·사진·오디오·파일·메시지·앱 정보/성능) **아니오** · 국외 이전 미국 · 확률형 아이템 **미포함** |
| 앱 가격 | 무료 / KRW 0 |
| 연령등급 | **MS 스토어 IARC 인증서 `9be63b1f-a8e8-83c3-8c90-3fd77a8dc6fb`** 등록 → **GRAC 전체이용가** (ESRB E, IARC 3+) |
| 검증 | **2026-12-13 06:35:33 요청 → 06:35:38 승인** (배포 옵션 `직접 적용`, 참고사항 300자) |
| 판매 상태 | **판매중** — 2026-12-13 **06:44:34** 전환(사용자 승인 06:42:34). 상태변경 히스토리 `06:44:34 판매중 ← 06:35:38 판매대기`. 증빙 `evidence/onestore-hazmat-selling-2026-12-13.png` |
| 인앱 광고 지면 | **발급 처리중** — 전면광고·리워드 비디오 광고 둘 다 2026-12-13 06:34 요청, 06:44 재확인 시 그대로(안내: 영업일 기준 평균 1일 → 주말이라 12-15(월) 이후 기대) |

상태 흐름: `등록중` → (검증요청) `검증중` → (5초 뒤 승인) `판매대기` → (상태 버튼) `판매중`.

## 2. IARC 등급 (MS 스토어 연동)

- IARC Live Rating Notice 메일(2026-12-12 19:50, `from: IARC Content Ratings <noreply@globalratings.com>`, 제목 `IARC Live Rating Notice: 위험물 전문가 키우기`)로 **Global Rating ID `9be63b1f-a8e8-83c3-8c90-3fd77a8dc6fb`** 확인.
- Rating Date 2026-12-11, Storefront Microsoft, Product Title `위험물 전문가 키우기`, Company `이정재`.
- 원스토어 `공통정보 > 연령등급 > 인증하기 > 기존 인증서 사용하기`에 위 ID를 넣으면 IARC가 상품명까지 대조해 **GRAC 전체이용가**로 적용된다(직접 입력·자체 설문 불필요).
- MS 스토어《위험물 전문가 키우기》는 이 메일이 왔다는 점에서 IARC 등급이 확정(Live)된 상태다.

## 3. 배포 페이지 (`work/hazmat-expert-game/onestore/`)

- `index.html` — 웹판 원문(`../index.html`, 303문항·노화·행정안전부 장관 17,400·한국소방산업기술원 원장 Lv.16/신뢰도 14,000·상무 CSO Lv.15·도감 24/점검 45·고액 투자 3종)에서 생성. `build.py`가 만든 산출물(커밋 대상).
- `build.py` — 변환 내용:
  1. `<head>`에 `window.__ONESTORE_BUILD__ = true`
  2. `AD_CONFIG.mode='onestore'` + `AD_CONFIG.onestore.placements`(빈 값) 추가
  3. `loadAdSense`·`renderWebBanner` 본문 제거 → 산출물에 `adsbygoogle`·`pagead2.googlesyndication`·`daumcdn` 문자열 **0건**
  4. 상·하단 배너 자리(`#ad-top`·`#ad-bottom`) `display:none`
  5. 지면 ID가 없으면 `markLimited()` → `.sponsor-ad-btn` 3개 숨김 + 안내 문구, `claimSponsor`도 가드. **안전기금 기부(25만 원)는 광고와 무관**하며 2026-12-13부터 `장비·투자` 모달 안에 있어 이 빌드에서도 그대로 동작
  6. PWA 배선(매니페스트·서비스워커) 제거, canonical을 `/onestore/`로, `one-bridge.js` 모듈 태그 삽입
- `one-bridge.js` — 원스토어 H5 SDK v1.2.0 로드·초기화(`createSDK → initializeAsync → setLoadingProgress(100) → startGameAsync`), pause/resume/exit에서 `pagehide` 저장 훅, `onBackPressed`, `window.__ONESTORE_ADS__` 노출. **`PLACEMENTS`가 지면 ID 자리**.
- `check_build.py` — 로컬/라이브 공용 브라우저 검증(플래그·브리지·배너 숨김·보상 버튼 숨김·`장비·투자` 모달 안 기부/고액 출연 노출·외부 광고 요청 0·콘솔 에러 0·순찰 진입).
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

## 6. 남은 일

1. ~~**판매중 전환(사용자 승인)**~~ — **2026-12-13 06:44:34 완료.**
2. **지면 ID 발급 → 반영** — 발급되면 `one-bridge.js`의 `PLACEMENTS`(exp/stamina/money=리워드, interstitial=전면) 채우고 `build.py` → 커밋·푸시 → URL 유효성 재확인. 지면 ID가 없을 때는 보상 버튼이 숨겨져 광고 없는 보상이 지급되지 않는다.
3. **공개 노출 확인** — 웹 스토어 URL로는 확인 불가(Web 상품은 앱 내 원플레이/AI Games 전용). 앱에서 직접 보는 것 말고는 확인 수단이 없다.
4. 《화학 전공 커리어 키우기》도 같은 절차로 `onestore/` 빌드 + 자산 준비 후 등록(이 문서가 템플릿).

## 6. 재현용 계정 메모

- 콘솔 아이디: `mkkplus1@naver.com` (vault `dev.onestore.net`)
- 2단계 인증 메일: `mkkplus1@gmail.com` (10분 유효, `gog gmail`로 판독)
- 정산정보는 계정 공통으로 이미 등록됨(우리은행/예금주 이정재) — 상품별 재입력 불필요
- 판매자명은 상품 판매정보에서 `데일리심 랩`으로 입력(계정 기본값은 `mkkplus1@naver.com`)

## 7. 판매 개시와 공개 노출 (2026-12-13 06:44~06:49)

- **전환 방법**: Apps → PID `0001014939` → `Web 상품관리 > 기본정보` 페이지 **우측 상단 상태 버튼**(`판매대기`) → 드롭다운 `판매중` → 콘솔 알림 "상품 상태가 판매중으로 변경되었습니다. … 노출될 때까지 다소 시간이 소요될 수 있습니다." (상품현황 목록이나 `공통정보` 탭에는 상태 버튼이 없다. `수정` 버튼은 PID 그룹명 인라인 편집이라 누르면 안 된다.)
- **전환 시각**: 2026-12-13 **06:44:34 KST** (상태변경 히스토리 기준). 배포정보도 `대한민국 / 한국어 / 판매중`.
- **웹 공개 URL은 노출되지 않는다 — 정상**: `https://m.onestore.co.kr/v2/ko-kr/app/0001014939` 은 "판매가 중지되었거나 이용할 수 없는 상품입니다"를 보여준다. 같은 시각 《프로신고러》(`0001014888`, 12-12 07:01 판매중)도 동일 응답이고, 실제 서비스 중인 원플레이 타이틀 《검투사 키우기》로 웹 스토어를 검색해도 웹 상품은 0건(APK 상품만 표시)이었다. ONEconsole 공지(2026-10-01 `원플레이 오픈 안내`)와 AI Game 가이드가 "원스토어 앱 안에서 즉시 실행 / 앱의 AI Games 메뉴에서 소개"라고 설명하므로, **Web(원플레이) 상품은 웹 스토어 상세페이지가 생기지 않고 원스토어 앱 안에서만 노출**된다.
  - 확인한 대체 경로: `onestore.co.kr/app/...` → `m.onestore.co.kr/app/...`(404), `/v2/ko-kr/app/OH01014939`(서비스 오류), `/v2/ko-kr/oneplay`(404). 앱 내 노출은 웹에서 검증할 수 없다.
- **다음 확인**: 인앱 광고 지면 ID 발급 → `scheduled-actions/🇰🇷-원스토어-심사·광고지면-확인`(매일 09:00)이 보고, 발급되면 `one-bridge.js` PLACEMENTS에 반영·재빌드·푸시.

## 5. 판매정보 문구 갱신 (2026-12-13 10:05, 콘솔 직접 저장)

공직 명칭 교체(한국소방산업기술원 원장·행정안전부 장관)와 도감 40종·문항 303·실무경력 전용 자격에 맞춰 `판매정보`를 콘솔에서 직접 수정·저장했습니다.

| 항목 | 이전 | 이후 |
| --- | --- | --- |
| 한줄설명 | `…화공안전기술사·국가안전 총괄수석까지…` (64자) | `…화공안전기술사·행정안전부 장관까지…` (**63자**) |
| 상품설명 첫 줄 | `무자격 수습에서 국가안전 총괄수석까지` | `무자격 수습에서 행정안전부 장관까지` |
| 플레이 항목 | 순찰 31종·특보 10종 · 도감 12종 · 총괄수석(대통령실 임명) | 순찰 **39종**·특보 **12종**·지정수량 **56문항**·표지 **14케이스** · 도감 **40종**(10·20·30·40 보상) · 자격은 **이전 자격+큐넷 실무경력** · 진급은 **자격·레벨·점검·도감** · **한국소방산업기술원 원장**(Lv.16·신뢰도 14,000) · **행정안전부 장관**(지명·4단계 인사청문회, 히든) |
| 상품설명 분량 | 989자 | **1,260자** (3,000 한도) |

- 저장 절차: `저장` → 확인 대화상자 `저장하시겠습니까?` 수락 → `저장되었습니다.` 알림 → 페이지 새로고침으로 값 유지 확인(1,260자).
- **재검증 없이 저장됨**: 저장 후에도 상품 상태는 `판매중` 그대로이고 `검증중`으로 바뀌지 않았습니다(재검증 요청 버튼은 누르지 않음).
- 판매정보 입력 원본은 `onestore-assets/listing-copy-ko.md`(같은 문구로 동기화).


# 위험물 전문가 키우기: 현장 안전지킴이

위험물 제1~6류 기출·법령 판단을 퀴즈로 풀면서, 만 22세 무자격 수습에서
**화공안전기술사·대통령직속 국가안전대진단 총괄수석**까지 키우는 위험물 안전관리
시뮬레이션 게임입니다. 브라우저에서 바로 실행되는 단일 HTML 웹게임입니다.

- 라이브: https://mkkplus1-star.github.io/hazmat-expert-game/
- 자격증 CBT 연계: https://mkkplus1-star.github.io/chem-cert-cbt/
- 원본 제작: Gemini로 만든 단일 HTML(`밸런스수정-v2`) → 이 저장소에서 메타태그·GA4·하단 안내 링크만 추가
  (게임 로직·문항·밸런스 수치는 원본 그대로)

## 게임 구성

| 화면 | 내용 |
| --- | --- |
| 🔍 현장순찰 | 위험물 현장 점검 16종 + 대형산업재해 교훈 특보 6종. 현장 상황에 맞는 조치·법령 판단을 고르고, 오판 시 신뢰도 하락·공정위험도 상승 |
| 🎓 자격·출마 | 위험물기능사 → 위험물산업기사 → 위험물기능장 → 화공안전기술사 필기·실기 응시, 사내 승진 심사(자격·레벨·현장 점검 횟수로 판정), 기술원장 공모·선출 |
| 👑 총괄수석 | **임명직** — 요건(화공안전기술사·Lv.16·신뢰도·만 35세)을 갖추면 대통령실 **임명 제안**이 도착하고, 수락하면 4단계 인사청문회·임명 검증 |
| 🧪 물질도감 | 제1~6류 대표 물질 12종 — 지정수량·성질·적응 소화설비를 수집 |
| 🧯 장비·투자 | 계측기·예방 장비 업그레이드, 공정위험도 저감 프로젝트, 안전 캠페인 후원·안전기금 기부 |
| 🛌 교대마감 | 일일 수당 정산, 기출 핵심 복습 퀴즈, 다음 날로 진행 (3일 연체 시 파산 엔딩) |

- 성장 경로: 무자격 취준생 → 위험물기능사 → 위험물산업기사 → 위험물기능장 → 화공안전기술사
- **노화**: 만 40세부터 2일(1년)마다 최대 체력 -3, 하한 90(게임 내 최고 단일 체력 소모인 총괄수석 검증 -70은 항상 가능). 대기실에 노화 안내가 표시되고, 이전 버전 저장본도 저장 시점 나이까지 노화를 따라잡습니다.
- **총괄수석은 선거·지원이 아니라 임명**: 대기실에 뜬 임명 제안을 수락해야 인사청문회가 시작됩니다. 보류해도 다음 날 다시 제안되고, 체력이 70 미만이면 회복 후 도착합니다.
- **자격시험은 하루 1회**: 응시하면(합격·불합격 무관) 그날은 자격·출마 화면에서 `오늘 응시 완료`로 잠기고, 교대마감으로 다음 날이 되면 다시 응시할 수 있습니다.
- 진행 상황은 브라우저 localStorage에만 저장되며 서버로 전송되지 않습니다.
- 목표 밸런스: 최고 엔딩(LEGEND TRUE ENDING)이 은퇴 직전(DAY 85~87, 만 65세)에 간신히 도달하는 수준.

## 밸런스 변경 · 90% 정답률 시뮬레이션 (2026-12-12)

- **총괄수석 임명 요건 신뢰도 16,000 → 14,000** (요건은 `chiefRequiredTrust()` 한 곳에서만 정하고 모달 표시도 같은 값을 씀 · 원장 임기 실패 패널티 +1,000은 유지 → 실패 중에는 15,000)
  - 도달률 **3.3%(5/150) → 13.3%(20/150)**: LEGEND 8.7% · TRUE 1.3% · 청문회 경질 3.3%, CSO 상무 47.3% → 38.7%
- **자격시험 하루(턴) 1회 제한**: `state.examToday` (nextDay()에서 0으로 초기화, 응시 시작 시 +1), 두 번째 응시는 버튼 `disabled` + `오늘 응시 완료` 안내, `startCertExam()` 직접 호출도 차단. 이전 저장본(examToday 없음)은 0으로 복구
- 자격시험 신뢰도 요구 하향: 기능사 400→**200**, 산업기사 1,000→**650**, 기능장 2,200→**1,400**, 기술사 4,000→**2,600**
- 사내 진급에서 중복 신뢰도 조건 제거 → **자격증 · 레벨 · 현장 점검 횟수**로만 판정
- 승진심사 합격 규칙 버그 수정: 문항이 3개인데 합격선이 `score === 2`로 남아 **만점(3/3)이 오히려 보류**되던 문제 → `3/3` 통과
- 검증: `python3 test_aging_chief.py` (48개 단위 확인), `python3 sim_q90.py index.html --runs=150` (정답률 90% · 무광고 · 150시드), `python3 evidence/verify_exam_1perday.py --runs=40` (봇도 하루 1회 응시 준수)
  - 결과(최종 코드): 스타 강사 45.3% · CSO 상무 38.7% · 총괄수석 LEGEND 8.7% · 청문회 경질 3.3% · 영웅기업 2.7% · 총괄수석 TRUE 1.3%
  - 평균 도달 만 65.3세 · 최종 최대 체력 148.8(노화로 누적 -68.1) · 대조군(노화 끔) 217.5

## 광고 슬롯 (애드센스 배너 + H5 보상형)

`pro-reporter-game`과 같은 방식의 광고 자리를 미리 심어 두었습니다. 승인 전에는 게임 플레이를 막지 않습니다.

- **AD_CONFIG** (`index.html` 스크립트 안, 주석 `1-B. 광고 슬롯`)
  - `adsenseClient: ''` → 애드센스 승인 후 `'ca-pub-1789929172356675'` 입력
  - `adsenseSlots: { top: '', bottom: '' }` → 광고 단위(슬롯) ID 입력
  - `h5Rewarded: true` → AdSense H5 보상형(`adBreak`) 훅 사용
- **배너 슬롯**: `#ad-top`(패널 위)·`#ad-bottom`(패널 아래) — 56px 슬림 자리. `adsenseClient`·`adsenseSlots`가 비어 있으면 `웹 · 광고 자리(승인 전)` 플레이스홀더, 채우면 `adsbygoogle.js` + `<ins class="adsbygoogle">`를 동적 로드.
- **보상형 훅**: `claimSponsor('exp'|'stamina'|'money')`가 `adBreak({ type: 'reward' })`를 거쳐 보상 지급. `adsenseClient`가 비어 있으면 광고 호출 없이 즉시 지급되고, 승인 후 광고가 없을 때만 8초 데모 시청 후 지급. `claimSponsor('donate')`(15만원 기부)는 광고와 무관.
- **GA4**: `ad_reward_click`(`ad_status: pending|live`), `ad_impression`, `ad_reward_granted` 이벤트 전송.
- 검증 기록·스크린샷: `evidence/` (`verify_ads.py`, `verify-ads-live.json`, `ads-desktop.png`, `ads-mobile-390.png`, `ads-desktop-bottom.png`).

## 운영 메모

- `assets/tailwind.js`는 Tailwind Play CDN 스크립트를 저장소에 포함한 파일입니다(CDN 장애·차단 대비).
- GA4 `G-NTSP6HP2P4`로 방문·조회수를 집계합니다.
- 개인정보처리방침·사이트 소개는 `mkkplus1-star.github.io` 루트 문서를 링크합니다.
- GitHub Pages: `main` 브랜치 루트(`/`) 배포.

## PWA · MS 스토어 출시 준비

- `manifest.webmanifest` · `sw.js` · `icons/` · `privacy.html` — MS 스토어(PWA 게임) 등록용 자산. 라이브: https://mkkplus1-star.github.io/hazmat-expert-game/
- `index.html` 의 PWA 배선(manifest 링크·서비스 워커 등록)은 `ms-store/inject_pwa.py` 가 마커 블록으로 삽입한다. 게임 본문은 건드리지 않으며 여러 번 실행해도 안전하다.
- 아이콘·스토어 로고 재생성: `python3 ms-store/make_icons.py` (원본 아트를 코드로 그린다)
- 스토어 스크린샷(1920×1080) 재생성: `python3 ms-store/shots.py` → `screenshots/`
- MSIX 패키지: `bash ms-store/make-msix.sh` (PWABuilder 생성 API, Product Identity 입력값은 `ms-store/product-identity.md`)
- 제출 진행 상황: `ms-store/STATUS.md`

# MS 스토어 등록 — 진행 상태 (위험물 전문가 키우기)

최종 갱신 2026-12-11 19:45 (KST) · 담당: 핸드오프 `🪟-위험물-화학커리어-ms-스토어-출시`

## 2026-12-11 — **심사 제출 완료 (In certification)**

- 파트너 센터 **인증을 위해 제출** 실행 → 제품 상태 `초안` → **`인증 중`**
- 진행 단계: 제출 → **사전 처리 중** → 인증 → 게시 중
- 게시 시점: **인증 통과 즉시 자동 게시** (Modify publishing time에서 변경 가능)
- 심사 소요: 보통 몇 시간 ~ 최대 3영업일
- 증빙: `ms-store/evidence/hazmat-in-certification-2026-12-11-192615.png`, `-before-submit-...png`, `-iarc-ratings-...png`, `-product-identity-...png`

### 제출 시점 섹션 상태 (모두 `완료`)
| 섹션 | 내용 |
| --- | --- |
| 가격 책정 및 가용성 | 무료(0 USD 기준, 전 시장 240개 지역/국가) |
| 속성 | 게임 / 장르 시뮬레이션+교육 / 개인 정보 사용 "예" / 정책·웹사이트 URL |
| 연령별 등급 | IARC 설문 완료 — **전체이용가**(GRAC 전체이용가, ESRB E, PEGI 3, IARC 3+, Microsoft 3+) · 현재 등급 ID `보류 중`(출시 시 확정) |
| 패키지 | `위험물 전문가 키우기.msixbundle` 1.74MB · **Validated** · v1.0.0.0 neutral · Windows.Desktop 10.0.19041.0 |
| Store 목록 (ko-KR) | 아래 값 참고 — 스크린샷 3장(1920×1080) + 300×300 타일 아이콘 |
| 제출 옵션 | 인증 통과 후 자동 게시 + **제한된 기능(runFullTrust) 사유 297자** |
| Xbox 크리에이터스 프로그램 | 시작하지 않음 (데스크톱 전용이라 제출 무관) |

### 입력값 요약
- 제품 이름 `위험물 전문가 키우기` / 간단한 제목 `위험물 전문가` / 개발자 `이정재` / 저작권 `© 2026 이정재`
- 짧은 설명 `위험물 판단과 법령 퀴즈로 무자격 수습에서 화공안전기술사까지 키우는 안전관리 시뮬레이션`
- 설명 736자(4문단 + 기능 7줄) / 이 버전의 새로운 기능 `첫 버전 출시` / 제품 기능 2개
- 웹사이트 `https://mkkplus1-star.github.io/hazmat-expert-game/`
- 개인정보처리방침 `https://mkkplus1-star.github.io/hazmat-expert-game/privacy.html`
- 지원 연락처 `mkkplus1@gmail.com` / 전체 문구: `ms-store/listing/listing-copy-ko.md`

### 이번에 확인한 파트너 센터 UI 사실 (다음 등록 때 참고)
- **가격**: 시장 그룹 `Default`의 `기준 가격 → 통화` 콤보박스에서 `USD - 미국`을 고른 뒤 `소매 가격`에서 `0`(무료)을 선택하고 `초안 저장`.
- **제한된 기능(runFullTrust) 사유서는 `제출 옵션` 페이지의 필수 입력란**에 있다. 이 칸이 비어 있으면 섹션이 `완료`가 되지 않아 `인증을 위해 제출`이 비활성. `추가적인 테스트 정보`에도 같은 내용을 남겨 두면 테스터가 참고한다.
- **스크린샷 다중 업로드 주의**: 이미지 1장을 올리고 저장하기 전에 다른 파일을 또 붙이면 목록이 초기화되어 앞장이 사라진다. 한 장 올리고 `저장` → 페이지 재진입 → 다음 장 순서로 넣어야 안전하다(이번엔 이 순서로 3장 확보).
- 세션은 10분 안팎으로 끊긴다. 섹션마다 `초안 저장` 후 넘어가면 재로그인 없이 이어졌다.
- 저장 직후엔 개요 화면 섹션에 `진행 중` 스피너가 뜨고 10~40초 뒤 `완료`로 바뀐다.

## 남은 일
1. 심사 통과 → 자동 게시 → 스토어 URL `https://apps.microsoft.com/detail/9PJP2RMHNRR6` 확정
2. 게임물관리위원회 자체등급분류 게임물 조회(`MSFT-SG…`) — 출시 후 1~2일 뒤 반영 확인
3. (별건) 토스 콘솔 등급분류 탭에 자체등급분류사업자명/일자/번호 입력 — 토스 제출 작업 소관
4. 반려 시 사유 확인 → 해당 섹션 수정 → 재제출

## 파일
- `ms-store/product-identity.md` — Store ID·Identity Name·Publisher 등
- `ms-store/listing/listing-copy-ko.md` — 스토어 목록 문구·이미지 경로
- `ms-store/make_icons.py`, `ms-store/shots.py`, `ms-store/inject_pwa.py`, `ms-store/make-msix.sh` — 재생성 스크립트
- `ms-store/package/hazmat-msix-*.zip`, `ms-store/package/unzipped/*.msixbundle` — 제출 패키지(저장소에는 커밋하지 않음)
- `screenshots/` — 스토어 스크린샷 3장

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""노화 · 행정안전부 장관 장관 지명 · 승진/자격 밸런스 단위 검증 (QuickJS).

    python3 test_aging_chief.py [index.html]

확인 항목
 1. 만 40세부터 2일(1년)마다 최대 체력 -3, 하한 90, 로그·대기실 안내 표시
 2. 이전 저장본(agedYears 없음) 복구 시 저장 시점 나이까지 노화 따라잡기(중복 감소 없음)
 3. 행정안전부 장관(임명직)은 히든 시나리오: 요건을 갖춰도 자격·공직 모달 목록에는 노출되지 않고,
    대기실에 '임명 제안'이 도착하는 순간에만 등장한다(직접 도전 버튼 없음)
 4. 체력 70 미만이면 제안 대신 대기 안내, 체력 회복 후 제안 도착
 5. 보류하면 다음 날 다시 제안, 수락하면 인사청문회 4단계 → 엔딩
 6. 사내 진급에 신뢰도 조건 없음(자격·레벨·점검 횟수·도감만 · 상무·CSO만 신뢰도 10,000), 승진심사는 3/3 만점 통과
 7. 자격시험 응시 요건은 실무경력만 — 레벨·신뢰도·도감 조건 없음(레벨 1·신뢰도 0·도감 0에서도 응시 가능)
 8. 행정안전부 장관 임명 요건 신뢰도 16,500 (16,499 불가 · 임기 실패 패널티 포함 시 17,500 · 모달 표시도 일치)
 9. 자격시험 하루 1회: 응시하면 같은 날 2회차 불가('오늘 응시 완료'·disabled), nextDay() 후 재응시 가능, 구 저장본 호환
10. 타 사업장 파견 하루 1회: 1회 파견 후 같은 날 버튼 disabled·'오늘 파견 완료' 표시, 함수 직접 호출도 차단
    (체력·수당 재차감 없음), nextDay() 후 재파견 가능, 구 저장본(파견 기록 없음) 호환
11. 한국소방산업기술원 원장 지원 조건: 화공안전기술사(certIdx 4) · Lv.16 · 신뢰도 14,800+연임 1,500 (경계값 14,799↔14,800), 버튼·함수 가드 동기화, UI는 공모 지원 → 임원추천위원회 심사 → 소방청장 임명 문구
12. 상무·CSO 진급 요건: Lv.15 · 도감 28종 · 현장 점검 100회 · 기술사 · 신뢰도 10,000 (경계값 27↔28, 99↔100, Lv.14↔15, 9,999↔10,000) · 사내 직급 레벨 문턱 인턴1·사원2·대리7·과장9·차장13·부장14·CSO15
    2026-12-14 상향: 대리·과장·차장·부장 레벨 +1 및 도감·신뢰도 단계 요건, 사원은 자격증 없음(무자격 승진)
    2026-12-14 2차: 과장 Lv.10 · 신뢰도 2,300 / 차장 Lv.13 · 신뢰도 4,000 (부장 Lv.14·5,800 아래 계단)
    2026-12-14 최종확정: 과장 Lv.9(신뢰도 2,300 유지) · 부장 신뢰도 6,500(차장 4,000 위 · CSO 10,000 아래)
    스카우트(직급 1단계 상승) 제안은 사내 승진 요건을 갖춘 사람에게만 온다 — 직급 요건을 건너뛰지 못한다
13. 순찰 신뢰도 하향(×0.24 + 6)과 대형재해 특보 +17, 행정안전부 장관 요건 Lv.15 유지
14. 고액 투자 3종: 연수(1,200,000원 · 체력 -15 · 1일 1회 · 기술사·실무 2문항 평가 → 만점 신뢰도 +160·EXP +200, 오답은 페널티 없이 소폭(문항당 +20/+30)), 스마트 안전관제(7,000,000원 1회 → 매일 기술료 150,000원), 안전기금 고액 출연(2,500,000원 1회 → 신뢰도 +300·위험도 -15%·EXP 없음), 구 저장본 호환
15. 소액 안전기금 기부(장비·투자 모달, 250,000원 · 체력 -5 · 하루 1회 → 신뢰도 +30·EXP 없음)
16. 장비·투자 4종 체력 소모: 연수 -15 · 스마트 안전관제 -15 · 고액 출연 -10 · 기부 -5 (체력 부족 시 버튼 disabled)
17. 레벨업 곡선(기본 150 · ×1.20+70 · 구 저장본 마이그레이션) · 파견 성공 EXP 80+25×자격
18. 2026-12-14 경험치 개편: 직급 배율 1.15^직급(인턴 ×1.00 · 과장 ×1.52 · CSO ×2.31) · 안전진단 +28/+52 ·
    학회·연수 문항당 +190/오답 +45(만점 +380) · 자격시험 불합격 자격등급×(40+정답×12)(0/3 +40 · 4/6 +88)와 합격 +200의 차등
"""
import json
import pathlib
import re
import sys

import quickjs
from sim_q90 import STUB, extract_game

ok = 0
fail = 0
CERT_NAMES = ['무자격', '위험물기능사', '위험물산업기사', '위험물기능장', '화공안전기술사']


def check(cond, label, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print("  ✓ %s%s" % (label, (' — ' + extra) if extra else ''))
    else:
        fail += 1
        print("  ✗ %s%s" % (label, (' — ' + extra) if extra else ''))


def btn(ctx, prefix):
    """현재 화면에서 onclick 이 prefix 로 시작하는 버튼의 {onc, disabled} (없으면 None)."""
    raw = ctx.eval("JSON.stringify(btnAttr(%s))" % json.dumps(prefix))
    return None if raw in (None, 'null') else json.loads(raw)


JS = r"""
function stage(){ return document.getElementById('game-stage').innerHTML; }
function idleText(){ renderIdleScreen(); return stage(); }
function reset(s){
  state = JSON.parse(INIT_STATE);
  if (s) for (var k in s) state[k] = s[k];
  localStorage.removeItem('hazmatMasterSaveV1');
  updateHUD();
}
function clickBestOk(){
  var html = stage(), re = /<button[^>]*onclick="([^"]*)"[^>]*>/g, m, best = null;
  while ((m = re.exec(html))) {
    var onc = m[1];
    if (/answerPromo\(true\)|answerExam\(true\)|answerAgencyTerm\(true\)|resolveAudit\(true/.test(onc)) { best = onc; break; }
  }
  if (best) eval(best);
  return !!best;
}
function btnAttr(prefix){
  var html = stage(), re = /<button\b([^>]*)>/g, m;
  while ((m = re.exec(html))) {
    var a = m[1], onc = (a.match(/onclick="([^"]*)"/) || [])[1] || '';
    if (onc.indexOf(prefix) === 0) return { onc: onc, disabled: /\sdisabled(\s|$)/.test(a) || /disabled=""/.test(a) };
  }
  return null;
}
function clickPatrolOption(){
  var html = stage(), re = /<button[^>]*onclick="(resolve[A-Za-z0-9_]*\([^"]*\))"/g, m;
  if ((m = re.exec(html))) { eval(m[1]); return m[1]; }
  return null;
}
function savedStamina(){
  var raw = localStorage.getItem('hazmatMasterSaveV1');
  if (!raw) return null;
  return JSON.parse(raw).state.stamina;
}
function clickBestChief(){
  var html = stage(), re = /<button[^>]*onclick="([^"]*answerChief[^"]*)"[^>]*>/g, m, best = null, bv = -1e9;
  while ((m = re.exec(html))) {
    var m2 = m[1].match(/answerChief\((-?[\d.]+), *[^)]*\)/);
    if (m2 && parseFloat(m2[1]) > bv) { bv = parseFloat(m2[1]); best = m[1]; }
  }
  if (best) eval(best);
  return !!best;
}
"""


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
    ctx = quickjs.Context()
    ctx.eval(STUB)
    ctx.eval(extract_game(path))
    ctx.eval("var INIT_STATE = JSON.stringify(state);")
    ctx.eval(JS)

    print("[1] 노화 규칙")
    ctx.eval("reset({day:37, maxStamina:150, stamina:150});")  # 만 40세
    check(ctx.eval("getCurrentAge()") == 40, "DAY 37 = 만 40세")
    ctx.eval("nextDay();")
    check(ctx.eval("state.agedYears") == 0 and ctx.eval("state.maxStamina") == 150, "만 40세에는 아직 감소 없음")
    ctx.eval("nextDay();")  # 만 41세
    check(ctx.eval("state.maxStamina") == 147, "만 41세 최대 체력 150 → 147", str(ctx.eval("state.maxStamina")))
    check(ctx.eval("state.stamina") == 147, "하루 시작 체력은 새 최대치(147)까지 회복")
    again = ctx.eval("syncAging(state)")
    check(again == 0, "같은 나이에서 중복 감소 없음", str(again))
    ctx.eval("reset({day:37, maxStamina:100, stamina:100, agedYears:0, money:99999999, certIdx:4, level:16});")
    ctx.eval("for (var i=0;i<40;i++) nextDay();")
    check(ctx.eval("state.maxStamina") == 90, "하한 90에서 멈춤", str(ctx.eval("state.maxStamina")))
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('노화' in loghtml, "노화 로그 출력")
    ctx.eval("reset({day:37, maxStamina:120, stamina:120, agedYears:0});")
    txt = ctx.eval("idleText()")
    check('노화: 매년 최대 체력 -3' in txt, "대기실 노화 안내 표시")

    print("[2] 이전 저장본 복구")
    ctx.eval("reset({day:87, maxStamina:160, stamina:160, level:10}); delete state.agedYears;")
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: state}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    r = ctx.eval("restoreSave()")
    check(r is True, "복구 성공")
    check(ctx.eval("state.agedYears") == 25, "만 65세까지 25년 노화 따라잡기", str(ctx.eval("state.agedYears")))
    check(ctx.eval("state.maxStamina") == 90, "160 → 90(하한)", str(ctx.eval("state.maxStamina")))

    print("[3] 행정안전부 장관 = 히든 시나리오 (모달 목록 비노출)")
    ctx.eval("reset({day:31, certIdx:4, level:15, trust:16500, maxStamina:150, stamina:150});")  # 만 37세 · Lv.15
    ctx.eval("openCareerModal();")
    modal = ctx.eval("stage()")
    check('도전 ➔' not in modal and 'startSafetyChiefCampaign' not in modal, "자격·공직 모달에 직접 도전 버튼 없음")
    check('행정안전부 장관' not in modal, "요건 충족 상태에서도 모달 목록에 행정안전부 장관 항목 없음", modal.count('행정안전부 장관'))
    check('임명직' not in modal and '인선위원회' not in modal and '요건 미충족' not in modal, "임명직·안내 문구 흔적 없음")
    check(ctx.eval("chiefEligible()") is True, "요건 충족 판정 true")
    ctx.eval("reset({day:5, certIdx:0, level:2, trust:0, maxStamina:100, stamina:100});")
    ctx.eval("openCareerModal();")
    modal_low = ctx.eval("stage()")
    check('행정안전부 장관' not in modal_low, "요건 미충족 상태에서도 모달 목록에 행정안전부 장관 항목 없음", modal_low.count('행정안전부 장관'))
    check('한국소방산업기술원 원장' in modal_low and '정기안전감리' in modal_low, "목록의 기존 공직·자격 항목은 그대로 노출")
    check(ctx.eval("state.day") == 5, "모달 열기 자체는 상태를 바꾸지 않음")
    src3 = pathlib.Path(path).read_text(encoding='utf-8')
    check('임명직(선거 없음)' not in src3, "index.html에서 임명직 안내 블록 완전히 제거")
    check('requiredPresTrust' not in src3, "모달 전용 임명요건 변수도 같이 정리(미사용 잔재 없음)")
    check('acceptChiefOffer' in src3 and 'deferChiefOffer' in src3, "임명 제안 화면·수락·보류 함수는 유지(히든 경로)")
    check('📨 행정안전부 장관 지명 보류 중' in src3 or '지명 보류 중' in src3, "보류 시 콜아웃은 유지")

    print("[4] 대기실 임명 제안 / 체력 부족 시 대기")
    ctx.eval("reset({day:31, certIdx:4, level:15, trust:16500, maxStamina:150, stamina:40});")
    txt = ctx.eval("idleText()")
    check('acceptChiefOffer' not in txt and '체력 70 이상이 되면' in txt, "체력 70 미만 → 제안 대신 대기 안내")
    ctx.eval("state.stamina = 120;")
    txt = ctx.eval("idleText()")
    check('acceptChiefOffer' in txt, "체력 회복 후 임명 제안 도착")
    check('보류' in txt, "보류 선택지 존재")

    print("[5] 보류 → 다음 날 재제안 / 수락 → 인사청문회")
    ctx.eval("deferChiefOffer();")
    txt = ctx.eval("stage()")
    check('보류 중' in txt and 'acceptChiefOffer' not in txt, "보류하면 오늘은 다시 띄우지 않음")
    ctx.eval("nextDay();")
    # 다음 날에는 스카우트·공직 제안이 먼저 뜰 수 있다 → 처리 후 대기실에서 임명 제안 확인
    if ctx.eval("stage()").find('resolveCareerOffer') >= 0:
        ctx.eval("eval(stage().match(/onclick=\"(resolveCareerOffer\\([^\"]*true[^\"]*\\))\"/)[1]);")
    check(ctx.eval("stage()").find('acceptChiefOffer') >= 0, "다음 날 다시 제안 도착")
    ctx.eval("state.stamina = state.maxStamina = 150;")
    ctx.eval("acceptChiefOffer();")
    txt = ctx.eval("stage()")
    check('행정안전부 장관' in txt and 'answerChief' in txt, "수락 → 인사청문회 1단계 화면")
    check(ctx.eval("state.stamina") == 80, "임명 검증 체력 -70", str(ctx.eval("state.stamina")))
    for _ in range(4):
        ctx.eval("clickBestChief();")
    check(ctx.eval("state.gameEnded") is True, "4단계 통과 → 엔딩 확정")
    end = ctx.eval("stage()")
    check('TRUE ENDING' in end or 'LEGEND' in end, "행정안전부 장관 엔딩 표시")

    print("[6] 사내 진급 조건 / 3문항 만점 통과")
    ctx.eval("reset({day:5, certIdx:1, level:2, trust:0, inspectionsDone:3, stamina:100, dex:{a:1,b:1,c:1}});")
    ctx.eval("openCareerModal();")
    modal = ctx.eval("stage()")
    check('startCorpPromotion(1)' in modal and 'disabled' not in modal.split('startCorpPromotion(1)')[0][-80:], "자격·레벨·점검만 충족하면 신뢰도 0에서도 승진 도전 가능")
    check('신뢰도' not in modal.split('사내 인사승진 심사')[1].split('</button>')[0], "승진 조건 UI에 신뢰도 표시 없음")
    ctx.eval("startCorpPromotion(1);")
    for _ in range(3):
        ctx.eval("clickBestOk();")
    check(ctx.eval("state.corpRankIdx") == 1, "3문항 만점 → 승진 성공", str(ctx.eval("state.corpRankIdx")))

    print("[7] 자격시험 응시 요건 = 실무경력만 (레벨·신뢰도·도감 삭제)")
    src = pathlib.Path(path).read_text(encoding='utf-8')
    m = re.search(r'const certReqs = \[(.*?)\];', src, re.S)
    check(not re.search(r'(lv|trust|dex):', m.group(1)), "certReqs에 레벨·신뢰도·도감 조건 없음")
    check('careerMet && state.money >= req.fee' in src, "응시 판정 = 실무경력 + 응시료 + 체력")
    # 레벨 1·신뢰도 0·도감 0 이어도 경력만 되면 응시 버튼이 열린다
    ctx.eval("reset({day:5, certIdx:0, level:1, trust:0, money:200000, stamina:100, dex:{}, maxStamina:100});")
    ctx.eval("openCareerModal();")
    b7 = btn(ctx, 'startCertExam(')
    check(bool(b7) and b7['disabled'] is False, "레벨 1·신뢰도 0·도감 0에서도 위험물기능사 응시 버튼 활성")
    modal7 = ctx.eval("stage()")
    check('Lv.' not in modal7.split('📜')[1].split('</button>')[0] if '📜' in modal7 else False,
          "자격시험 조건 문구에 레벨 요건 미표시")
    check('실무경력' in modal7, "자격시험 조건은 실무경력만 표시")

    print("[8] 행정안전부 장관 임명 요건 신뢰도 16,500 · 레벨 Lv.15")
    ctx.eval("reset({day:31, certIdx:4, level:15, trust:16500, maxStamina:150, stamina:150});")
    check(ctx.eval("chiefRequiredTrust()") == 16500, "요건 신뢰도 16,500", str(ctx.eval("chiefRequiredTrust()")))
    check(ctx.eval("chiefEligible()") is True, "Lv.15 → 요건 충족")
    ctx.eval("state.level = 14;")
    check(ctx.eval("chiefEligible()") is False, "Lv.14 → 미충족(경계값)")
    ctx.eval("state.level = 15;")
    check(ctx.eval("chiefEligible()") is True, "신뢰도 16,500 → 요건 충족")
    ctx.eval("state.trust = 16499;")
    check(ctx.eval("chiefEligible()") is False, "신뢰도 16,499 → 미충족(경계값)")
    ctx.eval("state.trust = 16500; state.agencyLastFailed = true;")
    check(ctx.eval("chiefRequiredTrust()") == 17500, "원장 임기 실패 패널티 +1,000 반영해 17,500", str(ctx.eval("chiefRequiredTrust()")))
    check(ctx.eval("chiefEligible()") is False, "패널티 중에는 16,500으로 부족")
    ctx.eval("state.agencyLastFailed = false; openCareerModal();")
    modal = ctx.eval("stage()")
    check('행정안전부 장관' not in modal, "패널티 해제 후에도 모달에 행정안전부 장관 항목 없음(히든 유지)")
    check('16,000' not in modal and '신뢰도 16000' not in modal, "모달에 16,000 잔재 없음")
    ctx.eval("renderIdleScreen();")
    idle = ctx.eval("stage()")
    check('acceptChiefOffer' in idle, "대기실 임명 제안도 신뢰도 16,500에서 도착")
    check('16500' in idle or '16,500' in idle, "임명 제안서 신뢰도 표기도 16,500", idle.split('현장 안전 신뢰도')[1][:14] if '현장 안전 신뢰도' in idle else '')

    print("[9] 자격시험 하루 1회 제한")
    ctx.eval("reset({day:5, certIdx:0, level:4, trust:200, money:200000, stamina:100, "
             "dex:{a:1,b:1,c:1,d:1}});")
    ctx.eval("openCareerModal();")
    b = btn(ctx, 'startCertExam(')
    check(bool(b) and b['disabled'] is False, "조건 충족 · 오늘 미응시 → 응시 버튼 활성")
    ctx.eval("startCertExam(1, 50000);")
    check(ctx.eval("state.examToday") == 1, "응시 시작 시 examToday 1", str(ctx.eval("state.examToday")))
    check(ctx.eval("state.stamina") == 60 and ctx.eval("state.money") == 150000, "체력 -40 · 응시료 50,000원 차감")
    ctx.eval("openCareerModal();")
    b2 = btn(ctx, 'startCertExam(')
    check(bool(b2) and b2['disabled'] is True, "같은 날 2회차 버튼 disabled")
    modal = ctx.eval("stage()")
    check('오늘 응시 완료' in modal and '하루 1회' in modal, "'오늘 응시 완료' 안내 표시")
    money_before = ctx.eval("state.money")
    stam_before = ctx.eval("state.stamina")
    ctx.eval("startCertExam(1, 50000);")
    check(ctx.eval("state.examToday") == 1, "함수 직접 호출도 2회차 차단(examToday 유지)", str(ctx.eval("state.examToday")))
    check(ctx.eval("state.money") == money_before and ctx.eval("state.stamina") == stam_before, "2회차 차단 시 응시료·체력 재차감 없음")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('응시 한도' in loghtml, "차단 로그 출력")
    ctx.eval("nextDay();")
    check(ctx.eval("state.examToday") == 0, "nextDay() → examToday 초기화")
    ctx.eval("openCareerModal();")
    b3 = btn(ctx, 'startCertExam(')
    check(bool(b3) and b3['disabled'] is False, "다음 날 다시 응시 가능")

    print("[10] 구 저장본(examToday 없음) 호환")
    ctx.eval("reset({day:12, certIdx:1, level:6, trust:800, money:300000, stamina:100}); delete state.examToday;")
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: state}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    check(ctx.eval("restoreSave()") is True, "복구 성공")
    check(ctx.eval("state.examToday") == 0, "examToday 없는 저장본 → 0으로 복구", str(ctx.eval("state.examToday")))
    ctx.eval("state.examToday = 1; saveGame();")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    ctx.eval("restoreSave();")
    check(ctx.eval("state.examToday") == 1, "응시 기록도 저장·복구(새로고침해도 하루 1회 유지)", str(ctx.eval("state.examToday")))

    print("[11] 타 사업장 파견 하루 1회 제한")
    ctx.eval("reset({day:5, certIdx:1, level:4, trust:200, money:200000, stamina:100});")
    ctx.eval("openCareerModal();")
    b = btn(ctx, 'startExternalAudit(')
    check(bool(b) and b['disabled'] is False, "조건 충족 · 오늘 미파견 → 파견 버튼 활성")
    modal = ctx.eval("stage()")
    check('파견 ➔' in modal and '1일 1회' in modal, "버튼 라벨 '파견 ➔' 및 조건에 '1일 1회' 표시")
    ctx.eval("startExternalAudit();")
    check(ctx.eval("state.auditsToday") == 1, "파견 시작 시 auditsToday 1", str(ctx.eval("state.auditsToday")))
    check(ctx.eval("state.stamina") == 65, "파견 체력 -35", str(ctx.eval("state.stamina")))
    ctx.eval("openCareerModal();")
    b2 = btn(ctx, 'startExternalAudit(')
    check(bool(b2) and b2['disabled'] is True, "같은 날 2회차 파견 버튼 disabled")
    modal = ctx.eval("stage()")
    check('오늘 파견 완료' in modal and '하루 1회' in modal, "'오늘 파견 완료' 표시 + 안내 문구")
    money_before = ctx.eval("state.money")
    stam_before = ctx.eval("state.stamina")
    ctx.eval("startExternalAudit();")
    check(ctx.eval("state.auditsToday") == 1, "함수 직접 호출도 2회차 차단(auditsToday 유지)", str(ctx.eval("state.auditsToday")))
    check(ctx.eval("state.stamina") == stam_before and ctx.eval("state.money") == money_before, "2회차 차단 시 체력·자문료 재차감 없음")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('파견 한도' in loghtml, "차단 로그 출력")
    ctx.eval("nextDay();")
    check(ctx.eval("state.auditsToday") == 0, "nextDay() → auditsToday 초기화")
    ctx.eval("state.stamina = 100; openCareerModal();")
    b3 = btn(ctx, 'startExternalAudit(')
    check(bool(b3) and b3['disabled'] is False, "다음 날 다시 파견 가능")
    ctx.eval("state.stamina = 20; openCareerModal();")
    b4 = btn(ctx, 'startExternalAudit(')
    check(bool(b4) and b4['disabled'] is True and '체력부족' in ctx.eval("stage()"), "체력 35 미만 → '체력부족' 표시·disabled")

    print("[12] 구 저장본(파견 기록 없음) 호환")
    ctx.eval("reset({day:12, certIdx:1, level:6, trust:800, money:300000, stamina:100}); delete state.auditsToday;")
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: state}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    check(ctx.eval("restoreSave()") is True, "복구 성공")
    check(ctx.eval("state.auditsToday") == 0, "auditsToday 없는 저장본 → 0으로 복구", str(ctx.eval("state.auditsToday")))
    ctx.eval("state.auditsToday = 1; saveGame();")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    ctx.eval("restoreSave();")
    check(ctx.eval("state.auditsToday") == 1, "파견 기록도 저장·복구(새로고침해도 하루 1회 유지)", str(ctx.eval("state.auditsToday")))

    print("[13] 한국소방산업기술원 원장 지원 조건 = 화공안전기술사 · Lv.16 · 신뢰도 14,800")
    ctx.eval("reset({day:61, certIdx:4, level:16, trust:14800, money:500000, stamina:120});")
    ctx.eval("openCareerModal();")
    b = btn(ctx, 'startAgencyElection(')
    check(bool(b) and b['disabled'] is False, "기술사 · Lv.16 · 신뢰도 14,800 → 원장 지원 버튼 활성")
    modal = ctx.eval("stage()")
    check('화공안전기술사 · Lv.16' in modal, "조건 문구 '화공안전기술사 · Lv.16' 표기")
    check('Lv.12' not in modal and 'Lv.14' not in modal, "잔재 문구 Lv.12/Lv.14 없음")
    check('원장 공모 지원' in modal and '지원 ➔' in modal, "모달 = '원장 공모 지원' · '지원 ➔'")
    check('공모·선출' not in modal and '출마' not in modal, "선거 표현(공모·선출·출마) 없음")
    ctx.eval("state.level = 15; openCareerModal();")
    b2 = btn(ctx, 'startAgencyElection(')
    check(bool(b2) and b2['disabled'] is True, "Lv.15 → 지원 버튼 disabled")
    ctx.eval("state.level = 16; state.certIdx = 3; openCareerModal();")
    b3 = btn(ctx, 'startAgencyElection(')
    check(bool(b3) and b3['disabled'] is True, "기능장(certIdx 3) → 지원 버튼 disabled")
    stam_before = ctx.eval("state.stamina")
    ctx.eval("startAgencyElection();")
    check(ctx.eval("state.stamina") == stam_before and ctx.eval("state.agencyTerms") == 0,
          "버튼 우회 직접 호출도 차단(체력·임기 변화 없음)")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('원장 지원 자격 미달' in loghtml, "차단 로그 출력")
    ctx.eval("state.certIdx = 4; state.stamina = 120; startAgencyElection();")
    vote_ui = ctx.eval("stage()")
    check('answerAgencyVote' in vote_ui, "기술사 · Lv.16 → 임추위 심사 절차 진입")
    check('임원추천위원회 심사' in vote_ui and '임추위 적격 점수' in vote_ui and '추천 기준 55.0점' in vote_ui,
          "심사 화면 = 임원추천위원회 심사 · 임추위 적격 점수 · 추천 기준 55.0점")
    check('찬성률' not in vote_ui and '선출' not in vote_ui, "심사 화면에 찬성률·선출 표현 없음")
    # 통과: 적격 점수 57.3점 → 임원추천위원회 추천 · 소방청장 임명
    ctx.eval("answerAgencyVote(4.3, ''); answerAgencyVote(4.4, ''); answerAgencyVote(4.6, '');")
    check(ctx.eval("state.agencyTerms") == 1, "적격 점수 55점 이상 → 원장 임명")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('임원추천위원회 추천 통과' in loghtml and '소방청장 임명 확정' in loghtml, "통과 로그 = 임추위 추천 통과 · 소방청장 임명")
    check('선출 확정' not in loghtml, "옛 '선출 확정' 로그 없음")
    # 실패: 적격 점수 44.0점 → 임추위 미추천(불합격)
    ctx.eval("reset({day:61, certIdx:4, level:16, trust:20000, money:500000, stamina:120}); startAgencyElection();")
    ctx.eval("answerAgencyVote(0, ''); answerAgencyVote(0, ''); answerAgencyVote(0, '');")
    check(ctx.eval("state.agencyTerms") == 0, "적격 점수 55점 미만 → 임명 없음")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('미추천' in loghtml and '추천 기준 55.0점' in loghtml, "실패 로그 = 임추위 심사 미추천(불합격)")
    check('낙선' not in loghtml, "옛 '낙선' 표현 없음")
    # 신뢰도 중심 요건: 초임 14,800 · 연임마다 +1,500
    ctx.eval("state.stamina = 120; state.trust = 14799; state.agencyTerms = 0; state.agencyLastFailed = false; openCareerModal();")
    ba = btn(ctx, 'startAgencyElection(')
    check(bool(ba) and ba['disabled'] is True, "신뢰도 14,799 → 원장 지원 disabled(경계값)")
    ctx.eval("state.trust = 14800; openCareerModal();")
    ba2 = btn(ctx, 'startAgencyElection(')
    check(bool(ba2) and ba2['disabled'] is False, "신뢰도 14,800 → 원장 지원 버튼 활성")
    _m = ctx.eval("stage()")
    check('14,800' in _m or '14800' in _m, "원장 조건 문구에 신뢰도 14,800 표기")
    ctx.eval("state.agencyTerms = 1; openCareerModal();")
    ba3 = btn(ctx, 'startAgencyElection(')
    check(bool(ba3) and ba3['disabled'] is True, "연임 2기 도전은 신뢰도 16,300 필요(14,800에서는 disabled)")
    ctx.eval("state.trust = 16300; openCareerModal();")
    ba4 = btn(ctx, 'startAgencyElection(')
    check(bool(ba4) and ba4['disabled'] is False, "신뢰도 16,300 → 2연임 도전 가능")
    # 함수 직접 호출도 신뢰도 미달이면 차단 (버튼 우회 방지)
    ctx.eval("state.trust = 14799; var _t = state.stamina; startAgencyElection();")
    check(ctx.eval("state.stamina") == ctx.eval("_t") and ctx.eval("state.agencyTerms") == 1,
          "신뢰도 14,799 직접 호출 → 차단(체력·임기 변화 없음)")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('원장 지원 자격 미달' in loghtml, "신뢰도 미달 차단 로그 출력")
    ctx.eval("state.agencyTerms = 0; delete window._t;")

    print("[14] 상무·CSO 진급 요건 = 레벨 15 · 도감 28 · 점검 100 · 기술사 · 신뢰도 10,000")
    rank = json.loads(ctx.eval("JSON.stringify(CORP_RANKS[6])"))
    check(rank['reqLv'] == 15 and rank['reqInsp'] == 100 and rank['reqCert'] == 4 and rank['reqDex'] == 28 and rank['reqTrust'] == 10000,
          "상무·CSO 요건 Lv.15 · 점검 100 · 도감 28 · 기술사 · 신뢰도 10,000",
          str((rank['reqLv'], rank['reqInsp'], rank['reqDex'], rank['reqCert'], rank['reqTrust'])))
    lv = [json.loads(ctx.eval("JSON.stringify(CORP_RANKS[%d])" % i))['reqLv'] for i in range(7)]
    check(lv == [1, 2, 7, 9, 13, 14, 15],
          "사내 직급 레벨 문턱 = 인턴 1 · 사원 2 · 대리 7 · 과장 9 · 차장 13 · 부장 14 · CSO 15", str(lv))
    cert = [json.loads(ctx.eval("JSON.stringify(CORP_RANKS[%d])" % i)).get('reqCert', 0) for i in range(7)]
    check(cert == [0, 0, 1, 2, 2, 3, 4],
          "직급별 자격 요건 = 인턴·사원 없음(무자격) · 대리 기능사(1) · 과장·차장 산업기사(2) · 부장 기능장(3) · CSO 기술사(4)", str(cert))
    dex = [json.loads(ctx.eval("JSON.stringify(CORP_RANKS[%d])" % i)).get('reqDex', 0) for i in range(7)]
    insp = [json.loads(ctx.eval("JSON.stringify(CORP_RANKS[%d])" % i)).get('reqInsp', 0) for i in range(7)]
    trust = [json.loads(ctx.eval("JSON.stringify(CORP_RANKS[%d])" % i)).get('reqTrust', 0) for i in range(7)]
    check(dex == [0, 3, 7, 11, 15, 20, 28], "도감 요건 계단 = 0·3·7·11·15·20·28", str(dex))
    check(insp == [0, 3, 10, 16, 24, 40, 100], "현장 점검 요건 계단 = 0·3·10·16·24·40·100", str(insp))
    check(trust == [0, 0, 500, 2300, 4000, 6500, 10000], "신뢰도 요건 계단 = 0·0·500·2,300·4,000·6,500·10,000", str(trust))
    check(json.loads(ctx.eval("JSON.stringify(CORP_RANKS[5])"))['reqDex'] == 20, "부장 요건에 도감 20종 조건")
    check(all(dex[i] <= dex[i+1] and insp[i] <= insp[i+1] and trust[i] <= trust[i+1] and lv[i] <= lv[i+1] for i in range(6)),
          "직급 요건이 단조 증가(역전 없음)")
    check(dex[5] < dex[6] and insp[5] < insp[6] and trust[5] < trust[6], "부장 < 상무·CSO 요건(최종 관문 서열 유지)")
    # 사원은 무자격(certIdx 0)으로도 승진할 수 있다
    ctx.eval("reset({day:4, certIdx:0, level:2, trust:0, inspectionsDone:3, corpRankIdx:0, stamina:120}); state.dex = {a:1,b:1,c:1};")
    check(ctx.eval("corpRankMet(1)") is True, "무자격(certIdx 0) · Lv.2 · 점검 3 · 도감 3 → 사원 승진 요건 충족")
    ctx.eval("openCareerModal();")
    b1 = btn(ctx, 'startCorpPromotion(1)')
    check(bool(b1) and b1['disabled'] is False, "무자격 상태에서 사원 승진 버튼 활성")
    _m1 = ctx.eval("stage()")
    check('무자격 취준생' not in _m1.split('사내 인사승진 심사')[1].split('</button>')[0], "사원 승진 조건줄에 자격증 문구 없음(무자격)")
    ctx.eval("startCorpPromotion(1); for (var i = 0; i < 3; i++) clickBestOk();")
    check(ctx.eval("state.corpRankIdx") == 1, "무자격 → 사원 승진 성공", str(ctx.eval("state.corpRankIdx")))
    _k28 = ','.join("k%d:1" % i for i in range(28))
    DEX28 = "{" + _k28 + "}"
    DEX27 = "{" + ','.join("k%d:1" % i for i in range(27)) + "}"

    def cso_state(dex=DEX28, insp=100, level=15, trust=10000):
        ctx.eval("reset({day:41, certIdx:4, level:%d, trust:%d, inspectionsDone:%d, corpRankIdx:5, stamina:120});"
                 % (level, trust, insp))
        ctx.eval("state.dex = %s; openCareerModal();" % dex)

    cso_state()
    b = btn(ctx, 'startCorpPromotion(6)')
    check(bool(b) and b['disabled'] is False, "Lv.15 · 점검 100 · 도감 28 · 신뢰도 10,000 → 상무 승진심사 버튼 활성")
    modal = ctx.eval("stage()")
    check('Lv.15' in modal and '100/100' in modal and '도감 28/28' in modal,
          "버튼 조건에 Lv.15 · 점검 100/100 · 도감 28/28 표기")
    cso_state(dex=DEX27)
    bd = btn(ctx, 'startCorpPromotion(6)')
    check(bool(bd) and bd['disabled'] is True and '27/28' in ctx.eval("stage()"), "도감 27종 → disabled(경계값)")
    cso_state(insp=99)
    b2 = btn(ctx, 'startCorpPromotion(6)')
    check(bool(b2) and b2['disabled'] is True and '99/100' in ctx.eval("stage()"), "점검 99회 → disabled(경계값)")
    cso_state(level=14)
    b3 = btn(ctx, 'startCorpPromotion(6)')
    check(bool(b3) and b3['disabled'] is True, "Lv.14 → disabled(경계값)")
    # 진급 신뢰도 조건은 상무·CSO에만 있다 — 9,999는 막히고 10,000에서 열린다
    cso_state(trust=9999)
    b4 = btn(ctx, 'startCorpPromotion(6)')
    check(bool(b4) and b4['disabled'] is True and ('9,999/10,000' in ctx.eval("stage()") or '9999/10000' in ctx.eval("stage()")), "신뢰도 9,999 → disabled(경계값·모달에 9,999/10,000 표기)")
    _st = ctx.eval("state.stamina")
    ctx.eval("startCorpPromotion(6);")
    check(ctx.eval("state.stamina") == _st and ctx.eval("state.corpRankIdx") == 5,
          "신뢰도 9,999 직접 호출 → 차단(체력·직급 변화 없음)")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('승진심사 자격 미달' in loghtml, "차단 로그 출력")
    cso_state()
    b5 = btn(ctx, 'startCorpPromotion(6)')
    check(bool(b5) and b5['disabled'] is False, "신뢰도 10,000 → CSO 승진심사 가능")
    # 다른 등급에는 신뢰도 조건이 없다 (사원 승진은 신뢰도 0에서도 가능)
    ctx.eval("reset({day:5, certIdx:1, level:2, trust:0, inspectionsDone:3, stamina:100}); openCareerModal();")
    check('신뢰도' not in ctx.eval("stage()").split('사내 인사승진 심사')[1].split('</button>')[0], "사원 승진 조건 UI에는 신뢰도 없음")
    # 상향된 직급 요건 — 직급별 경계값: 요건을 하나라도 1 미달이면 잠기고, 다 채우면 열린다
    LADDER = {2: dict(cert=1, lv=7, insp=10, dex=7, trust=500),
              3: dict(cert=2, lv=9, insp=16, dex=11, trust=2300),
              4: dict(cert=2, lv=13, insp=24, dex=15, trust=4000),
              5: dict(cert=3, lv=14, insp=40, dex=20, trust=6500)}
    TNAME = {2: '대리', 3: '과장', 4: '차장', 5: '부장'}
    for idx in sorted(LADDER):
        rk = LADDER[idx]
        DEX = "{" + ','.join("k%d:1" % i for i in range(rk['dex'])) + "}"
        ctx.eval("reset({day:30, certIdx:%d, level:%d, trust:%d, inspectionsDone:%d, corpRankIdx:%d, stamina:120}); state.dex = %s; openCareerModal();"
                 % (rk['cert'], rk['lv'], rk['trust'], rk['insp'], idx - 1, DEX))
        b = btn(ctx, 'startCorpPromotion(%d)' % idx)
        check(bool(b) and b['disabled'] is False, "%s 요건 충족 → 승진심사 버튼 활성" % TNAME[idx])
        _modal = ctx.eval("stage()")
        _t = str(rk['trust'])
        check('Lv.%d' % rk['lv'] in _modal and '%d/%d' % (rk['insp'], rk['insp']) in _modal
              and '%d/%d' % (rk['dex'], rk['dex']) in _modal
              and ('{:,}/{:,}'.format(rk['trust'], rk['trust']) in _modal or '%s/%s' % (_t, _t) in _modal),
              "%s 조건줄 = Lv.%d · 점검 %d/%d · 도감 %d/%d · 신뢰도 %s/%s" % (
                  TNAME[idx], rk['lv'], rk['insp'], rk['insp'], rk['dex'], rk['dex'],
                  '{:,}'.format(rk['trust']), '{:,}'.format(rk['trust'])))
        # 레벨 -1 → 잠김(경계값), +1 → 열림
        ctx.eval("state.level = %d; openCareerModal();" % (rk['lv'] - 1))
        bl = btn(ctx, 'startCorpPromotion(%d)' % idx)
        check(bool(bl) and bl['disabled'] is True and ('Lv.%d' % rk['lv']) in ctx.eval("stage()"),
              "%s 승진 Lv.%d → disabled(경계값·안내 Lv.%d)" % (TNAME[idx], rk['lv'] - 1, rk['lv']))
        ctx.eval("state.level = %d;" % rk['lv'])
        # 점검·도감·신뢰도 각각 -1 → 잠김
        for field, js in (('insp', 'state.inspectionsDone = %d;' % (rk['insp'] - 1)),
                          ('dex', 'state.dex = {' + ','.join('k%d:1' % i for i in range(rk['dex'] - 1)) + '};'),
                          ('trust', 'state.trust = %d;' % (rk['trust'] - 1))):
            ctx.eval(js + " openCareerModal();")
            bf = btn(ctx, 'startCorpPromotion(%d)' % idx)
            check(bool(bf) and bf['disabled'] is True, "%s 승진 %s 1 미달 → disabled(경계값)" % (TNAME[idx], field))
            ctx.eval({"insp": "state.inspectionsDone = %d;" % rk['insp'],
                      "dex": "state.dex = " + DEX + ";",
                      "trust": "state.trust = %d;" % rk['trust']}[field])
        # 자격 요건(대리 기능사 · 과장 산업기사 · 부장 기능장) 미달 → 잠김
        ctx.eval("state.certIdx = %d; openCareerModal();" % (rk['cert'] - 1))
        bc = btn(ctx, 'startCorpPromotion(%d)' % idx)
        check(bool(bc) and bc['disabled'] is True, "%s 승진 자격 %s 미달 → disabled" % (TNAME[idx], CERT_NAMES[rk['cert']]))
        ctx.eval("state.certIdx = %d; openCareerModal();" % rk['cert'])
        bo = btn(ctx, 'startCorpPromotion(%d)' % idx)
        check(bool(bo) and bo['disabled'] is False, "%s 승진 요건 복원 → 버튼 활성" % TNAME[idx])
    # 버튼 우회 직접 호출도 차단(요건 미달 상태)
    ctx.eval("reset({day:30, certIdx:1, level:7, trust:0, inspectionsDone:10, corpRankIdx:1, stamina:120}); state.dex = {a:1,b:1,c:1,d:1,e:1,f:1,g:1}; openCareerModal();")
    _st = ctx.eval("state.stamina")
    ctx.eval("startCorpPromotion(2);")
    check(ctx.eval("state.stamina") == _st and ctx.eval("state.corpRankIdx") == 1,
          "대리 신뢰도 0 직접 호출 → 차단(체력·직급 변화 없음)")

    print("[14-b] 스카우트(직급 1단계 상승) 제안도 사내 승진 요건을 넘지 못한다")
    # scout_refinery: 사원(corp 1) → 대리. 대리 요건 미달이면 제안이 뜨지 않는다
    ctx.eval("reset({day:3, certIdx:1, level:8, trust:400, inspectionsDone:2, corpRankIdx:1, stamina:120}); state.dex = {a:1};")
    check(ctx.eval("CAREER_OFFERS.filter(function(o){return o.id === 'scout_refinery';})[0].cond(state)") is False,
          "사원 · 대리 요건 미달(점검 2/10·도감 1/7·신뢰도 400/500) → 정유사 스카우트 제안 없음")
    ctx.eval("state.inspectionsDone = 10; state.dex = {a:1,b:1,c:1,d:1,e:1,f:1,g:1}; state.trust = 500;")
    check(ctx.eval("CAREER_OFFERS.filter(function(o){return o.id === 'scout_refinery';})[0].cond(state)") is True,
          "대리 요건 충족 → 정유사 스카우트 제안 도착(직급 1단계 상승은 승진심사 면제 보상)")
    # scout_global_chem: 과장(corp 3) → 차장. 차장 요건 미달이면 없음
    ctx.eval("reset({day:20, certIdx:2, level:13, trust:3500, inspectionsDone:24, corpRankIdx:3, stamina:120}); state.dex = {a:1,b:1,c:1,d:1,e:1,f:1,g:1,h:1,i:1,j:1,k:1,l:1,m:1,n:1,o:1};")
    check(ctx.eval("CAREER_OFFERS.filter(function(o){return o.id === 'scout_global_chem';})[0].cond(state)") is False,
          "과장 · 차장 요건 미달(신뢰도 3,500/4,000) → 글로벌 화학기업 제안 없음")
    ctx.eval("state.trust = 4000;")
    check(ctx.eval("CAREER_OFFERS.filter(function(o){return o.id === 'scout_global_chem';})[0].cond(state)") is True,
          "차장 요건 충족 → 글로벌 화학기업 제안 도착")
    # scout_semicon_cso: 부장(corp 5) → CSO. CSO 요건(점검 100·도감 28·기술사·신뢰도 10,000) 미달이면 없음
    ctx.eval("reset({day:40, certIdx:4, level:15, trust:10500, inspectionsDone:60, corpRankIdx:5, stamina:120});")
    DEX28B = "{" + ','.join("k%d:1" % i for i in range(28)) + "}"
    ctx.eval("state.dex = %s;" % DEX28B)
    check(ctx.eval("CAREER_OFFERS.filter(function(o){return o.id === 'scout_semicon_cso';})[0].cond(state)") is False,
          "부장 · CSO 요건 미달(점검 60/100) → 반도체 FAB 스카우트 제안 없음")
    ctx.eval("state.inspectionsDone = 100;")
    check(ctx.eval("CAREER_OFFERS.filter(function(o){return o.id === 'scout_semicon_cso';})[0].cond(state)") is True,
          "CSO 요건 충족 → 반도체 FAB 스카우트 제안 도착(승진심사 없이 임원 취임) ")

    print("[15] 순찰 신뢰도 하향 · 대형재해 특보")
    ctx.eval("reset({day:5, certIdx:1, level:4, trust:0, money:0, stamina:100, upgrades:{detector:1,stamina:1}});")
    ctx.eval("succeedInspection(null, '테스트', 10000, 100, 100, 'x');")
    check(ctx.eval("state.trust") == 30, "순찰 성공 신뢰도 = round(100×0.24)+6 = 30", str(ctx.eval("state.trust")))
    src15 = pathlib.Path(path).read_text(encoding='utf-8')
    check('baseTrust * gearMult * 0.24) + 6' in src15, "순찰 신뢰도 계수 ×0.24 + 6 (약 -27%)")
    check('const bonusTrust = 17;' in src15, "대형재해 특보 신뢰도 +17")

    print("[16] 고액 투자 3종")
    ctx.eval("reset({day:11, certIdx:3, level:22, exp:0, maxExp:5000, trust:5000, money:20000000, maxStamina:150, stamina:120});")
    ctx.eval("openGearModal();")
    b = btn(ctx, 'investTraining()')
    check(bool(b) and b['disabled'] is False, "연수 버튼 활성(자금·체력 충족)")
    m0 = ctx.eval("state.money"); t0 = ctx.eval("state.trust"); s0 = ctx.eval("state.stamina")
    # [밸런스] 2026-12-13: 연수는 돈만 내면 끝나지 않는다 — 참가비 1,200,000원 + 기술사·실무 2문항 평가
    ctx.eval("investTraining();")
    check(ctx.eval("state.money") == m0 - 1200000 and ctx.eval("state.stamina") == s0 - 15,
          "연수 참가비 1,200,000원 · 체력 -15", "%s / %s" % (ctx.eval("state.money") - m0, ctx.eval("state.stamina") - s0))
    check("answerTraining(true)" in ctx.eval("stage()") and "answerTraining(false)" in ctx.eval("stage()"),
          "학회 발표 평가 1문항 화면(정답/오답 선택지)")
    check(ctx.eval("state.trust") == t0, "평가 전에는 신뢰도 보상 없음")
    ctx.eval("answerTraining(true);")
    check("answerTraining(true)" in ctx.eval("stage()"), "1문항 통과 → 2문항 화면")
    x0 = ctx.eval("state.exp")
    ctx.eval("answerTraining(false);")
    check(ctx.eval("state.trust") == t0 + 100 and ctx.eval("state.exp") == x0 + 235,
          "1문항 정답 + 1문항 오답 → 신뢰도 +100 · EXP +235 (190+45, 오답도 조금 오름)",
          "%s / %s" % (ctx.eval("state.trust") - t0, ctx.eval("state.exp") - x0))
    check(ctx.eval("state.trainingToday") == 1, "연수 1일 1회 기록")
    check('openGearModal()' in ctx.eval("stage()"), "결과 화면에서 '장비·투자'로 돌아가기")
    t1 = ctx.eval("state.trust")
    ctx.eval("investTraining();")
    check(ctx.eval("state.trust") == t1, "같은 날 두 번째 연수 차단")
    ctx.eval("nextDay();")
    check(ctx.eval("state.trainingToday") == 0, "nextDay() → 연수 한도 초기화")
    # 만점 코스: 2문항 모두 정답 → 신뢰도 +200 · EXP +250
    ctx.eval("state.money = 5000000; state.stamina = 120;")
    tb2 = ctx.eval("state.trust"); xb2 = ctx.eval("state.exp")
    ctx.eval("investTraining(); answerTraining(true); answerTraining(true);")
    check(ctx.eval("state.trust") == tb2 + 160 and ctx.eval("state.exp") == xb2 + 380,
          "2문항 만점 → 신뢰도 +160 · EXP +380 (문항당 190)",
          "%s / %s" % (ctx.eval("state.trust") - tb2, ctx.eval("state.exp") - xb2))
    # 모두 오답이어도 페널티 없이 아주 약간만 오른다
    ctx.eval("state.money = 5000000; state.stamina = 120; nextDay();")
    tx = ctx.eval("state.trust"); xx = ctx.eval("state.exp")
    ctx.eval("investTraining(); answerTraining(false); answerTraining(false);")
    check(ctx.eval("state.trust") == tx + 40 and ctx.eval("state.exp") == xx + 90,
          "2문항 모두 오답 → 신뢰도 +40 · EXP +90 (깎지 않고 소폭만)",
          "%s / %s" % (ctx.eval("state.trust") - tx, ctx.eval("state.exp") - xx))
    ctx.eval("state.stamina = 10; openGearModal();")
    b2 = btn(ctx, 'investTraining()')
    check(bool(b2) and b2['disabled'] is True, "체력 15 미만 → 연수 disabled")
    ctx.eval("state.stamina = 120; state.smartSystem = false; state.money = 20000000; investSmartSystem();")
    check(ctx.eval("state.smartSystem") is True and ctx.eval("state.money") == 13000000, "스마트 안전관제: 7,000,000원 · 도입 완료")
    check(ctx.eval("state.stamina") == 105, "스마트 안전관제 체력 -15(구축·시운전)", str(ctx.eval("state.stamina")))
    ctx.eval("state.stamina = 120; state.money = 20000000; investSmartSystem();")
    check(ctx.eval("state.stamina") == 120, "스마트 안전관제는 1회성(체력 재차감 없음)")
    ctx.eval("state.stamina = 120; state.money = 20000000;")
    ctx.eval("state.bigDonation = false; investBigDonation();")
    check(ctx.eval("state.stamina") == 110, "고액 출연 체력 -10(협약식)", str(ctx.eval("state.stamina")))
    mw = ctx.eval("getDailyWage()"); mc = ctx.eval("getDailyLivingCost()")
    before = ctx.eval("state.money")
    ctx.eval("nextDay();")
    check(ctx.eval("state.money") == before + mw - mc + 150000, "도입 후 매일 기술료 +150,000원", str(ctx.eval("state.money") - before))
    s2 = ctx.eval("state.smartSystem")
    ctx.eval("state.money = 20000000; investSmartSystem();")
    check(ctx.eval("state.money") == 20000000 and ctx.eval("state.smartSystem") == s2, "스마트 안전관제는 1회성(재결제 없음)")
    ctx.eval("state.bigDonation = false; state.money = 20000000; state.riskGauge = 50;")
    tb = ctx.eval("state.trust"); xb = ctx.eval("state.exp")
    ctx.eval("investBigDonation();")
    check(ctx.eval("state.money") == 17500000 and ctx.eval("state.riskGauge") == 35, "고액 출연: 2,500,000원 · 위험도 -15%")
    check(ctx.eval("state.trust") == tb + 300, "고액 출연 신뢰도 +300", str(ctx.eval("state.trust") - tb))
    check(ctx.eval("state.exp") == xb, "고액 출연 EXP 없음", str(ctx.eval("state.exp") - xb))
    check(ctx.eval("state.bigDonation") is True, "고액 출연 1회 기록")
    ctx.eval("state.money = 20000000; investBigDonation();")
    check(ctx.eval("state.money") == 20000000, "고액 출연은 1회성(재결제 없음)")

    print("[16-b] 소액 안전기금 기부(장비·투자 모달)")
    ctx.eval("reset({day:11, certIdx:3, level:22, exp:0, maxExp:5000, trust:5000, money:300000, maxStamina:150, stamina:120});")
    ctx.eval("openGearModal();")
    bd = btn(ctx, "claimSponsor('donate')")
    check(bool(bd) and bd['disabled'] is False, "기부 버튼이 '장비·투자' 모달 안에서 활성", str(bd))
    m1 = ctx.eval("state.money"); t1b = ctx.eval("state.trust"); x1 = ctx.eval("state.exp"); s1 = ctx.eval("state.stamina")
    ctx.eval("claimSponsor('donate');")
    check(ctx.eval("state.money") == m1 - 250000 and ctx.eval("state.trust") == t1b + 30,
          "소액 기부: 250,000원 · 신뢰도 +30", "%s / %s" % (ctx.eval("state.money") - m1, ctx.eval("state.trust") - t1b))
    check(ctx.eval("state.stamina") == s1 - 5, "소액 기부 체력 -5", str(ctx.eval("state.stamina") - s1))
    check(ctx.eval("state.exp") == x1, "소액 기부 EXP 없음", str(ctx.eval("state.exp") - x1))
    check('id="gear-modal"' in ctx.eval("stage()"), "기부 후에도 모달 유지")
    m2 = ctx.eval("state.money")
    ctx.eval("claimSponsor('donate');")
    check(ctx.eval("state.money") == m2, "소액 기부 하루 1회 제한")
    ctx.eval("state.money = 100000; openGearModal();")
    bd2 = btn(ctx, "claimSponsor('donate')")
    check(bool(bd2) and bd2['disabled'] is True, "자금 25만 원 미만 → 기부 disabled")
    ctx.eval("state.money = 300000; nextDay(); openGearModal();")
    bd3 = btn(ctx, "claimSponsor('donate')")
    check(bool(bd3) and bd3['disabled'] is False, "다음 날 기부 다시 가능")
    ctx.eval("state.stamina = 3; openGearModal();")
    bd4 = btn(ctx, "claimSponsor('donate')")
    check(bool(bd4) and bd4['disabled'] is True, "체력 5 미만 → 기부 disabled")
    ctx.eval("state.money = 9000000; state.stamina = 5; openGearModal();")
    bd5 = btn(ctx, "investBigDonation()")
    check(bool(bd5) and bd5['disabled'] is True, "체력 10 미만 → 고액 출연 disabled")
    bd6 = btn(ctx, "investSmartSystem()")
    check(bool(bd6) and bd6['disabled'] is True, "체력 15 미만 → 스마트 안전관제 disabled")

    print("[16-c] 레벨업 곡선(기본 150 · ×1.20+70) · 파견 EXP 상향")
    ctx.eval("reset({level:1, exp:0, maxExp:150});")
    check(ctx.eval("state.maxExp") == 150, "새 게임 Lv.1 필요 경험치 150", str(ctx.eval("state.maxExp")))
    ctx.eval("gainExp(150);")
    check(ctx.eval("state.level") == 2 and ctx.eval("state.maxExp") == 250, "Lv.2 필요 경험치 250 (150×1.20+70)", str(ctx.eval("state.maxExp")))
    for _ in range(3):
        ctx.eval("gainExp(state.maxExp);")
    check(ctx.eval("state.level") == 5 and ctx.eval("state.maxExp") == 687, "Lv.5 필요 경험치 687", str(ctx.eval("state.maxExp")))
    # 파견 성공 EXP: 80 + 자격×25 (이전 40 + 자격×10)
    ctx.eval("reset({day:5, certIdx:4, level:10, maxExp:99999, trust:9999, money:0, stamina:100, auditsToday:0}); startExternalAudit();")
    check('resolveAudit(true' in ctx.eval("stage()"), "파견 화면 진입")
    x0 = ctx.eval("state.exp")
    ctx.eval("resolveAudit(true, 100000, 15);")
    check(ctx.eval("state.exp") - x0 >= 180, "파견 성공 EXP 상향(기술사 기준 180)", str(ctx.eval("state.exp") - x0))

    print("[17] 구 저장본(투자 기록 없음) 호환")
    ctx.eval("reset({day:12, certIdx:1, level:6, trust:800, money:300000, stamina:100}); delete state.trainingToday; delete state.smartSystem; delete state.bigDonation;")
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: state}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    check(ctx.eval("restoreSave()") is True, "복구 성공")
    check(ctx.eval("state.trainingToday") == 0 and ctx.eval("state.smartSystem") is False and ctx.eval("state.bigDonation") is False,
          "투자 필드 없는 저장본 → 기본값 복구")
    # 구 저장본(곡선 세대 없음)은 복원 때 새 곡선으로 맞춘다
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: {day:5, level:5, exp:0, maxExp:475, certIdx:1, trust:100, money:100000}}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    check(ctx.eval("restoreSave()") is True and ctx.eval("state.maxExp") == 687 and ctx.eval("state.expCurve") == 2,
          "구 저장본(Lv.5) 복원 → 새 곡선 maxExp 687", str(ctx.eval("state.maxExp")))

    print("[18] 순찰 체력 -35 차감 시점 = 진입이 아니라 보기 선택")
    ctx.eval("_savePaused = false; reset({day:5, certIdx:1, level:4, trust:0, money:0, stamina:100, maxStamina:100});")
    ctx.eval("startInspection();")
    check(ctx.eval("state.stamina") == 100, "순찰 진입만으로는 체력이 깎이지 않는다", str(ctx.eval("state.stamina")))
    check("resolve" in (ctx.eval("stage()") or ""), "순찰 문제 화면(보기 버튼) 렌더")
    check(ctx.eval("savedStamina()") == 100, "답을 고르기 전 저장본에도 체력 100 (새로고침해도 미리 차감 없음)", str(ctx.eval("savedStamina()")))
    onc = ctx.eval("clickPatrolOption()")
    check(bool(onc), "보기 클릭 실행", str(onc)[:40])
    check(ctx.eval("state.stamina") == 65, "보기를 골라 답하면 체력 -35", str(ctx.eval("state.stamina")))
    check(ctx.eval("savedStamina()") == 65, "차감된 체력이 즉시 저장", str(ctx.eval("savedStamina()")))
    # 같은 순찰의 응답 콜백을 다시 호출해도 추가 차감은 없다(중복 차감 방지)
    ctx.eval(onc)  # 같은 보기를 한 번 더 누른 상황
    check(ctx.eval("state.stamina") == 65, "같은 순찰 응답 재호출 → 추가 차감 없음", str(ctx.eval("state.stamina")))
    # 순찰 화면을 답하지 않고 벗어난 뒤에는 다른 응답 함수를 눌러도 차감되지 않는다
    ctx.eval("reset({day:5, certIdx:1, level:4, trust:0, money:0, stamina:100, maxStamina:100}); startInspection(); renderIdleScreen(); scenarioClass3WaterBan(); window.resolveClass3(true);")
    check(ctx.eval("state.stamina") == 100, "답 없이 벗어난 순찰의 차감 예약은 지워진다", str(ctx.eval("state.stamina")))
    # 대형재해 특보도 보기 선택 시점에 차감
    ctx.eval("reset({day:5, certIdx:1, level:4, trust:0, money:0, stamina:100, maxStamina:100});")
    ctx.eval("var __mr = Math.random; Math.random = function(){ return 0.0; }; startInspection(); Math.random = __mr;")
    check('resolveMajor(' in (ctx.eval("stage()") or ""), "대형재해 특보 화면 렌더")
    check(ctx.eval("state.stamina") == 100, "특보 진입만으로는 무차감", str(ctx.eval("state.stamina")))
    ctx.eval("clickPatrolOption();")
    check(ctx.eval("state.stamina") == 65, "특보 보기 선택 → 체력 -35", str(ctx.eval("state.stamina")))
    # 체력 35 미만은 종전대로 진입 불가
    ctx.eval("reset({day:5, certIdx:1, level:4, trust:0, money:0, stamina:34, maxStamina:100}); startInspection();")
    check(ctx.eval("state.stamina") == 34 and 'resolve' not in (ctx.eval("stage()") or ""), "체력 34 → 순찰 진입 차단(차감 없음)")

    print("[19] 실무경력 요건 (실제 큐넷 응시자격 · 게임 2일 = 실무 1년)")
    ctx.eval("reset({day:5, certIdx:1, certAcquiredDays:{1:5}, level:8, trust:600, money:600000, stamina:100, "
             "dex:{a:1,b:1,c:1,d:1,e:1,f:1,g:1}});")
    check(ctx.eval("certCareerMet(1)") is True, "위험물기능사 — 응시 경력 제한 없음")
    ctx.eval("state.day = 6;")
    check(ctx.eval("certCareerMet(2)") is False, "산업기사 — 기능사 취득 후 0.5년(1일)은 미달")
    ctx.eval("state.day = 7;")
    check(ctx.eval("certCareerMet(2)") is True, "산업기사 — 기능사 취득 후 1년(2일) 경과 → 충족")
    ctx.eval("reset({day:19, certIdx:2, certAcquiredDays:{1:1, 2:10}, level:11, trust:2000, money:900000, stamina:100, "
             "dex:{a:1,b:1,c:1,d:1,e:1,f:1,g:1,h:1,i:1}});")
    check(ctx.eval("certCareerMet(3)") is True, "기능장 — 산업기사 취득 후 4.5년이면 충족(5년 미만·기능사 9년 경로)",
          ctx.eval("certCareerLabel(3)"))
    ctx.eval("state.day = 20;")
    check(ctx.eval("certCareerMet(3)") is True, "기능장 — 산업기사 후 5년(10일) 경과 → 충족")
    ctx.eval("reset({day:15, certIdx:2, certAcquiredDays:{1:1, 2:15}, level:11, trust:2000, money:900000, stamina:100, "
             "dex:{a:1,b:1,c:1,d:1,e:1,f:1,g:1,h:1,i:1}});")
    check(ctx.eval("certCareerMet(3)") is True and ctx.eval("certCareerYears(2)") == 0,
          "기능장 — 산업기사 후 경력은 0이지만 기능사 후 7년(14일) 경로로 충족")
    ctx.eval("reset({day:6, certIdx:3, certAcquiredDays:{1:1, 2:3, 3:6}, level:14, trust:3000, money:900000, stamina:100});")
    check(ctx.eval("certCareerMet(4)") is True, "기술사 — 기능장 취득자는 경력 제한 없이 바로 응시 가능(취득 당일)")
    check('경력 제한 없음' in ctx.eval("certCareerLabel(4)"), "기술사 UI 문구에 '경력 제한 없음'", ctx.eval("certCareerLabel(4)"))
    ctx.eval("state.certIdx = 2; state.certAcquiredDays = {1:1, 2:3};")
    check(ctx.eval("certCareerMet(4)") is False, "기술사 — 기능장 없이는 충족 아님(대체 경로 오판 방지)")

    print("[20] 실무경력 미달 시 응시 차단 · UI 표시")
    ctx.eval("reset({day:6, certIdx:1, certAcquiredDays:{1:5}, level:8, trust:600, money:600000, stamina:100, "
             "dex:{a:1,b:1,c:1,d:1,e:1,f:1,g:1}});")
    ctx.eval("openCareerModal();")
    modal = ctx.eval("stage()")
    check('실무경력' in modal and '경력미달' in modal, "모달에 실무경력 문구·'경력미달' 표시")
    check('현재 0.5년' in modal, "남은 경력 표기('현재 0.5년')", modal.split('실무경력')[1][:60])
    b = btn(ctx, 'startCertExam(2')
    check(bool(b) and b['disabled'] is True, "경력 미달 → 응시 버튼 disabled")
    m0 = ctx.eval("state.money"); s0 = ctx.eval("state.stamina"); e0 = ctx.eval("state.examToday")
    ctx.eval("startCertExam(2, 120000);")
    check(ctx.eval("state.money") == m0 and ctx.eval("state.stamina") == s0 and ctx.eval("state.examToday") == e0,
          "버튼 우회 직접 호출해도 차단(응시료·체력·응시 횟수 변화 없음)")
    loghtml = ctx.eval("document.getElementById('log-box').children.map(function(p){return p.innerHTML;}).join('|')")
    check('응시 자격 미달' in loghtml, "차단 로그 출력")
    ctx.eval("state.day = 7; openCareerModal();")
    b2 = btn(ctx, 'startCertExam(2')
    check(bool(b2) and b2['disabled'] is False, "경력 충족(2일) 후 같은 조건에서 응시 버튼 활성")

    print("[21] 자격 취득일 기록·저장·복구 및 구 저장본 호환")
    ctx.eval("reset({day:8, certIdx:1, certAcquiredDays:{1:5}, level:8, trust:600, money:600000, stamina:100, "
             "dex:{a:1,b:1,c:1,d:1,e:1,f:1,g:1}});")
    ctx.eval("startCertExam(2, 120000); for (var i = 0; i < 6; i++) answerExam(true);")
    check(ctx.eval("state.certIdx") == 2, "경력 충족 → 산업기사 최종 합격")
    check(ctx.eval("state.certAcquiredDays[2]") == 8, "합격일(D8)이 취득일로 기록", str(ctx.eval("state.certAcquiredDays[2]")))
    ctx.eval("state.day = 10; saveGame();")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    check(ctx.eval("restoreSave()") is True, "복구 성공")
    check(ctx.eval("state.certAcquiredDays[1]") == 5 and ctx.eval("state.certAcquiredDays[2]") == 8,
          "취득일도 저장·복구", ctx.eval("JSON.stringify(state.certAcquiredDays)"))
    check(ctx.eval("certCareerYears(2)") == 1, "복구 후 경력 계산(기능장 응시까지 5년 중 1년)", str(ctx.eval("certCareerYears(2)")))
    # 구 저장본(취득일 기록 없음): 지금 보유한 자격은 오늘 취득, 그 아래 자격은 요건 간격만큼 앞선 날로 채운다
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: {day:40, level:12, certIdx:3, "
             "trust:3000, money:500000, stamina:100, corpRankIdx:3}}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    check(ctx.eval("restoreSave()") is True, "구 저장본 복구 성공")
    check(ctx.eval("JSON.stringify(state.certAcquiredDays)") == '{\"1\":28,\"2\":30,\"3\":40}',
          "기능장(D40)·산업기사(D30)·기능사(D28)로 채움", ctx.eval("JSON.stringify(state.certAcquiredDays)"))
    check(ctx.eval("certCareerMet(4)") is True, "구 저장본 기능장 보유자 → 기술사 응시 경력 충족(경력 제한 없음)")
    ctx.eval("localStorage.setItem('hazmatMasterSaveV1', JSON.stringify({v:1, state: {day:18, level:9, certIdx:2, "
             "trust:800, money:500000, stamina:100, corpRankIdx:2}}));")
    ctx.eval("state = JSON.parse(INIT_STATE);")
    ctx.eval("restoreSave();")
    check(ctx.eval("state.certAcquiredDays[1]") == 16 and ctx.eval("state.certAcquiredDays[2]") == 18,
          "구 저장본 산업기사(D18) → 기능사는 1년 앞선 D16", ctx.eval("JSON.stringify(state.certAcquiredDays)"))
    check(ctx.eval("certCareerMet(3)") is False, "구 저장본 산업기사 → 기능장 경력은 취득일부터 새로 쌓임")

    print("\n[22] 2026-12-14 경험치 개편 — 직급 배율 · 안전진단 · 학회연수 · 자격 불합격")
    # (1) 직급 배율 1.15^직급 — 인턴 ×1.00 · 과장(3) ×1.52 · 상무·CSO(6) ×2.31
    ctx.eval("reset({day:10, level:1, exp:0, maxExp:100000, corpRankIdx:0});")
    check(ctx.eval("gainExp(100)") == 100, "인턴(0) gainExp(100) → 100 (×1.00)")
    check(abs(ctx.eval("rankExpMult()") - 1.0) < 1e-9, "인턴 배율 ×1.00", str(ctx.eval("rankExpMult()")))
    ctx.eval("state.corpRankIdx = 3;")
    check(ctx.eval("gainExp(100)") == 152 and abs(ctx.eval("rankExpMult()") - 1.520875) < 1e-6,
          "과장(3) gainExp(100) → 152 (×1.52)")
    ctx.eval("state.corpRankIdx = 6;")
    check(ctx.eval("gainExp(100)") == 231, "상무·CSO(6) gainExp(100) → 231 (×2.31)")
    # (2) 안전진단 프로젝트 EXP — 1단계 +28 · 2단계 정밀 +52 (인턴 기준, 직급 배율 적용)
    ctx.eval("reset({day:10, certIdx:1, level:2, exp:0, maxExp:100000, corpRankIdx:0, money:2000000, stamina:100, maxStamina:100, riskGauge:90});")
    ctx.eval("openGearModal();")
    gm = ctx.eval("stage()")
    check('EXP +28' in gm and 'EXP +52' in gm, "장비·투자 모달에 EXP +28 / +52 표기")
    x1s = ctx.eval("state.exp")
    ctx.eval("doSafetyAction('purging');")
    check(ctx.eval("state.exp") == x1s + 28, "불활성화 정비 EXP +28", str(ctx.eval("state.exp") - x1s))
    ctx.eval("nextDay(); state.money = 2000000; state.stamina = 100; state.riskGauge = 90;")
    x2s = ctx.eval("state.exp")
    ctx.eval("doSafetyAction('foam');")
    check(ctx.eval("state.exp") == x2s + 52, "소화설비 교체(2단계 정밀) EXP +52", str(ctx.eval("state.exp") - x2s))
    ctx.eval("state.corpRankIdx = 3; nextDay(); state.money = 2000000; state.stamina = 100; state.riskGauge = 90;")
    x3s = ctx.eval("state.exp")
    ctx.eval("doSafetyAction('purging');")
    check(ctx.eval("state.exp") == x3s + 43, "과장 ×1.52 → 안전진단 +28이 +43으로", str(ctx.eval("state.exp") - x3s))
    # (3) 학회·연수 모달 문구가 새 수치(문항당 190 · 오답 45)와 동기화
    ctx.eval("reset({day:11, certIdx:3, level:22, exp:0, maxExp:90000, trust:5000, money:20000000, maxStamina:150, stamina:120, corpRankIdx:0}); openGearModal();")
    tm = ctx.eval("stage()")
    check('EXP +380' in tm and 'EXP +45' in tm, "연수 모달 문구: 만점 EXP +380 · 오답 EXP +45")
    # (4) 자격시험 불합격 EXP — 맞힌 문항에 비례, 합격(200×자격)보다 확실히 적고 0은 아님
    ctx.eval("reset({day:10, certIdx:0, level:1, exp:0, maxExp:90000, corpRankIdx:0, money:500000, stamina:120, maxStamina:120});")
    xf = ctx.eval("state.exp")
    ctx.eval("startCertExam(1, 50000); answerExam(true); answerExam(true); answerExam(true); answerExam(true); answerExam(false); answerExam(false);")
    check(ctx.eval("state.certIdx") == 0 and ctx.eval("state.exp") == xf + 88,
          "불합격 4/6 → EXP +88 (합격 200의 44%)", "%s / %s" % (ctx.eval("state.certIdx"), ctx.eval("state.exp") - xf))
    check('EXP +88' in ctx.eval("stage()"), "불합격 결과 화면에 획득 EXP 표시")
    ctx.eval("nextDay(); state.stamina = 120; state.money = 500000;")
    xe = ctx.eval("state.exp")
    ctx.eval("startCertExam(1, 50000); answerExam(false); answerExam(false); answerExam(false);")
    check(ctx.eval("state.exp") == xe + 40, "1차 필기 탈락(0/3) → EXP +40 (0은 아님)", str(ctx.eval("state.exp") - xe))
    ctx.eval("nextDay(); state.stamina = 120; state.money = 500000;")
    xp = ctx.eval("state.exp")
    ctx.eval("startCertExam(1, 50000); for (var i = 0; i < 6; i++) answerExam(true);")
    check(ctx.eval("state.certIdx") == 1 and ctx.eval("state.exp") == xp + 200,
          "합격 → EXP +200 (불합격 88과 뚜렷한 차등)", str(ctx.eval("state.exp") - xp))
    # (5) 직급 배율이 합격 보상에도 적용 — 같은 합격이 직급이 높으면 더 크다
    ctx.eval("reset({day:10, certIdx:0, level:1, exp:0, maxExp:90000, corpRankIdx:3, money:500000, stamina:120, maxStamina:120});")
    xq = ctx.eval("state.exp")
    ctx.eval("startCertExam(1, 50000); for (var i = 0; i < 6; i++) answerExam(true);")
    check(ctx.eval("state.exp") == xq + 304, "과장(×1.52) 합격 → EXP +304", str(ctx.eval("state.exp") - xq))

    print("\n결과: %d 통과 / %d 실패" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

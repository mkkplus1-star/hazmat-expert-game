#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""노화 · 총괄수석 임명제안 · 승진/자격 밸런스 단위 검증 (QuickJS).

    python3 test_aging_chief.py [index.html]

확인 항목
 1. 만 40세부터 2일(1년)마다 최대 체력 -3, 하한 90, 로그·대기실 안내 표시
 2. 이전 저장본(agedYears 없음) 복구 시 저장 시점 나이까지 노화 따라잡기(중복 감소 없음)
 3. 총괄수석(임명직): 요건 충족 → 대기실에 '임명 제안'만 뜸(직접 도전 버튼 없음)
 4. 체력 70 미만이면 제안 대신 대기 안내, 체력 회복 후 제안 도착
 5. 보류하면 다음 날 다시 제안, 수락하면 인사청문회 4단계 → 엔딩
 6. 사내 진급에 신뢰도 조건 없음(자격·레벨·점검 횟수만), 승진심사는 3/3 만점 통과
 7. 자격시험 신뢰도 요구: 200 / 650 / 1,400 / 2,600
"""
import pathlib
import re
import sys

import quickjs
from sim_q90 import STUB, extract_game

ok = 0
fail = 0


def check(cond, label, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print("  ✓ %s%s" % (label, (' — ' + extra) if extra else ''))
    else:
        fail += 1
        print("  ✗ %s%s" % (label, (' — ' + extra) if extra else ''))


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

    print("[3] 총괄수석 = 임명직 (직접 도전 버튼 없음)")
    ctx.eval("reset({day:31, certIdx:4, level:16, trust:16000, maxStamina:150, stamina:150});")  # 만 37세
    ctx.eval("openCareerModal();")
    modal = ctx.eval("stage()")
    check('도전 ➔' not in modal and 'startSafetyChiefCampaign' not in modal, "자격·공직 모달에 직접 도전 버튼 없음")
    check('임명직' in modal and '임명 제안' in modal, "모달에는 임명직 안내만")
    check(ctx.eval("chiefEligible()") is True, "요건 충족 판정 true")

    print("[4] 대기실 임명 제안 / 체력 부족 시 대기")
    ctx.eval("reset({day:31, certIdx:4, level:16, trust:16000, maxStamina:150, stamina:40});")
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
    check('국가안전대진단 총괄수석' in txt and 'answerChief' in txt, "수락 → 인사청문회 1단계 화면")
    check(ctx.eval("state.stamina") == 80, "임명 검증 체력 -70", str(ctx.eval("state.stamina")))
    for _ in range(4):
        ctx.eval("clickBestChief();")
    check(ctx.eval("state.gameEnded") is True, "4단계 통과 → 엔딩 확정")
    end = ctx.eval("stage()")
    check('TRUE ENDING' in end or 'LEGEND' in end, "총괄수석 엔딩 표시")

    print("[6] 사내 진급 조건 / 3문항 만점 통과")
    ctx.eval("reset({day:5, certIdx:1, level:2, trust:0, inspectionsDone:3, stamina:100});")
    ctx.eval("openCareerModal();")
    modal = ctx.eval("stage()")
    check('startCorpPromotion(1)' in modal and 'disabled' not in modal.split('startCorpPromotion(1)')[0][-80:], "자격·레벨·점검만 충족하면 신뢰도 0에서도 승진 도전 가능")
    check('신뢰도' not in modal.split('사내 인사승진 심사')[1].split('</button>')[0], "승진 조건 UI에 신뢰도 표시 없음")
    ctx.eval("startCorpPromotion(1);")
    for _ in range(3):
        ctx.eval("clickBestOk();")
    check(ctx.eval("state.corpRankIdx") == 1, "3문항 만점 → 승진 성공", str(ctx.eval("state.corpRankIdx")))

    print("[7] 자격시험 신뢰도 요구")
    src = pathlib.Path(path).read_text(encoding='utf-8')
    m = re.search(r'const certReqs = \[(.*?)\];', src, re.S)
    trusts = re.findall(r'trust: (\d+)', m.group(1))
    check(trusts == ['200', '650', '1400', '2600'], "기능사 200 · 산업기사 650 · 기능장 1,400 · 기술사 2,600", str(trusts))

    print("\n결과: %d 통과 / %d 실패" % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""문제 풀 전수 정적 검증 (QuickJS).

    python3 validate_pools.py [index.html]

확인 항목
 1. 현장 순찰 시나리오: 풀에 등록된 함수 전부를 실제로 호출해 화면을 그려 보고,
    정답 1개·오답 2개, 보기 문구 중복 없음, 성공/실패 보상에 쓰는 물질 ID가 도감에 존재
 2. 지정수량 문제: 필수 키, 보기 3개(정답 1), 괄호 안 배수식의 합과 표기 배수 일치
 3. 표지·게시판 케이스: 정답 1개·오답 2개, 문구 중복 없음
 4. 국가기술자격 1~4급 필기·실기: 보기 3개·정답 1개, 등급/단계별 문항 중복 없음
 5. 사내 승진 1~6단계: 보기 3개·정답 1개, 단계별 문항 중복 없음
 6. 중대산업재해 특보: 보기 3개·정답 1개
 7. 전체 문항 질문 문구 중복(정규화 후 완전 일치·유사도 0.92 이상) 없음
 8. 밸런스 불변 가드: 승진 심사 문항 수 3, 자격시험 1일 1회, 노화 상수, 행정안전부 장관 요건
"""
import json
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


def norm(s):
    """질문 문구 비교용 정규화: 말머리 배지·공백·문장부호 제거."""
    s = re.sub(r'\[[^\]]*\]', '', s)
    s = re.sub(r'[\s·,.\'"“”‘’()~\-—/]+', '', s)
    return s


def similar(a, b):
    from difflib import SequenceMatcher
    return SequenceMatcher(None, a, b).ratio()


SQRT = quickjs.Context()
SQRT.eval(STUB)
SQRT.eval(extract_game(sys.argv[1] if len(sys.argv) > 1 else 'index.html'))


def js(expr):
    return json.loads(SQRT.eval("JSON.stringify(%s)" % expr))


BEFORE = {  # 2026-12-12 확대 전 기준
    '순찰 시나리오(고유)': 15,
    '대형재해 특보': 6,
    '지정수량 문제': 16,
    '표지·게시판 케이스': 2,
    '자격시험 문항(1~4급)': 48,
    '사내 승진 문항': 18,
}


def opt_check(item, label, pool_dups, min_opts=3):
    q = item.get('q', '')
    opts = item.get('opts', [])
    if not isinstance(q, str) or len(q.strip()) < 15:
        check(False, label + ' 질문 문구', repr(q)[:60])
        return
    if len(opts) < min_opts:
        check(False, label + ' 보기 개수', '%d개' % len(opts))
        return
    trues = [o for o in opts if o.get('ok') is True]
    texts = [o.get('text', '').strip() for o in opts]
    problems = []
    if len(trues) != 1:
        problems.append('정답 %d개' % len(trues))
    if len(set(texts)) != len(texts):
        problems.append('보기 문구 중복')
    if any(len(t) < 8 for t in texts):
        problems.append('보기 문구 과소')
    if problems:
        check(False, label, ', '.join(problems) + ' · ' + q[:40])
    n = norm(q)
    pool_dups.setdefault(n, []).append(label)


# ---------------------------------------------------------------- 1. 현장 순찰
print("\n[1] 현장 순찰 시나리오")
names = js("SCENARIO_POOL.map(f => f.name)")
check(len(names) >= 30, '시나리오 풀 등록 수 ≥ 30', '%d개 항목 (기존 16)' % len(names))
SQRT.eval("function resetScenarioState(){ state.usedCalcIdx = []; state.usedAccidentIdx = []; }")
seen_names = set()
scenario_ok = True
for name in names:
    seen_names.add(name)
    try:
        SQRT.eval("resetScenarioState()")
        SQRT.eval("%s()" % name)
        html = SQRT.eval("document.getElementById('game-stage').innerHTML")
        handlers = re.findall(r'onclick="([a-zA-Z0-9_]+)\((true|false)', html)
        labels = re.findall(r'class="btn-game[^"]*">([^<]+)</button>', html)
        trues = sum(1 for _, v in handlers if v == 'true')
        falses = sum(1 for _, v in handlers if v == 'false')
        if trues != 1 or falses < 2:
            check(False, '%s 정답/오답 구성' % name, '정답 %d · 오답 %d' % (trues, falses))
            scenario_ok = False
        if len(set(labels)) != len(labels) or len(labels) < 3:
            check(False, '%s 보기 문구' % name, '%d개' % len(labels))
            scenario_ok = False
        for h in set(h for h, _ in handlers):
            if not SQRT.eval("typeof window.%s === 'function'" % h):
                check(False, '%s 처리함수 %s 미정의' % (name, h))
                scenario_ok = False
        if len(html) > 9000:
            check(False, '%s 렌더 길이' % name, '%d자' % len(html))
            scenario_ok = False
    except Exception as e:  # noqa: BLE001
        check(False, '%s 실행' % name, str(e)[:80])
        scenario_ok = False
check(scenario_ok, '모든 시나리오 렌더·정답 1개·보기 중복 없음', '%d종' % len(seen_names))

ids = js("HAZMAT_MASTER.map(h => h.id)")
check(len(ids) == 40, '도감 물질 40종(제1~6류) 유지', '%d종' % len(ids))
check(len(set(ids)) == len(ids), '도감 물질 ID 중복 없음')
classes = js("HAZMAT_MASTER.map(h => h.cls)")
check(all(c in ('제1류','제2류','제3류','제4류','제5류','제6류') for c in classes),
      '도감 유별 표기 정상', ' '.join(sorted(set(classes))))
hz = js("HAZMAT_MASTER")
check(not [h['id'] for h in hz if not (h.get('name') and h.get('qty') and h.get('prop') and h.get('fire'))],
      '도감 항목 필수 필드(명칭·지정수량·성상·소화)')
src_ids = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').read_text(encoding='utf-8')
unreachable = [h['id'] for h in hz if src_ids.count("'%s'" % h['id']) + src_ids.count('"%s"' % h['id']) < 2]
check(not unreachable, '모든 도감 물질이 순찰·지정수량·표본 판독으로 수집 가능', '미수집 경로 %d종' % len(unreachable))

acc = js("MAJOR_ACCIDENT_EVENTS")
acc_bad = [e['badge'] for e in acc if sum(1 for o in e['opts'] if o['ok']) != 1 or len(e['opts']) != 3]
check(len(acc) >= 10, '대형재해 교훈 특보 ≥ 10종', '%d종' % len(acc))
check(not acc_bad, '특보 정답 1개·보기 3개', '불량 %d건' % len(acc_bad))

# ---------------------------------------------------------------- 2. 지정수량 문제
print("\n[2] 지정수량 계산 문제")
dq = js("DESIGNATED_QTY_PROBLEMS")
check(len(dq) >= 32, '문항 수 ≥ 32', '%d문항 (기존 16)' % len(dq))
dq_bad = []
dq_math = []
for p in dq:
    if not all(isinstance(p.get(k), str) and p[k].strip() for k in ('q', 'ans', 'note')):
        dq_bad.append('필수 키 누락: ' + p.get('q', '')[:30])
        continue
    if p['hazId'] not in ids:
        dq_bad.append('도감 ID 오류: ' + p['hazId'])
    opts = [p['ans']] + p['traps']
    if len(p['traps']) < 2 or len(set(opts)) != len(opts):
        dq_bad.append('보기 중복/부족: ' + p['q'][:30])
    if p['ans'] in p['traps']:
        dq_bad.append('정답이 오답과 동일: ' + p['q'][:30])
    # 괄호 안 배수식 검증(문자열 파싱): "N배 (... a/b + c/d ... = N배 ...)"
    ans = p['ans']
    if '배 (' not in ans or '=' not in ans:
        dq_math.append('배수식 미검출: ' + p['q'][:28])
        continue
    head = float(ans.split('배 (')[0].strip().rstrip('배'))
    inside = ans.split('배 (', 1)[1]
    expr_part, tail = inside.split('=', 1)
    stated_sum = float(tail.strip().split('배')[0].strip())
    pairs = re.findall('[0-9][0-9,]*/[0-9][0-9,]*', expr_part)
    if not pairs:
        dq_math.append('배수식 미검출: ' + p['q'][:28])
        continue
    total = 0.0
    for pair in pairs:
        a, b = pair.split('/')
        total += int(a.replace(',', '')) / int(b.replace(',', ''))
    if abs(total - stated_sum) > 0.001 or abs(total - head) > 0.001:
        dq_math.append('%s → 계산 %.2f · 표기 %s/%s' % (p['q'][:24], total, head, stated_sum))
check(not dq_math, '배수 계산식과 표기 배수 일치', '불량 %d건' % len(dq_math))
for bad in dq_bad[:3] + dq_math[:3]:
    print('      · ' + bad)

# ---------------------------------------------------------------- 3. 표지 케이스
print("\n[3] 표지·게시판 판독 케이스")
cases = js("PLACARD_CASES")
check(len(cases) >= 10, '케이스 수 ≥ 10', '%d건 (기존 2)' % len(cases))
case_bad = []
for c in cases:
    opts = [c['ans']] + c['traps']
    if not c['q'].strip() or len(c['traps']) < 2 or len(set(opts)) != len(opts) or not c['note'].strip():
        case_bad.append(c['q'][:30])
check(not case_bad, '질문·정답·오답·해설 구성', '불량 %d건' % len(case_bad))

# ---------------------------------------------------------------- 4. 자격시험
print("\n[4] 국가기술자격 1~4급 필기·실기")
exam = js("EXAM_BANKS")
total_exam = 0
exam_bad = []
for g in ('1', '2', '3', '4'):
    for stage in ('written', 'practical'):
        items = exam[g][stage]
        total_exam += len(items)
        if len(items) < 12:
            exam_bad.append('등급 %s %s %d문항' % (g, stage, len(items)))
        qs = [norm(i['q']) for i in items]
        if len(set(qs)) != len(qs):
            exam_bad.append('등급 %s %s 문항 중복' % (g, stage))
check(not exam_bad, '등급별 필기·실기 ≥ 12문항 · 중복 없음', '불량 %d건' % len(exam_bad))
check(total_exam >= 96, '자격시험 총 문항 ≥ 96', '%d문항 (기존 48)' % total_exam)

# ---------------------------------------------------------------- 5. 사내 승진
print("\n[5] 사내 인사승진 1~6단계")
corp = js("CORP_PROMOTION_SCENARIOS")
total_corp = 0
corp_bad = []
for g in ('1', '2', '3', '4', '5', '6'):
    items = corp[g]
    total_corp += len(items)
    if len(items) < 6:
        corp_bad.append('단계 %s %d문항' % (g, len(items)))
    qs = [norm(i['q']) for i in items]
    if len(set(qs)) != len(qs):
        corp_bad.append('단계 %s 문항 중복' % g)
check(not corp_bad, '단계별 ≥ 6문항 · 중복 없음', '불량 %d건' % len(corp_bad))
check(total_corp >= 36, '승진 총 문항 ≥ 36', '%d문항 (기존 18)' % total_corp)

# ---------------------------------------------------------------- 6. 전체 보기 구성
print("\n[6] 전체 문항 정답 1개·보기 3개·문구 중복 없음")
all_bad = []
qsim = {}
for g in ('1', '2', '3', '4'):
    for stage in ('written', 'practical'):
        for it in exam[g][stage]:
            trues = sum(1 for o in it['opts'] if o['ok'] is True)
            texts = [o['text'] for o in it['opts']]
            if trues != 1 or len(it['opts']) != 3 or len(set(texts)) != 3:
                all_bad.append('시험 %s/%s: %s' % (g, stage, it['q'][:30]))
for g in ('1', '2', '3', '4', '5', '6'):
    for it in corp[g]:
        trues = sum(1 for o in it['opts'] if o['ok'] is True)
        texts = [o['text'] for o in it['opts']]
        if trues != 1 or len(it['opts']) != 3 or len(set(texts)) != 3:
            all_bad.append('승진 %s: %s' % (g, it['q'][:30]))
check(not all_bad, '시험·승진 보기 구성', '불량 %d건' % len(all_bad))
for b in all_bad[:3]:
    print('      · ' + b)

# ---------------------------------------------------------------- 7. 질문 중복
print("\n[7] 전체 질문 문구 중복")
all_q = []
for g in ('1', '2', '3', '4'):
    for stage in ('written', 'practical'):
        all_q += [i['q'] for i in exam[g][stage]]
for g in ('1', '2', '3', '4', '5', '6'):
    all_q += [i['q'] for i in corp[g]]
all_q += [p['q'] for p in dq]
all_q += [c['q'] for c in cases]
exact = len(all_q) - len(set(norm(q) for q in all_q))
check(exact == 0, '정규화 완전 일치 중복 없음', '중복 %d건 · 총 %d문항' % (exact, len(all_q)))
near = []
norms = [norm(q) for q in all_q]
for i in range(len(norms)):
    for j in range(i + 1, len(norms)):
        if abs(len(norms[i]) - len(norms[j])) > 25:
            continue
        if similar(norms[i], norms[j]) >= 0.92:
            near.append((all_q[i][:34], all_q[j][:34]))
check(not near, '유사도 0.92 이상 근접 중복 없음', '의심 %d쌍' % len(near))
for a, b in near[:3]:
    print('      · ' + a + '  /  ' + b)

# ---------------------------------------------------------------- 8. 밸런스 가드
print("\n[8] 밸런스 불변 가드")
src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').read_text(encoding='utf-8')
check('shuffleArray(CORP_PROMOTION_SCENARIOS[targetRankIdx]).slice(0, 3)' in src,
      '승진 심사는 풀에서 3문항만 추출(문항 수·만점 기준 유지)')
check('if (state.examToday >= 1)' in src, '자격시험 하루 1회 제한 유지')
check('if (state.auditsToday >= 1)' in src and 'state.auditsToday = (state.auditsToday || 0) + 1' in src,
      '타 사업장 파견 하루 1회 제한 유지')
check('state.auditsToday = 0;' in src, '파견 횟수 nextDay() 초기화 유지')
check('state.certIdx >= 4 && state.level >= 16' in src, '원장 출마 조건(화공안전기술사 · Lv.16) 유지')
check('const AGING_PER_YEAR = 3;' in src, '노화 상수(연 -3) 유지')
check('16500 + (state.agencyLastFailed ? 1000 : 0)' in src, '행정안전부 장관 요건 신뢰도 16,500 유지(실패 중 17,500)')
check('reqCert: 4, reqLv: 15, reqInsp: 100, reqDex: 28, reqTrust: 10000' in src, '상무·CSO 진급 요건 Lv.15 · 점검 100 · 도감 28종 · 신뢰도 10,000 유지')
check('reqCert: 1, reqLv: 7, reqInsp: 10, reqDex: 7, reqTrust: 500' in src
      and 'reqCert: 2, reqLv: 10, reqInsp: 16, reqDex: 11, reqTrust: 2300' in src
      and 'reqCert: 2, reqLv: 13, reqInsp: 24, reqDex: 15, reqTrust: 4000' in src
      and 'reqCert: 3, reqLv: 14, reqInsp: 40, reqDex: 20, reqTrust: 5800' in src,
      '사내 직급 요건(대리 Lv.7／과장 Lv.10／차장 Lv.13／부장 Lv.14 + 도감·신뢰도) 유지')
check("title: '정규직 사원 (안전환경팀)', bonusWage: 15000, reqCert: 0" in src,
      '사원은 자격증 없이 승진(reqCert 0) 유지')
check('return 14800 + state.agencyTerms * 1500' in src, '원장 신뢰도 요건(14,800 + 연임 1,500) 유지')
check('agencyRequiredTrust()' in src and src.count('agencyRequiredTrust()') >= 3, '원장 신뢰도 요건은 agencyRequiredTrust() 한 곳에서 쓰임(모달·가드 동기화)')
check('function corpRankMet(idx)' in src and 'corpRankMet(nextCorpIdx)' in src and 'corpRankMet(targetRankIdx)' in src, '사내 진급 판정은 corpRankMet() 한 곳(모달·가드 동기화)')
# [자격] 자격시험은 실무경력만 본다 — 레벨·신뢰도·도감 요건 잔재 없음
cert_block = re.search(r'const certReqs = \[(.*?)\];', src, re.S).group(1)
check(not re.search(r'(lv|trust|dex):', cert_block), '자격시험 요건에 레벨·신뢰도·도감 조건 없음')
check('careerMet && state.money >= req.fee' in src, '자격시험 응시 판정 = 실무경력 + 응시료 + 체력')
check('certCareerMet(targetCertIdx)' in src, 'startCertExam() 도 실무경력만 검사')
check('baseTrust * gearMult * 0.24) + 6' in src, '순찰 신뢰도 ×0.24 + 6 하향 유지')
check('const bonusTrust = 17;' in src, '대형재해 특보 신뢰도 +17 유지')
check("s.trust >= 300 &&" in src and "s.trust >= 10500," in src, '중간 이벤트 6종 신뢰도 기준(300~10,500) 유지')
check(src.count('corpRankMet(s.corpRankIdx + 1)') == 3,
      '직급 1단계 상승 스카우트 3종은 사내 승진 요건을 갖춘 사람에게만(직급 건너뛰기 차단)')
check('function investTraining()' in src and 'function investSmartSystem()' in src and 'function investBigDonation()' in src,
      '고액 투자 3종(연수·스마트 안전관제·고액 출연) 유지')
check('const SMART_ROYALTY = 150000;' in src and 'state.smartSystem ? SMART_ROYALTY : 0' in src,
      '스마트 안전관제 매일 기술료 150,000원 유지')
check('state.gameEnded || state.trainingToday >= 1' in src and 'state.trainingToday = 0;' in src,
      '연수 하루 1회 제한·nextDay 초기화 유지')
check('const TRAINING_COST = 1200000;' in src and 'answerTraining(${o.ok})' in src,
      '연수 = 1,200,000원 · 2문항 평가(만점 +200·+250) 유지')
check('state.stamina < 10' in src and 'state.stamina < 15' in src and 'state.stamina < 5' in src
      and src.count('state.stamina -=') >= 4,
      '장비·투자 4종(연수·스마트 안전관제·고액 출연·기부) 체력 소모 유지')
check('state.money < 250000 || state.stamina < 5' in src and 'gainExp(20)' not in src,
      '안전기금 기부 25만 원 · 체력 -5 · EXP 없음 유지')
check('adsenseClient' in src and 'h5Rewarded' in src, '광고 자리 설정 유지')
check("'./sw.js'" in src, 'PWA 서비스워커 등록 유지')

# ---------------------------------------------------------------- 9. 보기 길이 균형
print("\n[9] 정답이 가장 긴 보기인 비율 (무작위 기준 33.3%)")
import unicodedata
from analyze_length_bias import vis_len, rows_from_opts


def bias_rows():
    out = []
    for name in dict.fromkeys(names):
        try:
            SQRT.eval("resetScenarioState()")
            SQRT.eval("%s()" % name)
            html = SQRT.eval("document.getElementById('game-stage').innerHTML")
            raw = re.findall(r'<button onclick="[a-zA-Z0-9_]+\((true|false)[^"]*"[^>]*>(.*?)</button>', html, re.S)
            opts = [{'text': re.sub(r'<[^>]+>', '', t).strip(), 'ok': f == 'true'} for f, t in raw]
            r = rows_from_opts('순찰 시나리오', name, opts)
            if r:
                out.append(r)
        except Exception:
            pass
    for e in acc:
        r = rows_from_opts('대형재해 특보', e.get('badge', ''), e['opts'])
        if r:
            out.append(r)
    for p in dq:
        r = rows_from_opts('지정수량', p['q'], [{'text': p['ans'], 'ok': True}] + [{'text': t, 'ok': False} for t in p['traps']])
        if r:
            out.append(r)
    for c in cases:
        r = rows_from_opts('표지·게시판', c['q'], [{'text': c['ans'], 'ok': True}] + [{'text': t, 'ok': False} for t in c['traps']])
        if r:
            out.append(r)
    for g in ('1', '2', '3', '4'):
        for stage in ('written', 'practical'):
            for it in exam[g][stage]:
                r = rows_from_opts('자격시험', it['q'], it['opts'])
                if r:
                    out.append(r)
    for g in ('1', '2', '3', '4', '5', '6'):
        for it in corp[g]:
            r = rows_from_opts('사내승진', it['q'], it['opts'])
            if r:
                out.append(r)
    return out


bias = bias_rows()
bias_bad = []
for pool_name in ('순찰 시나리오', '대형재해 특보', '지정수량', '표지·게시판', '자격시험', '사내승진'):
    sub = [r for r in bias if r['pool'] == pool_name]
    n_long = sum(1 for r in sub if r['strict_longest'])
    allowed = (len(sub) + 2) // 3  # 무작위 기준(1/3) 이하
    check(n_long <= allowed, '%s 보기 길이 균형' % pool_name,
          '%d/%d (%.1f%%) · 허용 %d' % (n_long, len(sub), 100.0 * n_long / max(1, len(sub)), allowed))
    if n_long > allowed:
        bias_bad.append(pool_name)
total_long = sum(1 for r in bias if r['strict_longest'])
check(total_long <= len(bias) // 10, '전체 정답 최장 비율 ≤ 10%',
      '%d/%d (%.1f%%)' % (total_long, len(bias), 100.0 * total_long / max(1, len(bias))))
gap_bad = []
for pool_name in ('순찰 시나리오', '지정수량', '자격시험', '사내승진'):
    sub = [r for r in bias if r['pool'] == pool_name]
    if not sub:
        continue
    diff = sum(r['ans_len'] - (sum(r['lens']) - r['ans_len']) / 2.0 for r in sub) / len(sub)
    gap_bad.append((pool_name, diff))
check(all(abs(d) <= 4.0 for _, d in gap_bad), '정답-오답 평균 길이 차 4자 이내',
      ' · '.join('%s %+.1f' % (k, v) for k, v in gap_bad))

# ---------------------------------------------------------------- 결과 표
print("\n[문항 수 요약]")
after = {
    '순찰 시나리오(고유)': len(seen_names),
    '대형재해 특보': len(acc),
    '지정수량 문제': len(dq),
    '표지·게시판 케이스': len(cases),
    '자격시험 문항(1~4급)': total_exam,
    '사내 승진 문항': total_corp,
}
for k, v in after.items():
    print('  %-22s %3d → %3d  (%.2f배)' % (k, BEFORE[k], v, v / BEFORE[k]))
print('  %-22s %3d → %3d' % ('합계', sum(BEFORE.values()), sum(after.values())))

print("\n결과: %d개 통과 · %d개 실패" % (ok, fail))
sys.exit(1 if fail else 0)

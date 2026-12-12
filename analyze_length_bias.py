#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정답 보기 길이 편향 전수 분석 (QuickJS).

    python3 analyze_length_bias.py [index.html] [--verbose] [--json]

모든 문항 풀(현장순찰 시나리오·대형재해 특보·지정수량·표지·자격시험·사내승진·파견/감리)의
보기 글자 수를 재서 "가장 긴 보기가 정답"인 비율을 낸다. 3개 보기 무작위 기준 33.3%.
이모지·공백은 화면 폭을 차지하지 않으므로 기본 지표에서 제외한다(--raw 로 원문자 수).
"""
import json
import sys
import unicodedata

import quickjs
from sim_q90 import STUB, extract_game


def vis_len(s):
    """화면에 보이는 글자 수: 이모지·변형선택자·공백·문장부호 제외."""
    out = 0
    for ch in s:
        if ch.isspace():
            continue
        o = ord(ch)
        if o >= 0x1F000:            # 이모지 블록
            continue
        if o in (0xFE0F, 0x200D):    # variation selector / ZWJ
            continue
        cat = unicodedata.category(ch)
        if cat in ('So', 'Cf', 'Sk'):
            continue
        out += 1
    return out


def rows_from_opts(label, q, opts):
    texts = [o.get('text', '') for o in opts]
    oks = [o.get('ok') is True for o in opts]
    if sum(oks) != 1:
        return None  # 구성 불량은 validate_pools 담당
    i = oks.index(True)
    return {
        'pool': label,
        'q': q,
        'ans': texts[i],
        'opts': texts,
        'lens': [vis_len(t) for t in texts],
        'ans_len': vis_len(texts[i]),
        'max_len': max(vis_len(t) for t in texts),
        'min_len': min(vis_len(t) for t in texts),
        'strict_longest': vis_len(texts[i]) == max(vis_len(t) for t in texts) and
                          sum(1 for t in texts if vis_len(t) == vis_len(texts[i])) == 1,
        'tied_longest': vis_len(texts[i]) == max(vis_len(t) for t in texts),
        'shortest': vis_len(texts[i]) == min(vis_len(t) for t in texts),
    }


def main():
    path = 'index.html'
    verbose = '--verbose' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if args:
        path = args[0]

    ctx = quickjs.Context()
    ctx.eval(STUB)
    ctx.eval(extract_game(path))

    def js(expr):
        return json.loads(ctx.eval("JSON.stringify(%s)" % expr))

    rows = []

    # 1) 현장 순찰 시나리오 (함수 실행 후 그려진 버튼 파싱)
    import re
    names = js("SCENARIO_POOL.map(f => f.name)")
    ctx.eval("function _resetScenarioState(){ state.usedCalcIdx = []; state.usedAccidentIdx = []; }")
    for name in dict.fromkeys(names):
        for variant in range(2):  # 무작위 분기(이황화탄소/황린 등)를 두 번 그려 본다
            try:
                ctx.eval("_resetScenarioState()")
                ctx.eval("%s()" % name)
                html = ctx.eval("document.getElementById('game-stage').innerHTML")
                btns = re.findall(r'<button onclick="([a-zA-Z0-9_]+)\((true|false)[^"]*"[^>]*>(.*?)</button>', html, re.S)
                if not btns:
                    continue
                opts = []
                for fn, flag, text in btns:
                    text = re.sub(r'<[^>]+>', '', text).strip()
                    opts.append({'text': text, 'ok': flag == 'true'})
                row = rows_from_opts('순찰 시나리오', name, opts)
                if row:
                    rows.append(row)
            except Exception as e:  # noqa: BLE001
                print('  ! %s 실행 실패: %s' % (name, str(e)[:70]))

    # 2) 대형재해 특보
    for e in js("MAJOR_ACCIDENT_EVENTS"):
        row = rows_from_opts('대형재해 특보', e.get('badge', ''), e['opts'])
        if row:
            rows.append(row)

    # 3) 지정수량 문제 (ans + traps 문자열)
    for p in js("DESIGNATED_QTY_PROBLEMS"):
        opts = [{'text': p['ans'], 'ok': True}] + [{'text': t, 'ok': False} for t in p['traps']]
        row = rows_from_opts('지정수량', p['q'], opts)
        if row:
            rows.append(row)

    # 4) 표지·게시판
    for c in js("PLACARD_CASES"):
        opts = [{'text': c['ans'], 'ok': True}] + [{'text': t, 'ok': False} for t in c['traps']]
        row = rows_from_opts('표지·게시판', c['q'], opts)
        if row:
            rows.append(row)

    # 5) 자격시험
    exam = js("EXAM_BANKS")
    for g in ('1', '2', '3', '4'):
        for stage in ('written', 'practical'):
            for it in exam[g][stage]:
                row = rows_from_opts('자격시험 %s급 %s' % (g, '필기' if stage == 'written' else '실기'), it['q'], it['opts'])
                if row:
                    rows.append(row)

    # 6) 사내 승진
    corp = js("CORP_PROMOTION_SCENARIOS")
    for g in ('1', '2', '3', '4', '5', '6'):
        for it in corp[g]:
            row = rows_from_opts('사내승진 %s단계' % g, it['q'], it['opts'])
            if row:
                rows.append(row)

    # 7) 파견 감리 (자격시험 문제은행을 재사용하므로 별도 집계만)
    pool = set()
    for g in ('1', '2', '3', '4'):
        for stage in ('written', 'practical'):
            for it in exam[g][stage]:
                pool.add(it['q'])
    for r in rows:
        r['in_audit_pool'] = r['q'] in pool

    # ---- 집계
    def pct(sub):
        n = len(sub)
        if not n:
            return '  0/  0 (  -  )'
        sl = sum(1 for r in sub if r['strict_longest'])
        tl = sum(1 for r in sub if r['tied_longest'])
        return '%3d/%3d (정답 최장 %5.1f%% · 동률포함 %5.1f%%)' % (
            sl, n, 100.0 * sl / n, 100.0 * tl / n)

    def group(pool_name):
        sub = [r for r in rows if r['pool'].startswith(pool_name)]
        print('  %-14s %s' % (pool_name, pct(sub)))
        return sub

    print('[정답이 가장 긴 보기인 비율]  무작위 기준 33.3%')
    grp_patrol = group('순찰 시나리오')
    group('대형재해')
    group('지정수량')
    group('표지')
    group('자격시험')
    group('사내승진')
    print('  %-14s %s' % ('[전체]', pct(rows)))

    # 순찰 전체 = 순찰 시나리오 + 대형재해 특보 + 지정수량 + 표지 (현장 순찰에서 나오는 문제)
    patrol_all = [r for r in rows if r['pool'] in ('순찰 시나리오', '대형재해 특보', '지정수량', '표지·게시판')]
    print('\n[현장 순찰 전체(시나리오+특보+지정수량+표지)] %s' % pct(patrol_all))

    print('\n[보기 길이 평균]')
    for label in ('순찰 시나리오', '대형재해', '지정수량', '표지', '자격시험', '사내승진'):
        sub = [r for r in rows if r['pool'].startswith(label)]
        if not sub:
            continue
        avg_ans = sum(r['ans_len'] for r in sub) / len(sub)
        avg_other = sum(sum(r['lens']) - r['ans_len'] for r in sub) / (len(sub) * 2)
        print('  %-14s 정답 %5.1f자 · 오답 %5.1f자 · 차 %+5.1f' % (label, avg_ans, avg_other, avg_ans - avg_other))

    if verbose:
        print('\n[정답이 최장인 문항]')
        for r in sorted(rows, key=lambda r: -(r['ans_len'] - (sorted(r['lens'])[-2]))):
            if r['strict_longest']:
                print('  %-12s +%2d  %s | %s' % (r['pool'], r['ans_len'] - sorted(r['lens'])[-2],
                                                 r['q'][:44], r['ans'][:48]))

    if '--json' in sys.argv:
        json.dump(rows, open('length_rows.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('saved: length_rows.json')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《위험물 전문가 키우기》 정답률 90% 시뮬레이션 (무광고).

    python3 sim_q90.py [index.html] [--runs=150] [--acc=0.9] [--out=sim_q90_result.json]
                       [--label=after] [--seed=1000]

게임 코드는 건드리지 않는다. index.html 의 게임 스크립트를 QuickJS 로 그대로 실행하고,
화면(game-stage)에 그려진 선택지를 실제 onclick 문자열로 눌러 진행한다.
정답률 acc(기본 0.90) = 매 선택마다 가장 좋은(=ok:true, delta 최대) 선택지를 누르되
(1-acc) 확률로 다른 선택지를 누른다. 오답 선택은 Math.random 을 한 번 더 소비하므로
같은 시드라도 100% 런과 난수 흐름이 달라진다.

플레이 정책(90% 정답률의 '능숙한 플레이어')
  · 하루: (장비 구매) → 행정안전부 장관 검증 → 자격시험(1회/일) → 사내승진 → 원장 선출·임기
          → 외부 안감리(1회/일) → 현장 순찰(체력 35) 순으로 조건이 되면 실행, 체력이 모자라면 하루 마감
  · 조건 충족 여부는 openCareerModal() 이 그린 버튼의 disabled 속성으로 판정한다(게임 규칙 그대로)
  · 스카우트·공직 제안은 수락, 도감 마일스톤 보상은 수령, 위험도 ≥55면 안전설비 정비(자금 여유 시)
  · 광고(캠페인 시청)는 쓰지 않는다 — 무광고 기준
"""
import argparse
import json
import pathlib
import re
import statistics
from collections import Counter

import quickjs

STUB = r"""
var __log = [];
function El(id){
  this.id = id; this._html = ''; this.textContent = ''; this.disabled = false;
  this.style = {}; this.dataset = {}; this.children = []; this.onclick = null; this.value = '';
  var set = new Set();
  this.classList = { add: function(c){ set.add(c); }, remove: function(c){ set.delete(c); }, contains: function(c){ return set.has(c); }, toggle: function(c){} };
}
Object.defineProperty(El.prototype, 'innerHTML', { get: function(){ return this._html; }, set: function(v){ this._html = String(v); } });
El.prototype.prepend = function(c){ this.children.unshift(c); };
El.prototype.appendChild = function(c){ this.children.push(c); return c; };
El.prototype.remove = function(){};
El.prototype.addEventListener = function(){};
El.prototype.querySelector = function(){ return new El('q'); };
El.prototype.querySelectorAll = function(){ return []; };
El.prototype.focus = function(){};
var document = {
  _els: {},
  getElementById: function(id){ if(!this._els[id]) this._els[id] = new El(id); return this._els[id]; },
  createElement: function(){ return new El('new'); },
  head: { appendChild: function(){} },
  body: { appendChild: function(){} },
  querySelector: function(){ return new El('q'); },
  documentElement: { scrollWidth: 0 }
};
var window = this;
var navigator = { userAgent: 'Mozilla/5.0' };
var location = { reload: function(){}, href: 'http://localhost/' };
var localStorage = { _d:{}, getItem: function(k){ return this._d[k] || null; }, setItem: function(k,v){ this._d[k]=String(v); }, removeItem: function(k){ delete this._d[k]; } };
function setTimeout(fn, ms){ return 0; }
function setInterval(fn, ms){ return 0; }
function clearInterval(){ }
function clearTimeout(){ }
function gtag(){}
var __seed = 12345;
Math.random = function () {
  __seed = (__seed * 1103515245 + 12345) % 2147483648;
  return __seed / 2147483648;
};
"""

HARNESS = r"""
// ======================= 정답률 90% 하네스 =======================
var ACC = 0.90;
var TRACE = false; // --trace: 하루 단위 진행 스냅샷 기록
var INIT_STATE = JSON.stringify(state);
var ENDING = '';
var S = null;
var ORIG_ENDING = triggerEnding;
triggerEnding = function (type, finalVal) {
  ENDING = type;
  S.finalVal = (finalVal === undefined ? 0 : finalVal);
  return ORIG_ENDING(type, finalVal === undefined ? 0 : finalVal);
};
// 노화로 깎인 양을 누적 (함수 한 번만 감싼다 — 런마다 감싸면 중복 집계됨)
var ORIG_SYNC = (typeof syncAging === 'function') ? syncAging : null;
if (ORIG_SYNC) {
  syncAging = function (s) { var r = ORIG_SYNC(s); if (S) S.agingLost += (r || 0); return r; };
}
// 중간 이벤트(CAREER_OFFERS) 6종 발생 기록: 몇 일차·어떤 신뢰도/레벨/직급에서 떴는지
var ORIG_OFFER = (typeof triggerCareerOfferEvent === 'function') ? triggerCareerOfferEvent : null;
if (ORIG_OFFER) {
  triggerCareerOfferEvent = function (offer) {
    if (S) {
      S.offers[offer.id] = (S.offers[offer.id] || 0) + 1;
      if (!S.offerAt[offer.id]) S.offerAt[offer.id] = { day: state.day, trust: state.trust, level: state.level, corp: state.corpRankIdx, age: getCurrentAge() };
    }
    return ORIG_OFFER(offer);
  };
}

function stageHtml(){ return document.getElementById('game-stage').innerHTML; }

function btnList(html){
  var out = [], re = /<button\b([^>]*)>/g, m;
  while ((m = re.exec(html))) {
    var attrs = m[1];
    var onc = (attrs.match(/onclick="([^"]*)"/) || [])[1] || '';
    if (!onc) continue;
    out.push({ onc: onc.replace(/&quot;/g, '"'), disabled: /\sdisabled(\s|$)/.test(attrs) || /disabled=""/.test(attrs) });
  }
  return out;
}

// 선택지 점수: ok:true(=정답) 1점, 오답 0점. 원장 선출·행정안전부 장관은 delta, 실격 선택지는 최하.
function scoreOf(onc){
  var m;
  if ((m = onc.match(/^resolveCareerOffer\('[^']*',\s*(true|false)\)/))) return m[1] === 'true' ? 1 : 0; // 스카우트·공직 제안: 수락 > 거절
  if ((m = onc.match(/^answerChief\((-?[\d.]+),/))) return parseFloat(m[1]);
  if ((m = onc.match(/^answerAgencyVote\((-?[\d.]+),\s*'([^']*)'\)/))) return m[2] ? -1e9 : parseFloat(m[1]);
  if (/\((true)(,|\))/.test(onc)) return 1;
  if (/\((false)(,|\))/.test(onc) || /,\s*false\)/.test(onc)) return 0;
  return null;
}

function answerList(){
  var html = stageHtml(), raw = btnList(html), out = [];
  for (var i = 0; i < raw.length; i++) {
    var sc = scoreOf(raw[i].onc);
    if (sc === null) continue;
    out.push({ onc: raw[i].onc, score: sc });
  }
  return out;
}

function chooseIdx(list){
  var best = 0, bestScore = -1e18, others = [];
  for (var i = 0; i < list.length; i++) {
    if (list[i].score > bestScore) { bestScore = list[i].score; best = i; }
  }
  for (var j = 0; j < list.length; j++) if (j !== best) others.push(j);
  if (others.length && Math.random() >= ACC) {
    S.wrongPicks++;
    return others[Math.floor(Math.random() * others.length)];
  }
  return best;
}

// 화면에 문제가 떠 있는 동안 정답(또는 오답)을 눌러 흐름을 끝까지 진행한다
function answerFlow(){
  var guard = 0;
  while (!state.gameEnded && guard++ < 40) {
    var list = answerList();
    if (!list.length) return true;
    var pick = list[chooseIdx(list)];
    S.answers++;
    eval(pick.onc);
  }
  return false;
}

// 자격·승진·감리·원장·행정안전부 장관: openCareerModal() 이 disabled 로 표시한 조건을 그대로 신뢰
function careerAction(prefix, name){
  openCareerModal();
  var list = btnList(stageHtml());
  for (var i = 0; i < list.length; i++) {
    if (list[i].onc.indexOf(prefix) === 0) {
      if (list[i].disabled) return false;
      S[name] = (S[name] || 0) + 1;
      eval(list[i].onc);
      answerFlow();
      return true;
    }
  }
  return false;
}
// 👑 행정안전부 장관은 임명직 — 대기실에 뜬 '임명 제안'을 수락해야 인사청문회로 이어진다
function maybeAcceptChief(){
  if (state.gameEnded) return false;
  var html = stageHtml();
  if (html.indexOf('acceptChiefOffer') < 0) return false;
  S.chiefOffers++;
  if (!S.chiefDay) S.chiefDay = state.day;
  eval('acceptChiefOffer()');
  answerFlow();
  return true;
}

function tryChief(){ return false; }
function tryExam(){ return careerAction('startCertExam(', 'exams'); }
function tryPromote(){ return careerAction('startCorpPromotion(', 'promotions'); }
function tryAgency(){ return careerAction('startAgencyElection(', 'agencyTries'); }
function tryAudit(){ return careerAction('startExternalAudit(', 'audits'); }
function tryPatrol(){
  if (state.gameEnded || state.stamina < 35) return false;
  startInspection();
  S.patrols++;
  answerFlow();
  return true;
}

// 장비: 계측기(수당·신뢰도 +22%/Lv) → 방화복(최대 체력 +20/Lv)
function gearStep(){
  var det = [0, 120000, 350000, 900000];
  var sta = [0, 100000, 280000, 700000];
  if (state.upgrades.detector < 4 && state.money >= det[state.upgrades.detector] + 70000) {
    buyGear('detector', det[state.upgrades.detector]); S.gearDet++; return true;
  }
  if (state.upgrades.stamina < 4 && state.money >= sta[state.upgrades.stamina] + 70000) {
    buyGear('stamina', sta[state.upgrades.stamina]); S.gearSta++; return true;
  }
  return false;
}
function dexStep(){
  var n = Object.keys(state.dex).length, ms = [10, 20, 30, 40];
  for (var i = 0; i < ms.length; i++) {
    if (n >= ms[i] && state.claimedMilestones.indexOf(ms[i]) < 0) {
      claimDexMilestone(ms[i]); S.dexClaims++;
      return true;
    }
  }
  return false;
}

// [투자] 고액 자금 선택지: 돈이 쌓이면 연수·스마트 안전관제·고액 출연을 실행
// 봇은 생활비·응시료·비상금 300만 원을 남기고 투자한다(무턱대고 전액 소진하지 않는 플레이)
var INVEST_RESERVE = 3000000;
function investStep(){
  if (state.gameEnded) return false;
  if (!state.bigDonation && state.stamina >= 10 && state.money >= 2500000 + INVEST_RESERVE) { investBigDonation(); S.investDon++; return true; }
  if (!state.smartSystem && state.stamina >= 15 && state.money >= 7000000 + INVEST_RESERVE) { investSmartSystem(); S.investSys++; return true; }
  return false;
}
function trainingStep(){
  if (state.gameEnded || state.trainingToday >= 1 || state.stamina < 15) return false;
  if (state.money < 1200000 + INVEST_RESERVE) return false;
  investTraining(); S.training++;
  answerFlow(); // 학회 발표 평가(기술사·실무 2문항) — 정답률 ACC 그대로 적용
  return true;
}

function dayActions(){
  var guard = 0, examsToday = 0, promosToday = 0;
  while (!state.gameEnded && guard++ < 120) {
    if (maybeAcceptChief()) continue;
    if (state.riskGauge >= 55 && state.money >= 150000 && state.stamina >= 5 && state.safetyToday < 1) {
      doSafetyAction('purging'); S.safety++; continue;
    }
    if (tryChief()) continue;
    if (examsToday < 1 && tryExam()) { examsToday++; continue; } // [밸런스] 자격시험 1일 1회(게임 규칙과 동일)
    if (promosToday < 1 && tryPromote()) { promosToday++; continue; }
    if (tryAgency()) continue;
    if (state.auditsToday < 1 && tryAudit()) continue;
    if (trainingStep()) continue; // [투자] 연수(1,200,000원 · 2문항 평가 → 최대 신뢰도 +200·EXP +250)를 순찰보다 먼저
    if (tryPatrol()) continue;
    break;
  }
  if (!state.gameEnded) { try { renderIdleScreen(); } catch (e) {} }
}

function endDay(){
  var d0 = state.day;
  nextDay();
  if (state.gameEnded) return false;
  if (state.day === d0) return false;
  S.days++;
  if (maybeAcceptChief()) return true;
  // 스카우트·공직 제안이 떴으면 수락
  var list = answerList();
  if (list.length) { var pick = list[chooseIdx(list)]; S.answers++; eval(pick.onc); }
  return true;
}

// CSO·원장·행정안전부 장관 도달 시점을 기록 (난이도 서열 검증용)
function markProgress(){
  if (state.corpRankIdx >= 6 && !S.csoDay) { S.csoDay = state.day; S.csoInsp = state.inspectionsDone; S.csoDex = Object.keys(state.dex).length; S.csoTrust = state.trust; }
  for (var ri = 0; ri <= state.corpRankIdx; ri++) { if (!S.rankDay[ri]) { S.rankDay[ri] = state.day; S.rankAge[ri] = getCurrentAge(); } }
  if (state.agencyTerms > 0 && !S.agencyDay) S.agencyDay = state.day;
  if (state.certIdx >= 4 && !S.cert4Day) S.cert4Day = state.day;
  if (state.level >= 15 && !S.lv15Day) S.lv15Day = state.day;
  if (state.inspectionsDone >= 100 && !S.insp100Day) S.insp100Day = state.day;
  if (state.trust >= 14000 && !S.trust14kDay) S.trust14kDay = state.day;
  var n = Object.keys(state.dex).length;
  if (n >= 25 && !S.dex25Day) S.dex25Day = state.day;
  if (n >= 28 && !S.dex28Day) S.dex28Day = state.day;
  if (state.trust >= 10000 && !S.trust10kDay) S.trust10kDay = state.day;
}

function runOnce(seed){
  __seed = seed;
  localStorage.removeItem('hazmatMasterSaveV1');
  state = JSON.parse(INIT_STATE);
  ENDING = '';
  S = { answers: 0, wrongPicks: 0, patrols: 0, exams: 0, promotions: 0, audits: 0,
        agencyTries: 0, chiefTries: 0, safety: 0, gearDet: 0, gearSta: 0, dexClaims: 0,
        training: 0, investDon: 0, investSys: 0,
        days: 0, finalVal: 0, minMaxStamina: 0, maxMaxStamina: 0, agingLost: 0,
        maxAt40: 0, maxAt65: 0, chiefOffers: 0, offers: {}, offerAt: {}, trace: [],
        csoDay: 0, csoInsp: 0, csoDex: 0, csoTrust: 0, rankDay: {}, rankAge: {}, agencyDay: 0, cert4Day: 0, lv15Day: 0, trust14kDay: 0, dex25Day: 0, dex28Day: 0, trust10kDay: 0, insp100Day: 0, chiefDay: 0 };
  window.onload();
  openGearModal(); openHazmatDex();     // buyGear / claimDexMilestone 핸들러 등록
  renderIdleScreen();
  var firstMax = state.maxStamina;
  S.minMaxStamina = state.maxStamina;
  S.maxMaxStamina = state.maxStamina;
  var dayGuard = 0;
  while (!state.gameEnded && dayGuard++ < 400) {
    while (!state.gameEnded && investStep()) {}
    while (!state.gameEnded && gearStep()) {}
    if (state.gameEnded) break;
    dexStep();
    dayActions();
    markProgress();
    if (state.gameEnded) break;
    if (!endDay()) break;
    var ageNow = getCurrentAge();
    if (TRACE) S.trace.push({ day: state.day, trust: state.trust, level: state.level,
                              cert: state.certIdx, corp: state.corpRankIdx, age: ageNow,
                              insp: state.inspectionsDone, dex: Object.keys(state.dex).length });
    if (ageNow >= 40 && !S.maxAt40) S.maxAt40 = state.maxStamina;
    if (state.gameEnded) break;
    if (state.maxStamina < S.minMaxStamina) S.minMaxStamina = state.maxStamina;
    if (state.maxStamina > S.maxMaxStamina) S.maxMaxStamina = state.maxStamina;
  }
  var out = {
    seed: seed, ending: ENDING || 'none',
    age: getCurrentAge(), day: state.day, level: state.level,
    cert: state.certIdx, corp: state.corpRankIdx, trust: state.trust,
    money: state.money, maxStamina: state.maxStamina, minMaxStamina: S.minMaxStamina,
    maxMaxStamina: S.maxMaxStamina, agedYears: state.agedYears || 0,
    maxAt40: S.maxAt40, maxAt65: S.maxAt65, agingLost: S.agingLost,
    agencyTerms: state.agencyTerms, dex: Object.keys(state.dex).length,
    patrols: S.patrols, exams: S.exams, promotions: S.promotions, audits: S.audits,
    agencyTries: S.agencyTries, chiefTries: S.chiefTries, wrongPicks: S.wrongPicks,
    chiefOffers: S.chiefOffers, offers: S.offers, offerAt: S.offerAt,
    training: S.training, investDon: S.investDon, investSys: S.investSys, trace: S.trace,
    csoDay: S.csoDay, csoInsp: S.csoInsp, csoDex: S.csoDex, csoTrust: S.csoTrust, rankDay: S.rankDay, rankAge: S.rankAge, agencyDay: S.agencyDay, cert4Day: S.cert4Day, lv15Day: S.lv15Day,
    trust14kDay: S.trust14kDay, dex25Day: S.dex25Day, dex28Day: S.dex28Day, trust10kDay: S.trust10kDay, insp100Day: S.insp100Day, chiefDay: S.chiefDay,
    answers: S.answers, days: S.days, finalVal: S.finalVal,
    firstMax: firstMax
  };
  return JSON.stringify(out);
}
"""


def extract_game(path, aging_off=False):
    html = pathlib.Path(path).read_text(encoding='utf-8')
    if aging_off:
        html = html.replace('const AGING_PER_YEAR = 3;', 'const AGING_PER_YEAR = 0;')
    scripts = [s for s in re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, re.S) if s.strip()]
    return max(scripts, key=len)


def run(path, runs, acc, seed0, aging_off=False, trace=False):
    ctx = quickjs.Context()
    ctx.eval(STUB)
    ctx.eval(extract_game(path, aging_off))
    ctx.eval("var __origOnload = window.onload;")
    ctx.eval(HARNESS.replace("ACC = 0.90", "ACC = %r" % float(acc)))
    if trace:
        ctx.eval("TRACE = true;")
    out = []
    for i in range(runs):
        r = json.loads(ctx.eval("runOnce(%d)" % (seed0 + i)))
        out.append(r)
    return out


def summarize(rows, label):
    endings = Counter(r['ending'] for r in rows)
    n = len(rows)
    def avg(key):
        vals = [r[key] for r in rows]
        return round(statistics.fmean(vals), 1)
    ages = [r['age'] for r in rows]
    print("=== %s · 시드 %d개 · 정답률 %s ===" % (label, n, rows[0].get('acc', '')))
    print("엔딩 분포:")
    for k, v in endings.most_common():
        print("  %-18s %3d  (%5.1f%%)" % (k, v, 100.0 * v / n))
    print("도달 나이: 평균 %.1f세 (최소 %d · 최대 %d)" % (sum(ages) / n, min(ages), max(ages)))
    print("평균 최종 최대체력 %.1f · 최저 최대체력 %.1f · 최고 최대체력 %.1f · 만 40세 시점 %.1f" %
          (avg('maxStamina'), avg('minMaxStamina'), avg('maxMaxStamina'), avg('maxAt40')))
    print("노화로 깎인 최대체력(누적) %.1f" % avg('agingLost'))
    tot_ans = sum(r['answers'] for r in rows)
    tot_wrong = sum(r['wrongPicks'] for r in rows)
    print("실측 정답률 %.2f%% (%d회 선택 / 오답 %d회)" % (100.0 * (1 - tot_wrong / float(tot_ans)), tot_ans, tot_wrong))
    print("평균 DAY %.1f · Lv %.1f · 신뢰도 %.0f · 자산 %.0f원 · 도감 %.1f종 · 원장 %.1f기" %
          (avg('day'), avg('level'), avg('trust'), avg('money'), avg('dex'), avg('agencyTerms')))
    print("행동: 순찰 %.1f회 · 시험 %.1f회 · 승진 %.1f회 · 감리 %.1f회 · 원장도전 %.1f회 · 오답선택 %.1f회" %
          (avg('patrols'), avg('exams'), avg('promotions'), avg('audits'), avg('agencyTries'),
           avg('wrongPicks')))
    if 'training' in rows[0]:
        print("투자: 연수 %.1f회 · 고액출연 %d/%d런 · 스마트안전관제 %d/%d런" %
              (avg('training'), sum(1 for r in rows if r['investDon']), n,
               sum(1 for r in rows if r['investSys']), n))
    def rate(key):
        k = sum(1 for r in rows if r.get(key))
        return '%3d / %d (%5.1f%%)' % (k, n, 100.0 * k / n)
    print("난이도 서열: 장관(행안부) 달성 %s · 원장 진입 %s · 상무·CSO 달성 %s (기술사 %s · Lv.15 %s · 점검100 %s · 도감28 %s · 신뢰도10k %s)" % (
        rate('chiefDay'), rate('agencyDay'), rate('csoDay'), rate('cert4Day'), rate('lv15Day'), rate('insp100Day'), rate('dex28Day'), rate('trust10kDay')))
    def days_avg(key):
        v = [r[key] for r in rows if r.get(key)]
        return '%4.1f일' % statistics.fmean(v) if v else '  -  '
    print("평균 도달일 — CSO %s · 원장 %s · 행정안전부 장관 %s (Lv.15 %s · 점검100 %s · 도감28 %s · 신뢰도10k %s)" % (
        days_avg('csoDay'), days_avg('agencyDay'), days_avg('chiefDay'), days_avg('lv15Day'), days_avg('insp100Day'), days_avg('dex28Day'), days_avg('trust10kDay')))
    if any(r.get('rankDay') for r in rows):
        titles = ['인턴', '사원', '대리', '과장', '차장', '부장', 'CSO']
        def rd(i):
            v = [r['rankDay'][str(i)] for r in rows if r.get('rankDay', {}).get(str(i))]
            return v
        def ra(i):
            return [r['rankAge'][str(i)] for r in rows if r.get('rankAge', {}).get(str(i))]
        print("사내 직급별 도달일(평균): " + " · ".join(
            "%s %s" % (titles[i], ('D%.1f' % statistics.fmean(rd(i))) if rd(i) else '-') for i in range(7)))
        print("사내 직급별 도달 만나이(평균): " + " · ".join(
            "%s %s" % (titles[i], ('%.1f세' % statistics.fmean(ra(i))) if ra(i) else '-') for i in range(7)))
        print("사내 직급별 도달률: " + " · ".join(
            "%s %d/%d" % (titles[i], len(rd(i)), n) for i in range(7)))
        print("사내 직급별 체류기간(평균): " + " · ".join(
            "%s %s" % (titles[i], ('%.1f일' % statistics.fmean([r['rankDay'][str(i + 1)] - r['rankDay'][str(i)]
                for r in rows if r.get('rankDay', {}).get(str(i)) and r.get('rankDay', {}).get(str(i + 1))]))
                if any(r.get('rankDay', {}).get(str(i)) and r.get('rankDay', {}).get(str(i + 1)) for r in rows) else '-')
            for i in range(6)) + " · CSO(은퇴까지) %s" % (
                ('%.1f일' % statistics.fmean([r['day'] - r['rankDay']['6'] for r in rows if r.get('rankDay', {}).get('6')]))
                if any(r.get('rankDay', {}).get('6') for r in rows) else '-'))
    reached = sum(1 for r in rows if r['chiefOffers'] > 0)
    print("행정안전부 장관 지명 도달: %d / %d 런 (%.1f%%) — 그중 엔딩까지 %d런" %
          (reached, n, 100.0 * reached / n,
           sum(1 for r in rows if r['ending'].startswith(('true_master', 'bad_dismissed', 'bad_corrupt')))))
    if any('offers' in r for r in rows):
        print("중간 이벤트(CAREER_OFFERS) 6종 발생:")
        ids = ['scout_refinery', 'public_fire_committee', 'scout_global_chem',
               'public_moel_psm', 'scout_semicon_cso', 'public_national_taskforce']
        for oid in ids:
            hit = [r for r in rows if r.get('offers', {}).get(oid)]
            if hit:
                meta = [r['offerAt'][oid] for r in hit if r.get('offerAt', {}).get(oid)]
                aday = statistics.fmean(m['day'] for m in meta)
                atrst = statistics.fmean(m['trust'] for m in meta)
                alv = statistics.fmean(m['level'] for m in meta)
                aage = statistics.fmean(m['age'] for m in meta)
                print("  %-24s %3d/%d (%5.1f%%) · 평균 %4.1f일차 · 만 %.1f세 · 신뢰도 %.0f · Lv %.1f" %
                      (oid, len(hit), n, 100.0 * len(hit) / n, aday, aage, atrst, alv))
            else:
                print("  %-24s   0/%d (  0.0%%) · 발생 없음" % (oid, n))
    return earnings(endings, n)


def earnings(endings, n):
    return {k: v for k, v in endings.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('html', nargs='?', default='index.html')
    ap.add_argument('--runs', type=int, default=150)
    ap.add_argument('--acc', type=float, default=0.9)
    ap.add_argument('--seed', type=int, default=1000)
    ap.add_argument('--label', default='after')
    ap.add_argument('--no-aging', action='store_true', help='노화만 끈 대조군(같은 밸런스)으로 실행')
    ap.add_argument('--out', default='')
    ap.add_argument('--trace', action='store_true', help='하루 단위 진행 스냅샷도 저장')
    a = ap.parse_args()
    rows = run(a.html, a.runs, a.acc, a.seed, a.no_aging, a.trace)
    for r in rows:
        r['acc'] = a.acc
    summarize(rows, a.label)
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
        print('saved:', a.out)


if __name__ == '__main__':
    main()

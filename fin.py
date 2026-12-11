# -*- coding: utf-8 -*-
"""기업 재무 — Yahoo Finance fundamentals(연간 최근 4~5년·분기 최근 5~6개) 손익·재무상태.

(2단계) EDINET API 키가 생기면 유가증권보고서 XBRL 로 2020년~ 연간·사업부문을 보강한다.
"""
import re
from datetime import date, datetime, timedelta, timezone

import net


def _d(s):
    return date.fromisoformat(s[:10])


def _fallback_fy(end):
    e = _d(end)
    return e.year - 1 if (e.month == 1 and e.day <= 10) else e.year


class Facts:
    """정규화된 팩트 모음: series[key][concept] = [{s,e,v,f,filed,fy,fp,acc}]"""

    def __init__(self):
        self.series = {}
        self.cur = 'JPY'
        self.fymap = {}       # 회계연도 종료일 → FY 라벨
        self.src = ''

    # ---------- Yahoo fundamentals-timeseries
    @classmethod
    def from_yahoo(cls, ts):
        self = cls()
        mp = {'rev': 'TotalRevenue', 'gp': 'GrossProfit', 'op': 'OperatingIncome', 'pbt': 'PretaxIncome',
              'ni': 'NetIncomeCommonStockholders', 'eps': 'DilutedEPS', 'rnd': 'ResearchAndDevelopment',
              'sga': 'SellingGeneralAndAdministration', 'cogs': 'CostOfRevenue',
              'assets': 'TotalAssets', 'liab': 'TotalLiabilitiesNetMinorityInterest', 'eq': 'StockholdersEquity',
              'cash': 'CashAndCashEquivalents', 'sti': 'OtherShortTermInvestments', 'ltd': 'TotalDebt'}
        curs = {}
        for key, nm in mp.items():
            rows = []
            for pre, days in (('annual', 364), ('quarterly', 90)):
                for (asof, v, cur) in ts.get(pre + nm, []):
                    if not asof:
                        continue
                    e = _d(asof)
                    s = None if key in ('assets', 'liab', 'eq', 'cash', 'sti', 'ltd') else (e - timedelta(days=days)).isoformat()
                    rows.append({'s': s, 'e': asof, 'v': v, 'f': 'A' if pre == 'annual' else 'Q',
                                 'filed': asof, 'fy': None, 'fp': None, 'acc': None})
                    if cur:
                        curs[cur] = curs.get(cur, 0) + 1
            if rows:
                self.series[key] = {nm: rows}
        self.cur = max(curs, key=curs.get) if curs else 'JPY'
        self.src = 'Yahoo Finance (최근 4~5년)'
        return self if self.series.get('rev') or self.series.get('ni') else None

    def label_of(self, end):
        if end in self.fymap:
            return self.fymap[end]
        e = _d(end)
        for k, v in self.fymap.items():
            if abs((_d(k) - e).days) <= 7:
                return v
        return _fallback_fy(end)


def _dur(r):
    return (_d(r['e']) - _d(r['s'])).days if r.get('s') else None


def _latest(rows):
    """같은 (시작,종료) 중 가장 최근 제출값."""
    best = {}
    for r in rows:
        k = (r.get('s'), r['e'])
        if k not in best or r['filed'] >= best[k]['filed']:
            best[k] = r
    return list(best.values())


def build_tables(F, first_fy=2019):
    """→ annual / quarter / bs_annual / bs_quarter 딕셔너리."""
    # 1) 회계연도 창 (연간 기간 팩트 전체에서)
    win = {}
    for key in ('rev', 'ni', 'op', 'gp', 'eps'):
        for c, rows in (F.series.get(key) or {}).items():
            for r in rows:
                d = _dur(r)
                if d and 350 <= d <= 380:
                    lab = F.label_of(r['e'])
                    if lab not in win or r['filed'] > win[lab][2]:
                        win[lab] = (r['s'], r['e'], r['filed'])
    if not win:
        return None
    labs = sorted(win)
    last_lab = labs[-1]
    win = {k: (v[0], v[1]) for k, v in win.items()}

    def locate(end):
        """종료일 → (FY라벨, 분기번호)"""
        e = _d(end)
        for lab, (s, en) in win.items():
            if _d(s) - timedelta(days=3) <= e <= _d(en) + timedelta(days=3):
                q = max(1, min(4, round((e - _d(s)).days / 91.3)))
                return lab, q
        # 진행 중인 회계연도(마지막 연간 이후) / 그 이전
        s_last, e_last = win[last_lab]
        if e > _d(e_last):
            k = 1 + int((e - _d(e_last)).days // 366)
            start = _d(e_last) + timedelta(days=1) + timedelta(days=365 * (k - 1))
            return last_lab + k, max(1, min(4, round((e - start).days / 91.3)))
        lab0 = labs[0]
        s0 = _d(win[lab0][0])
        k = 1 + int((s0 - e).days // 366)
        start = s0 - timedelta(days=365 * k)
        return lab0 - k, max(1, min(4, round((e - start).days / 91.3)))

    def dur_series(key):
        """→ annual{lab: v}, quarter{(lab,q): (v, derived)}, ends"""
        A, Q, ends_a, ends_q = {}, {}, {}, {}
        concepts = F.series.get(key) or {}
        for c, rows in concepts.items():          # 우선순위 순서
            rows = _latest(rows)
            a_c, disc, cum = {}, {}, {}
            for r in rows:
                d = _dur(r)
                if d is None:
                    continue
                if 350 <= d <= 380:
                    lab = F.label_of(r['e'])
                    a_c[lab] = r['v']; ends_a.setdefault(lab, r['e'])
                elif 75 <= d <= 105:
                    lab, q = locate(r['e'])
                    disc[(lab, q)] = r['v']; ends_q.setdefault((lab, q), r['e'])
                elif 165 <= d <= 200 or 255 <= d <= 290:
                    lab, q = locate(r['e'])
                    if lab in win and abs((_d(r['s']) - _d(win[lab][0])).days) > 6:
                        continue
                    cum[(lab, q)] = r['v']; ends_q.setdefault((lab, q), r['e'])
            for lab, v in a_c.items():
                A.setdefault(lab, v)
            fys = set(l for l, _ in disc) | set(l for l, _ in cum) | set(a_c)
            for lab in fys:
                qv = {}
                for q in (1, 2, 3, 4):
                    if (lab, q) in disc:
                        qv[q] = (disc[(lab, q)], False)
                    elif q == 1:
                        continue
                    elif q == 4:
                        if lab in a_c and all(k in qv for k in (1, 2, 3)) and key != 'eps':
                            qv[4] = (a_c[lab] - sum(qv[k][0] for k in (1, 2, 3)), True)
                        elif lab in a_c and all(k in qv for k in (1, 2, 3)) and key == 'eps':
                            qv[4] = (round(a_c[lab] - sum(qv[k][0] for k in (1, 2, 3)), 2), True)
                    else:
                        cur, prev = cum.get((lab, q)), (cum.get((lab, q - 1)) if q > 2 else
                                                        (disc.get((lab, 1)) if (lab, 1) in disc else None))
                        if cur is not None and prev is not None and key != 'eps':
                            qv[q] = (cur - prev, True)
                        elif cur is not None and all(k in qv for k in range(1, q)) and key != 'eps':
                            qv[q] = (cur - sum(qv[k][0] for k in range(1, q)), True)
                    if q == 4 and lab in win:
                        ends_q.setdefault((lab, 4), win[lab][1])
                for q, val in qv.items():
                    Q.setdefault((lab, q), val)
        return A, Q, ends_a, ends_q

    def inst_series(key):
        out = {}
        for c, rows in (F.series.get(key) or {}).items():
            for r in _latest(rows):
                if r.get('s'):
                    continue
                if r['e'] not in out:
                    out[r['e']] = r['v']
        return out

    # 2) 손익
    IS_KEYS = ['rev', 'cogs', 'gp', 'rnd', 'sga', 'op', 'pbt', 'ni', 'eps']
    ann, qtr, der = {}, {}, {}
    all_a, all_q = set(), set()
    ends_a_all, ends_q_all = {}, {}
    for k in IS_KEYS:
        A, Q, ea, eq = dur_series(k)
        ann[k], qtr[k] = A, Q
        all_a |= set(A); all_q |= set(Q)
        for kk, vv in ea.items():
            ends_a_all.setdefault(kk, vv)
        for kk, vv in eq.items():
            ends_q_all.setdefault(kk, vv)
    # 매출총이익 보충 = 매출 − 매출원가
    for lab in all_a:
        if lab not in ann['gp'] and lab in ann['rev'] and lab in ann['cogs']:
            ann['gp'][lab] = ann['rev'][lab] - ann['cogs'][lab]
    for kq in all_q:
        if kq not in qtr['gp'] and kq in qtr['rev'] and kq in qtr['cogs']:
            qtr['gp'][kq] = (qtr['rev'][kq][0] - qtr['cogs'][kq][0], True)

    a_labs = sorted(l for l in all_a if l >= first_fy and any(l in ann[k] for k in ('rev', 'ni')))
    q_labs = sorted(kq for kq in all_q if kq[0] >= first_fy and any(kq in qtr[k] for k in ('rev', 'ni')))
    annual = {'cols': [f'FY{l}' for l in a_labs], 'ends': [ends_a_all.get(l, win.get(l, ('', ''))[1]) for l in a_labs],
              'rows': {k: [ann[k].get(l) for l in a_labs] for k in IS_KEYS if any(ann[k].get(l) is not None for l in a_labs)}}
    quarter = {'cols': [f'{q}Q{str(l)[2:]}' for l, q in q_labs], 'ends': [ends_q_all.get(kq, '') for kq in q_labs],
               'rows': {k: [(qtr[k].get(kq) or (None,))[0] for kq in q_labs] for k in IS_KEYS
                        if any(qtr[k].get(kq) for kq in q_labs)},
               'der': {k: [bool((qtr[k].get(kq) or (None, False))[1]) for kq in q_labs] for k in IS_KEYS
                       if any((qtr[k].get(kq) or (None, False))[1] for kq in q_labs)}}

    # 3) 재무상태 (시점)
    I = {k: inst_series(k) for k in ('assets', 'liab', 'eq', 'eqt', 'loe', 'cash', 'sti', 'ltd', 'ltdnc', 'ltdc', 'debtc', 'stb')}
    dates = sorted(set(I['assets']))

    def bs_at(dt):
        g = lambda k: I[k].get(dt)
        assets, eq = g('assets'), g('eq')
        liab = g('liab')
        if liab is None and g('loe') is not None and (g('eqt') or eq) is not None:
            liab = g('loe') - (g('eqt') or eq)
        cash = g('cash')
        sti = g('sti') or 0
        parts = None
        if g('ltd') is not None:
            parts = g('ltd') + (g('stb') or 0)
        elif g('debtc') is not None or g('ltdnc') is not None:
            parts = (g('ltdnc') or 0) + (g('debtc') if g('debtc') is not None else (g('ltdc') or 0) + (g('stb') or 0))
        elif g('ltdc') is not None or g('stb') is not None:
            parts = (g('ltdc') or 0) + (g('stb') or 0)
        debt = parts if parts is not None else (0 if (assets is not None and cash is not None) else None)
        netdebt = (debt - (cash or 0) - sti) if (debt is not None and cash is not None) else None
        return {'assets': assets, 'liab': liab, 'eq': eq, 'cash': (cash + sti) if cash is not None else None,
                'debt': debt, 'netdebt': netdebt, 'nodebt': parts is None}

    fy_end_lab = {}
    for lab, (s, e) in win.items():
        fy_end_lab[e] = lab
    bsa_cols, bsa_vals, bsq_cols, bsq_vals = [], [], [], []
    for dt in dates:
        lab, q = locate(dt)
        if lab < first_fy:
            continue
        v = bs_at(dt)
        is_fy = dt in fy_end_lab or any(abs((_d(dt) - _d(e)).days) <= 3 for e in fy_end_lab)
        if is_fy:
            bsa_cols.append((lab, dt)); bsa_vals.append(v)
        bsq_cols.append((lab, q, dt)); bsq_vals.append(v)

    def pack(cols, vals, fmt):
        keys = ['assets', 'liab', 'eq', 'cash', 'debt', 'netdebt']
        seen, cc, vv = set(), [], []
        for c, v in zip(cols, vals):
            lbl = fmt(c)
            if lbl in seen:
                continue
            seen.add(lbl); cc.append((lbl, c[-1])); vv.append(v)
        return {'cols': [c for c, _ in cc], 'ends': [e for _, e in cc],
                'rows': {k: [v[k] for v in vv] for k in keys},
                'nodebt': [v['nodebt'] for v in vv]}

    bs_annual = pack(bsa_cols, bsa_vals, lambda c: f'FY{c[0]}')
    bs_quarter = pack(bsq_cols, bsq_vals, lambda c: f'{c[1]}Q{str(c[0])[2:]}')
    return {'annual': annual, 'quarter': quarter, 'bs_annual': bs_annual, 'bs_quarter': bs_quarter,
            'cur': F.cur, 'src': F.src, 'fy_windows': {str(k): v for k, v in win.items()}}


# ─────────────────────────────────────────────── 회사 상세 조립
YF_TYPES = [p + t for p in ('annual', 'quarterly') for t in
            ('TotalRevenue', 'GrossProfit', 'OperatingIncome', 'PretaxIncome', 'NetIncomeCommonStockholders',
             'DilutedEPS', 'ResearchAndDevelopment', 'SellingGeneralAndAdministration', 'CostOfRevenue',
             'TotalAssets', 'TotalLiabilitiesNetMinorityInterest', 'StockholdersEquity',
             'CashAndCashEquivalents', 'OtherShortTermInvestments', 'TotalDebt')]


def build_company(t, ysym, prev=None):
    """→ dict (data/co/{t}.json). 실패한 부분은 이전 캐시 값을 유지."""
    out = dict(prev or {})
    out['t'] = t
    notes = []
    # 1) 프로필
    try:
        s = net.y_summary(ysym, modules=('assetProfile', 'price'))
        ap = s.get('assetProfile') or {}
        pr = s.get('price') or {}
        prof = out.get('profile') or {}
        prof.update({'name': pr.get('longName') or pr.get('shortName') or prof.get('name'),
                     'sector': ap.get('sector'), 'industry': ap.get('industry'),
                     'emp': ap.get('fullTimeEmployees'), 'web': ap.get('website'),
                     'hq': ', '.join(x for x in (ap.get('city'), ap.get('state'), ap.get('country')) if x),
                     'bm_en': ap.get('longBusinessSummary') or prof.get('bm_en')})
        out['profile'] = prof
    except Exception as e:
        notes.append(f'프로필 실패: {str(e)[:80]}')
    # 2) 재무 (Yahoo)
    try:
        Y = Facts.from_yahoo(net.y_timeseries(ysym, YF_TYPES))
        ty = build_tables(Y, first_fy=2015) if Y else None
        if ty:
            out.update(ty)
        else:
            notes.append('Yahoo 재무 없음')
    except Exception as e:
        notes.append(f'Yahoo 재무 실패: {str(e)[:80]}')
    out['updated'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    out['notes'] = notes
    return out

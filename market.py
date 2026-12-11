# -*- coding: utf-8 -*-
"""도쿄증권거래소 스냅샷 · 일봉 캐시 · 52주/60일 신고가·신저가 · 밸류에이션 · ETF/지수."""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

import net
from themes import theme_of, ko_name, ja_alias, THEME_ETF, EXTRA_ETFS, INDICES

JST = timezone(timedelta(hours=9))
CLOSE = (15, 30)        # 도쿄 정규장 마감 (2024-11 연장)
READY = (15, 45)        # 마감 데이터가 확정됐다고 보는 시각


def jst_now():
    return datetime.now(JST)


def expected_session():
    """지금 시점에 '마감된' 최근 도쿄 정규장 날짜 (공휴일은 모름 → 평일 기준)."""
    n = jst_now()
    d = n.date()
    if n.weekday() < 5 and (n.hour, n.minute) >= READY:
        return d.isoformat()
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.isoformat()


# ───────────────────────────────────────────── 세션 달력 / 지수 / 환율
def session_calendar(status):
    """닛케이225(또는 대형 ETF) 1년 일봉으로 세션 달력. 실패하면 평일 달력으로 대체."""
    for sym in ('^N225', '1321.T', '1306.T'):
        try:
            ch = net.y_chart(sym, '1y', '1d', tries=4)
            if len(ch['t']) > 150:
                status['calendar'] = f'Yahoo {sym}'
                cal = ch['t']
                exp = expected_session()
                rmt = (ch.get('meta') or {}).get('regularMarketTime')
                if cal[-1] < exp and rmt and datetime.fromtimestamp(rmt, JST).date().isoformat() == exp:
                    # 야후가 오늘 일봉을 아직 안 붙였지만 오늘 거래가 있었으면(공휴일 아님) 오늘을 붙인다
                    cal = cal + [exp]
                    status['calendar'] += ' + 당일 보충'
                return cal
        except Exception as e:
            print(f'  [calendar] {sym} 실패: {e}')
    status['calendar'] = '평일 근사(공휴일 미반영)'
    end = datetime.fromisoformat(expected_session()).date()
    out, d = [], end - timedelta(days=400)
    while d <= end:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def indices(status, prev):
    """INDICES 의 후보 기호를 순서대로 시도한다 (Yahoo → JPX → TradingView)."""
    ysyms = [c for _, cands in INDICES for c in cands if not c.startswith(('TV:', 'JPX:'))]
    q = net.y_quote(ysyms)
    tv_need = [c[3:] for _, cands in INDICES for c in cands if c.startswith('TV:')]
    tv = {}
    if tv_need:
        try:
            cols = ['close', 'change']
            j = net.tv_scan({'symbols': {'tickers': tv_need}, 'columns': cols}, market='global')
            for r in net.tv_rows(j, cols):
                tv[r['_s']] = r
        except Exception as e:
            print(f'  [index] TV 실패: {e}')
    jpx = {}
    prev_map = {x['n']: x for x in (prev or [])}
    out = []
    for name, cands in INDICES:
        got = None
        for c in cands:
            if c.startswith('TV:'):
                t = tv.get(c[3:])
                if t and t.get('close') is not None:
                    got = {'s': c, 'n': name, 'p': t['close'], 'ch': t.get('change'), 'src': 'TradingView'}
            elif c.startswith('JPX:'):
                try:
                    if c not in jpx:
                        jpx[c] = net.jpx_index(c[4:])
                    if jpx[c]:
                        got = {'s': c, 'n': name, 'p': jpx[c][0], 'ch': jpx[c][1], 'src': 'JPX'}
                except Exception as e:
                    print(f'  [index] JPX 실패: {e}')
                    jpx[c] = None
            else:
                r = q.get(c)
                if r and r.get('regularMarketPrice') is not None:
                    got = {'s': c, 'n': name, 'p': r['regularMarketPrice'], 'ch': r.get('regularMarketChangePercent'),
                           'src': 'Yahoo'}
            if got:
                break
        if got:
            if name == '원/100엔' and got['p'] and got['p'] < 50:     # KRW/JPY(원/엔) → 원/100엔
                got['p'] = got['p'] * 100
            out.append(got)
        elif name in prev_map:
            out.append(dict(prev_map[name], stale=True))
    status['indices'] = f'{sum(1 for x in out if not x.get("stale"))}/{len(INDICES)}'
    return out


def jpykrw(idx, prev_fx):
    """원/엔 (1엔당 원). 지수 카드의 원/100엔 → 없으면 이전 값."""
    for x in idx:
        if x['n'] == '원/100엔' and x.get('p') and 500 < x['p'] < 1500 and not x.get('stale'):
            return float(x['p']) / 100
    return prev_fx or 9.3


def usdjpy(idx):
    for x in idx:
        if x['n'] == '엔/달러' and x.get('p') and 80 < x['p'] < 250:
            return float(x['p'])
    return 150.0


# ───────────────────────────────────────────── 유니버스 스냅샷
TV_COLS = ['name', 'description', 'close', 'change', 'high', 'low', 'volume', 'market_cap_basic',
           'price_earnings_ttm', 'dividends_yield_current', 'sector', 'industry',
           'price_52_week_high', 'price_52_week_low', 'High.3M', 'Low.3M',
           'Perf.W', 'Perf.1M', 'Perf.3M', 'Perf.YTD', 'type', 'subtype', 'currency']
SAFE_COLS = ['name', 'description', 'close', 'change', 'high', 'low', 'volume', 'market_cap_basic',
             'price_earnings_ttm', 'dividends_yield_current', 'sector', 'industry',
             'price_52_week_high', 'price_52_week_low', 'Perf.W', 'Perf.1M', 'Perf.3M', 'Perf.YTD']


def _tv_universe(min_mcap):
    """TV 스캐너(일본). 필터/컬럼이 거부되면 단계적으로 줄여서 다시 시도."""
    flt_full = [{'left': 'exchange', 'operation': 'equal', 'right': 'TSE'},
                {'left': 'market_cap_basic', 'operation': 'egreater', 'right': min_mcap},
                {'left': 'type', 'operation': 'in_range', 'right': ['stock']},
                {'left': 'is_primary', 'operation': 'equal', 'right': True}]
    flt_min = flt_full[:2]
    last = None
    for flt, cols in ((flt_full, TV_COLS), (flt_min, TV_COLS), (flt_min, SAFE_COLS)):
        try:
            j = net.tv_scan({'filter': flt, 'options': {'lang': 'en'}, 'markets': ['japan'],
                             'symbols': {'query': {'types': []}, 'tickers': []},
                             'columns': cols, 'sort': {'sortBy': 'market_cap_basic', 'sortOrder': 'desc'},
                             'range': [0, 4000]}, market='japan')
            rows = net.tv_rows(j, cols)
            if len(rows) > 50:
                return rows
            last = RuntimeError(f'TV 결과가 너무 적음 {len(rows)}')
        except Exception as e:
            last = e
            print(f'  [TV] 필터 {len(flt)}개·컬럼 {len(cols)}개 실패: {e} {getattr(e, "body", "")[:200]}')
    raise last


def _tv_local_names(codes):
    """일본어 회사명(헤드라인 매칭·표시용). 실패해도 무방."""
    out = {}
    for col in ('local_description', 'description'):
        try:
            j = net.tv_scan({'symbols': {'tickers': ['TSE:' + c for c in codes]}, 'columns': [col],
                             'options': {'lang': 'ja'}}, market='japan')
            for r in net.tv_rows(j, [col]):
                v = r.get(col)
                if v and re.search(r'[぀-ヿ一-鿿]', v):
                    out[r['_s'].split(':')[-1]] = v
            if len(out) > len(codes) * 0.3:
                return out
        except Exception as e:
            print(f'  [TV 일본어명] {col} 실패(무시): {str(e)[:80]}')
    return out


def _tv_extra(codes):
    """보조 컬럼(차기 FY EPS 컨센서스). 실패해도 무방."""
    cols = ['earnings_per_share_forecast_next_fy']
    try:
        j = net.tv_scan({'symbols': {'tickers': ['TSE:' + t for t in codes]}, 'columns': cols}, market='japan')
        return {r['_s'].split(':')[-1]: r for r in net.tv_rows(j, cols)}
    except Exception as e:
        print(f'  [TV extra] 실패(무시): {e}')
        return {}


_SUFFIX = re.compile(r'\b(common stock|ordinary shares?|inc\.?|corp\.?|corporation|holdings?|ltd\.?|limited|plc|'
                     r'co\.?|company|group|kabushiki kaisha|k\.k\.|the)\b', re.I)


def base_name(desc):
    s = _SUFFIX.sub(' ', desc or '')
    s = re.sub(r'[^\w&\- ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


_JA_SUFFIX = re.compile(r'(株式会社|\(株\)|（株）|ホールディングス|グループ本社|フィナンシャルグループ|グループ|HD$)')


def ja_short(name):
    return _JA_SUFFIX.sub('', name or '').strip(' ・')


def snapshot(min_mcap, status, univ_cache_path, usdjpy_rate=150.0):
    """→ list[dict] 각 종목 스냅샷(시총은 엔화). TV 실패 시 캐시 유니버스 + Yahoo quote."""
    rows = None
    try:
        # 시총 단위 점검: 엔화 기준 필터 결과가 적거나 최대 시총이 3조 미만이면 달러로 온 것
        # → 달러 기준 필터로 다시 받아 엔화로 환산
        conv, raw = 1.0, None
        try:
            raw = _tv_universe(min_mcap)
        except Exception as e:
            print(f'  [TV] 엔화 기준 조회 실패/부족: {e}')
        mx = max((r.get('market_cap_basic') or 0) for r in raw) if raw else 0
        if not raw or mx < 3e12:
            print(f'  [TV] 시총 최대 {mx:.3g} → 달러 단위로 보고 달러 기준 재조회')
            raw = _tv_universe(min_mcap / usdjpy_rate)
            mx = max((r.get('market_cap_basic') or 0) for r in raw) if raw else 0
            if mx < 3e12:
                conv = usdjpy_rate
                status['mcap_unit'] = f'TV 시총 USD → 엔 환산({usdjpy_rate:.1f})'
        rows = []
        for r in raw:
            t = r.get('name')
            if not t or (r.get('subtype') or '') in ('preferred', 'warrant', 'right', 'unit'):
                continue
            if r.get('close') is None or r.get('high') is None or r.get('low') is None:
                continue
            mc = r.get('market_cap_basic')
            rows.append({'t': t, 'n': r.get('description') or t, 'sec': r.get('sector'), 'ind': r.get('industry'),
                         'c': r['close'], 'h': r['high'], 'l': r['low'], 'ch': r.get('change'),
                         'v': r.get('volume'), 'mc': mc * conv if mc else None,
                         'pe': r.get('price_earnings_ttm'), 'dy': r.get('dividends_yield_current'),
                         'h52': r.get('price_52_week_high'), 'l52': r.get('price_52_week_low'),
                         'h3m': r.get('High.3M'), 'l3m': r.get('Low.3M'),
                         'pw': r.get('Perf.W'), 'p1m': r.get('Perf.1M'), 'p3m': r.get('Perf.3M'),
                         'pytd': r.get('Perf.YTD'), 'src': 'TV'})
        rows = [r for r in rows if (r.get('mc') or 0) >= min_mcap * 0.98]
        status['universe'] = f'TradingView {len(rows)}종목'
    except Exception as e:
        print(f'[universe] TradingView 실패 → Yahoo 폴백: {e}')
        rows = None

    if rows is None:
        base_rows = None
        if os.path.exists(univ_cache_path):
            try:
                base_rows = json.load(open(univ_cache_path, encoding='utf-8'))['rows']
            except Exception:
                base_rows = None
        if not base_rows:
            raise RuntimeError('TradingView 실패 + 캐시 유니버스 없음 (첫 실행은 TradingView 가 필요)')
        q = net.y_quote([ysym(x['t']) for x in base_rows])
        rows = []
        for x in base_rows:
            r = q.get(ysym(x['t']))
            if not r or r.get('regularMarketPrice') is None:
                continue
            mc = r.get('marketCap')
            if mc and mc < min_mcap:
                continue
            rows.append({'t': x['t'], 'n': r.get('longName') or x.get('n'), 'sec': x.get('sec'), 'ind': x.get('ind'),
                         'jn': x.get('jn'), 'c': r.get('regularMarketPrice'),
                         'h': r.get('regularMarketDayHigh') or r.get('regularMarketPrice'),
                         'l': r.get('regularMarketDayLow') or r.get('regularMarketPrice'),
                         'ch': r.get('regularMarketChangePercent'),
                         'v': r.get('regularMarketVolume'), 'mc': mc, 'pe': r.get('trailingPE'), 'dy': None,
                         'h52': r.get('fiftyTwoWeekHigh'), 'l52': r.get('fiftyTwoWeekLow'),
                         'h3m': None, 'l3m': None, 'pw': None, 'p1m': None, 'p3m': None, 'pytd': None, 'src': 'Yahoo'})
        rows = [r for r in rows if r['h'] is not None and r['l'] is not None]
        status['universe'] = f'Yahoo 폴백 {len(rows)}종목 (TV 실패)'
        if len(rows) < 50:
            raise RuntimeError('Yahoo 폴백 유니버스도 부족')

    # 일본어명: 캐시 → TV(ja) → 대표 종목 사전
    prev_jn = {}
    if os.path.exists(univ_cache_path):
        try:
            prev_jn = {x['t']: x.get('jn') for x in json.load(open(univ_cache_path, encoding='utf-8'))['rows'] if x.get('jn')}
        except Exception:
            pass
    need = [r['t'] for r in rows if not r.get('jn') and r['t'] not in prev_jn]
    fresh = _tv_local_names(need) if need else {}
    for r in rows:
        r['jn'] = r.get('jn') or prev_jn.get(r['t']) or fresh.get(r['t']) or (ja_alias(r['t']) or [None])[0]
        r['ko'] = ko_name(r['t'])
        r['th'] = theme_of(r['t'], r.get('sec'), r.get('ind'))
    status['names'] = f"일본어명 {sum(1 for r in rows if r.get('jn'))}/{len(rows)} · 한글명 {sum(1 for r in rows if r.get('ko'))}"
    json.dump({'updated': datetime.now(timezone.utc).isoformat(timespec='seconds'),
               'rows': [{'t': r['t'], 'n': r['n'], 'jn': r.get('jn'), 'sec': r.get('sec'), 'ind': r.get('ind'),
                         'mc': r.get('mc')} for r in rows]},
              open(univ_cache_path, 'w', encoding='utf-8'), ensure_ascii=False)
    return rows


# ───────────────────────────────────────────── 일봉 캐시
KEEP_BARS = 300


def ysym(t):
    return t if t.endswith('.T') else t + '.T'


def _fetch_hist(t):
    try:
        ch = net.y_chart(ysym(t), '1y', '1d', tries=4)
        if ch['t']:
            return t, {'t': ch['t'], 'h': ch['h'], 'l': ch['l'], 'c': ch['c']}, 'yahoo'
    except Exception:
        pass
    try:
        st = net.stooq_daily(t)
        if st:
            return t, st, 'stooq'
    except Exception:
        pass
    return t, None, None


def update_history(rows, cal, session, hist_path, status, budget_sec=600, workers=4):
    """캐시에 오늘 바를 붙이고, 끊기거나 의심스러운 종목은 1년치를 다시 받는다."""
    H = {}
    if os.path.exists(hist_path):
        try:
            H = json.load(open(hist_path, encoding='utf-8')).get('s', {})
        except Exception as e:
            print(f'  [hist] 캐시 손상 → 새로 시작: {e}')
    try:
        si = cal.index(session)
        prev_sess = cal[si - 1] if si > 0 else None
    except ValueError:
        prev_sess = cal[-1] if cal and cal[-1] < session else None

    need = []
    for r in rows:
        t = r['t']
        h = H.get(t)
        if not h or not h.get('t'):
            need.append(t)
            continue
        last = h['t'][-1]
        if last == session:
            base_i = len(h['t']) - 2
        elif last == prev_sess:
            base_i = len(h['t']) - 1
        else:
            need.append(t)
            continue
        if base_i < 0:
            need.append(t)
            continue
        # 전일 종가 정합성 검사 (분할·오류 감지)
        if r.get('ch') is not None and r['c']:
            exp_prev = r['c'] / (1 + r['ch'] / 100.0)
            cp = h['c'][base_i]
            if cp and abs(exp_prev / cp - 1) > 0.025:
                need.append(t)
                continue
        if last == session:
            h['h'][-1], h['l'][-1], h['c'][-1] = r['h'], r['l'], r['c']
        else:
            h['t'].append(session); h['h'].append(r['h']); h['l'].append(r['l']); h['c'].append(r['c'])

    got, src_cnt, t0 = 0, {}, time.time()
    if need:
        print(f'  [hist] 재수집 {len(need)}종목')
        snap = {r['t']: r for r in rows}
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_fetch_hist, t): t for t in need}
            for f in as_completed(futs):
                t, data, src = f.result()
                if data:
                    r = snap[t]
                    if data['t'][-1] < session:
                        data['t'].append(session); data['h'].append(r['h']); data['l'].append(r['l']); data['c'].append(r['c'])
                    elif data['t'][-1] == session:
                        data['h'][-1], data['l'][-1], data['c'][-1] = r['h'], r['l'], r['c']
                    H[t] = data
                    got += 1
                    src_cnt[src] = src_cnt.get(src, 0) + 1
                if time.time() - t0 > budget_sec:
                    print('  [hist] 시간 예산 초과 → 남은 종목은 근사치로')
                    for ff in futs:
                        ff.cancel()
                    break
    for t, h in H.items():
        for k in ('t', 'h', 'l', 'c'):
            h[k] = h[k][-KEEP_BARS:]
        h['h'] = [round(x, 4) for x in h['h']]
        h['l'] = [round(x, 4) for x in h['l']]
        h['c'] = [round(x, 4) for x in h['c']]
    os.makedirs(os.path.dirname(hist_path), exist_ok=True)
    json.dump({'v': 1, 'session': session, 's': H}, open(hist_path, 'w', encoding='utf-8'), separators=(',', ':'))
    status['history'] = f'캐시 {len(rows) - len(need)} + 재수집 {got}/{len(need)} {src_cnt or ""}'.strip()
    return H


# ───────────────────────────────────────────── 신고가 / 신저가
def _ret(c, n):
    if len(c) > n and c[-1 - n]:
        return (c[-1] / c[-1 - n] - 1) * 100
    return None


def classify(rows, H, session, krw_per_jpy):
    """각 종목에 52주/60일 신고·신저가 플래그와 수익률을 붙인다. 시총(억원) = 시총(엔) × 원/엔."""
    year0 = session[:4] + '-01-01'
    for r in rows:
        h = H.get(r['t'])
        r.update(nh52=False, nl52=False, nh60=False, nl60=False, young=False, approx=False)
        r['mck'] = round(r['mc'] * krw_per_jpy / 1e8) if r.get('mc') else None
        if h and h['t'] and h['t'][-1] == session and len(h['t']) >= 21:
            hh, ll, cc = h['h'], h['l'], h['c']
            p52h, p52l = hh[-246:-1], ll[-246:-1]       # 도쿄는 연 245거래일 안팎
            p60h, p60l = hh[-60:-1], ll[-60:-1]
            r['young'] = len(hh) - 1 < 235
            if len(p52h) >= 60:
                r['nh52'] = hh[-1] > max(p52h)
                r['nl52'] = ll[-1] < min(p52l)
            if len(p60h) >= 40:
                r['nh60'] = hh[-1] > max(p60h)
                r['nl60'] = ll[-1] < min(p60l)
            r['hi52v'] = max(hh[-246:]); r['lo52v'] = min(ll[-246:])
            r['r1w'] = _ret(cc, 5); r['r1m'] = _ret(cc, 20); r['r3m'] = _ret(cc, 61)
            base = [c for t, c in zip(h['t'], cc) if t < year0]
            r['ytd'] = (cc[-1] / base[-1] - 1) * 100 if base else None
            r['offhi'] = (cc[-1] / r['hi52v'] - 1) * 100 if r['hi52v'] else None
            r['spark'] = [round(x, 2) for x in cc[-60:]]
        else:
            r['approx'] = True
            if r.get('h52'):
                r['nh52'] = r['h'] >= r['h52'] * 0.9995
            if r.get('l52'):
                r['nl52'] = r['l'] <= r['l52'] * 1.0005
            if r.get('h3m'):
                r['nh60'] = r['h'] >= r['h3m'] * 0.9995
            if r.get('l3m'):
                r['nl60'] = r['l'] <= r['l3m'] * 1.0005
            r['hi52v'] = r.get('h52'); r['lo52v'] = r.get('l52')
            r['r1w'] = r.get('pw'); r['r1m'] = r.get('p1m'); r['r3m'] = r.get('p3m'); r['ytd'] = r.get('pytd')
            r['offhi'] = (r['c'] / r['h52'] - 1) * 100 if r.get('h52') else None
    return rows


# ───────────────────────────────────────────── 밸류에이션 (리스트 종목)
def _num(x):
    try:
        x = float(x)
        return x if x == x and abs(x) != float('inf') else None
    except (TypeError, ValueError):
        return None


def valuations(rows_by_t, tickers, status):
    q = net.y_quote([ysym(t) for t in tickers])
    extra = {}
    miss_f = [t for t in tickers if _num((q.get(ysym(t)) or {}).get('forwardPE')) is None]
    if miss_f:
        extra = _tv_extra(miss_f)
    ok = 0
    for t in tickers:
        r = rows_by_t[t]
        y = q.get(ysym(t)) or {}
        if y:
            ok += 1
        price = r['c']
        pe = _num(r.get('pe'))
        if pe is None:
            pe = _num(y.get('trailingPE'))
        eps_t = _num(y.get('epsTrailingTwelveMonths'))
        r['pe'] = round(pe, 1) if pe and pe > 0 else ('neg' if (eps_t is not None and eps_t <= 0) else None)
        fpe = _num(y.get('forwardPE'))
        eps_f = _num(y.get('epsForward'))
        if fpe is None:
            e2 = _num((extra.get(t) or {}).get('earnings_per_share_forecast_next_fy'))
            if e2:
                eps_f = e2
                fpe = price / e2 if e2 > 0 else None
        r['fpe'] = round(fpe, 1) if fpe and fpe > 0 else ('neg' if (eps_f is not None and eps_f <= 0) else None)
        dy = _num(r.get('dy'))
        if dy is None:
            rate = _num(y.get('dividendRate')) or _num(y.get('trailingAnnualDividendRate'))
            dy = rate / price * 100 if rate and price else (0.0 if y else None)
        r['dy'] = round(dy, 2) if dy is not None else None
        if not r.get('mc') and _num(y.get('marketCap')):
            r['mc'] = _num(y.get('marketCap'))
        r['ename'] = y.get('longName') or y.get('shortName') or r['n']
        r['earn'] = y.get('earningsTimestamp')
    status['valuation'] = f'Yahoo quote {ok}/{len(tickers)}' + (f', TV 보조 {len(extra)}' if extra else '')


# ───────────────────────────────────────────── ETF 성과
def _etf_one(sym):
    ch = net.y_chart(sym, '1y', '1d', tries=4)
    c, t = ch['c'], ch['t']
    if len(c) < 30:
        return None
    y0 = [x for d, x in zip(t, c) if d < t[-1][:4] + '-01-01']
    return {'s': sym, 'last': t[-1], 'p': round(c[-1], 2), 'd1': _ret(c, 1), 'w1': _ret(c, 5), 'm1': _ret(c, 20),
            'm3': _ret(c, 61), 'ytd': (c[-1] / y0[-1] - 1) * 100 if y0 else None,
            'spark': [round(x, 2) for x in c[-60:]]}


def etf_perf(status):
    syms = list(dict.fromkeys(list(THEME_ETF.values()) + [s for s, _ in EXTRA_ETFS]))
    out = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for f in as_completed([ex.submit(_etf_one, s) for s in syms]):
            try:
                r = f.result()
                if r:
                    out[r['s']] = r
            except Exception as e:
                print(f'  [etf] 실패: {e}')
    miss = [s for s in syms if s not in out]
    if miss:   # TV 폴백 (기간수익률만)
        cols = ['name', 'close', 'change', 'Perf.W', 'Perf.1M', 'Perf.3M', 'Perf.YTD']
        try:
            j = net.tv_scan({'symbols': {'tickers': ['TSE:' + s.replace('.T', '') for s in miss]}, 'columns': cols},
                            market='japan')
            for r in net.tv_rows(j, cols):
                s = r['_s'].split(':')[-1] + '.T'
                if s in miss and s not in out:
                    out[s] = {'s': s, 'p': r['close'], 'd1': r['change'], 'w1': r['Perf.W'],
                              'm1': r['Perf.1M'], 'm3': r['Perf.3M'], 'ytd': r['Perf.YTD'], 'spark': []}
        except Exception as e:
            print(f'  [etf] TV 폴백 실패: {e}')
    status['etf'] = f'{len(out)}/{len(syms)}'
    return out

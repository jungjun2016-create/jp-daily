# -*- coding: utf-8 -*-
"""뉴스·소셜 수집 — NHK·Nikkei Asia·Japan Times·Bloomberg RSS, Google News(일본어 테마 검색), Yahoo 종목 뉴스, Reddit."""
import html
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import net
from themes import THEMES

FEEDS = [
    ('NHK', 'https://www3.nhk.or.jp/rss/news/cat5.xml'),
    ('Google News', 'https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ja&gl=JP&ceid=JP:ja'),
    ('Nikkei Asia', 'https://asia.nikkei.com/rss/feed/nar'),
    ('Japan Times', 'https://www.japantimes.co.jp/business/feed/'),
    ('Bloomberg', 'https://feeds.bloomberg.com/markets/news.rss'),
    ('Bloomberg', 'https://feeds.bloomberg.com/technology/news.rss'),
    ('CNBC', 'https://www.cnbc.com/id/19832390/device/rss/rss.html'),
    ('Investing.com', 'https://www.investing.com/rss/news_25.rss'),
]
# 영문 피드는 일본 관련 기사만 남긴다
JP_HINT = re.compile(r'\b(japan|japanese|nikkei|topix|tokyo|boj|bank of japan|yen|osaka|takaichi|ueda|kishida|ishiba)\b', re.I)

# 테마별 구글뉴스 검색어 (일본어, 최근 1일)
GN_QUERY = {
    'semis': '半導体株', 'elec': '電子部品 株価', 'wires': '電線株 データセンター', 'autos': '自動車株',
    'machinery': '機械株 ロボット', 'heavy': '防衛関連株', 'trading': '商社株', 'banks': '銀行株 日銀',
    'finance': '保険株 証券株', 'realestate': '不動産株', 'retail': 'インバウンド関連株', 'games': 'ゲーム株',
    'internet': 'ソフトバンクグループ 株価', 'telecom': '通信株', 'pharma': '製薬株', 'medtech': '医療機器 株価',
    'foods': '食品株', 'chem': '化学株', 'steel': '鉄鋼株 非鉄', 'energy': '石油株 原油',
    'power': '電力株 原発', 'transport': '海運株',
}
GN_MARKET = ['日経平均 終値', '東証 大引け', '東証 ストップ高', '年初来高値 銘柄', 'Nikkei stocks', 'Japan stocks']

_TAG = re.compile(r'<[A-Za-z/!][^>]*>')    # '<8035>' 같은 종목코드 표기는 지우지 않는다


def _clean(s):
    return re.sub(r'\s+', ' ', html.unescape(_TAG.sub(' ', s or ''))).strip()


def _when(s):
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        try:
            return datetime.fromisoformat(s.replace('Z', '+00:00'))
        except Exception:
            return None


def parse_rss(raw, source):
    out = []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return out
    for it in root.iter():
        tag = it.tag.rsplit('}', 1)[-1]
        if tag not in ('item', 'entry'):
            continue
        g = {}
        for ch in it:
            k = ch.tag.rsplit('}', 1)[-1]
            if k == 'link' and ch.get('href'):
                g['link'] = ch.get('href')
            elif k not in g:
                g[k] = (ch.text or '').strip()
        title = _clean(g.get('title'))
        link = g.get('link') or g.get('guid')
        if not title or not link:
            continue
        src = source
        if source == 'Google News' and g.get('source'):
            src = _clean(g.get('source'))
        elif source == 'Google News' and ' - ' in title:
            title, src = title.rsplit(' - ', 1)
        ts = _when(g.get('pubDate') or g.get('published') or g.get('updated'))
        out.append({'t': title, 'u': link, 's': src, 'ts': ts.isoformat(timespec='minutes') if ts else None,
                    'd': _clean(g.get('description') or g.get('summary'))[:300]})
    return out


def _feed(src_url):
    src, url = src_url
    try:
        return parse_rss(net.fetch(url, tries=2, timeout=20), src)
    except Exception as e:
        print(f'  [rss] {src} 실패: {str(e)[:90]}')
        return None


def fresh(items, hours=36):
    lim = datetime.now(timezone.utc) - timedelta(hours=hours)
    out = []
    for x in items:
        if not x.get('ts'):
            out.append(x)
            continue
        try:
            if datetime.fromisoformat(x['ts']) >= lim:
                out.append(x)
        except Exception:
            out.append(x)
    return out


def headlines(status, tickers_for_yahoo=()):
    jobs = list(FEEDS)
    gn = lambda q, lang: 'https://news.google.com/rss/search?' + urllib.parse.urlencode(
        {'q': q + ' when:1d', **({'hl': 'ja', 'gl': 'JP', 'ceid': 'JP:ja'} if lang == 'ja' else
                                 {'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'})})
    for key, q in GN_QUERY.items():
        jobs.append(('Google News', gn(q, 'ja'), key))
    for q in GN_MARKET:
        jobs.append(('Google News', gn(q, 'en' if q.isascii() else 'ja')))
    for t in tickers_for_yahoo:
        jobs.append(('Yahoo Finance', f'https://feeds.finance.yahoo.com/rss/2.0/headline?s={t}&region=US&lang=en-US',
                     '$' + t.replace('.T', '')))
    res, ok, fail = [], 0, 0

    def run(job):
        src, url = job[0], job[1]
        items = _feed((src, url))
        return job, items

    with ThreadPoolExecutor(max_workers=6) as ex:
        for job, items in ex.map(run, jobs):
            if items is None:
                fail += 1
                continue
            ok += 1
            tag = job[2] if len(job) > 2 else None
            english = job[0] in ('Bloomberg', 'CNBC', 'Investing.com')
            for x in items[:25]:
                if english and not JP_HINT.search(x['t'] + ' ' + (x.get('d') or '')[:200]):
                    continue
                if tag and tag.startswith('$'):
                    x['tick'] = [tag[1:]]
                elif tag:
                    x['gth'] = tag
                res.append(x)
    # 중복 제거 (제목 정규화)
    seen, out = set(), []
    for x in res:
        k = re.sub(r'[\s\W_]', '', x['t'].lower())[:60]
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    out = fresh(out)
    out.sort(key=lambda x: x.get('ts') or '', reverse=True)
    status['news'] = f'피드 {ok}/{ok + fail} 성공, 헤드라인 {len(out)}건'
    return out


# ─────────────────────────────────────────────── 매칭
_GENERIC_EN = {'japan', 'nippon', 'tokyo', 'osaka', 'mitsubishi', 'mitsui', 'sumitomo', 'daiwa', 'japanese',
               'holdings', 'group', 'corporation', 'company', 'industries', 'electric', 'financial', 'trust'}
_GENERIC_JA = {'日本', '東京', '大阪', '三菱', '三井', '住友', '大和', '日立', '東洋', '中央', 'グループ', 'ホールディングス'}


def build_name_index(rows, top=600):
    """회사명 → 종목코드. 일본어 약칭(사전·TV 일본어명)과 영문명(대형주)을 함께 쓴다."""
    from market import base_name, ja_short
    from themes import ja_alias
    idx = []
    for r in sorted(rows, key=lambda r: -(r.get('mc') or 0))[:top]:
        names = set(ja_alias(r['t']))
        js = ja_short(r.get('jn') or '')
        if js:
            names.add(js)
        for nm in names:
            if len(nm) >= 2 and nm not in _GENERIC_JA and not (nm.isascii() and len(nm) < 3):
                pat = re.escape(nm) if not nm.isascii() else r'\b' + re.escape(nm) + r'\b'
                idx.append((re.compile(pat), r['t']))
        en = base_name(r.get('ename') or r['n'])
        first = en.split(' ')[0] if en else ''
        if len(first) >= 5 and first.lower() not in _GENERIC_EN:
            idx.append((re.compile(r'\b' + re.escape(first) + r"(?:'s)?\b", re.I), r['t']))
    return idx


# "<7203>" "（7203）" "【285A】" "7203.T" "TSE: 7203" 형식의 코드 표기
_TK = re.compile(r'(?:[<＜(（【\[]\s*(\d{3}[0-9A-Z])\s*[>＞)）】\]])|(?:\b(\d{3}[0-9A-Z])\.T\b)|(?:\bTSE\s*:\s*(\d{3}[0-9A-Z])\b)')


def tag_items(items, idx, universe_set, theme_of_ticker):
    for x in items:
        tk = set(x.get('tick') or [])
        text = x['t']
        for m in _TK.finditer(text + ' ' + (x.get('d') or '')[:160]):
            c = next(g for g in m.groups() if g)
            if c in universe_set:
                tk.add(c)
        for rx, t in idx:
            if rx.search(text):
                tk.add(t)
        x['tick'] = sorted(tk)[:5]
        th = set(theme_of_ticker[t] for t in x['tick'] if t in theme_of_ticker)
        low = ' ' + text.lower() + ' '
        for key, _, _, kws in THEMES:
            if any(k in low for k in kws):
                th.add(key)
        if x.get('gth'):
            th.add(x['gth'])
        x['th'] = sorted(th)
    return items


# ─────────────────────────────────────────────── 소셜
def reddit_social(status):
    """Reddit 일본 주식 관련 인기글. (일본 개인투자자 커뮤니티·X 는 공개 API 가 없어 직접 수집하지 않는다)"""
    out = {'ape': [], 'posts': [], 'st': []}
    hint = re.compile(r'(nikkei|topix|japan|japanese|yen|boj|tokyo|7203|sony|toyota|softbank|nintendo)', re.I)
    jobs = [('JapanFinance', 'https://www.reddit.com/r/JapanFinance/top.json?t=day&limit=15', False),
            ('JapanStocks', 'https://www.reddit.com/r/JapanStocks/top.json?t=week&limit=15', False),
            ('stocks', 'https://www.reddit.com/r/stocks/search.json?q=japan&restrict_sr=1&sort=top&t=week&limit=15', True),
            ('investing', 'https://www.reddit.com/r/investing/search.json?q=japan&restrict_sr=1&sort=top&t=week&limit=15', True)]
    for sub, url, need_hint in jobs:
        for u in (url, url.replace('www.reddit.com', 'old.reddit.com')):
            try:
                raw = net.fetch(u, tries=1, timeout=15, headers={'User-Agent': 'jp-daily-dashboard/1.0 (by u/jpdaily)'})
                j = __import__('json').loads(raw.decode('utf-8', 'replace'))
                for c in (j.get('data') or {}).get('children') or []:
                    d = c.get('data') or {}
                    t = _clean(d.get('title'))
                    if d.get('stickied') or (need_hint and not hint.search(t)):
                        continue
                    out['posts'].append({'sub': sub, 't': t, 'sc': d.get('score'), 'cm': d.get('num_comments'),
                                         'u': 'https://www.reddit.com' + (d.get('permalink') or '')})
                break
            except Exception as e:
                print(f'  [reddit] r/{sub} 실패: {str(e)[:60]}')
        time.sleep(0.5)
    out['posts'].sort(key=lambda p: -(p.get('sc') or 0))
    out['posts'] = out['posts'][:20]
    status['social'] = f"Reddit 글 {len(out['posts'])}"
    return out

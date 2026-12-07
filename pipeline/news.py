#!/usr/bin/env python3
"""뮤킷 뉴스 — 매일 08:00 한 장 카드에 실을 줄을 고른다.

  python3 pipeline/news.py [YYYY-MM-DD]          줄 뽑아 출력
  python3 pipeline/news.py --count [YYYY-MM-DD]  실을 수 있는 줄 수만 출력

줄은 research/news_industry.csv (수집일,내용,출처) 에서 온다. 사람이(제작 세션이) 확인해 적은 줄만 싣는다.
운영자 지시(2026-11-29):
- 한 번 나간 소식은 다시 싣지 않는다(pipeline/news_seen.py 장부 · 지난 카드 대조, 기간 제한 없음).
- 모자란 채로 내지 않는다 — 08:00 전까지 자료를 더 찾아 채운다.
"""
import csv, json, os, re, sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news_seen

N_LINES = 9            # 한 장에 싣는 줄 수
MIN_LINES = 7          # 이보다 적으면 08:00 전까지 더 찾는다(news.yml 대기 조건)
OVERSEAS_MIN = 5       # 해외 소식 최소 줄 수
FRESH_DAYS = 3         # 수집 후 며칠까지 싣나
SOURCES = {}
PHOTOS = {}   # 줄 → (사진 경로, 크레딧) — research/news_industry.csv 의 '사진'·'크레딧' 열

KST = timezone(timedelta(hours=9))
REL = ('오늘', '내일', '모레', '어제', '이번 주', '이번주', '다음 주', '지난주')
bare = lambda t: re.sub(r'<[^>]+>', '', t or '')

def build(d0):
    try:
        rows = list(csv.DictReader(open('research/news_industry.csv', encoding='utf-8')))
    except FileNotFoundError:
        rows = []
    keys, srcs = news_seen.used_before(d0)
    ok = []
    for r in rows:
        line, src, day = r.get('내용', ''), (r.get('출처') or '').strip(), r.get('수집일', '')
        try:
            dd = date.fromisoformat(day)
        except Exception:
            continue
        if dd > d0 or dd + timedelta(days=FRESH_DAYS) < d0:
            continue
        if not src or any(w in bare(line) for w in REL):
            continue
        if news_seen.is_used(line, src, keys, srcs):
            print('   이미 나간 소식 — 뺀다:', bare(line)[:50], file=sys.stderr); continue
        if news_seen.past_dated(line, d0):
            print('   날짜가 지난 소식 — 뺀다:', bare(line)[:50], file=sys.stderr); continue
        ok.append(r)
    # 같은 줄이 두 번 적혔으면 하나만
    seen, uniq = set(), []
    for r in sorted(ok, key=lambda r: r['수집일'], reverse=True):
        k = news_seen.key(r['내용'])
        if k not in seen:
            seen.add(k); uniq.append(r)
    dom = [r for r in uniq if r['내용'].startswith(('🇰🇷', '🚫'))]
    ovs = [r for r in uniq if r not in dom]
    n_ovs = min(len(ovs), max(OVERSEAS_MIN, N_LINES - len(dom)))
    pick = ovs[:n_ovs] + dom[:N_LINES - n_ovs]
    pick += [r for r in ovs[n_ovs:]][:N_LINES - len(pick)]
    # 사진이 있는 소식을 앞으로(표지 사진 = 목록 01번)
    has = lambda r: bool((r.get('사진') or '').strip()) and os.path.exists((r.get('사진') or '').strip())
    pick = [r for r in pick if has(r)] + [r for r in pick if not has(r)]
    for r in pick:
        SOURCES[r['내용']] = r['출처']
        ph = (r.get('사진') or '').strip()
        if ph and os.path.exists(ph):
            PHOTOS[r['내용']] = (ph, (r.get('크레딧') or '').strip())
    return [r['내용'] for r in pick]

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a[:2] == '20']
    d0 = date.fromisoformat(args[0]) if args else datetime.now(KST).date()
    lines = build(d0)
    if '--count' in sys.argv:
        print(len(lines)); sys.exit(0)
    print(f'# 뮤킷 뉴스 {d0:%-m월 %-d일} — {len(lines)}줄')
    for i, l in enumerate(lines, 1):
        print(f'{i:2}. {l}')

#!/usr/bin/env python3
"""발행 전 점검 — 지침서(DOCTRINE.md) 10절 체크리스트 중 글만 보고 확인할 수 있는 것.

  python3 pipeline/post_check.py queue/2026-12-17/slot2 ...

걸리면 종료 코드 1로 막는다. 경고만 하는 점검은 지키지 않게 된다(지침서 10절).
2026-12-16 측정: 12월 46건 중 「뮤킷 한 줄」 0건, 팔로우 유도 0건.
"""
import json, os, re, sys, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = datetime.timezone(datetime.timedelta(hours=9))

# 장비 글로 치는 표시 — 지침서 1절: 장비 뉴스는 전체 발행의 3분의 1 이하
GEAR_HINT = re.compile(r'KIT\s*\d|장비|신제품|출시|스펙|믹서|마이크|스피커|앰프|인터페이스|헤드폰|플러그인')
# 장비가 아닌 고정 코너
NON_GEAR = re.compile(r'뮤킷 뉴스|공간의 소리|무대 체크|이번 주 공연|소리의 기본|THIS WEEK')


def is_gear(post):
    if post.get('corner') in ('공간의 소리', '무대 체크', '이번 주 공연', '소리의 기본'):
        return False
    cap = post.get('caption') or ''
    head = cap.split('\n')[0]
    if NON_GEAR.search(head):
        return False
    return bool(GEAR_HINT.search(head))


def gear_share(days=30, extra=0):
    """최근 days 일 동안 올린 글 중 장비 글의 비율."""
    cut = (datetime.datetime.now(KST) - datetime.timedelta(days=days)).strftime('%Y-%m-%d')
    n = g = 0
    for pj in glob.glob(os.path.join(ROOT, 'queue', '*', 'slot*', 'post.json')):
        day = os.path.basename(os.path.dirname(os.path.dirname(pj)))
        if day < cut or not re.match(r'\d{4}-\d\d-\d\d$', day):
            continue
        if not os.path.exists(os.path.join(os.path.dirname(pj), 'posted.json')):
            continue
        try:
            post = json.load(open(pj, encoding='utf-8'))
        except Exception:
            continue
        n += 1
        g += 1 if is_gear(post) else 0
    n += extra
    g += extra
    return (g / n if n else 0.0), g, n


def check(slot_dir):
    pj = os.path.join(slot_dir, 'post.json')
    if not os.path.exists(pj):
        return []
    try:
        post = json.load(open(pj, encoding='utf-8'))
    except Exception as e:
        return ['post.json 을 읽지 못했다: %s' % e]
    cap = post.get('caption') or ''
    bad = []
    if not (post.get('one_line') or re.search(r'뮤킷 한 줄', cap)):
        bad.append('한 줄 판단이 없다 — post.json 에 one_line 을 넣거나 캡션에 「뮤킷 한 줄」을 적는다 (지침서 3·10절)')
    if not re.search(r'(출처|Source)\s*[:：]|https?://', cap):
        bad.append('출처가 없다 — 어디서 가져온 소식인지와 발표 날짜를 적는다 (지침서 4절)')
    if is_gear(post):
        share, g, n = gear_share(extra=1)
        if share > 1 / 3 and n >= 9:
            bad.append('장비 글이 최근 30일 %d/%d (%.0f%%) 이 된다 — 3분의 1을 넘는다. '
                       '공간의 소리·무대 체크·이번 주 공연으로 돌린다 (지침서 1·10절)'
                       % (g, n, share * 100))
    return bad


if __name__ == '__main__':
    dirs = sys.argv[1:]
    if not dirs:
        day = datetime.datetime.now(KST).strftime('%Y-%m-%d')
        dirs = sorted(glob.glob(os.path.join(ROOT, 'queue', day, 'slot*')))
    blocking = []
    for d in dirs:
        if not os.path.isdir(d) or os.path.exists(os.path.join(d, 'posted.json')):
            continue
        name = '%s/%s' % (os.path.basename(os.path.dirname(d)), os.path.basename(d))
        try:
            bad = check(d)
        except Exception as e:
            bad = ['점검기가 터졌다 (%s: %s) — 눈으로 확인하기 전에는 올리지 않는다'
                   % (type(e).__name__, e)]
        for x in bad:
            print('::error::[%s] %s' % (name, x))
            blocking.append(name)
    if blocking:
        print('::error::발행 전 점검에서 막혔다: ' + ', '.join(sorted(set(blocking))))
        sys.exit(1)
    print('점검 통과')

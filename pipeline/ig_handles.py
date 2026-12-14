#!/usr/bin/env python3
"""공식 인스타그램 계정 장부 — research/ig_seed.csv → research/ig_accounts.csv

후보 계정(장부의 '후보계정' + 공식 홈페이지에 걸린 instagram.com 링크)을
인스타그램 Graph API business_discovery로 하나씩 조회해 '공식'인지 확인한다.
  - 계정의 웹사이트 주소가 공식 홈페이지 도메인과 같으면 확인(웹사이트 일치)
  - 아니면 계정 이름·소개에 브랜드 이름(또는 별칭)이 있고 팔로워 1,000명 이상이면 확인(이름 일치)
확인된 계정만 run_slot.py가 자동 태그·공동 게시 초대에 쓴다.
GitHub Actions(IG_TOKEN, IG_USER_ID)에서 돈다.
"""
import csv, json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
SEED, OUT = 'research/ig_seed.csv', 'research/ig_accounts.csv'
TOK, UID = os.environ.get('IG_TOKEN', ''), os.environ.get('IG_USER_ID', '')
B = 'https://graph.facebook.com/v21.0'
ERRS = 0
import urllib.error
SKIP = {'p', 'reel', 'reels', 'explore', 'stories', 'accounts', 'tv', 'about', 'developer', 'legal', 'direct', 'instagram'}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(1_500_000).decode('utf-8', 'ignore')


def from_homepage(dom):
    found = []
    for u in (f'https://www.{dom}/', f'https://{dom}/'):
        try:
            h = get(u)
        except Exception:
            continue
        for m in re.findall(r'instagram\.com/([A-Za-z0-9_.]{2,30})', h):
            m = m.strip('.').lower()
            if m not in SKIP and m not in found:
                found.append(m)
        if found:
            break
    return found


def lookup(handle):
    f = f'business_discovery.username({handle}){{username,name,biography,website,followers_count}}'
    url = f'{B}/{UID}?' + urllib.parse.urlencode({'fields': f, 'access_token': TOK})
    try:
        d = json.loads(get(url))
        return d.get('business_discovery')
    except urllib.error.HTTPError as e:
        global ERRS
        if ERRS < 3:
            ERRS += 1
            print('  조회 오류', handle, e.code, e.read()[:300].decode('utf-8', 'ignore'))
        return None
    except Exception as e:
        return None


def root(d):
    d = (d or '').lower()
    d = re.sub(r'^https?://', '', d).split('/')[0]
    d = re.sub(r'^(www|kr|ko|en|global|us)\.', '', d)
    return d


def main():
    if not (TOK and UID):
        print('IG_TOKEN / IG_USER_ID 없음 — 건너뜀')
        return
    seed = list(csv.DictReader(open(SEED, encoding='utf-8')))
    old = {}
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT, encoding='utf-8')):
            old[r['이름']] = r
    out, ok = [], 0
    for s in seed:
        names = [s['이름']] + [a for a in s['별칭'].split('|') if a]
        cands = [c.strip().lstrip('@').lower() for c in s['후보계정'].split('|') if c.strip()]
        if s['종류'] == '브랜드' or not cands:
            for c in from_homepage(s['홈페이지']):
                if c not in cands:
                    cands.append(c)
        best = None
        home = from_homepage(s['홈페이지']) if s['종류'] != '브랜드' else [c for c in cands if c not in [x.strip().lstrip('@').lower() for x in s['후보계정'].split('|')]]
        if s['종류'] == '브랜드':
            home = from_homepage(s['홈페이지'])
        # 1순위: 공식 홈페이지에 직접 걸린 인스타그램 링크(후보와 같으면 그것, 아니면 첫 링크)
        if home:
            pick = next((h for h in home if h in cands), None) or (home[0] if s['종류'] == '브랜드' else None)
            if pick:
                best = {'계정': pick, '팔로워': '', '검증근거': '공식 홈페이지 링크'}
        for c in ([] if best else cands[:6]):
            d = lookup(c)
            time.sleep(0.4)
            if not d:
                continue
            site_ok = root(s['홈페이지']) and root(s['홈페이지']).split('.')[0] in root(d.get('website', ''))
            text = (d.get('name', '') + ' ' + d.get('biography', '')).lower()
            name_ok = any(n.lower() in text for n in names if len(n) >= 2) and (d.get('followers_count') or 0) >= 1000
            if site_ok or name_ok:
                best = {'계정': d['username'], '팔로워': d.get('followers_count', ''),
                        '검증근거': '웹사이트 일치' if site_ok else '이름 일치'}
                break
        row = {'이름': s['이름'], '별칭': s['별칭'], '종류': s['종류'], '나라': s['나라'],
               '계정': '', '팔로워': '', '검증근거': '확인 안 됨', '확인일': datetime.now(KST).strftime('%Y-%m-%d')}
        if best:
            row.update(best); ok += 1
        elif s['이름'] in old and old[s['이름']].get('계정'):
            row = old[s['이름']]          # 이번에 조회가 실패해도 지난번 확인값은 유지
        out.append(row)
        print(f"  {s['이름']:<24} {row['계정'] or '-':<26} {row['팔로워']!s:>9} {row['검증근거']}")
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['이름', '별칭', '종류', '나라', '계정', '팔로워', '검증근거', '확인일'])
        w.writeheader(); w.writerows(out)
    print(f'확인된 공식 계정 {sum(1 for r in out if r["계정"])}/{len(out)}')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""레퍼런스 엔진 — SPACE·SYSTEM 코너용 '공간 사례' 창고를 매일 채운다.

research/news_feed.csv(매일 2회 수집)에서 설치 사례·공간 기사를 골라 기사 본문을 열고,
대표 사진 주소, 본문 사진 수, 사진 크레딧 문장, 등장 브랜드, 공간 유형을 뽑아
research/references.csv에 쌓는다. 사진 파일은 받지 않는다(주소와 크레딧만 기록).

크레딧 등급
  A = 브랜드·설치사·공간이 배포한 사진(courtesy/press/브랜드명) → 크레딧 그대로 쓸 수 있음
  P = 사진가 저작물(Photography by …, 撮影) → 사용 허락 필요
  C = 크레딧은 있으나 판단 필요
  U = 크레딧 없음 → 쓰지 않거나 도면으로 대신
"""
import csv, html, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
FEED = 'research/news_feed.csv'
OUT = 'research/references.csv'
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
MAX_FETCH = 140
UA = {'User-Agent': 'Mozilla/5.0 (MUKITmagazineBot/1.0; +https://www.instagram.com/mukitmag/)'}

INSTALL = re.compile(r"install|upgrade|chooses|selects|deploys|equips|powers|outfits|transform|"
                     r"renovat|retrofit|opens|reopen|case stud|venue|arena|stadium|theat(?:re|er)|"
                     r"concert hall|opera|church|cathedral|hotel|bar\b|club|restaurant|store|flagship|"
                     r"boutique|museum|gallery|studio|campus|university|school|theme park|casino|cruise|"
                     r"installiert|setzt auf|ausgestattet|installe|équipe|導入|採用|設置|納入|改修|"
                     r"설치|구축|도입|개관|오픈", re.I)
SOUND = re.compile(r"sound|audio|acoustic|speaker|listening|music|hi-?fi|vinyl|record|dj\b|concert|"
                   r"loudspeaker|amplif|klang|lautsprecher|enceinte|音|オーディオ|スピーカー|リスニング|"
                   r"음향|오디오|스피커|리스닝|사운드|LP|바이닐|음악", re.I)
VERB = re.compile(r"install|upgrade|chooses|selects|deploys|equips|powers|outfits|transform|moderni[sz]|"
                  r"renovat|retrofit|relies on|specif|kits out|fitted|inside the|case stud|walkthrough|"
                  r"(?-i:\bat (?:the )?[A-Z])|installiert|setzt auf|ausgestattet|installe|équipe|導入|採用|設置|納入|改修|"
                  r"설치|구축|도입|개관", re.I)
SPACE_T = re.compile(r"listening|hi-?fi|vinyl|record (?:bar|store|shop)|music (?:venue|bar|room|hall)|"
                     r"concert hall|auditorium|recording studio|sound|audio|speaker|acoustic|jazz|dj\b|club\b|"
                     r"nightclub|opera|theat(?:re|er)|音楽|ジャズ|喫茶|オーディオ|リスニング|ホール|"
                     r"리스닝|LP|음악|공연장|콘서트홀|오디오|스튜디오|사운드|재즈", re.I)
STRONG = re.compile(r"loudspeaker|speakers?\b|listening|acoustic|sound system|audio|hi-?fi|amplifier|"
                    r"turntable|vinyl|lautsprecher|enceinte|スピーカー|オーディオ|음향|스피커|오디오", re.I)
TYPES = [('바·클럽·식음', r"listening bar|\bbars?\b|\bclub\b|nightclub|restaurant|café|cafe|lounge|kissa|喫茶|バー|리스닝|LP바|카페|클럽|레스토랑"),
         ('호텔', r"hotel|resort|ホテル|호텔|리조트"),
         ('리테일', r"store|retail|flagship|boutique|shop|mall|showroom|매장|스토어|플래그십|쇼룸"),
         ('공연장', r"theat(?:re|er)|concert hall|opera|arena|stadium|venue|amphitheat|auditorium|festival|ホール|劇場|공연장|콘서트홀|극장|아레나"),
         ('예배', r"church|cathedral|chapel|worship|mosque|temple|교회|성당"),
         ('전시', r"museum|gallery|exhibition|installation art|sound art|美術館|미술관|갤러리|전시"),
         ('스튜디오', r"studio|mastering|post-production|スタジオ|스튜디오"),
         ('교육', r"campus|university|college|school|대학|학교"),
         ('업무', r"office|meeting room|boardroom|conference|headquarters|workplace|회의실|사옥"),
         ('테마파크', r"theme park|attraction|immersive|planetarium|zoo|aquarium|테마파크")]
BRANDS = ['L-Acoustics', 'd&b', 'Meyer Sound', 'Martin Audio', 'Genelec', 'JBL', 'Bose', 'Shure',
          'Sennheiser', 'Q-SYS', 'QSC', 'Biamp', 'Symetrix', 'Crestron', 'AMX', 'Extron', 'Allen & Heath',
          'Yamaha', 'DiGiCo', 'Avid', 'Funktion-One', 'Void', 'K-array', 'Adamson', 'Coda Audio', 'NEXO',
          'RCF', 'EAW', 'Danley', 'Fohhn', 'Outline', 'Powersoft', 'Lab.gruppen', 'Clear-Com', 'Riedel',
          'Dante', 'Audinate', 'Klipsch', 'McIntosh', 'Bowers & Wilkins', 'B&W', 'KEF', 'Focal', 'PMC',
          'ATC', 'Kii', 'Neumann', 'Tannoy', 'TAD', 'Pioneer', 'AlphaTheta', 'Technics', 'Devialet',
          'Sonos', 'Bang & Olufsen', 'Ojas', 'Fyne', 'Harbeth', 'Altec', 'Western Electric', 'Ampex',
          'Holoplot', 'Spatial', 'TiMax', 'Amadeus', 'Kling & Freitag', 'Turbosound', 'Electro-Voice',
          'Renkus-Heinz', 'Community', 'Atlas', 'Apart', 'Audac', 'Ateis', 'TOA', 'Panasonic', 'Sony']

CREDIT = re.compile(r"(?:(?:photo(?:graph)?s?|images?|pictures?|fotos?|bilder?|crédits? photos?|写真|撮影)"
                    r"\s*(?:credit|courtesy(?: of)?|by|von|par|:|：|©|–|-)\s*[^<\n|]{2,80}"
                    r"|courtesy of [^<\n|]{2,70}|©\s*[^<\n|]{2,60})", re.I)
TAGS = re.compile(r'<[^>]+>')


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read(1_500_000).decode('utf-8', 'ignore')


FOOTER = re.compile(r'publishing|all rights reserved|limited|\bltd\b|\binc\b|gmbh|media group|privacy|cookie|'
                    r'quay house|ambury|registered|company number', re.I)


def real_credits(credits):
    return [c for c in credits if not (c.startswith('©') and (FOOTER.search(c) or re.search(r'(?:19|20)\d\d', c)))
            and not FOOTER.search(c[:60])]


def grade(credits, brands, title=''):
    credits = real_credits(credits)
    t = ' '.join(credits).lower()
    if not t:
        # 사진 크레딧이 없는 업계지 기사 — 제목에 브랜드가 있으면 보도자료 기반(B): 브랜드 원본 보도자료에서 사진을 찾는다
        tb = [b for b in brands if b.lower() in title.lower()]
        return 'B' if tb else 'U'
    if re.search(r"what hi-?fi|musicradar|guitar world|future|sound on sound|t3\\b|techradar|the verge|wired", t):
        return 'M'      # 매체가 직접 찍은 사진 — 쓰지 않는다(사진가 사진처럼 허락 필요)
    if re.search(r'getty|shutterstock|alamy|istock|adobe stock|reuters|\bap photo|afp|unsplash', t):
        return 'X'      # 스톡·통신사 사진 — 쓰지 않는다
    if 'courtesy' in t or 'press' in t or 'supplied' in t or any(b.lower() in t for b in brands):
        return 'A'
    if re.search(r'photograph|photography|撮影|fotograf', t):
        return 'P'
    return 'C'


def scan(row):
    try:
        h = get(row['링크'])
    except Exception as e:
        return None
    og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', h) or \
         re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image', h)
    clean = re.sub(r'<(script|style|nav|header|footer|aside|form|noscript|svg)\b.*?</\1>', ' ', h, flags=re.S | re.I)
    m = re.search(r'<article.*?</article>', clean, re.S | re.I)
    body = m.group(0) if m else clean
    imgs = {u for u in re.findall(r'<img[^>]+src=["\']([^"\']+\.(?:jpe?g|png|webp)[^"\']*)', body, re.I)
            if not re.search(r'logo|icon|avatar|sprite|banner|ads?/|placeholder|1x1', u, re.I)}
    text = html.unescape(TAGS.sub(' ', body))
    text = re.sub(r'\s+', ' ', text)
    credits = []
    nocode = re.sub(r'<(script|style|noscript|svg)\b.*?</\1>', ' ', h, flags=re.S | re.I)
    for c in CREDIT.findall(html.unescape(TAGS.sub('\n', nocode))):
        if re.search(r'[{};]|image-|webp|\.jpg|\.png', c):
            continue
        c = re.sub(r'\s+', ' ', c).strip()
        if c and c not in credits and len(credits) < 4:
            credits.append(c[:100])
    brands = [b for b in BRANDS if re.search(r'(?<![A-Za-z])' + re.escape(b) + r'(?![A-Za-z])', text)]
    if row['분야'] in ('공간', '아카이브') and len(STRONG.findall(text)) < 3:
        return None      # 공간 기사인데 장비·청취 이야기가 거의 없다
    kind = next((k for k, p in TYPES if re.search(p, row['제목'], re.I)), None) or \
           next((k for k, p in TYPES if re.search(p, text[:2500], re.I)), '기타')
    return {
        '수집일': datetime.now(KST).strftime('%Y-%m-%d'),
        '발행일': row['발행일'] or (re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', h) or [None, ''])[1], '나라': row['지역'], '매체': row['매체'], '유형': kind,
        '제목': row['제목'], '링크': row['링크'],
        '대표사진': (og.group(1) if og else row.get('이미지', '')) or '',
        '본문사진수': len(imgs), '크레딧': ' | '.join(real_credits(credits)),
        '크레딧등급': grade(credits, brands, row['제목']), '브랜드': ', '.join(brands[:8]),
        '상태': '후보',
    }


# 과거 설치 사례 아카이브 — 매 실행마다 매체별로 몇 페이지씩 거슬러 올라간다
ARCHIVES = [
    # (나라, 매체, 목록 주소(page 자리 {n}), 기사 주소 정규식, 마지막 페이지)
    ('영국', 'Installation', 'https://www.installation-international.com/case-studies/page/{n}',
     r'^https://www\.installation-international\.com/case-studies/[a-z0-9-]{15,}/?$', 140),
    ('미국', 'AV Network', 'https://www.avnetwork.com/installations/page/{n}',
     r'^https://www\.avnetwork\.com/(?!.*(?:/page/|tag/|author/))(?:[a-z0-9-]+/){1,3}[a-z0-9]+(?:-[a-z0-9]+){3,}/?$', 80),
    ('국제', 'Mondo*dr', 'https://www.mondodr.com/category/magazine/installations/page/{n}/',
     r'^https://www\.mondodr\.com/(?!.*(?:category/|/page/|tag/|author/))(?:[a-z0-9-]+/){0,4}[a-z0-9]+(?:-[a-z0-9]+){3,}/?$', 60),
]
STATE = 'research/refs_archive_state.json'
PAGES_PER_RUN = 5


def crawl_archives(seen):
    import json
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    out = []
    for region, name, tpl, pat, last in ARCHIVES:
        n = st.get(name, 1)
        for _ in range(PAGES_PER_RUN):
            if n > last:
                break
            try:
                h = get(tpl.format(n=n))
            except Exception as e:
                print(f'  아카이브 {name} p{n} 실패 {type(e).__name__}')
                break
            got = {}
            for href, inner in re.findall(r'<a[^>]+href=["\']([^"\'#?]+)["\'][^>]*>(.*?)</a>', h, re.S | re.I):
                if href.startswith('/'):
                    href = re.match(r'https?://[^/]+', tpl).group(0) + href
                if not re.match(pat, href):
                    continue
                t = re.sub(r'\s+', ' ', html.unescape(TAGS.sub(' ', inner))).strip()
                if len(t) > len(got.get(href, '')):
                    got[href] = t
            for href, t in got.items():
                if href in seen:
                    continue
                seen.add(href)
                if not t:
                    t = href.rstrip('/').rsplit('/', 1)[-1].replace('-', ' ')
                out.append({'수집일': datetime.now(KST).strftime('%Y-%m-%d'), '발행일': '', '지역': region,
                            '분야': '아카이브', '매체': name, '제목': t[:200], '링크': href, '이미지': ''})
            n += 1
        st[name] = n
        print(f'  아카이브 {name}: 다음 페이지 {n}/{last}')
    json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=1)
    return out


def main():
    rows = list(csv.DictReader(open(FEED, encoding='utf-8')))
    have = []
    if os.path.exists(OUT):
        have = list(csv.DictReader(open(OUT, encoding='utf-8')))
    for r in have:
        cr = [c.strip() for c in r.get('크레딧', '').split(' | ') if c.strip()]
        br = [b.strip() for b in r.get('브랜드', '').split(',') if b.strip()]
        r['크레딧'] = ' | '.join(real_credits(cr))
        if r.get('상태', '후보') == '후보':
            r['크레딧등급'] = grade(cr, br, r.get('제목', ''))
    seen = {r['링크'] for r in have}
    cut = (datetime.now(KST) - timedelta(days=DAYS)).strftime('%Y-%m-%d')
    cand = []
    for r in rows:
        if r['링크'] in seen or (r.get('발행일') or r['수집일'])[:10] < cut:
            continue
        f, t = r['분야'], r['제목']
        if f in ('사례', '설계통합') and VERB.search(t):
            cand.append(r)
        elif f == '공간' and SPACE_T.search(t):
            cand.append(r)
        elif f in ('프로오디오', '하이파이', '공통') and VERB.search(t):
            cand.append(r)
    # 최신 기사 먼저, 남는 자리에 아카이브(오래된 설치 사례)
    arch = crawl_archives(set(seen) | {r['링크'] for r in cand})
    cand = cand[:MAX_FETCH] + arch[:max(0, MAX_FETCH + 60 - len(cand))]
    with ThreadPoolExecutor(8) as ex:
        found = [x for x in ex.map(scan, cand) if x]
    # 크레딧을 못 읽고 저장된 줄(U)은 남는 자리만큼 다시 읽는다
    room = max(0, 60 - len(found))
    redo = [r for r in have if r.get('크레딧등급') == 'U' and r.get('상태') == '후보' and not r.get('재확인')][:room]
    if redo:
        fake = [{'링크': r['링크'], '분야': '재확인', '제목': r['제목'], '발행일': r['발행일'],
                 '지역': r['나라'], '매체': r['매체'], '이미지': r['대표사진']} for r in redo]
        with ThreadPoolExecutor(8) as ex:
            again = {x['링크']: x for x in ex.map(scan, fake) if x}
        for r in redo:
            x = again.get(r['링크'])
            if x:
                for k in ('대표사진', '본문사진수', '크레딧', '크레딧등급', '브랜드', '유형', '발행일'):
                    r[k] = x[k] or r.get(k, '')
            r['재확인'] = 'Y'
        print(f'크레딧 재확인 {len(redo)}건 → A {sum(1 for r in redo if r["크레딧등급"]=="A")}건')
    fields = ['수집일', '발행일', '나라', '매체', '유형', '제목', '링크', '대표사진', '본문사진수',
              '크레딧', '크레딧등급', '브랜드', '상태', '재확인']
    allrows = have + found
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for r in allrows:
            for k in fields:
                r.setdefault(k, '')
            w.writerow(r)
    from collections import Counter
    print(f'후보 {len(cand)}건 확인 → 새 레퍼런스 {len(found)}건 · 창고 {len(allrows)}건')
    print('등급', dict(Counter(r['크레딧등급'] for r in found)))
    print('유형', dict(Counter(r['유형'] for r in found)))
    print('나라', dict(Counter(r['나라'] for r in found)))
    for r in found:
        if r['크레딧등급'] == 'A':
            print(f"- [A·{r['유형']}·{r['나라']}] {r['제목'][:80]} | {r['크레딧'][:60]}")


if __name__ == '__main__':
    main()

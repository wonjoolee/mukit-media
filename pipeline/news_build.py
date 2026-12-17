#!/usr/bin/env python3
"""뮤킷 뉴스 한 장을 끝까지 만든다 — 줄 고르기 → 카드 → 스토리 → 릴스 → 캡션.

  python3 pipeline/news_build.py queue/2026-11-30/slot1 [YYYY-MM-DD]

매일 08:00(슬롯1) 게시. GitHub Actions(news.yml) 또는 제작 세션에서 돈다.
"""
import json, os, re, subprocess, sys
from datetime import date, datetime, timedelta, timezone
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news, news_card, news_reel, news_seen

WD = ['월', '화', '수', '목', '금', '토', '일']
TAGS = '#뮤킷뉴스 #프로오디오 #음향장비 #악기 #홈레코딩'
strip = lambda s: re.sub(r'<[^>]+>', '', s)

def shot(html, out, w, h):
    subprocess.run(['node', '-e', f'''
const {{chromium}}=require('playwright');
(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:{w},height:{h}}}}});
await p.goto('file://{os.path.abspath(html)}');await p.waitForTimeout(800);
await p.locator('#s1').screenshot({{path:'{out}.png'}});await b.close();}})()'''], check=True)
    Image.open(out + '.png').convert('RGB').save(out, 'JPEG', quality=92)
    os.remove(out + '.png')

def domain(src):
    m = re.search(r'([a-z0-9-]+\.)+[a-z]{2,}', (src or '').lower())
    return m.group(0).replace('www.', '') if m else (src or '').split(' ')[0]

def main(outdir, d0):
    lines = news.build(d0)
    if not lines:
        raise SystemExit('뮤킷 뉴스: 실을 줄이 없다 — research/news_industry.csv 를 채울 것')
    os.makedirs(outdir, exist_ok=True)
    os.makedirs('data/latest', exist_ok=True)
    json.dump({'date': d0.isoformat(), 'lines': lines},
              open('data/latest/news_lines.json', 'w'), ensure_ascii=False, indent=1)

    # 2026-12-17 운영자 지시: 제로그램 손 편지처럼 손 글씨 뉴스 (pipeline/assets/hand_dates.txt 의 날짜)
    # 손 편지 뒤에 사진 소식 카드를 그대로 붙인다 — 뮤킷은 사진이 꼭 들어가야 한다(2026-12-03).
    import handwritten
    hand = handwritten.enabled(d0)
    if hand:
        ph = [(i, l) + news.PHOTOS[l] for i, l in enumerate(lines, 1) if l in news.PHOTOS][:4]
        pj = []
        for k, (i, l, img, cr) in enumerate(ph):
            h = news_card.photo_card(outdir, d0, img, l, cr, i, len(lines), cover=False)
            shot(h, f'{outdir}/_ph{k}.jpg', 1200, 1500)
            os.remove(h)
            pj.append(f'{outdir}/_ph{k}.jpg')
        news_card.main(outdir, d0)   # post_check 용 kit.html 자리
        handwritten.render(outdir, d0, lines, 'mukit', photo_jpgs=pj)
    if not hand:
        news_card.main(outdir, d0)
        shot(f'{outdir}/kit.html', f'{outdir}/01.jpg', 1200, 1500)
        # 사진 소식(운영자 지시 2026-12-07 "여전히 사진이 부족해요"): 표지는 사진, 목록은 둘째 장
        ph = [(i, l) + news.PHOTOS[l] for i, l in enumerate(lines, 1) if l in news.PHOTOS][:4]
        if ph:
            os.rename(f'{outdir}/01.jpg', f'{outdir}/02.jpg')
            for k, (i, l, img, cr) in enumerate(ph):
                h = news_card.photo_card(outdir, d0, img, l, cr, i, len(lines), cover=(k == 0))
                shot(h, f'{outdir}/{1 if k == 0 else k + 2:02d}.jpg', 1200, 1500)
                os.remove(h)
            print(f'사진 카드 {len(ph)}장 (표지: {strip(ph[0][1])[:40]})')
        else:
            print('사진 소식 없음 — 목록 카드 한 장으로 나간다(사진 열을 채울 것)')
        try:
            news_card.main(outdir, d0, story=True)
            shot(f'{outdir}/story.html', f'{outdir}/story.jpg', 1200, 2050)
            os.remove(f'{outdir}/story.html')
        except Exception as e:
            print('스토리 생성 실패 — 릴스가 스토리로 올라간다:', e)
        try:
            news_reel.main(outdir, d0)
        except Exception as e:
            print('릴스 생성 실패 — 카드만 올린다:', e)

    body = [strip(l) for l in lines]
    srcs = []
    for l in lines:
        dm = domain(news.SOURCES.get(l, ''))
        if dm and dm not in srcs:
            srcs.append(dm)
    head = f'뮤킷 뉴스 {d0.month}월 {d0.day}일 {WD[d0.weekday()]}요일 🎛️'
    cap = (f'{head}\n{body[0].split(" ", 1)[-1]}\n\n'
           '프로오디오·MI·악기 업계의 국내외 소식을 매일 아침 8시, 한 장으로 모았습니다.\n\n'
           + '\n\n'.join(body) + '\n\n'
           + ('출처: ' + ' · '.join(srcs[:9]) + '\n\n' if srcs else '')
           + '저장해 두시면 장비 고를 때 꺼내 보기 좋습니다.\n\n' + TAGS)
    # 뮤킷 한 줄 — 나열 중에서 오늘 하나를 고르는 것이 편집부의 판단이다(지침서 3절).
    # 뮤킷은 소리의 매거진이므로 소리가 나는 쪽(공간·무대·공연·녹음)을 장비보다 먼저 고른다.
    SOUND = ('공연', '무대', '투어', '페스티벌', '공연장', '홀', '극장', '교회', '카페',
             '리스닝', '클럽', '라이브', '녹음', '스튜디오', '음반', '앨범', '사운드트랙',
             '공간', '음향', '콘서트', '연주', '아티스트')
    _s = [l for l in body if any(w in l for w in SOUND)]
    _pick = (_s or body or [''])[0]
    _pick = re.sub(r'^[^가-힣A-Za-z0-9]+', '', _pick).split(' — ')[0].strip()
    one_line = f'오늘 하나만 본다면 이 줄입니다. {_pick}' if _pick else None

    json.dump({'type': 'news', 'hook': 'statement', 'caption': cap, 'tags': [],
               'one_line': one_line},
              open(f'{outdir}/post.json', 'w'), ensure_ascii=False, indent=1)
    news_seen.record(d0, lines, news.SOURCES)
    print(f'MUKIT NEWS built {outdir} — {len(lines)}줄')

if __name__ == '__main__':
    d0 = (date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2
          else datetime.now(timezone(timedelta(hours=9))).date())
    main(sys.argv[1], d0)

#!/usr/bin/env python3
"""해외 스키·아웃도어 업계 소식을 RSS로 매일 긁어 모은다.

  python3 pipeline/fetch_news.py [--days 14]

결과: research/news_feed.csv (수집일,발행일,지역,매체,제목,링크)
이건 '후보 풀'이다. 뉴스 카드에 실리는 줄은 research/news_industry.csv 에
사람이 확인한 뒤 옮겨 적는다. 이 파일을 그대로 싣지 않는다.

에이전트 프록시 때문에 로컬에서는 대부분 막힌다. GitHub Actions 러너에서 돈다.
"""
import csv, os, re, sys, urllib.request, urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

DAYS = int(sys.argv[sys.argv.index('--days')+1]) if '--days' in sys.argv else 14
OUT = 'research/news_feed.csv'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; SANKIT-magazine/1.0; +https://instagram.com/sankitmag)'}

# (지역, 분야, 매체, [후보 주소...])
# 분야: 스키 · 하이킹 · 자전거 · 공통(아웃도어 업계 전반)
# 뺀 곳(403, 자동 접근 거부 — 우회하지 않는다): PlanetSKI · Snow-Forecast · ALPIN ·
#   Pinkbike · Rennrad-News. 필요하면 프레스 메일로 수신 허락을 받는다.
# (지역, 분야, 매체, [후보 주소...])
# 분야: 신스·MI · 프로오디오 · 하이파이 · 공통
# 뺀 곳(403, 자동 접근 거부 — 우회하지 않는다): Reverb · AV Magazine ·
#   AudioTechnology · rAVe Pubs. 필요하면 프레스 메일로 수신 허락을 받는다.
SOURCES = [
    # ── 설치 사례가 많은 매체 · 브랜드 뉴스룸 (레퍼런스 엔진용) ──
    ('국제', '설계통합', 'Mondo*dr',      ['https://www.mondodr.com/feeds/all', 'https://www.mondodr.com/feed']),
    ('미국', '설계통합', 'Live Design',   ['https://www.livedesignonline.com/rss.xml']),
    ('아시아', '설계통합', 'Pro AVL Asia 설치', ['html:https://www.proavl-asia.com/news-features/installation']),
    ('프랑스', '사례', 'L-Acoustics',     ['https://www.l-acoustics.com/feed/']),
    ('미국', '사례', 'Meyer Sound',       ['https://meyersound.com/feed/']),
    ('영국', '사례', 'Funktion-One',      ['https://funktion-one.com/feed/']),
    ('영국', '사례', 'Void Acoustics',    ['https://voidacoustics.com/feed/']),
    ('이탈리아', '사례', 'K-array',       ['https://www.k-array.com/feed/', 'https://www.k-array.com/en/feed/']),
    ('캐나다', '사례', 'Adamson',         ['https://adamsonsystems.com/feed/']),
    ('영국', '사례', 'Coda Audio',        ['https://codaaudio.com/feed/']),
    ('미국', '사례', 'Bose Professional', ['https://www.boseprofessional.com/en_us/news/rss']),
    ('핀란드', '사례', 'Genelec',         ['https://www.genelec.com/rss', 'https://www.genelec.com/news/rss']),
    # ── 공간 레퍼런스 (리스닝바·매장·호텔·공연장·스튜디오) — 발굴용. 사진은 크레딧 규칙을 따른다 ──
    ('영국', '공간', 'Dezeen',          ['https://www.dezeen.com/feed/']),
    ('이탈리아', '공간', 'designboom',  ['https://www.designboom.com/feed/']),
    ('미국', '공간', 'ArchDaily',       ['https://feeds.feedburner.com/Archdaily', 'https://www.archdaily.com/feed']),
    ('영국', '공간', 'Wallpaper*',      ['https://www.wallpaper.com/feeds/all', 'https://www.wallpaper.com/rss']),
    ('네덜란드', '공간', 'Frame',       ['https://frameweb.com/rss', 'https://www.frameweb.com/feed']),
    ('일본', '공간', 'Casa BRUTUS',     ['https://casabrutus.com/feed', 'https://casabrutus.com/rss']),
    ('한국', '공간', '월간 SPACE',      ['https://vmspace.com/rss/rss.html', 'https://www.vmspace.com/rss']),
    # ── AV 설계 · 시스템 통합 (Q-SYS, Symetrix, Biamp, Crestron, AMX, Extron 등) ──
    ('미국', '설계통합', 'rAVe [PUBS]',          ['https://www.ravepubs.com/feed/']),
    ('미국', '설계통합', 'Commercial Integrator', ['https://www.commercialintegrator.com/feed/']),
    ('미국', '설계통합', 'AV Network',           ['https://www.avnetwork.com/feeds/all', 'https://www.avnetwork.com/feeds.xml']),
    ('미국', '설계통합', 'Sound & Communications', ['https://www.soundandcommunications.com/feed/']),
    ('미국', '설계통합', 'AVNation',             ['https://avnation.tv/feed/', 'https://www.avnation.tv/feed/']),
    ('영국', '설계통합', 'InAVate',              ['https://www.inavateonthenet.net/rss/news', 'https://www.inavateonthenet.net/rss']),
    ('영국', '설계통합', 'AV Magazine',          ['https://www.avinteractive.com/feed/', 'https://www.avinteractive.com/rss']),
    ('영국', '설계통합', 'Installation',         ['https://www.installation-international.com/feeds/all', 'https://www.installation-international.com/feed']),
    ('독일', '설계통합', 'Professional System',  ['https://www.professional-system.de/feed/']),
    # ── 신스 · MI(악기) ──
    ('국제', '신스MI',   'Synth Anatomy',      ['https://www.synthanatomy.com/feed']),
    ('국제', '신스MI',   'Synthtopia',         ['https://www.synthtopia.com/feed/']),
    ('독일', '신스MI',   'gearnews',           ['https://www.gearnews.com/feed/']),
    ('영국', '신스MI',   'MusicRadar',         ['https://www.musicradar.com/feeds/articletype/news',
                                                'https://www.musicradar.com/rss']),
    ('영국', '신스MI',   'MusicTech',          ['https://musictech.com/feed/']),
    ('국제', '신스MI',   'CDM',                ['https://cdm.link/feed/']),

    # ── 프로오디오 · 설치 ──
    ('영국', '프로오디오', 'Sound On Sound',    ['https://www.soundonsound.com/rss.xml',
                                                'https://www.soundonsound.com/feed']),
    ('미국', '프로오디오', 'Mix',               ['https://www.mixonline.com/feed']),
    ('미국', '프로오디오', 'Pro Sound News',    ['https://www.prosoundnetwork.com/rss.xml',
                                                'https://www.prosoundnetwork.com/feed/']),
    ('영국', '프로오디오', 'Production Expert', ['https://www.production-expert.com/production-expert-1?format=rss']),
    ('영국', '프로오디오', 'Installation',      ['https://www.installation-international.com/feed']),
    ('미국', '프로오디오', 'audioXpress',       ['https://audioxpress.com/rss']),

    # ── 하이파이 ──
    ('영국', '하이파이', 'What Hi-Fi?',         ['https://www.whathifi.com/rss']),
    ('미국', '하이파이', 'Stereophile',         ['https://www.stereophile.com/rss/index.rss',
                                                'https://www.stereophile.com/feed']),
    ('국제', '하이파이', 'Darko.Audio',         ['https://darko.audio/feed/']),

    # ── 공통(업계·유통·M&A) ──
    ('미국', '공통',    'MI Trade News',        ['https://www.musicincmag.com/feed',
                                                'https://www.mmrmagazine.com/feed']),

    # ── 한국 ──
    # ── 아시아 (운영자 지정 2026-11-05: Pro AVL Asia 등 아시아 프로AV 매체를 넓게) ──
    # Pro AVL Asia는 RSS가 없어 기사 목록 HTML을 읽는다('html:' 접두어).
    ('아시아', '프로오디오', 'Pro AVL Asia',     ['html:https://www.proavl-asia.com/news-features/audio']),
    ('아시아', '프로오디오', 'e-Tech Asia',      ['https://www.e-techasia.com/feed/', 'https://e-techasia.com/feed/']),
    ('아시아', '프로오디오', 'Systems Integration Asia', ['https://www.systemsintegrationasia.com/feed/',
                                                       'https://systemsintegrationasia.com/feed/']),
    # ── 나라별 확장 (운영자 지시 2026-12-06: 일본·영국·중국·독일·미국·호주·프랑스 등 넓게, 이미지도 꼭) ──
    # 영국
    ('영국', '프로오디오', 'Audio Media International', ['https://audiomediainternational.com/feed/']),
    ('영국', '프로오디오', 'TPi',               ['https://www.tpimagazine.com/feed/']),
    ('영국', '신스MI',   'Guitar World',        ['https://www.guitarworld.com/feeds/all', 'https://www.guitarworld.com/rss']),
    ('영국', '신스MI',   'Guitarist',           ['https://www.guitarworld.com/guitarist/feeds/all']),
    # 미국
    ('미국', '프로오디오', 'ProSoundWeb',       ['https://www.prosoundweb.com/feed/']),
    ('미국', '프로오디오', 'FOH',               ['https://fohonline.com/feed/']),
    ('미국', '신스MI',   'Premier Guitar',      ['https://www.premierguitar.com/feeds/feed.rss', 'https://www.premierguitar.com/rss']),
    ('미국', '하이파이', 'Sound & Vision',      ['https://www.soundandvision.com/rss.xml', 'https://www.soundandvision.com/feed']),
    # 독일
    ('독일', '신스MI',   'AMAZONA.de',          ['https://www.amazona.de/feed/']),
    ('독일', '신스MI',   'bonedo',              ['https://www.bonedo.de/feed/', 'https://www.bonedo.de/artikel/feed/']),
    ('독일', '프로오디오', 'Sound&Recording',    ['https://www.soundandrecording.de/feed/']),
    ('독일', '프로오디오', 'Production Partner', ['https://www.production-partner.de/feed/']),
    ('독일', '신스MI',   'delamar',             ['https://www.delamar.de/feed/']),
    # 프랑스
    ('프랑스', '신스MI', 'Audiofanzine',        ['https://fr.audiofanzine.com/news/a.rss.xml', 'https://fr.audiofanzine.com/rss/news.xml']),
    ('프랑스', '프로오디오', 'Sonovision',      ['https://www.sonovision.com/feed/']),
    # 호주
    ('호주', '신스MI',   'Mixdown',             ['https://mixdownmag.com.au/feed/', 'https://www.mixdownmag.com.au/feed/']),
    ('호주', '프로오디오', 'CX Network',        ['https://www.cxnetwork.com.au/feed/']),
    ('호주', '하이파이', 'StereoNET',           ['https://www.stereo.net.au/rss', 'https://www.stereonet.com/feed']),
    # 일본
    ('일본', '하이파이', 'AV Watch',            ['https://av.watch.impress.co.jp/data/rss/1.0/avw/feed.rdf']),
    ('일본', '신스MI',   'DTMステーション',      ['https://www.dtmstation.com/feed', 'https://www.dtmstation.com/feed/']),
    ('일본', '하이파이', 'PHILE WEB',           ['https://www.phileweb.com/rss.php', 'https://www.phileweb.com/news/rss.xml']),
    ('일본', '프로오디오', 'Sound & Recording',  ['https://www.snrec.jp/feed/', 'https://snrec.jp/feed/']),
    ('일본', '신스MI',   'Guitar magazine WEB', ['https://guitarmagazine.jp/feed/']),
    ('일본', '프로오디오', 'PRONEWS',           ['https://jp.pronews.com/feed', 'https://jp.pronews.com/feed/']),
    # 중국(중국어 매체는 RSS가 드물다 — 영문 아시아 매체 Pro AVL Asia·e-Tech Asia의 중국 기사로 보완)
    ('중국', '하이파이', 'AudioApp 音频应用',    ['https://www.audioapp.cn/rss.php', 'https://www.audioapp.cn/portal.php?mod=rss']),
    # 국내 주력은 RSS가 아니라 네이버 뉴스 검색이다(pipeline/fetch_news_kr.py).
    ('한국', '공통',    '연합뉴스 문화',         ['https://www.yna.co.kr/rss/culture.xml']),
    ('한국', '공통',    '연합뉴스 산업',         ['https://www.yna.co.kr/rss/industry.xml']),
]

# ── 잡음 거르기 ───────────────────────────────────────────────────────
# 커머스 글. "deal" 한 단어로 거르면 진짜 업계 뉴스가 같이 날아가므로
# 상거래 표현만 콕 집는다.
DROP = ('black friday', 'cyber monday', 'gift guide', 'best gifts', 'holiday gift',
        '% off', 'discount code', 'coupon', 'deals:', 'deal of the day', 'on sale',
        'best deals', 'deals for', '블랙프라이데이')

# 종합 매체는 우리 주제가 제목에 있어야 받는다.
NEED = {
    '연합뉴스 문화': ('음향', '오디오', '악기', '신디사이저', '기타', '피아노', '스피커',
                    '공연장', '콘서트', '페스티벌', '녹음', '스튜디오', '앰프', '마이크'),
    '연합뉴스 산업': ('음향', '오디오', '악기', '스피커', '헤드폰', '이어폰', '음악',
                    '삼익', '영창', '커즈와일', '야마하'),
}


def keep(name, title):
    t = title.lower()
    if any(d in t for d in DROP):
        return False
    need = NEED.get(name)
    if need and not any(k in title for k in need):
        return False
    return True


def txt(e, *tags):
    for t in tags:
        x = e.find(t)
        if x is not None:
            if x.text and x.text.strip():
                return x.text.strip()
            if t.endswith('link') and x.get('href'):
                return x.get('href')
    return ''

def when(s):
    if not s: return None
    try: return parsedate_to_datetime(s)
    except Exception: pass
    for f in ('%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d'):
        try:
            d = datetime.strptime(s.strip()[:len(f)+6 if '%z' in f else len(s.strip())], f)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except Exception: continue
    return None

MONTHS = {m: i for i, m in enumerate(['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'], 1)}


def pull_html(url):
    """RSS가 없는 매체(Pro AVL Asia): 기사 목록 HTML에서 제목·링크·날짜를 읽는다."""
    import html as _h
    from urllib.parse import urljoin
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        h = r.read().decode('utf-8', 'ignore')
    out = []
    for m in re.finditer(r'<h3 class="article-title[^"]*">\s*<a href="([^"]+)">(.*?)</a>.*?<span class="date">([^<]+)</span>', h, re.S):
        link, title, d = m.group(1), _h.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip(), m.group(3).strip()
        pub = None
        mm = re.match(r'(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})', d)
        if mm:
            pub = datetime(int(mm.group(3)), MONTHS[mm.group(2).lower()], int(mm.group(1)), tzinfo=timezone.utc)
        mi = re.search(r"href=\"%s\" style=\"background:url\('([^']+)'" % re.escape(link), h)
        out.append((pub, re.sub(r'\s+', ' ', title), urljoin(url, link), urljoin(url, mi.group(1)) if mi else ''))
    return out


def pull(url):
    if url.startswith('html:'):
        return pull_html(url[5:])
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        root = ET.fromstring(r.read())
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    out = []
    for it in root.iter():
        tag = it.tag.split('}')[-1]
        if tag not in ('item', 'entry'):
            continue
        title = txt(it, 'title', '{http://www.w3.org/2005/Atom}title')
        link = txt(it, 'link', '{http://www.w3.org/2005/Atom}link')
        if not link:
            l = it.find('{http://www.w3.org/2005/Atom}link')
            link = l.get('href') if l is not None else ''
        pub = when(txt(it, 'pubDate', 'published', 'updated',
                       '{http://www.w3.org/2005/Atom}published',
                       '{http://www.w3.org/2005/Atom}updated'))
        title = re.sub(r'\s+', ' ', title).strip()
        if title and link:
            out.append((pub, title, link.strip(), image_of(it)))
    return out


def image_of(it):
    """기사 대표 사진 주소: media:content / media:thumbnail / enclosure / 본문 첫 <img>."""
    for e in it.iter():
        tag = e.tag.split('}')[-1]
        if tag in ('content', 'thumbnail') and e.get('url') and re.search(r'\.(jpe?g|png|webp)', e.get('url'), re.I):
            return e.get('url')
        if tag == 'enclosure' and (e.get('type') or '').startswith('image') and e.get('url'):
            return e.get('url')
    for e in it.iter():
        if e.text and '<img' in e.text:
            m = re.search(r'<img[^>]+src=["\']([^"\']+)', e.text)
            if m:
                return m.group(1)
    return ''

def main():
    today = datetime.now(timezone.utc).date()
    cut = datetime.now(timezone.utc) - timedelta(days=DAYS)

    old = []
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            old = list(csv.DictReader(f))
    seen = {r['링크'] for r in old}

    fresh, report = [], []
    for region, field, name, urls in SOURCES:
        items, why = None, ''
        for u in urls:
            try:
                items = pull(u)
                if items:
                    break
                why = '항목 0개'
            except Exception as e:
                why = f'{type(e).__name__} {str(e)[:50]}'
        if not items:
            report.append(f'  {name:<22} 실패  {why}')
            continue
        n = 0
        dropped = 0
        for pub, title, link, img in items[:30]:
            if pub and pub < cut:
                continue
            if link in seen:
                continue
            if not keep(name, title):
                dropped += 1
                continue
            seen.add(link)
            fresh.append({'수집일': today.isoformat(),
                          '발행일': pub.date().isoformat() if pub else '',
                          '지역': region, '분야': field, '매체': name, '제목': title, '링크': link, '이미지': img})
            n += 1
        report.append(f'  {name:<22} 항목 {len(items):>3}개 · 새 글 {n:>3}개'
                      + (f' · 거름 {dropped}개' if dropped else ''))

    # 변수 이름을 keep 으로 두면 모듈의 keep() 함수를 가려
    # 위 루프의 keep(name, title) 이 UnboundLocalError 로 죽는다(2026-11-28에 당했다).
    kept = [r for r in old
            if not r.get('수집일') or
            (datetime.fromisoformat(r['수집일']).date() + timedelta(days=DAYS)) >= today]
    for r in kept:
        r.setdefault('분야', '공통')
        r.setdefault('이미지', '')
    rows = fresh + kept
    rows.sort(key=lambda r: (r.get('발행일') or r.get('수집일') or ''), reverse=True)

    os.makedirs('research', exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, ['수집일', '발행일', '지역', '분야', '매체', '제목', '링크', '이미지', '네이버', '사진설명', '사진제공'], extrasaction='ignore', restval='')
        w.writeheader(); w.writerows(rows)

    print('\n'.join(report))
    ok = sum(1 for l in report if '실패' not in l)
    print(f'\n매체 {ok}/{len(SOURCES)} 성공 · 새 글 {len(fresh)}개 · 보관 {len(rows)}개 -> {OUT}')
    if ok == 0:
        # continue-on-error 가 실패를 '성공'으로 덮어 버리므로 로그에 못을 박는다
        print('::error::해외 수집이 한 곳도 성공하지 못했다 — 코드나 네트워크를 확인할 것')
        sys.exit(1)

if __name__ == '__main__':
    main()

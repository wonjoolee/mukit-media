# Clyne Media(프로오디오·MI 전문 홍보대행사)의 최신 보도자료와 보도사진 목록을 뽑는다.
# 사용: python3 -I pipeline/clyne_scan.py [최근 며칠=60] > /tmp/clyne.tsv
# 출력(TSV, 최신순): 날짜 \t 브랜드폴더 \t 제목 \t 보도자료 URL \t 사진 URL들(공백 구분)
# 사진은 보도자료 페이지의 'Photo Files (Click for high-res JPG images)' 링크. 72dpi 미리보기·로고는 뺀다.
import datetime, html, re, sys, time, urllib.parse, urllib.request

BASE = "https://clynemedia.com/"
UA = {"User-Agent": "Mozilla/5.0 (MUKIT magazine press research)"}
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 60
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
SKIP = {"ClyneMedia", "IndustryCal"}


def get(url):
    try:
        time.sleep(0.4)
        return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode("latin-1", "ignore")
    except Exception:
        return ""


def text(h):
    h = re.sub(r"(?s)<(script|style).*?</\1>", "", h)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h)).split())


def date_of(t):
    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(20\d\d)", t, re.I)
    if not m:
        return None
    return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))


home = get(BASE)
clients = sorted({u.strip("/").split("/")[0] for u in re.findall(r'href="(/?[A-Za-z_]+/index\.html)"', home)} - SKIP)
cut = datetime.date.today() - datetime.timedelta(days=DAYS)
rows = []
for c in clients:
    idx = get(f"{BASE}{c}/index.html")
    links = [u for u, t in re.findall(r'href="([^"]+\.html)"[^>]*>(.*?)</a>', idx, re.S)
             if "index.html" not in u and len(text(t)) > 20][:3]
    for rel in links:
        url = urllib.parse.urljoin(f"{BASE}{c}/index.html", rel)
        h = get(url)
        t = text(h)
        d = date_of(t)
        if not d or d < cut:
            continue
        title = text(re.search(r"(?s)<title>(.*?)</title>", h).group(1)) if "<title>" in h else ""
        imgs = [urllib.parse.urljoin(url, x) for x in dict.fromkeys(re.findall(r'href="([^"]+\.(?:jpg|jpeg|png|JPG|JPEG|PNG))"', h))
                if "logo" not in x.lower() and "_72" not in x]
        rows.append((d, c, title, url, imgs))
rows.sort(key=lambda r: r[0], reverse=True)
for d, c, title, url, imgs in rows:
    print(f"{d}\t{c}\t{title}\t{url}\t{' '.join(imgs)}")

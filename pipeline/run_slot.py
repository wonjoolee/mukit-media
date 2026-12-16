"""GitHub Actions에서 실행: 현재 KST 시간대의 queue 게시물을 인스타그램에 게시.

queue/YYYY-MM-DD/slotN/
  post.json   {"caption": "...", "tags": [{"username":"head_ski","x":0.5,"y":0.4}], "reel_caption": "..."}
  01.jpg..05.jpg   카드 (1080x1350)
  reel.mp4         릴스 (1080x1920, 선택)
  posted.json      게시 후 자동 생성 (중복 게시 방지)

환경변수: IG_TOKEN, IG_USER_ID, GITHUB_REPOSITORY, DRY_RUN(선택), SLOT(선택: 1/2/3 강제)
queue/PAUSE 파일이 있으면 아무것도 게시하지 않음.
"""
import json, os, re, sys, time, datetime, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(KST)
REPO = os.environ.get("GITHUB_REPOSITORY", "wonjoolee/mukit-media")
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
DRY = os.environ.get("DRY_RUN") == "1"
T = os.environ.get("IG_TOKEN", "")
U = os.environ.get("IG_USER_ID", "")
B = "https://graph.facebook.com/v21.0"


SLOT_TIMES = {"1": "08:00", "4": "10:00", "2": "12:10", "5": "18:00", "3": "21:00"}  # 슬롯별 게시 시각(KST)


def slot_now():
    """수동 실행이면 SLOT 값. 예약 실행이면 '오늘 시각이 지났는데 아직 안 올라간' 가장 이른 슬롯 하나."""
    if os.environ.get("SLOT"):
        return int(os.environ["SLOT"])
    hm = now.strftime("%H:%M")
    day = os.path.join(ROOT, "queue", f"{now:%Y-%m-%d}")
    for sl, t in sorted(SLOT_TIMES.items(), key=lambda kv: kv[1]):
        if t > hm:
            break
        d = os.path.join(day, f"slot{sl}")
        if os.path.exists(os.path.join(d, "post.json")) and not os.path.exists(os.path.join(d, "posted.json")):
            return int(sl)
    return 0


def call(method, path, params):
    params = dict(params, access_token=T)
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(B + path + "?" + data.decode())
    else:
        req = urllib.request.Request(B + path, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return {"error": json.load(e).get("error")}
        except Exception:
            return {"error": str(e)}


def create(p, tries=3):
    """미디어 컨테이너 생성. 인스타가 이미지를 못 받아 간 일시 오류(9004 등)는 잠시 뒤 다시 시도."""
    r = {}
    for i in range(tries):
        r = call("POST", f"/{U}/media", p)
        e = r.get("error") if isinstance(r.get("error"), dict) else None
        if not e or not (e.get("code") == 9004 or e.get("is_transient")):
            return r
        time.sleep(15 * (i + 1))
    return r


def wait(cid, tries=40, gap=12):
    """처리 상태 확인. 호출 수를 줄이려고 12초 간격(앱 전체 호출 한도가 두 계정 공유)."""
    s = {}
    time.sleep(6)
    for _ in range(tries):
        s = call("GET", "/" + cid, {"fields": "status_code,status"})
        if s.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
            return s
        time.sleep(gap)
    return s


def permalink(mid):
    return call("GET", "/" + mid, {"fields": "permalink"}).get("permalink")


def auto_tags(post):
    """research/ig_accounts.csv(확인된 공식 계정)에서 캡션에 나온 브랜드·수입사·공연장을 찾아
    사진 태그(최대 8), 캡션 멘션, 공동 게시 초대(최대 3: 국내 수입사·공연장 우선)를 붙인다.
    운영자 지시 2026-12-14: "더 많은 계정을 태그 걸어주세요"."""
    f = os.path.join(ROOT, "research", "ig_accounts.csv")
    if not os.path.exists(f):
        return post
    import csv as _csv
    text = (post.get("caption", "") + " " + post.get("title", "")).lower()
    hits = []
    for r in _csv.DictReader(open(f, encoding="utf-8")):
        h = (r.get("계정") or "").strip()
        if not h:
            continue
        names = [r["이름"]] + [a for a in (r.get("별칭") or "").split("|") if a]
        pos = [text.find(n.lower()) for n in names if len(n) >= 2 and re.search(
            r"(?<![a-z0-9])" + re.escape(n.lower()) + r"(?![a-z0-9])", text)]
        pos = [p for p in pos if p >= 0]
        if pos or ("@" + h.lower()) in text:
            hits.append((min(pos) if pos else 0, r.get("종류", ""), h))
    hits.sort()
    seen, accts = set(), []
    for _, kind, h in hits:
        if h.lower() not in seen:
            seen.add(h.lower()); accts.append((kind, h))
    if not accts:
        return post
    have = {t.get("username", "").lower() for t in post.get("tags") or []}
    spots = [(0.2, 0.8), (0.8, 0.8), (0.5, 0.6), (0.2, 0.3), (0.8, 0.3), (0.5, 0.9), (0.35, 0.5), (0.65, 0.5), (0.1, 0.5), (0.9, 0.5), (0.5, 0.15), (0.3, 0.7), (0.7, 0.2), (0.5, 0.4)]
    tags = list(post.get("tags") or [])
    for i, (_, h) in enumerate(accts[:14]):
        if h.lower() not in have:
            x, y = spots[len(tags) % len(spots)]
            tags.append({"username": h, "x": x, "y": y})
    post["tags"] = tags[:14]
    miss = [h for _, h in accts if "@" + h.lower() not in post.get("caption", "").lower()]
    if miss:
        post["caption"] = post["caption"].rstrip() + "\n\n" + " ".join("@" + h for h in miss[:14])
    if not post.get("collaborators"):
        order = {"수입사": 0, "공연장": 1, "페스티벌": 1, "스튜디오": 1, "브랜드": 2, "행사": 3, "매체": 4}
        post["collaborators"] = [h for k, h in sorted(accts, key=lambda a: order.get(a[0], 3))][:3]
    print("auto tags:", [t["username"] for t in post["tags"]], "collab:", post["collaborators"])
    return post


def with_collab(params, post):
    """공동 게시(Collab) 초대 — post.json "collaborators": ["계정", …] (최대 3). 상대가 수락하면 그 계정 피드에도 함께 뜬다."""
    c = [x.lstrip("@") for x in (post.get("collaborators") or [])][:3]
    if c:
        params["collaborators"] = json.dumps(c)
    return params


def make_or_drop_collab(params, maker):
    r = maker(params)
    if "error" in r and "collaborators" in params:
        print("collab invite failed, retry without:", r["error"].get("message", r["error"]) if isinstance(r["error"], dict) else r["error"])
        params.pop("collaborators")
        r = maker(params)
    return r


def single_image(rel, post, f):
    """카드가 1장이면 캐러셀 대신 단일 이미지로 게시."""
    p = with_collab({"image_url": RAW + rel + "/" + f, "caption": post["caption"]}, post)
    if post.get("tags"):
        p["user_tags"] = json.dumps(post["tags"])
    r = make_or_drop_collab(p, create)
    if "error" in r and "user_tags" in p:
        p.pop("user_tags"); r = create(p)
    if "error" in r:
        raise SystemExit(f"image error: {r}")
    s = wait(r["id"], 30, 3)
    if s.get("status_code") != "FINISHED":
        raise SystemExit(f"image not finished: {s}")
    pb = call("POST", f"/{U}/media_publish", {"creation_id": r["id"]})
    if "error" in pb:
        raise SystemExit(f"publish error: {pb}")
    return pb["id"], permalink(pb["id"])


def carousel(rel, post):
    imgs = sorted(f for f in os.listdir(os.path.join(ROOT, rel)) if re.fullmatch(r"\d\d\.jpg", f))[:10]
    if len(imgs) == 1:
        return single_image(rel, post, imgs[0])
    kids = []
    for i, f in enumerate(imgs):
        p = {"image_url": RAW + rel + "/" + f, "is_carousel_item": "true"}
        if i == 0 and post.get("tags"):
            p["user_tags"] = json.dumps(post["tags"])
        r = create(p)
        if "error" in r and "user_tags" in p:
            print("tag failed, retry without tag:", r["error"])
            p.pop("user_tags")
            r = create(p)
        if "error" in r:
            raise SystemExit(f"child error {f}: {r}")
        s = wait(r["id"], 30, 3)
        if s.get("status_code") != "FINISHED":
            raise SystemExit(f"child not finished {f}: {s}")
        kids.append(r["id"])
    r = make_or_drop_collab(with_collab({"media_type": "CAROUSEL", "children": ",".join(kids), "caption": post["caption"]}, post),
                            lambda q: call("POST", f"/{U}/media", q))
    if "error" in r:
        raise SystemExit(f"carousel error: {r}")
    s = wait(r["id"], 30, 3)
    if s.get("status_code") != "FINISHED":
        raise SystemExit(f"carousel not finished: {s}")
    p = call("POST", f"/{U}/media_publish", {"creation_id": r["id"]})
    if "error" in p:
        raise SystemExit(f"publish error: {p}")
    return p["id"], permalink(p["id"])


def reel(rel, post):
    r = call("POST", f"/{U}/media", {"media_type": "REELS", "video_url": RAW + rel + "/reel.mp4",
                                     "caption": post.get("reel_caption") or post["caption"], "share_to_feed": "false"})  # 운영자 지시 2026-12-07: 격자에 같은 게시물이 두 번 보이지 않게(릴스는 릴스 탭에만)
    if "error" in r:
        raise SystemExit(f"reel error: {r}")
    s = wait(r["id"])
    if s.get("status_code") != "FINISHED":
        raise SystemExit(f"reel not finished: {s}")
    p = call("POST", f"/{U}/media_publish", {"creation_id": r["id"]})
    if "error" in p:
        raise SystemExit(f"reel publish error: {p}")
    return p["id"], permalink(p["id"])


def story(rel):
    """스토리 게시: story.jpg(1080x1920) > reel.mp4 > 01.jpg 순서로 있는 것을 쓴다. 캡션·링크는 붙지 않는다."""
    d = os.path.join(ROOT, rel)
    if os.path.exists(os.path.join(d, "story.jpg")):
        params = {"media_type": "STORIES", "image_url": RAW + rel + "/story.jpg"}
    elif os.path.exists(os.path.join(d, "reel.mp4")):
        params = {"media_type": "STORIES", "video_url": RAW + rel + "/reel.mp4"}
    else:
        params = {"media_type": "STORIES", "image_url": RAW + rel + "/01.jpg"}
    r = call("POST", f"/{U}/media", params)
    if "error" in r:
        raise SystemExit(f"story error: {r}")
    s = wait(r["id"])
    if s.get("status_code") != "FINISHED":
        raise SystemExit(f"story not finished: {s}")
    p = call("POST", f"/{U}/media_publish", {"creation_id": r["id"]})
    if "error" in p:
        raise SystemExit(f"story publish error: {p}")
    return p["id"]


BLOCK_FILE = os.path.join(ROOT, "queue", "BLOCKED_UNTIL")


def blocked(err):
    """인스타 제한 오류면 쉬는 시간을 정한다.
    - 활동 제한(2207051, action is blocked): 3시간. 24시간 안에 두 번째면 6시간.
    - 호출 한도(request limit reached, code 4/17/32): 1시간.
    - 그 밖의 오류(일시 오류 등)는 쉬지 않는다(False)."""
    t = str(err)
    low = t.lower()
    if "request limit reached" in low or re.search(r"[\"']code[\"']:\s*(4|17|32)\b", t):
        kind, hours = "rate limit", 1      # 앱 호출 한도(Application request limit). 계정 제한 아님
    elif "2207051" in t or "action is blocked" in low:
        kind, hours = "action block", 3
    else:
        return False
    log = os.path.join(ROOT, "queue", "BLOCK_LOG")
    recent = []
    if os.path.exists(log):
        for line in open(log):
            try:
                ts = datetime.datetime.fromisoformat(line.split(" | ")[0])
                if now - ts < datetime.timedelta(hours=24):
                    recent.append(line)
            except ValueError:
                pass
    if kind == "action block" and any("action block" in l for l in recent):
        hours = 6
    until = (datetime.datetime.now(KST) + datetime.timedelta(hours=hours)).isoformat()
    open(BLOCK_FILE, "w").write(until)
    with open(log, "a") as f:
        f.write(f"{datetime.datetime.now(KST).isoformat()} | {kind} | {hours}h | {t[:300]}\n")
    print(f"INSTAGRAM {kind.upper()} — pausing {hours}h until", until)
    print("API error text:", t[:500])
    return True


def quiet():
    """새벽·심야(23:00~06:59 KST)에는 다시 올리기·알림 스토리를 하지 않는다."""
    return now.hour >= 23 or now.hour < 7


def retry_missing():
    """게시는 됐지만 릴스·스토리가 빠진 슬롯을, 게시 1시간 뒤부터 최대 2번 다시 올린다(20시간 이내만).
    무언가 다시 올렸으면 True(이번 실행은 여기서 끝내 간격을 둔다)."""
    did = False
    if quiet():
        return False
    for day in (now - datetime.timedelta(days=1), now):
        base = os.path.join(ROOT, "queue", f"{day:%Y-%m-%d}")
        if not os.path.isdir(base):
            continue
        for sl in sorted(os.listdir(base)):
            d = os.path.join(base, sl)
            pj = os.path.join(d, "posted.json")
            if not os.path.exists(pj):
                continue
            out = json.load(open(pj, encoding="utf-8"))
            try:
                age = now - datetime.datetime.fromisoformat(out["posted_at"])
            except Exception:
                continue
            if age < datetime.timedelta(hours=1) or age > datetime.timedelta(hours=20) or out.get("retries", 0) >= 2:
                continue
            need = []
            if "reel_error" in out and "reel_id" not in out and os.path.exists(os.path.join(d, "reel.mp4")):
                need.append("reel")
            if "story_error" in out and "story_id" not in out:
                need.append("story")
            if not need:
                continue
            rel = os.path.relpath(d, ROOT)
            post = json.load(open(os.path.join(d, "post.json"), encoding="utf-8"))
            out["retries"] = out.get("retries", 0) + 1
            print("retry missing", rel, need)
            stop = False
            for k in need:
                try:
                    if k == "reel":
                        out["reel_id"], out["reel_url"] = reel(rel, post)
                    else:
                        out["story_id"] = story(rel)
                    out.pop(k + "_error", None)
                    print(" ", k, "ok")
                except SystemExit as e:
                    out[k + "_error"] = str(e)
                    print(" ", k, "failed:", e)
                    if blocked(e):
                        stop = True
                        break
            json.dump(out, open(pj, "w"), ensure_ascii=False, indent=1)
            did = True
            if stop:
                return True
    return did


def live_post(post, minutes=20):
    """게시 중 오류가 나도 실제로는 올라갔을 수 있다. 최근 게시물 캡션 첫 줄이 같으면 그 게시물을 돌려준다."""
    first = post["caption"].split("\n")[0].strip()
    r = call("GET", f"/{U}/media", {"fields": "id,timestamp,caption,permalink", "limit": 5})
    for m in r.get("data", []):
        ts = datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        if (m.get("caption") or "").split("\n")[0].strip() == first and datetime.datetime.now(datetime.timezone.utc) - ts < datetime.timedelta(minutes=minutes):
            return m["id"], m["permalink"]
    return None


def posted_today(post, days=1):
    """인스타그램에 직접 물어본다 — 같은 첫 줄이 이미 올라가 있으면 다시 올리지 않는다.

    2026-12-15 뮤킷 중복 발행: 글은 올라갔는데 posted.json 커밋이 rebase 충돌로
    실패해 다음 실행이 같은 글을 또 올렸다. 저장소 상태와 무관하게 막으려면
    계정 자체에 물어보는 수밖에 없다(지침서 8절).
    """
    if not (T and U):
        return None
    first = (post.get("caption") or "").split("\n")[0].strip()
    if len(first) < 8:
        return None
    r = call("GET", f"/{U}/media", {"fields": "id,timestamp,caption,permalink", "limit": 25})
    if r.get("error"):
        print("중복 확인 실패(계정 조회):", str(r["error"])[:120])
        return None
    cut = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    for m in r.get("data", []):
        try:
            ts = datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        except Exception:
            continue
        if ts < cut:
            continue
        if (m.get("caption") or "").split("\n")[0].strip() == first:
            return m.get("permalink") or m.get("id")
    return None


def use_reserve(rel, d):
    """queue/_reserve/ 에서 가장 오래된 완성본을 오늘 슬롯으로 옮기고 푸시한다(이미지 주소가 GitHub에 있어야 하므로)."""
    import shutil, subprocess
    base = os.path.join(ROOT, "queue", "_reserve")
    if not os.path.isdir(base):
        print("reserve: empty")
        return False
    cands = sorted(x for x in os.listdir(base)
                   if os.path.exists(os.path.join(base, x, "post.json"))
                   and any(f.endswith(".jpg") for f in os.listdir(os.path.join(base, x))))
    if not cands:
        print("reserve: empty")
        return False
    src = os.path.join(base, cands[0])
    if os.path.isdir(d):
        shutil.rmtree(d)
    shutil.copytree(src, d)
    shutil.rmtree(src)
    print("reserve used:", cands[0], "->", rel, f"(남은 예비분 {len(cands) - 1}개)")
    try:
        subprocess.run(["git", "config", "user.name", "MUKIT bot"], cwd=ROOT, check=True)
        subprocess.run(["git", "config", "user.email", "mukit-bot@users.noreply.github.com"], cwd=ROOT, check=True)
        subprocess.run(["git", "add", "queue"], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-qm", f"reserve -> {rel}"], cwd=ROOT, check=True)
        for i in range(5):
            if subprocess.run(["git", "pull", "--rebase", "-q"], cwd=ROOT).returncode == 0 and \
               subprocess.run(["git", "push", "-q"], cwd=ROOT).returncode == 0:
                break
            time.sleep(7 * (i + 1))
        time.sleep(20)  # raw.githubusercontent 반영 대기
    except Exception as e:
        print("reserve push failed:", e)
        return False
    return True


def main():
    if os.environ.get("STORY_ONLY"):
        if not (T and U):
            raise SystemExit("IG_TOKEN / IG_USER_ID secrets missing")
        print("story only:", os.environ["STORY_ONLY"], story(os.environ["STORY_ONLY"].strip("/")))
        return
    if os.path.exists(os.path.join(ROOT, "queue", "PAUSE")):
        print("PAUSED: queue/PAUSE exists")
        return
    if DRY and T and U:
        print("TOKEN CHECK (early):", call("GET", "/" + U, {"fields": "username"}).get("username"))
    if os.path.exists(BLOCK_FILE):
        until = datetime.datetime.fromisoformat(open(BLOCK_FILE).read().strip())
        if now < until:
            print("PAUSED by Instagram block until", until.isoformat())
            return
        os.remove(BLOCK_FILE)
    if not DRY and T and U and not os.environ.get("SLOT") and retry_missing():
        return
    slot = slot_now()
    if slot == 0:
        print("KST", now.isoformat(), "nothing due")
        return
    rel = f"queue/{now:%Y-%m-%d}/slot{slot}"
    d = os.path.join(ROOT, rel)
    print("KST", now.isoformat(), "slot", slot, rel)
    if not os.path.isdir(d) or not os.path.exists(os.path.join(d, "post.json")):
        # 운영자 지시(2026-12-07): "무조건 어떤 것이든지 올라가야 한다" — 비면 예비분을 쓴다
        if DRY or slot not in (1, 2, 3) or not use_reserve(rel, d):
            print("nothing queued")
            return
    if os.path.exists(os.path.join(d, "posted.json")):
        print("already posted")
        if not DRY and T and U:
            retry_missing()  # 예약 실행(SLOT 지정)이어도 빠진 릴스·스토리는 이때 다시 올린다
        return
    post = auto_tags(json.load(open(os.path.join(d, "post.json"), encoding="utf-8")))
    # 지침서 6절 캡션 구조를 올리기 직전에 맞춘다 — 만드는 쪽이 빠뜨려도 여기서 들어간다.
    # (2026-12-16: 12월 46건 중 「뮤킷 한 줄」 0건, 팔로우 유도 0건이었다)
    try:
        import caption as _cap
        post["caption"] = _cap.finalize(
            post["caption"],
            one_line=post.get("one_line"),
            weekday=datetime.datetime.now(KST).weekday(),
        )
    except Exception as _e:
        print("::warning::캡션 구조 정리 실패:", _e)
    dup = posted_today(post)
    if dup and os.environ.get("FORCE_REPOST") != "1":
        print("::error::같은 글이 이미 계정에 있다 — 올리지 않는다:", dup)
        json.dump({"slot": slot, "skipped": "duplicate", "existing": dup,
                   "checked_at": datetime.datetime.now(KST).isoformat()},
                  open(os.path.join(d, "posted.json"), "w"), ensure_ascii=False, indent=1)
        return
    if DRY:
        if T and U:
            me = call("GET", "/" + U, {"fields": "username"})
            print("TOKEN CHECK:", me.get("username") or me)
        else:
            print("TOKEN CHECK: secrets missing")
        imgs = [f for f in os.listdir(d) if f.endswith(".jpg")]
        print("DRY RUN ok:", len(imgs), "cards, reel:", os.path.exists(os.path.join(d, "reel.mp4")))
        print(post["caption"][:200])
        return
    if not (T and U):
        raise SystemExit("IG_TOKEN / IG_USER_ID secrets missing")
    out = {"slot": slot, "posted_at": datetime.datetime.now(KST).isoformat()}
    try:
        out["carousel_id"], out["carousel_url"] = carousel(rel, post)
    except SystemExit as e:
        hit = live_post(post)
        if not hit:
            if blocked(e):
                return
            raise
        out["carousel_id"], out["carousel_url"] = hit
        out["carousel_note"] = "error after publish, but post is live: " + str(e)[:200]
        # Meta가 게시 성공 직후 'request limit' 오류를 돌려주는 경우가 반복됨(실제로는 올라감).
        # 쉬지 않고 1분 뒤 릴스·스토리를 이어서 시도한다. 거기서도 막히면 그때 쉰다.
        json.dump(out, open(os.path.join(d, "posted.json"), "w"), ensure_ascii=False, indent=1)
        time.sleep(60)
    print("carousel:", out["carousel_url"])
    if os.path.exists(os.path.join(d, "reel.mp4")):
        try:
            out["reel_id"], out["reel_url"] = reel(rel, post)
            print("reel:", out["reel_url"])
        except SystemExit as e:
            out["reel_error"] = str(e)
            print("reel failed:", e)
    if os.environ.get("NO_STORY") != "1":
        try:
            out["story_id"] = story(rel)
            print("story:", out["story_id"])
        except SystemExit as e:
            out["story_error"] = str(e)
            print("story failed:", e)
    json.dump(out, open(os.path.join(d, "posted.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

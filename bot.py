"""Anno da Ronin autopilot (@annodaronin).

Runs on GitHub Actions cron. Each run handles ONE slot, in Italy time (Europe/Rome, DST-safe):
  story_am  08:30  quote story                     (from day 1)
  reel      12:30  daily, 10 s Ken Burns reel (from day 1, growth)
  carousel  19:00  "Giorno X/365" carousel 6-7 slides (from day 1)
  story_pm  21:30  question/poll-style story        (from day 15 = week 3)
Warm-up days are counted from the first real publish (state.json "start").

Texts: Gemini free tier (fallback texts if it fails). Images: bank/ (same ronin character).
Publishing: official Instagram Graph API only. Media are hosted on raw.githubusercontent.com
(orphan branch "media", force-pushed each run, so the repo does not grow).

Env: GEMINI_API_KEY, IG_TOKEN (if missing the bot waits and exits 0), IG_USER_ID (optional),
     GH_PAT (optional, refreshes an Instagram-Login token), MODE (auto|carousel|reel|story_am|story_pm),
     SCHEDULE (cron string that fired), DRY_RUN=1 (render only).
"""
import json
import os
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

import content as C
import render as R

HERE = os.path.dirname(os.path.abspath(__file__))
BANK = os.path.join(HERE, "bank")
OUT = os.path.join(HERE, "out")
STATE = os.path.join(HERE, "state.json")
REPO = os.environ.get("GITHUB_REPOSITORY", "9simo94-web/annodaronin-autopilot")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
ROME = ZoneInfo("Europe/Rome")
PAGE_ID = os.environ.get("FB_PAGE_ID", "61597810264713")
DRY = os.environ.get("DRY_RUN") == "1"
GEMINI_MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-flash-lite-latest"] if m]
SLOTS = {"story_am": (8, 30), "reel": (12, 30), "carousel": (19, 0), "story_pm": (21, 30)}
IG = "https://graph.facebook.com/v21.0"


def log(*a):
    print(datetime.now(timezone.utc).strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- state
def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {}


def save_state(s):
    json.dump(s, open(STATE, "w"), indent=1, ensure_ascii=False)


def git(*args, **kw):
    return subprocess.run(["git", *args], cwd=HERE, check=True, text=True, capture_output=True, **kw).stdout.strip()


def commit_state(msg):
    if DRY:
        return
    git("config", "user.name", "annodaronin-bot")
    git("config", "user.email", "bot@users.noreply.github.com")
    git("add", "state.json")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=HERE).returncode == 0:
        return
    git("commit", "-m", msg)
    git("pull", "--rebase", "origin", BRANCH)
    git("push", "origin", f"HEAD:{BRANCH}")


# ---------------------------------------------------------------- which slot
def slot_from_schedule(cron):
    """Map the cron (UTC) that fired to a local slot; the twin cron of the other DST season maps to nothing."""
    m = re.match(r"\s*(\d+)\s+(\d+)\s", cron or "")
    if not m:
        return None
    now = datetime.now(timezone.utc)
    fired = now.replace(hour=int(m.group(2)), minute=int(m.group(1)), second=0, microsecond=0)
    if fired > now + timedelta(hours=1):
        fired -= timedelta(days=1)
    loc = fired.astimezone(ROME)
    for name, (h, mi) in SLOTS.items():
        if (loc.hour, loc.minute) == (h, mi):
            return name
    return None


def warmup_day(state):
    if not state.get("start"):
        return 1
    d0 = datetime.fromisoformat(state["start"]).date()
    return (datetime.now(ROME).date() - d0).days + 1


def allowed(slot, state):
    day = warmup_day(state)
    if slot in ("carousel", "story_am"):
        return True
    if slot == "reel":
        return day >= 1  # reel ogni giorno: e' il formato che porta follower nuovi
    if slot == "story_pm":
        return day >= 15
    return False


# ---------------------------------------------------------------- choices
def pick_image(state, prefer_tall=False):
    files = sorted(f for f in os.listdir(BANK) if f.lower().endswith((".jpg", ".png")))
    used = state.setdefault("img_used", {})
    files.sort(key=lambda f: used.get(f, 0))
    pool = files[:6]
    if prefer_tall:
        from PIL import Image
        tall = [f for f in pool if Image.open(os.path.join(BANK, f)).height / Image.open(os.path.join(BANK, f)).width > 1.5]
        pool = tall or pool
    f = random.choice(pool)
    used[f] = time.time()
    return f


def pick_topic(state):
    used = state.setdefault("topics_used", [])
    left = [t for t in C.TOPICS if t not in used]
    if not left:
        used.clear()
        left = list(C.TOPICS)
    t = random.choice(left)
    used.append(t)
    return t


def recent(state, add=None):
    r = state.setdefault("recent", [])
    if add:
        r.append(add)
        del r[:-40]
    return r


def hashtags(state):
    i = state.get("tag_i", 0)
    state["tag_i"] = i + 1
    rnd = random.Random(i)
    tags = rnd.sample(C.HASHTAGS_CORE, 2) + rnd.sample(C.HASHTAGS_POOL, 3)
    return " ".join(tags)


# ---------------------------------------------------------------- Gemini
def gemini(prompt, fallback):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        log("GEMINI_API_KEY assente: uso testi di riserva")
        return dict(fallback)
    last, dead = None, set()
    for rnd in range(3):  # free tier often answers 503 "high demand": go round the models a few times
        for model in GEMINI_MODELS:
            if model in dead:
                continue
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                    json={"contents": [{"parts": [{"text": prompt}]}],
                          "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9}},
                    timeout=60)
                if r.status_code == 200:
                    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    txt = re.sub(r"^```(json)?|```$", "", txt.strip()).strip()
                    data = json.loads(txt)
                    if isinstance(data, list):
                        data = data[0]
                    log("Testi da", model)
                    return data
                last = f"{model}: {r.status_code} {r.text[:160]}"
                if r.status_code in (400, 403, 404):
                    dead.add(model)
            except Exception as e:  # network / JSON
                last = f"{model}: {str(e)[:160]}"
            log("Gemini:", last.replace("\n", " "))
            time.sleep(5)
        time.sleep(30 * (rnd + 1))
    log("Gemini non disponibile, uso testi di riserva")
    return dict(fallback)


# ---------------------------------------------------------------- builders
def caption(hook, body, question, state):
    parts = [hook.strip(), "", body.strip(), "",
             "👉 Commenta RONIN e ti mando la guida in DM.",
             "💾 Salva il post e condividilo con chi ne ha bisogno.", "",
             question.strip(), "", hashtags(state)]
    return "\n".join(parts)[:2150]


def build_carousel(state, folder):
    n = state.get("series_day", 0) + 1
    topic = pick_topic(state)
    c = gemini(C.CAROUSEL_PROMPT.format(day=n, topic=topic, recent="; ".join(recent(state)[-15:]) or "nessuno"),
               C.FALLBACK_CAROUSEL)
    points = [p for p in c.get("points", []) if p.get("title")][:5] or C.FALLBACK_CAROUSEL["points"]
    a, b = pick_image(state), pick_image(state)
    from PIL import Image
    A = Image.open(os.path.join(BANK, a)).convert("RGB")
    B = Image.open(os.path.join(BANK, b)).convert("RGB")
    total = len(points) + 2
    files = []
    p = os.path.join(folder, "s1.jpg")
    R.hook_slide(A, f"Giorno {n}/365", c.get("hook", ""), c.get("sub", ""), p, total)
    files.append(p)
    for i, pt in enumerate(points):
        p = os.path.join(folder, f"s{i + 2}.jpg")
        R.value_slide(A, i + 1, pt.get("title", ""), pt.get("body", ""), p, i + 1, total)
        files.append(p)
    p = os.path.join(folder, f"s{total}.jpg")
    R.cta_slide(B, c.get("closing", ""), p, total - 1, total)
    files.append(p)
    ch = re.sub(r"^\s*giorno\s*\d+\s*(/\s*365)?\s*[.:,—-]*\s*", "", c.get("caption_hook", c.get("hook", "")), flags=re.I)
    cap = caption(f"Giorno {n}/365 — {ch}", c.get("caption_body", ""),
                  c.get("question", ""), state)
    meta = {"topic": topic, "day": n, "hook": c.get("hook"), "images": [a, b], "story_quote": c.get("story_quote")}
    return files, cap, meta


def build_story(state, folder, kind):
    topic = pick_topic(state)
    c = gemini(C.STORY_PROMPT.format(topic=topic, kind=kind, recent="; ".join(recent(state)[-15:]) or "nessuna"),
               C.FALLBACK_STORY)
    img = pick_image(state, prefer_tall=True)
    from PIL import Image
    p = os.path.join(folder, "story.jpg")
    R.quote_card(Image.open(os.path.join(BANK, img)).convert("RGB"), c.get("kicker", ""), c.get("quote", ""),
                 c.get("foot", ""), p)
    return p, {"topic": topic, "quote": c.get("quote"), "image": img}


def build_reel(state, folder):
    topic = pick_topic(state)
    c = gemini(C.REEL_PROMPT.format(topic=topic, recent="; ".join(recent(state)[-15:]) or "nessuna"), C.FALLBACK_REEL)
    img = pick_image(state, prefer_tall=True)
    from PIL import Image
    p = os.path.join(folder, "reel.mp4")
    R.reel(Image.open(os.path.join(BANK, img)).convert("RGB"), c.get("kicker", ""), c.get("quote", ""),
           c.get("foot", ""), p, seconds=10)
    cap = caption(c.get("caption_hook", c.get("quote", "")), c.get("caption_body", ""), c.get("question", ""), state)
    return p, cap, {"topic": topic, "quote": c.get("quote"), "image": img}


# ---------------------------------------------------------------- hosting
def host(files):
    """Put files on an orphan commit pushed to branch 'media'; return immutable raw URLs."""
    env = {**os.environ, "GIT_AUTHOR_NAME": "annodaronin-bot", "GIT_AUTHOR_EMAIL": "bot@users.noreply.github.com",
           "GIT_COMMITTER_NAME": "annodaronin-bot", "GIT_COMMITTER_EMAIL": "bot@users.noreply.github.com"}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    entries, names = [], []
    for f in files:
        sha = git("hash-object", "-w", f)
        name = f"{stamp}_{os.path.basename(f)}"
        entries.append(f"100644 blob {sha}\t{name}")
        names.append(name)
    tree = subprocess.run(["git", "mktree"], cwd=HERE, input="\n".join(entries) + "\n", text=True,
                          capture_output=True, check=True).stdout.strip()
    commit = subprocess.run(["git", "commit-tree", tree, "-m", f"media {stamp}"], cwd=HERE, text=True,
                            capture_output=True, check=True, env=env).stdout.strip()
    git("push", "-f", "origin", f"{commit}:refs/heads/media")
    urls = [f"https://raw.githubusercontent.com/{REPO}/{commit}/{n}" for n in names]
    for u in urls:
        for _ in range(30):
            if requests.head(u, timeout=20).status_code == 200:
                break
            time.sleep(4)
        else:
            raise RuntimeError(f"file non raggiungibile: {u}")
    return urls


# ---------------------------------------------------------------- Instagram API
def ig(method, path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    r = requests.request(method, f"{IG}/{path}", params=params, timeout=90)
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram {path}: {r.status_code} {r.text[:500]}")
    return r.json()


def ig_user():
    """Instagram-Login tokens live on graph.instagram.com, Facebook/system-user tokens on graph.facebook.com."""
    global IG
    try:
        IG = "https://graph.instagram.com/v21.0"
        uid = ig("GET", "me", fields="user_id,username")
        log("API Instagram Login, account", uid.get("username"))
        return uid["user_id"]
    except Exception as e:
        log("Non e' un token Instagram Login:", str(e)[:160])
    IG = "https://graph.facebook.com/v21.0"
    uid = os.environ.get("IG_USER_ID") or "17841411677346131"
    if not uid:
        uid = ig("GET", PAGE_ID, fields="instagram_business_account")["instagram_business_account"]["id"]
    log("API Facebook Graph, account", ig("GET", uid, fields="username").get("username"))
    return uid


def wait_ready(cid, tries=60):
    for _ in range(tries):
        st = ig("GET", cid, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {cid}: {st}")
        time.sleep(5)
    raise RuntimeError(f"container {cid} non pronto")


def publish(uid, cid):
    wait_ready(cid)
    mid = ig("POST", f"{uid}/media_publish", creation_id=cid)["id"]
    try:
        link = ig("GET", mid, fields="permalink").get("permalink")
    except Exception:
        link = None
    log("Pubblicato", mid, link or "")
    return mid, link


def pub_carousel(uid, urls, cap):
    kids = [ig("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
    for k in kids:
        wait_ready(k)
    cid = ig("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(kids), caption=cap)["id"]
    return publish(uid, cid)


def pub_story(uid, url):
    return publish(uid, ig("POST", f"{uid}/media", media_type="STORIES", image_url=url)["id"])


def pub_reel(uid, url, cap):
    cid = ig("POST", f"{uid}/media", media_type="REELS", video_url=url, caption=cap, share_to_feed="true")["id"]
    wait_ready(cid, tries=120)
    return publish(uid, cid)


def refresh_token(state):
    """Only for 60-day Instagram-Login tokens; system-user tokens never expire."""
    if "graph.instagram.com" not in IG or not os.environ.get("GH_PAT"):
        return
    if time.time() - state.get("token_refreshed", 0) < 20 * 86400:
        return
    try:
        r = requests.get("https://graph.instagram.com/refresh_access_token",
                         params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_TOKEN"]}, timeout=30)
        r.raise_for_status()
        new = r.json()["access_token"]
        subprocess.run(["gh", "secret", "set", "IG_TOKEN", "--repo", REPO, "--body", new], check=True,
                       env={**os.environ, "GH_TOKEN": os.environ["GH_PAT"]})
        os.environ["IG_TOKEN"] = new
        state["token_refreshed"] = time.time()
        log("Token Instagram rinnovato")
    except Exception as e:
        log("Rinnovo token non riuscito:", e)


# ---------------------------------------------------------------- main
def main():
    state = load_state()
    mode = (os.environ.get("MODE") or "auto").strip()
    if mode == "auto":
        slot = slot_from_schedule(os.environ.get("SCHEDULE", ""))
        if not slot:
            log("Cron dell'altra stagione (ora legale/solare): niente da fare.")
            return
        if not allowed(slot, state):
            log(f"Slot {slot} non previsto oggi (giorno di rodaggio {warmup_day(state)}).")
            return
        today = datetime.now(ROME).date().isoformat()
        if state.get("done", {}).get(slot) == today:
            log(f"Slot {slot} gia' fatto oggi.")
            return
    else:
        slot = mode
    if not DRY and not os.environ.get("IG_TOKEN"):
        log("IG_TOKEN non ancora impostato: in attesa, nessuna pubblicazione.")
        return

    folder = os.path.join(OUT, datetime.now(ROME).strftime("%Y%m%d-%H%M") + "-" + slot)
    os.makedirs(folder, exist_ok=True)
    log("Slot:", slot, "| giorno rodaggio:", warmup_day(state))

    if slot == "carousel":
        files, cap, meta = build_carousel(state, folder)
    elif slot == "reel":
        f, cap, meta = build_reel(state, folder)
        files = [f]
    elif slot in ("story_am", "story_pm"):
        f, meta = build_story(state, folder, "citazione" if slot == "story_am" else "domanda")
        files, cap = [f], ""
    else:
        raise SystemExit(f"MODE sconosciuto: {slot}")
    open(os.path.join(folder, "caption.txt"), "w").write(cap)
    json.dump(meta, open(os.path.join(folder, "meta.json"), "w"), ensure_ascii=False, indent=1)
    if DRY:
        log("DRY_RUN: file in", folder)
        print(cap)
        return

    uid = ig_user()
    refresh_token(state)
    urls = host(files)
    if slot == "carousel":
        mid, link = pub_carousel(uid, urls, cap)
        state["series_day"] = meta["day"]
    elif slot == "reel":
        mid, link = pub_reel(uid, urls[0], cap)
    else:
        mid, link = pub_story(uid, urls[0])
    recent(state, meta.get("hook") or meta.get("quote"))
    state.setdefault("start", datetime.now(ROME).date().isoformat())
    state.setdefault("done", {})[slot] = datetime.now(ROME).date().isoformat()
    hist = state.setdefault("history", [])
    hist.append({"at": datetime.now(ROME).isoformat(timespec="minutes"), "slot": slot, "id": mid, "link": link,
                 "topic": meta.get("topic")})
    del hist[:-60]
    save_state(state)
    commit_state(f"{slot}: pubblicato {mid}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("ERRORE:", e)
        sys.exit(1)

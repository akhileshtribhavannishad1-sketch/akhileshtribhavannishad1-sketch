#!/usr/bin/env python3
"""
Fetch live GitHub contribution calendar and featured repository metadata
for akhileshtribhavannishad1-sketch and save to data/*.json.
Uses Python standard library plus requests/beautifulsoup4 when available.
"""
import datetime
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

USERNAME = os.environ.get("GH_PROFILE_USER", "akhileshtribhavannishad1-sketch")
CONTRIB_URL = f"https://github.com/users/{USERNAME}/contributions"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "..", "data")
CONTRIB_OUT = os.path.join(DATA_DIR, "contributions.json")
REPOS_OUT = os.path.join(DATA_DIR, "repos.json")

FEATURED_REPOS = [
    ("niat-web/QuizMaster", "QuizMaster", "Collaborative open-source Python repository under niat-web.", "Python", "tech"),
    ("akhileshtribhavannishad1-sketch/obsidia", "obsidia", "Handmade gothic fine jewelry — luxury fashion editorial & e-commerce.", "TypeScript", "agent"),
    ("akhileshtribhavannishad1-sketch/akhilesh-portfolio", "akhilesh-portfolio", "Interactive 3D developer portfolio — Hacktoberfest 26 Winner.", "JavaScript", "studio"),
    ("akhileshtribhavannishad1-sketch/dev-hackton-focus-break", "dev-hackton-focus-break", "Neon 3D browser game about focus and digital distractions.", "JavaScript", "tech"),
    ("akhileshtribhavannishad1-sketch/omnicast-tv", "omnicast-tv", "Pinned web project under akhileshtribhavannishad1-sketch.", "HTML", "studio"),
    ("fossasia/member", "fossasia/member", "FOSSASIA GitHub organization membership & community hub.", "Community", "oss"),
]


class ContributionParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tooltips = {}
        self._current_tip = None
        self._tip_buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in a.get("class", ""):
            date = a.get("data-date")
            if date:
                self.cells[a.get("id", date)] = {
                    "date": date,
                    "level": int(a.get("data-level") or 0),
                }
        elif tag == "tool-tip" and a.get("for"):
            self._current_tip = a["for"]
            self._tip_buf = []

    def handle_data(self, data):
        if self._current_tip is not None:
            self._tip_buf.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self._current_tip is not None:
            self.tooltips[self._current_tip] = "".join(self._tip_buf).strip()
            self._current_tip = None
            self._tip_buf = []


def fetch_url(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "profile-readme-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_days():
    html = fetch_url(CONTRIB_URL)
    parser = ContributionParser()
    parser.feed(html)
    if not parser.cells:
        print("no calendar cells found -- github markup may have changed", file=sys.stderr)
        sys.exit(1)

    days = []
    for cid, cell in parser.cells.items():
        text = parser.tooltips.get(cid, "")
        if re.search(r"no contributions", text, re.I):
            count = 0
        else:
            m = re.match(r"(\d+)", text)
            count = int(m.group(1)) if m else 0
        days.append({"date": cell["date"], "count": count, "level": cell["level"]})
    days.sort(key=lambda d: d["date"])
    return days


def compute_current_streak(days):
    idx = len(days) - 1
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    streak = 0
    end_idx = idx
    while idx >= 0 and days[idx]["count"] > 0:
        streak += 1
        idx -= 1
    start = days[idx + 1]["date"] if streak else ""
    end = days[end_idx]["date"] if streak and end_idx >= 0 else ""
    return {"length": streak, "start": start, "end": end}


def compute_longest_streak(days):
    best, best_s, best_e = 0, "", ""
    cur, cur_s = 0, ""
    for d in days:
        if d["count"] > 0:
            if cur == 0:
                cur_s = d["date"]
            cur += 1
            if cur > best:
                best, best_s, best_e = cur, cur_s, d["date"]
        else:
            cur = 0
    return {"length": best, "start": best_s, "end": best_e}


def compute_monthly(days):
    by_m = {}
    for d in days:
        m = d["date"][:7]
        by_m[m] = by_m.get(m, 0) + d["count"]
    return [{"month": m, "total": by_m[m]} for m in sorted(by_m)]


def fetch_repos():
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"User-Agent": "profile-readme-bot/1.0", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    existing = {}
    if os.path.exists(REPOS_OUT):
        try:
            for item in json.load(open(REPOS_OUT, encoding="utf-8")):
                existing[item["full_name"]] = item
        except Exception:
            pass

    results = []
    for full_name, label, fallback_desc, fallback_lang, color_key in FEATURED_REPOS:
        stars = existing.get(full_name, {}).get("stars", 0)
        lang = fallback_lang
        try:
            meta = json.loads(fetch_url(f"https://api.github.com/repos/{full_name}", headers=headers))
            stars = int(meta.get("stargazers_count") or stars)
            if meta.get("language"):
                lang = meta["language"]
        except Exception as exc:
            print(f"warn: could not refresh {full_name}: {exc}", file=sys.stderr)
        results.append({
            "full_name": full_name,
            "label": label,
            "desc": fallback_desc,
            "lang": lang,
            "color_key": color_key,
            "stars": stars,
        })
    return results


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    days = fetch_days()
    total = sum(d["count"] for d in days)
    active = sum(1 for d in days if d["count"] > 0)
    best = max(days, key=lambda d: d["count"]) if days else {"date": "", "count": 0}

    out = {
        "user": USERNAME,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "total_contributions": total,
        "active_days": active,
        "current_streak": compute_current_streak(days),
        "longest_streak": compute_longest_streak(days),
        "best_day": best,
        "monthly": compute_monthly(days),
        "days": days,
    }
    with open(CONTRIB_OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"wrote {CONTRIB_OUT}: {total} contributions across {len(days)} days (active: {active})")

    repos = fetch_repos()
    with open(REPOS_OUT, "w", encoding="utf-8") as f:
        json.dump(repos, f, indent=2)
    print(f"wrote {REPOS_OUT}: {len(repos)} repos")


if __name__ == "__main__":
    main()

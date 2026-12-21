"""Builds contrib_dark.svg / contrib_light.svg: last-30-days contribution graph (terminal style).
Run:  GH_TOKEN=xxxx python graph.py        (live data)
      python graph.py demo                 (sample data, to preview the layout)
"""
import os, re, sys, json, urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape

USER = "iamarif-17"
DAYS = 30
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

THEMES = {
    "contrib_dark":  dict(bg="#1e1e2e", fg="#cdd6f4", dim="#585b70", sub="#a6adc8", accent="#c6a0f6"),
    "contrib_light": dict(bg="#eff1f5", fg="#4c4f69", dim="#9ca0b0", sub="#6c6f85", accent="#8839ef"),
}

def fetch_days():
    tok = os.environ.get("GH_TOKEN") or os.environ.get("ACCESS_TOKEN")
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=DAYS + 2)
    q = ('query{user(login:"%s"){contributionsCollection(from:"%s",to:"%s"){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
         % (USER, start.strftime("%Y-%m-%dT00:00:00Z"), end.strftime("%Y-%m-%dT%H:%M:%SZ")))
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": q}).encode())
    req.add_header("Authorization", f"bearer {tok}")
    data = json.load(urllib.request.urlopen(req, timeout=30))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    today = end.date()
    days = [today - timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    return [(d, counts.get(d.isoformat(), 0)) for d in days]

def demo_days():
    vals = [4, 0, 12, 3, 0, 22, 9, 0, 0, 31, 5, 0, 18, 7, 0, 66, 140, 233, 2, 0, 4, 0, 0, 15, 0, 9, 6, 0, 27, 11]
    today = date.today()
    days = [today - timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    return list(zip(days, vals))

def nice_max(v):
    for n in (10, 20, 30, 50, 100, 150, 200, 300, 400, 500, 800, 1000, 2000, 5000):
        if n >= v * 1.1:
            return n
    return int(v * 1.2)

def label_date(d):
    return d.strftime("%b ") + str(d.day)

def render(name, th, series, width):
    counts = [c for _, c in series]
    total = sum(counts)
    best_date, best = max(series, key=lambda x: x[1])
    active = sum(1 for c in counts if c > 0)
    i = len(counts) - 1
    if counts[i] == 0:
        i -= 1
    streak = 0
    while i >= 0 and counts[i] > 0:
        streak += 1; i -= 1

    pad, H = 30, 400
    top, base = 178, 350
    px0, px1 = pad + 36, width - pad
    slot = (px1 - px0) / DAYS
    bw = slot * 0.7
    ymax = nice_max(max(max(counts), 1))
    uid = name.replace("_", "")
    a, o = th["accent"], []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{H}" viewBox="0 0 {width} {H}" font-family="{FONT}">')
    o.append(f'<defs>'
             f'<pattern id="dots{uid}" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="{a}"/></pattern>'
             f'<pattern id="chk{uid}" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="{a}"/><rect x="2" y="2" width="2" height="2" fill="{a}"/></pattern>'
             f'</defs>')
    o.append(f'<rect width="100%" height="100%" rx="16" fill="{th["bg"]}"/>')
    o.append(f'<text x="{pad}" y="52" font-size="19" font-weight="bold" fill="{a}">Contribution Graph</text>')
    o.append(f'<text x="{width - pad}" y="50" font-size="12" text-anchor="end" fill="{th["sub"]}">daily · last {DAYS} days</text>')

    stats = [(f"{total:,}", f"Last {DAYS} Days"),
             (f"{best}", f"Best Day ({label_date(best_date)})"),
             (f"{total / DAYS:.1f}", "Daily Average"),
             (f"{active}", "Active Days"),
             (f"{streak}d", "Current Streak")]
    cw = (width - 2 * pad) / 5
    for k, (num, lab) in enumerate(stats):
        x = pad + k * cw
        for dx in (0, 5):
            o.append(f'<line x1="{x + dx:.1f}" y1="86" x2="{x + dx:.1f}" y2="128" stroke="{th["fg"]}" stroke-width="2.4" stroke-dasharray="0.1 4.6" stroke-linecap="round"/>')
        o.append(f'<text x="{x + 20:.1f}" y="112" font-size="34" font-weight="300" fill="{th["fg"]}">{escape(num)}</text>')
        o.append(f'<text x="{x + 20:.1f}" y="132" font-size="13" fill="{th["sub"]}">{escape(lab)}</text>')

    mid = (top + base) / 2
    o.append(f'<line x1="{px0}" y1="{mid}" x2="{px1}" y2="{mid}" stroke="{th["dim"]}" stroke-dasharray="1 4"/>')
    for yy, v in ((base, 0), (mid, ymax // 2), (top, ymax)):
        o.append(f'<text x="{px0 - 10}" y="{yy + 4}" font-size="12" text-anchor="end" fill="{th["sub"]}">{v}</text>')

    maxc = max(counts) or 1
    last_cx = last_top = 0
    for idx, (d, c) in enumerate(series):
        x = px0 + idx * slot + (slot - bw) / 2
        h = c / ymax * (base - top)
        if c > 0:
            h = max(h, 4)
            r = c / maxc
            fill = a if r >= 0.6 else (f"url(#chk{uid})" if r >= 0.25 else f"url(#dots{uid})")
            o.append(f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{fill}"/>')
        else:
            h = 1.5
            o.append(f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{bw:.1f}" height="{h}" fill="{th["dim"]}"/>')
        last_cx, last_top = x + bw / 2, base - h
        if idx % 5 == 0 or idx == DAYS - 1:
            lab = label_date(d) if idx == 0 or d.day == 1 else str(d.day)
            o.append(f'<text x="{x + bw / 2:.1f}" y="{base + 26}" font-size="12" text-anchor="middle" fill="{th["sub"]}">{lab}</text>')
    o.append(f'<line x1="{px0}" y1="{base}" x2="{px1}" y2="{base}" stroke="{th["dim"]}" stroke-width="2"/>')

    tip = last_top - 6
    o.append(f'<text x="{px1:.1f}" y="{tip - 30:.1f}" font-size="13" font-weight="bold" text-anchor="end" fill="{th["fg"]}">Today</text>')
    o.append(f'<polygon points="{last_cx - 3:.1f},{tip - 22:.1f} {last_cx + 3:.1f},{tip - 22:.1f} {last_cx + 3:.1f},{tip - 10:.1f} {last_cx + 8:.1f},{tip - 10:.1f} {last_cx:.1f},{tip:.1f} {last_cx - 8:.1f},{tip - 10:.1f} {last_cx - 3:.1f},{tip - 10:.1f}" fill="{th["fg"]}"/>')
    o.append('</svg>')
    open(f"{name}.svg", "w").write("\n".join(o))

def card_width():
    try:
        m = re.search(r'<svg[^>]*\swidth="(\d+)"', open("dark_mode.svg").read())
        return int(m.group(1))
    except Exception:
        return 1050

if __name__ == "__main__":
    try:
        series = demo_days() if "demo" in sys.argv else fetch_days()
    except Exception as e:
        print("graph fetch failed, keeping existing files:", e)
        sys.exit(0)
    w = card_width()
    for name, th in THEMES.items():
        render(name, th, series, w)
    print("graph done, width", w, "total", sum(c for _, c in series))

"""Builds dark_mode.svg / light_mode.svg (neofetch-style card) with live GitHub stats.
Run locally:  GH_TOKEN=xxxx python today.py
"""
import os, json, urllib.request
from datetime import date
from html import escape

USER = "iamarif-17"
JOINED_FALLBACK = date(2024, 1, 1)  # only used if the API call fails

INFO = [
    ("OS", "macOS, Linux"),
    ("Uptime", None),  # filled automatically
    ("Location", "Bangalore, India"),
    ("Stack", "React, FastAPI, LangGraph, PostgreSQL"),
    ("Tools", "VS Code, PyCharm, Claude Code"),
    ("Languages", "Python, TypeScript, JavaScript, SQL"),
    ("Role", "Applied AI / Full-Stack Engineer"),
    ("Projects", "Rune, Tessera"),
    ("GitHub", USER),
]
CONTACT = [
    ("Email", "arifalipstr1916@gmail.com"),
    ("LinkedIn", "in/arif-ali-a705a8240"),
    ("Portfolio", "https://arif-ali.vercel.app"),
]

THEMES = {
    "dark_mode":  dict(bg="#1e1e2e", fg="#cdd6f4", key="#b4befe", val="#89b4fa", dim="#585b70",
                       bar=["#45475a", "#e78a9f", "#a6d8a0", "#f5e0b0", "#89b4fa", "#c6a0f6", "#94e2d5", "#b4befe"]),
    "light_mode": dict(bg="#eff1f5", fg="#4c4f69", key="#5c5fa8", val="#1e66f5", dim="#9ca0b0",
                       bar=["#acb0be", "#d20f39", "#40a02b", "#df8e1d", "#1e66f5", "#8839ef", "#179299", "#7287fd"]),
}

def gh(query=None, path=None):
    tok = os.environ.get("GH_TOKEN") or os.environ.get("ACCESS_TOKEN")
    if query:
        req = urllib.request.Request("https://api.github.com/graphql",
                                     data=json.dumps({"query": query}).encode())
    else:
        req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    if tok:
        req.add_header("Authorization", f"bearer {tok}")
    return json.load(urllib.request.urlopen(req, timeout=30))

def stats():
    try:
        u = gh(path=f"/users/{USER}")
        repos = gh(path=f"/users/{USER}/repos?per_page=100&type=owner")
        stars = sum(r["stargazers_count"] for r in repos)
        commits = gh(path=f"/search/commits?q=author:{USER}&per_page=1")["total_count"]
        contrib = gh(query='{user(login:"%s"){repositoriesContributedTo(first:1,contributionTypes:[COMMIT,PULL_REQUEST]){totalCount}}}' % USER)
        c = contrib["data"]["user"]["repositoriesContributedTo"]["totalCount"]
        return dict(joined=date.fromisoformat(u["created_at"][:10]), repos=u["public_repos"], contributed=c, stars=stars, commits=commits, followers=u["followers"])
    except Exception as e:
        print("stats fetch failed, using zeros:", e)
        return dict(joined=JOINED_FALLBACK, repos=0, contributed=0, stars=0, commits=0, followers=0)

def uptime(since):
    t = date.today(); y = t.year - since.year; m = t.month - since.month; d = t.day - since.day
    if d < 0:
        m -= 1; d += 30
    if m < 0:
        y -= 1; m += 12
    return f"{y} years, {m} months, {d} days"

W = 60  # chars per info line

def leader(k, v):
    dots = W - len(k) - len(v) - 3
    return k, "." * max(dots, 3), v

def render(name, th, s, ascii_lines):
    fs, lh = 14, 20
    cw = 8.4
    ax, ay, afs, alh = 30, 40, 9, 11
    ix = 400
    tx = lambda t: escape(t)
    out = []
    y = ay
    rows = []
    rows.append(("head", "arif@iamarif-17"))
    for k, v in INFO:
        rows.append(("kv", (k, uptime(s["joined"]) if k == "Uptime" else v)))
    rows.append(("sec", "Contact"))
    for k, v in CONTACT:
        rows.append(("kv", (k, v)))
    rows.append(("sec", "GitHub Stats"))
    rows.append(("kv2", (f"Repos", f"{s['repos']} {{Contributed: {s['contributed']}}}", "Stars", str(s["stars"]))))
    rows.append(("kv2", ("Commits", f"{s['commits']:,}", "Followers", str(s["followers"]))))
    rows.append(("bar", None))
    height = max(len(rows) * lh + 80, len(ascii_lines) * alh + 80)
    width = ix + int((W + 2) * cw) + 50
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="{fs}">')
    out.append(f'<rect width="100%" height="100%" rx="16" fill="{th["bg"]}"/>')
    # ascii portrait
    out.append(f'<text x="{ax}" y="{ay}" fill="{th["fg"]}" font-size="{afs}" xml:space="preserve">')
    for i, line in enumerate(ascii_lines):
        out.append(f'<tspan x="{ax}" y="{ay + i*alh}">{tx(line)}</tspan>')
    out.append('</text>')
    # info
    y = ay
    for kind, data in rows:
        if kind == "head":
            n = len(data)
            out.append(f'<text x="{ix}" y="{y}" fill="{th["fg"]}">{tx(data)}</text>')
            out.append(f'<line x1="{ix + (n+1)*cw}" y1="{y-4}" x2="{ix + (W+2)*cw}" y2="{y-4}" stroke="{th["dim"]}"/>')
        elif kind == "sec":
            out.append(f'<text x="{ix}" y="{y}" fill="{th["fg"]}">- {tx(data)}</text>')
            out.append(f'<line x1="{ix + (len(data)+4)*cw}" y1="{y-4}" x2="{ix + (W+2)*cw}" y2="{y-4}" stroke="{th["dim"]}"/>')
        elif kind == "kv":
            k, d, v = leader(*data)
            out.append(f'<text x="{ix}" y="{y}" xml:space="preserve" textLength="{(W+2)*cw}" lengthAdjust="spacing"><tspan fill="{th["dim"]}">. </tspan><tspan fill="{th["key"]}">{tx(k)}:</tspan><tspan fill="{th["dim"]}"> {d} </tspan><tspan fill="{th["val"]}">{tx(v)}</tspan></text>')
        elif kind == "kv2":
            k1, v1, k2, v2 = data
            half = W // 2 + 6
            d1 = "." * max(half - len(k1) - len(v1) - 4, 3)
            d2 = "." * max(W - half - len(k2) - len(v2) - 6, 3)
            out.append(f'<text x="{ix}" y="{y}" xml:space="preserve" textLength="{(W+2)*cw}" lengthAdjust="spacing"><tspan fill="{th["dim"]}">. </tspan><tspan fill="{th["key"]}">{k1}:</tspan><tspan fill="{th["dim"]}"> {d1} </tspan><tspan fill="{th["val"]}">{tx(v1)}</tspan><tspan fill="{th["fg"]}"> | </tspan><tspan fill="{th["key"]}">{k2}:</tspan><tspan fill="{th["dim"]}"> {d2} </tspan><tspan fill="{th["val"]}">{v2}</tspan></text>')
        elif kind == "bar":
            for i, c in enumerate(th["bar"]):
                out.append(f'<rect x="{ix + 18 + i*30}" y="{y-6}" width="30" height="24" fill="{c}"/>')
        y += lh
    out.append('</svg>')
    open(f"{name}.svg", "w").write("\n".join(out))

if __name__ == "__main__":
    s = stats()
    art = open("ascii.txt").read().split("\n")
    for name, th in THEMES.items():
        render(name, th, s, art)
    print("done", s)

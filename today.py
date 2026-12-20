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
    ("AI.Stack", "LangGraph, RAG, FAISS, MCP"),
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
    return f"{plural(y, 'year')}, {plural(m, 'month')}, {plural(d, 'day')}"

W = 60            # info block width in characters
CW = 8.4          # approx. character width at 14px

def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")

def render(name, th, s, ascii_lines):
    fs, lh = 14, 20
    tx = escape
    rows = [("head", "arif@iamarif-17")]
    for k, v in INFO:
        rows.append(("kv", (k, uptime(s["joined"]) if k == "Uptime" else v)))
    rows.append(("sec", "Contact"))
    for k, v in CONTACT:
        rows.append(("kv", (k, v)))
    rows.append(("sec", "GitHub Stats"))
    rows.append(("kv2", ("Repos", f"{s['repos']} {{Contributed: {s['contributed']}}}", "Stars", str(s["stars"]))))
    rows.append(("kv2", ("Commits", f"{s['commits']:,}", "Followers", str(s["followers"]))))
    rows.append(("bar", None))
    ax, ay = 30, 40
    alh = len(rows) * lh / len(ascii_lines)      # portrait fills the full block height
    afs = alh / 1.2                               # monospace: char width = alh / 2
    aw = max(len(l) for l in ascii_lines) * alh / 2
    ix = int(ax + aw + 40)
    T = (W + 2) * CW
    R = ix + T                                    # right edge: values are right-aligned here
    height = int(max(ay + len(rows) * lh, ay + len(ascii_lines) * alh) + 30)
    width = int(R + 50)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="{fs}">',
         f'<rect width="100%" height="100%" rx="16" fill="{th["bg"]}"/>',
         f'<text x="{ax}" y="{ay}" fill="{th["fg"]}" font-size="{afs}" xml:space="preserve">']
    for i, line in enumerate(ascii_lines):
        o.append(f'<tspan x="{ax}" y="{ay + i*alh:.1f}">{tx(line)}</tspan>')
    o.append('</text>')

    def dots(x1, x2, y):
        if x2 - x1 > 6:
            o.append(f'<line x1="{x1:.1f}" y1="{y-1.5}" x2="{x2:.1f}" y2="{y-1.5}" stroke="{th["dim"]}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="0.1 8.3"/>')

    def rule(x1, y):
        o.append(f'<line x1="{x1:.1f}" y1="{y-4}" x2="{R:.1f}" y2="{y-4}" stroke="{th["dim"]}"/>')

    y = ay
    for kind, d in rows:
        if kind == "head":
            o.append(f'<text x="{ix}" y="{y}" fill="{th["fg"]}">{tx(d)}</text>')
            rule(ix + (len(d) + 1) * CW, y)
        elif kind == "sec":
            o.append(f'<text x="{ix}" y="{y}" fill="{th["fg"]}">- {tx(d)}</text>')
            rule(ix + (len(d) + 4) * CW, y)
        elif kind == "kv":
            k, v = d
            o.append(f'<text x="{ix}" y="{y}" xml:space="preserve"><tspan fill="{th["dim"]}">. </tspan><tspan fill="{th["key"]}">{tx(k)}:</tspan></text>')
            o.append(f'<text x="{R:.1f}" y="{y}" text-anchor="end" fill="{th["val"]}">{tx(v)}</text>')
            dots(ix + (len(k) + 4) * CW, R - (len(v) + 1) * CW, y)
        elif kind == "kv2":
            k1, v1, k2, v2 = d
            xa = ix + 0.56 * T          # end of left value
            xb = xa + 3 * CW            # start of right key
            o.append(f'<text x="{ix}" y="{y}" xml:space="preserve"><tspan fill="{th["dim"]}">. </tspan><tspan fill="{th["key"]}">{k1}:</tspan></text>')
            o.append(f'<text x="{xa:.1f}" y="{y}" text-anchor="end" fill="{th["val"]}">{tx(v1)}</text>')
            dots(ix + (len(k1) + 4) * CW, xa - (len(v1) + 1) * CW, y)
            o.append(f'<text x="{xa + 1.5*CW:.1f}" y="{y}" text-anchor="middle" fill="{th["fg"]}">|</text>')
            o.append(f'<text x="{xb:.1f}" y="{y}" fill="{th["key"]}">{k2}:</text>')
            o.append(f'<text x="{R:.1f}" y="{y}" text-anchor="end" fill="{th["val"]}">{tx(v2)}</text>')
            dots(xb + (len(k2) + 2) * CW, R - (len(v2) + 1) * CW, y)
        elif kind == "bar":
            for i, c in enumerate(th["bar"]):
                o.append(f'<rect x="{ix + 18 + i*30}" y="{y-6}" width="30" height="24" fill="{c}"/>')
        y += lh
    o.append('</svg>')
    open(f"{name}.svg", "w").write("\n".join(o))

if __name__ == "__main__":
    s = stats()
    art = open("ascii.txt").read().split("\n")
    for name, th in THEMES.items():
        render(name, th, s, art)
    print("done", s)

#!/usr/bin/env python3
"""Regenerate stats / languages / contributions cards from live GitHub data.
Run daily by .github/workflows/update-profile.yml. Stdlib only."""
import json, os, re, urllib.request
from collections import Counter
from datetime import date

USER = "moizshaikh38"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
THEMES = {
    "dark": dict(bg="#0d1117", panel="#161b22", line="#30363d", txt="#e6edf3", mut="#8b949e",
                 greens=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"], red="#ff453a"),
    "light": dict(bg="#ffffff", panel="#f6f8fa", line="#d0d7de", txt="#1f2328", mut="#656d76",
                  greens=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"], red="#d1242f"),
}
LANG_COLORS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
               "CSS": "#663399", "Python": "#3572A5", "Shell": "#89e051"}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-updater",
                                                "Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    return urllib.request.urlopen(req, timeout=30).read().decode()


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def svg(t, w, h, body, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['greens'][4]}" stop-opacity=".16"/><stop offset=".55" stop-color="{t['bg']}" stop-opacity="0"/><stop offset="1" stop-color="{t['red']}" stop-opacity=".13"/></linearGradient></defs>
<style>
text{{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;fill:{t['txt']}}}
@keyframes pop{{0%{{opacity:0;transform:scale(.15) rotate(-14deg)}}60%{{opacity:1;transform:scale(1.22) rotate(3deg)}}100%{{opacity:1;transform:scale(1) rotate(0)}}}}
@keyframes fadeUp{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:translateY(0)}}}}
.sq{{transform-origin:center;transform-box:fill-box;animation:pop .55s cubic-bezier(.2,1.4,.4,1) both}}
.fu{{animation:fadeUp .7s ease both}}
</style>
<rect width="{w}" height="{h}" rx="16" fill="{t['bg']}"/><rect width="{w}" height="{h}" rx="16" fill="url(#g)"/>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="15" fill="none" stroke="{t['line']}"/>
{body}</svg>'''


def main():
    # contributions (public graph)
    html = fetch(f"https://github.com/users/{USER}/contributions")
    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html))
    rows = []
    for d, cid, lvl in re.findall(r'data-date="([\d-]+)" id="([^"]+)" data-level="(\d)"', html):
        m = re.match(r"(\d+|No) contributions?", tips.get(cid, ""))
        rows.append((date.fromisoformat(d), int(lvl),
                     0 if not m or m.group(1) == "No" else int(m.group(1))))
    rows.sort()
    total = sum(n for _, _, n in rows)
    active = sum(1 for _, _, n in rows if n > 0)
    best = cur = 0
    for _, _, n in rows:
        cur = cur + 1 if n > 0 else 0
        best = max(best, cur)

    # repos / languages (public, excl. profile repo + forks)
    repos = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100"))
    public = len(repos)
    langs = Counter(r["language"] for r in repos
                    if r["language"] and not r["fork"] and r["name"] != USER)
    lang_total = sum(langs.values()) or 1
    lang_list = [(name, round(100 * c / lang_total)) for name, c in langs.most_common(3)]
    # make squares sum to exactly 100
    diff = 100 - sum(n for _, n in lang_list)
    if lang_list:
        lang_list[0] = (lang_list[0][0], lang_list[0][1] + diff)

    os.makedirs(OUT, exist_ok=True)
    for tname, t in THEMES.items():
        suf = "" if tname == "dark" else "-light"
        # stats
        stats = [(total, "contributions", "last 12 months", 1.0),
                 (active, "active days", "days with a push", min(1, active / 90)),
                 (best, "day streak", "longest run", min(1, best / 30)),
                 (public, "public repos", "+ private flagship", min(1, public / 20))]
        body = (f'<text x="36" y="46" font-size="23" font-weight="800">Stats</text>'
                f'<text x="884" y="46" font-size="13" fill="{t["mut"]}" text-anchor="end">'
                f'real GitHub numbers · refreshed by script</text>')
        for i, (val, label, sub, frac) in enumerate(stats):
            x = 36 + i * 218
            body += (f'<g class="fu" style="animation-delay:{i*.15:.2f}s">'
                     f'<rect x="{x}" y="66" width="202" height="150" rx="14" fill="{t["panel"]}" stroke="{t["line"]}"/>')
            for s in range(10):
                filled = s < max(1, round(10 * frac))
                body += (f'<rect class="sq" style="animation-delay:{.2+i*.15+s*.06:.2f}s" '
                         f'x="{x+20+s*17}" y="196" width="13" height="13" rx="3" '
                         f'fill="{t["greens"][4] if filled else t["greens"][0]}"/>')
            body += (f'<text x="{x+20}" y="140" font-size="52" font-weight="800">{val}</text>'
                     f'<text x="{x+20}" y="166" font-size="16" font-weight="700">{label}</text>'
                     f'<text x="{x+20}" y="184" font-size="12.5" fill="{t["mut"]}">{sub}</text></g>')
        open(os.path.join(OUT, f"stats{suf}.svg"), "w").write(
            svg(t, 920, 240, body, f"Stats: {total} contributions, {active} active days, "
                                   f"{best} day streak, {public} public repos"))
        # languages
        seq = []
        for name, n in lang_list:
            seq += [LANG_COLORS.get(name, "#8b949e")] * n
        body = (f'<text x="36" y="46" font-size="23" font-weight="800">Languages</text>'
                f'<text x="884" y="46" font-size="13" fill="{t["mut"]}" text-anchor="end">'
                f'100 squares · 1 square = 1% · public repos by primary language</text>')
        for i, col in enumerate(seq[:100]):
            body += (f'<rect class="sq" style="animation-delay:{i*.018:.2f}s" '
                     f'x="{86+(i%20)*38}" y="{72+(i//20)*38}" width="31" height="31" rx="6" fill="{col}"/>')
        lx = 86
        for name, n in lang_list:
            col = LANG_COLORS.get(name, "#8b949e")
            body += (f'<g class="fu"><rect x="{lx}" y="276" width="16" height="16" rx="4" fill="{col}"/>'
                     f'<text x="{lx+26}" y="290" font-size="16" font-weight="700">{name}</text>'
                     f'<text x="{lx+150}" y="290" font-size="16" fill="{t["mut"]}">{n}%</text></g>')
            lx += 270
        open(os.path.join(OUT, f"languages{suf}.svg"), "w").write(
            svg(t, 920, 318, body, "Languages: " + ", ".join(f"{n} {p}%" for n, p in lang_list)))
        # contributions graph
        first = rows[0][0]
        body = (f'<text x="36" y="46" font-size="23" font-weight="800">Contributions</text>'
                f'<text x="884" y="46" font-size="13" fill="{t["mut"]}" text-anchor="end">'
                f'{total} in the last year · {active} active days · longest streak {best} days</text>')
        months = {}
        for d, lvl, n in rows:
            delta = (d - first).days
            col_i, row_i = delta // 7, delta % 7
            x, y = 52 + col_i * 15.4, 78 + row_i * 15.4
            body += (f'<rect class="sq" style="animation-delay:{col_i*.02+row_i*.015:.2f}s" '
                     f'x="{x:.1f}" y="{y:.1f}" width="12" height="12" rx="3" fill="{t["greens"][lvl]}">'
                     f'<title>{n} on {d.isoformat()}</title></rect>')
            if d.day <= 7 and d.month not in months:
                months[d.month] = (x, d.strftime("%b"))
        for x, label in months.values():
            body += f'<text x="{x:.0f}" y="70" font-size="11.5" fill="{t["mut"]}">{label}</text>'
        for i, lab in enumerate(["Mon", "Wed", "Fri"]):
            body += f'<text x="14" y="{78+(1+i*2)*15.4+11:.0f}" font-size="11" fill="{t["mut"]}">{lab}</text>'
        body += f'<text x="700" y="214" font-size="12" fill="{t["mut"]}">Less</text>'
        for i in range(5):
            body += f'<rect x="{738+i*17}" y="202" width="12" height="12" rx="3" fill="{t["greens"][i]}"/>'
        body += (f'<text x="828" y="214" font-size="12" fill="{t["mut"]}">More</text>'
                 f'<text x="52" y="214" font-size="12.5" fill="{t["mut"]}">'
                 f'Every square is a real day on GitHub. Hover a square on the profile for the count.</text>')
        open(os.path.join(OUT, f"contributions{suf}.svg"), "w").write(
            svg(t, 920, 238, body, f"{total} contributions in the last year"))
    print(f"total={total} active={active} streak={best} public={public} langs={lang_list}")


if __name__ == "__main__":
    main()

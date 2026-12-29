"""Render the public profile dashboard. Pipe the GraphQL response into stdin."""
from datetime import date
import json
from pathlib import Path
import sys
from xml.etree import ElementTree


def render(calendar):
    weeks = calendar['weeks']
    days = {(i, j): (date.fromisoformat(d['date']), d['contributionCount'])
            for i, week in enumerate(weeks)
            for j, d in enumerate(week['contributionDays'])}
    total = calendar['totalContributions']
    if len(days) < 350 or sum(n for _, n in days.values()) != total:
        raise ValueError('Incomplete calendar')
    peak = best = streak = 0
    for _, count in days.values():
        streak = streak + 1 if count else 0
        best, peak = max(streak, best), max(count, peak)
    active = {k for k, (_, n) in days.items() if n}
    last = max(d for d, n in days.values())
    dx = 958 / len(weeks)

    # Follow actual active days in week order, snaking through dense weeks.
    route = [(0, 3)]
    def walk(x, y):
        i, j = route[-1]
        while i != x:
            i += 1 if x > i else -1
            route.append((i, j))
        while j != y:
            j += 1 if y > j else -1
            route.append((i, j))
    for i in range(len(weeks)):
        rows = [j for x, j in active if x == i]
        if rows:
            lo, hi = min(rows), max(rows)
            if route[-1][1] > (lo + hi) / 2:
                lo, hi = hi, lo
            walk(i, lo)
            walk(i, hi)
    walk(len(weeks) - 1, 3)
    if len(route) < 60:
        walk(len(weeks) - 1, 6)
        walk(0, 6)

    def point(i, j):
        return f'translate({72+i*dx:.1f}px,{488+j*18}px)'
    frames = ''.join(f'{100*k/(len(route)+14):.3f}%{{transform:{point(*p)}}}'
                     for k, p in enumerate(route))
    duration = max(12, len(route) * .125)
    step = duration / (len(route)+14)
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 658" width="1100" height="658">
<title>Ibrahim Alemi · {total} contributions on {len(active)} days · GitHub's yearly calendar ending {last}</title>
<style>
svg{{--bg:#101116;--fg:#fcf7ef;--muted:#b2b2be;--line:#30313b;--base:#272934;--edge:#171921;--orange:#ff6843;--snake:#54eddb}}
@media(prefers-color-scheme:light){{svg{{--bg:#f5f4f0;--fg:#15151a;--muted:#52535c;--line:#d6d4cf;--base:#deddd8;--edge:#bcbab7;--orange:#c23a15;--snake:#00776e}}}}
text{{font:600 19px monospace;fill:var(--muted)}}
.label{{letter-spacing:2px;fill:var(--orange)}}
.number{{font:700 49px Arial,sans-serif;fill:var(--fg)}}
.segment{{fill:var(--snake)}}
@media(prefers-reduced-motion:no-preference){{
@keyframes slither{{{frames}100%{{transform:{point(*route[-1])}}}}}
.segment{{animation:slither {duration:.3f}s linear infinite both}}
@keyframes bite{{0%{{opacity:1}}1%{{opacity:.13}}96%{{opacity:.13}}100%{{opacity:1}}}}
.food{{animation:bite {duration:.3f}s linear infinite}}
}}
</style>
<rect width="1100" height="658" rx="26" fill="var(--bg)"/>
<text class="label" x="46" y="48">GITHUB ACTIVITY</text>
<text x="1054" y="48" text-anchor="end">YEAR THROUGH {last.strftime('%d %b %Y').upper()}</text>
<path d="M46 165H1054M46 410H1054" stroke="var(--line)" stroke-width="2"/>
<text class="label" x="46" y="205">DAILY CONTRIBUTIONS</text>
<text class="label" x="46" y="462">CONTRIBUTION SNAKE</text>
<text x="1054" y="462" text-anchor="end">MORE</text>''']
    for x, n, title in zip([46, 321, 582, 851], [total,len(active),best,peak],
                           ['Contributions','Active days','Longest streak','Best day']):
        svg.append(f'<text class="number" x="{x}" y="115">{n}{"d" if title=="Longest streak" else ""}</text><text x="{x}" y="144">{title}</text>')
    colors = ['var(--base)', '#ffb48d', '#ff8452', '#ff5429', '#df3416']
    svg.append('<text x="865" y="462" text-anchor="end">LESS</text>')
    for k, c in enumerate(colors):
        svg.append(f'<rect x="{880+k*22}" y="447" width="16" height="16" rx="4" fill="{c}"/>')
    # Draw the back row first so the front faces correctly occlude it.
    for (i,j), (day,n) in sorted(days.items(),key=lambda item:(item[0][1],-item[0][0])):
        col = colors[1+min(3, int((n-1)*4/peak))] if n else colors[0]
        x, y = 113+i*dx-j*9, 321-i*.98+j*10
        h = round(84*(n/peak)**.65)+7 if n else 5
        side = '#bd3d1d' if n else 'var(--edge)'
        bevel = '#81220f' if n else 'var(--edge)' 
        svg.append(f'<g transform="translate({x:.1f} {y-h:.1f})"><path fill="{side}" d="M-8 9l16 -1.1v{h}l-16 1.1Z"/><path fill="{bevel}" d="M8 7.9l8 -9v{h}l-8 9Z"/><path fill="{col}" d="M0 0l16 -1.1 -8 9 -16 1.1Z"/></g>')
        eat = f'class="food" style="animation-delay:{step*route.index((i,j)):.3f}s"' if n else ''
        svg.append(f'<rect {eat} x="{72+i*dx:.1f}" y="{488+j*18}" width="15" height="15" rx="4" fill="{col}"/>')
        if day.day == 1 and i <= len(weeks)-3:
            svg.append(f'<text x="{72+i*dx:.1f}" y="636">{day:%b}</text>')
    for k in reversed(range(7)):
        i, j = route[max(0,len(route)//2-k)]
        svg.append(f'<g class="segment" transform="translate({72+i*dx:.1f} {488+j*18})" style="animation-delay:{step*k:.3f}s"><rect width="16" height="16" rx="5" opacity="{1-k*.13:.2f}"/>')
        if not k:
            svg.append('<path d="M5 5h2m3 0h2" stroke="var(--bg)" stroke-width="3"/>')
        svg.append('</g>')
    svg.append('</svg>')
    result = '\n'.join(svg)
    ElementTree.fromstring(result)
    return result


if __name__ == '__main__':
    data = json.load(sys.stdin)['data']['user']['contributionsCollection']
    output = Path(__file__).resolve().parents[1] / 'assets' / 'activity.svg'
    output.write_text(render(data['contributionCalendar']), encoding='utf-8')

"""Builds intro.svg, the animated intro for the GitHub profile README.
  python generate.py --refresh   update stats.json from GitHub (needs GITHUB_TOKEN), then build
  python generate.py             build from the saved stats.json
  python generate.py --at 4.5 out.svg   freeze one moment, for checking
Standard library only."""
import json, os, random, sys, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
P = json.loads((HERE / "profile.json").read_text("utf-8"))
W, H, CW, FS = 860, 520, 10, 16.5
BG, INK, DIM, RAIN, COAT = "#0b1220", "#dbe7f5", "#7488a3", "#6fb3ff", "#ffd34d"
LANG = {"TypeScript": "#6fb3ff", "HTML": "#ff8a5c", "Java": "#ffd34d", "JavaScript": "#b7e36a",
        "Python": "#5fd3bc", "CSS": "#b79cff", "Solidity": "#f07ca8"}

def api(url, token, body=None):
    r = urllib.request.Request("https://api.github.com/" + url, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + token, "User-Agent": "profile-intro"})
    return json.load(urllib.request.urlopen(r, timeout=30))

def refresh():
    tok, langs, n = os.environ["GITHUB_TOKEN"], {}, 0
    for r in api(f"users/{P['login']}/repos?per_page=100", tok):
        if r["fork"] or r["archived"] or r["private"] or r["name"] == P["login"]: continue
        n += 1
        for k, v in api(f"repos/{r['full_name']}/languages", tok).items(): langs[k] = langs.get(k, 0) + v
    q = 'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions}}}}'
    c = api("graphql", tok, {"query": q, "variables": {"l": P["login"]}})
    c = c["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    (HERE / "stats.json").write_text(json.dumps({"projects": n, "contributions": c, "languages": langs}, indent=1), "utf-8")

args = sys.argv[1:]
if "--refresh" in args: refresh()
AT = float(args[args.index("--at") + 1]) if "--at" in args else None
OUT = Path(args[-1]) if AT is not None else HERE / "intro.svg"
S = json.loads((HERE / "stats.json").read_text("utf-8"))
rnd = random.Random(6)
ART = json.loads((HERE / "art.json").read_text("utf-8"))   # made by make_art.py
o = []
SH = 0

def an(name, dur, delay, ease="linear", n="1", fill="both"):
    """One CSS animation; --at shifts every delay back so a paused frame can be captured."""
    return f"{name} {dur:g}s {ease} {round(delay + SH - (AT or 0), 3):g}s {n} {fill}"

def text(x, y, s, col=INK, delay=None, bold=False, size=FS, cw=CW):
    xs = " ".join(f"{x + i*cw:g}" for i in range(len(s)))   # fixed grid, whatever font the viewer has
    st = f' style="animation:{an("on", .01, delay)}"' if delay is not None else ""
    o.append(f'<text x="{xs}" y="{y}" fill="{col}" font-size="{size}"{" font-weight=\"700\"" if bold else ""}{st}>{escape(s)}</text>')

def typed(x, y, s, start, step, col=INK):
    for i, c in enumerate(s):
        if c != " ": text(x + i*CW, y, c, col, start + i*step)
    return start + len(s)*step

def scene(start, end):
    st = an("on", .01, start) + (f",{an('off', .25, end, fill='forwards')}" if end else "")
    o.append(f'<g{"" if end is None else " class=\"tmp\""} style="animation:{st}">')

FONT = {"R": "11110 10001 10001 11110 10100 10010 10001", "A": "01110 10001 10001 11111 10001 10001 10001",
        "I": "111 010 010 010 010 010 111", "D": "11110 10001 10001 10001 10001 10001 11110",
        "N": "10001 11001 10101 10101 10011 10001 10001", "G": "01111 10000 10000 10111 10001 10001 01111"}

# 1. rain falls and lands as the name
scene(0, 3.1)
for _ in range(60):
    x, ln = rnd.randrange(0, W, 6), rnd.randint(12, 34)
    o.append(f'<rect class="r" x="{x}" y="-40" width="2" height="{ln}" opacity="{rnd.uniform(.15,.5):.2f}" '
             f'style="animation:{an("fall", rnd.uniform(.6,1.1), rnd.uniform(0,2.2), n="2")}"/>')
word, px = "RAIDINGRAIN", 11
cols = sum(len(FONT[c].split()[0]) + 1 for c in word) - 1
cx, y0 = (W - cols*px) / 2, 190
for ch in word:
    rows = FONT[ch].split()
    for r, row in enumerate(rows):
        for c, b in enumerate(row):
            if b == "1":
                d = .25 + (6-r)*.16 + rnd.uniform(0, .45)
                o.append(f'<rect class="r" x="{cx+c*px:g}" y="{y0+r*px}" width="{px-1}" height="{px-1}" '
                         f'style="animation:{an("drop", .42, d, "cubic-bezier(.5,0,.9,.6)")},{an("cool", .5, d+.42)}"/>')
    cx += (len(rows[0]) + 1) * px
o.append("</g>")

# 2. boot checks, then login
scene(3.3, 8.1)
text(50, 70, "raidingOS", RAIN, bold=True); text(150, 70, "starting up", DIM)
t = 3.6
for i, (n, d) in enumerate(P["boot"]):
    y = 112 + i*30
    text(50, y, "[", DIM, t); text(70, y, "OK", COAT, t+.18, True); text(100, y, "]", DIM, t)
    text(130, y, n, INK, t, True); text(300, y, d, DIM, t)
    t += .34
t += .3
text(50, 302, "login:", DIM, t); t = typed(120, 302, P["login"], t+.25, .06)
text(50, 332, "password:", DIM, t+.15); t = typed(150, 332, "•"*8, t+.35, .05)
text(50, 382, f"Welcome back, {P['name']}.", COAT, t+.3, True)
o.append("</g>")

# 2b. the chase: the kitten pounces, the robot is already gone
T0, GR = 8.35, 420
def sprite(rows, pal, q, x=0, y=0):
    """Pixel art as one path per colour, which keeps the file small."""
    path = {}
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            k = c
            while k < len(row) and row[k] == row[c]: k += 1
            if row[c] in pal: path.setdefault(row[c], []).append(f"M{x+c*q} {y+r*q}h{(k-c)*q}v{q}h-{(k-c)*q}z")
            c = k
    for k, d in path.items(): o.append(f'<path fill="{pal[k]}" d="{"".join(d)}"/>')
CAT = {"K": "#17151d", "B": "#b9a78e", "b": "#8f7f6b", "L": "#d9cab2", "S": "#574a40", "W": "#f7f0e4", "E": "#c4e36f", "P": "#e88f86"}
BOT = ["......R.....", "......M.....", "..MMMMMMMM..", ".MMKKKKKKMM.", ".MMBKKBKKMM.", ".MMKKKKKKMM.", "..MMMMMMMM..", "....DDD.....",
       ".MMMMMMMMMM.", "MM.MMRMMM.MM", "D..MMMMMM..D", "...DDDDDD..."]
BLEG = [["..MM..MM....", ".MM....MM...", "DD......DDD."], ["....MMM.....", "....MM.MM...", "....DDDDDD.."]]
BP = {"M": "#d9e5f0", "D": "#8fa6c4", "K": "#0b1220", "B": "#6ff0d0", "R": "#ff6b5c"}

scene(T0, T0 + 5.45)
o.append(f'<rect width="{W}" height="{H}" fill="#31517f"/>')
for layer, col, lo, hi, base in (("far", "#294570", 120, 230, GR), ("near", "#1f3659", 60, 150, GR)):
    o.append(f'<g style="animation:{an(layer, 2.6, T0, "cubic-bezier(.3,.45,.65,1)")}">'); x = 0
    while x < 2100:
        w, h = rnd.randrange(56, 130, 8), rnd.randrange(lo, hi, 8)
        o.append(f'<rect x="{x}" y="{base-h}" width="{w+1}" height="{h}" fill="{col}"/>')
        for wy in range(base-h+14, base-20, 24):
            for wx in range(x+10, x+w-10, 18):
                if rnd.random() < .13: o.append(f'<rect x="{wx}" y="{wy}" width="6" height="8" fill="#ffd34d" opacity=".55"/>')
        x += w
    o.append("</g>")
o.append(f'<rect y="{GR}" width="{W}" height="{H-GR}" fill="#16243b"/><g style="animation:{an("road", 2.6, T0, "cubic-bezier(.3,.45,.65,1)")}">')
for x in range(0, 3000, 90): o.append(f'<rect x="{x}" y="{GR+42}" width="44" height="6" fill="#3b5680"/>')
o.append("</g>")
for _ in range(34):
    o.append(f'<rect class="r" x="{rnd.randrange(0, W, 6)}" y="-40" width="2" height="{rnd.randint(12,30)}" opacity="{rnd.uniform(.25,.6):.2f}" '
             f'style="animation:{an("fall", rnd.uniform(.6,1), T0 - rnd.uniform(0,1), n="infinite")}"/>')

def smooth(g):
    """Scale2x: twice the pixels, with rounded corners."""
    n, m, out = len(g), len(g[0]), []
    at = lambda y, x: g[y][x] if 0 <= y < n and 0 <= x < m else "."
    for y in range(n):
        a = b = ""
        for x in range(m):
            e, u, l, ri, dn = at(y,x), at(y-1,x), at(y,x-1), at(y,x+1), at(y+1,x)
            if u != dn and l != ri: a += (l if l==u else e) + (ri if u==ri else e); b += (l if l==dn else e) + (ri if dn==ri else e)
            else: a += e*2; b += e*2
        out += [a, b]
    return out

o.append(f'<g style="animation:{an("bot", 5.45, T0)}">')
for i, l in enumerate(BLEG):
    o.append(f'<g opacity="0" style="animation:{an("cyc2", .22, T0 - .11*(2-i), "steps(1)", "infinite")}">'); sprite(smooth(BOT + l), BP, 4, 0, GR - 114 - 5*i); o.append("</g>")
o.append("</g>")

def act(frames, start, end, step, q=3):
    """One bit of the kitten's performance: frames loop between start and end (seconds into the chase)."""
    o.append(f'<g opacity="0" style="animation:{an("on", .01, T0+start)}' + (f',{an("off", .01, T0+end, fill="forwards")}' if end else "") + '">')
    n = len(frames)
    for i, fr in enumerate(frames):
        if n > 1: o.append(f'<g opacity="0" style="animation:{an(f"cyc{n}", step*n, T0 - step*(n-i), "steps(1)", "infinite")}">')
        sprite(fr, CAT, q, 0, GR - 62*q + 9)
        if n > 1: o.append("</g>")
    o.append("</g>")
o.append(f'<g style="animation:{an("cat", 5.45, T0)}"><g style="animation:{an("hop", .5, T0+2.75, "linear")}">')
act(ART["run"], 0, 2.1, .07); act(ART["crouch"], 2.1, 2.75, .09); act(ART["leap"], 2.75, 3.25, 1); act(ART["crouch"][:1], 3.25, 3.5, 1)
act(ART["sit"], 3.5, 4.55, .3); act(ART["blink"], 4.55, 4.75, 1); act(ART["sit"], 4.75, None, .3)
o.append("</g></g>")
text(566, GR-140, "!", COAT, T0+2.35, True, 40, 24)     # it notices
o[-1] = f'<g style="animation:{an("off", .1, T0+2.85, fill="forwards")}">{o[-1]}</g>'
for i in range(9):                                        # dust where it took off
    o.append(f'<rect x="{500+i*13}" y="{GR-14-(i%3)*9}" width="{14-(i%3)*3}" height="{14-(i%3)*3}" fill="#c9d8ea" style="animation:{an("puff", .7, T0+2.86+i*.02, "ease-out")}"/>')
for i in range(5):
    o.append(f'<rect x="560" y="{GR-104+i*20}" width="300" height="4" fill="#dbe7f5" style="animation:{an("zip", .4, T0+2.9+i*.03, "ease-out")}"/>')
text(50, 60, "$", RAIN, bold=True); typed(70, 60, "./catch_robot.sh", T0+.2, .05)
for s, x, c, d in (("robotics 1", 286, INK, 3.9), ("cat 0", 494, COAT, 4.3)): text(x, 140, s, c, T0+d, True, 26, 16)
o.append("</g>")
SH = 5.55                                                 # everything after this starts later

# 3. the card that stays
scene(8.4, None)
PT = json.loads((HERE / "portrait.json").read_text("utf-8"))   # made by make_portrait.py
top = (H - len(PT["rows"])*2.8) / 2 + 2.4
for r, (row, tones) in enumerate(zip(PT["rows"], PT["tone"])):  # the photo, typed out line by line
    o.append(f'<g style="animation:{an("on", .01, 9.0 + r*.013)}">')
    for k in sorted(set(tones) - {" "}):
        cs = [(c, row[c]) for c in range(len(row)) if tones[c] == k]; g = round(34 + (ord(k)-97)/15*221)
        o.append(f'<text x="{" ".join(str(15+c*2) for c, _ in cs)}" y="{top+r*2.8:.1f}" font-size="3.9" font-weight="700" fill="#{g:02x}{g:02x}{g:02x}">{escape("".join(ch for _, ch in cs))}</text>')
    o.append("</g>")

X = 345
o.append('<g transform="translate(0 36)">')            # centres the text beside the portrait
text(X, 60, f"{P['name'].lower()}@rain:~$", RAIN); typed(X + (len(P['name'])+9)*CW, 60, "./about.sh", 8.6, .055)
text(X, 104, P["name"], COAT, 9.4, True, 26, 16); text(X + 16*len(P["name"]) + 14, 104, "@" + P["login"], DIM, 9.4)
for i, l in enumerate(P["lines"]): text(X, 134 + i*24, l, INK, 9.55 + i*.1)
t = 9.75
for i, (k, a, b) in enumerate(P["card"]):
    y = 226 + i*27
    text(X, y, k, RAIN, t); text(X+80, y, a, INK, t, True); text(X+80+(len(a)+2)*CW, y, b, DIM, t); t += .14
y = 226 + len(P["card"])*27 + 14
text(X, y, "code", RAIN, t)
tot = sum(S["languages"].values()); top = sorted(S["languages"].items(), key=lambda kv: -kv[1])[:4]
x, full = X+80, 385
o.append(f'<g style="animation:{an("grow", .7, t, "ease-out")};transform-origin:{x}px 0">')
for k, v in top + [("other", tot - sum(v for _, v in top))]:
    w = full*v/tot
    o.append(f'<rect x="{x:.1f}" y="{y-12}" width="{max(w-3,1):.1f}" height="13" fill="{LANG.get(k, "#44597a")}"/>'); x += w
o.append("</g>")
for i, (k, v) in enumerate(top):
    xx, yy = X+80+(i % 2)*195, y+26+(i//2)*24
    o.append(f'<rect x="{xx}" y="{yy-10}" width="10" height="10" fill="{LANG.get(k, "#44597a")}" style="animation:{an("on",.01,t+.3)}"/>')
    text(xx+18, yy, f"{k} {100*v/tot:.0f}%", INK, t+.3)
y += 88
text(X, y, "stats", RAIN, t+.5); text(X+80, y, str(S["contributions"]), INK, t+.5, True)
s = "contributions in the last year"; xx = X+80+(len(str(S["contributions"]))+1)*CW; text(xx, y, s, DIM, t+.5)
text(X+80, y+25, str(S["projects"]), INK, t+.6, True); text(X+80+(len(str(S["projects"]))+1)*CW, y+25, "public repos", DIM, t+.6)
o.append(f'<rect x="{X}" y="{y+42}" width="10" height="17" fill="{COAT}" style="animation:{an("on",.01,t+.8)},{an("cur",1.1,t+.8,"steps(1)","infinite","none")}"/>')
o.append("</g>")
o.append("</g>")

css = f"""text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace;white-space:pre}}
.r{{fill:{RAIN}}}.tmp{{opacity:0}}
@keyframes on{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes off{{from{{opacity:1}}to{{opacity:0}}}}
@keyframes fall{{to{{transform:translateY({H+60}px)}}}}
@keyframes drop{{from{{transform:translateY(-300px)}}to{{transform:none}}}}
@keyframes cool{{from{{fill:#fff}}to{{fill:{RAIN}}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
@keyframes far{{to{{transform:translateX(-420px)}}}}
@keyframes near{{to{{transform:translateX(-1050px)}}}}
@keyframes road{{to{{transform:translateX(-1900px)}}}}
@keyframes cyc2{{0%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes cyc6{{0%{{opacity:1}}16.67%,100%{{opacity:0}}}}
@keyframes bot{{0%{{transform:translateX(-110px)}}22%{{transform:translateX(420px)}}40%{{transform:translateX(500px)}}52%{{transform:translateX(500px)}}60%,100%{{transform:translateX(1150px)}}}}
@keyframes cat{{0%,6%{{transform:translateX(-270px)}}28%{{transform:translateX(120px)}}38.5%{{transform:translateX(170px)}}50.4%{{transform:translateX(170px)}}59.6%,100%{{transform:translateX(360px)}}}}
@keyframes hop{{0%{{transform:none;animation-timing-function:ease-out}}45%{{transform:translateY(-62px);animation-timing-function:ease-in}}100%{{transform:none}}}}
@keyframes puff{{0%{{opacity:0;transform:none}}10%{{opacity:.9}}100%{{opacity:0;transform:translate(-40px,-30px)}}}}
@keyframes zip{{0%{{opacity:0;transform:translateX(-60px)}}30%{{opacity:.8}}100%{{opacity:0;transform:translateX(320px)}}}}
@keyframes grow{{from{{transform:scaleX(0)}}to{{transform:none}}}}
@keyframes long{{from{{transform:none;opacity:.8}}to{{transform:translateY(128px);opacity:.8}}}}
@keyframes short{{from{{transform:none;opacity:.8}}to{{transform:translateY(27px);opacity:.8}}}}
@keyframes splash{{0%,70%{{opacity:0;transform:none}}75%{{opacity:.9}}100%{{opacity:0;transform:translateY(-7px)}}}}
@keyframes blink{{0%,94%,100%{{opacity:1}}96%,98%{{opacity:0}}}}
@keyframes cur{{0%{{opacity:1}}50%{{opacity:0}}}}
""" + ("*{animation-play-state:paused!important}" if AT is not None else "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
label = f"{P['name']} (@{P['login']}). {' '.join(P['lines'])}"
OUT.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{escape(label)}">'
    f'<style>{css}</style><clipPath id="c"><rect width="{W}" height="{H}" rx="12"/></clipPath><g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG}"/>'
    + "\n".join(o) + "</g></svg>", "utf-8")
print(OUT, OUT.stat().st_size // 1024, "KB")

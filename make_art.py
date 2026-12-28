"""One-off: draws the pixel kitten into art.json. Needs Pillow.
  python make_art.py [check.png]"""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor

GW, GH, S = 86, 62, 8
PAL = {"K": "#17151d", "B": "#b9a78e", "b": "#8f7f6b", "L": "#d9cab2", "S": "#574a40", "W": "#f7f0e4", "E": "#c4e36f", "P": "#e88f86"}
KEYS = " " + "".join(PAL); C = KEYS.index
sin, cos = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))

class Cat:
    def __init__(s): s.im = Image.new("L", (GW*S, GH*S)); s.d = ImageDraw.Draw(s.im); s.px = []
    def dot(s, x, y, r, c, ry=None): ry = ry or r; s.d.ellipse(((x-r)*S, (y-ry)*S, (x+r)*S, (y+ry)*S), fill=C(c))
    def poly(s, pts, c): s.d.polygon([(x*S, y*S) for x, y in pts], fill=C(c))
    def tube(s, pts, c, bands=None, tip=None):          # pts: (x, y, radius) joined by a smooth curve
        P = [pts[0]] + pts + [pts[-1]]; out = []
        for i in range(1, len(P)-2):
            for k in range(24):
                t = k/24; out.append(tuple(.5*(2*b + (e-a)*t + (2*a-5*b+4*e-f)*t*t + (3*b-a-3*e+f)*t**3) for a, b, e, f in zip(P[i-1], P[i], P[i+1], P[i+2])))
        out.append(pts[-1]); n = len(out)
        for i, (x, y, r) in enumerate(out):
            u = i/n; k = c
            if tip and u > .84: k = tip
            elif bands and (u*bands) % 1 > .62: k = "S"
            s.dot(x, y, r, k)
        return out
    def leg(s, p, a, b, l1, l2, near=True, w=(4.4, 2.7)):
        c, e = ("B", "b") if near else ("b", "b")
        k = (p[0]+l1*sin(a), p[1]+l1*cos(a)); f = (k[0]+l2*sin(b), k[1]+l2*cos(b))
        if near: s.tube([(*p, w[0]+.9), (*k, w[1]+1.3), (*f, w[1]+.7)], e)
        s.tube([(*p, w[0]), (*k, w[1]+.5), (*f, w[1])], c)
        for u in (.2, .65):                               # bands on the leg
            x, y = k[0]+(f[0]-k[0])*u, k[1]+(f[1]-k[1])*u; s.d.line([((x-2.8*cos(b))*S, (y+2.8*sin(b))*S), ((x+1*cos(b))*S, (y-1*sin(b))*S)], fill=C("S"), width=int(1.3*S))
        s.dot(f[0]+1.2*cos(max(-60, min(60, b))), f[1]+.2-1.2*sin(max(-60, min(60, b)))*.6, 3.4, "W" if near else "L", 2.3)
    def stripes(s, spine, us, depth=.75):
        n = len(spine)
        for u in us:
            i = min(int(u*n), n-2); (x, y, r), (x2, y2, _) = spine[i], spine[i+1]; h = math.hypot(x2-x, y2-y) or 1; tx, ty = (x2-x)/h, (y2-y)/h
            pts = [(x + ty*r*q - tx*1.6*(1-q*q)*2, y - tx*r*q - ty*1.6*(1-q*q)*2) for q in (1.0, .7, .35, 1-2*depth*.62)]
            s.d.line([(a*S, b*S) for a, b in pts], fill=C("S"), width=int(1.9*S), joint="curve")
    def head(s, x, y, look="chase", tilt=0):
        q = lambda a, b: (x + a*cos(tilt) - b*sin(tilt), y + a*sin(tilt) + b*cos(tilt)); P = lambda l: [q(*v) for v in l]
        back = 2 if look == "chase" else 0                # ears lean back at speed
        s.dot(x, y, 13.4, "b", 11.4)
        for e in ([(-11.5,-3), (-10.5-back,-18), (-1,-9.6)], [(3,-9.8), (11-back,-18), (12,-3.5)]): s.poly(P(e), "B")
        s.poly(P([(-9.4,-6.5), (-9-back,-14.4), (-3.6,-9)]), "P"); s.poly(P([(5.4,-9), (10-back,-14.4), (10.4,-6)]), "P")
        s.dot(x, y, 12.6, "B", 10.6)
        for l in ([(-3.4,-10.8), (-2.6,-5)], [(1,-10.8), (1,-4.4)], [(5.2,-10.4), (4.6,-5)], [(-12.6,1.6), (-8.4,2.4)], [(-12,5), (-8.4,5)], [(12.6,2), (11,2.4)]): s.d.line([(a*S, b*S) for a, b in P(l)], fill=C("S"), width=int(1.7*S))
        m = q(3.6, 5.6); s.dot(*m, 6.6, "W", 4.6)
        s.px.append((round(x), round(y), look))
    def grid(s, up=0):
        g = [[max(range(len(KEYS)), key=h.__getitem__) for h in [s.im.crop((x*S, y*S, x*S+S, y*S+S)).histogram() for x in range(GW)]] for y in range(GH)]
        out = [r[:] for r in g]
        for y in range(GH):
            for x in range(GW):
                if not g[y][x] and any(0 <= y+b < GH and 0 <= x+a < GW and g[y+b][x+a] for a, b in ((1,0),(-1,0),(0,1),(0,-1))): out[y][x] = C("K")
        EYE = {"chase": ["KKKKK", "KEEKW", "KEEKK", "KEEKK", ".KKK."], "sit": [".KKK.", "KEKWE", "KEKKE", "KEKKE", ".KKK."], "blink": [".....", ".....", "K...K", ".KKK."]}
        if up: out = out[up:] + [[0]*GW for _ in range(up)]
        for x, y, look in [(a, b-up, l) for a, b, l in s.px]:                           # the face is placed pixel by pixel
            def put(rows, a, b):
                for j, r in enumerate(rows):
                    for i, c in enumerate(r):
                        if c != "." and 0 <= y+b+j < GH and 0 <= x+a+i < GW: out[y+b+j][x+a+i] = C(c)
            put(EYE[look], -5, -2); put(EYE[look], 6, -2)
            put(["PPP", ".P."], 2, 3); put(["K..K..K", ".KK.KK."] if look != "chase" else ["K..K..K", ".KKKKK.", "..PPP.."], 0, 5)
        return ["".join(KEYS[v] for v in r) for r in out]

def run(F, H, arch, lift, tail, ext=0):
    c = Cat(); hy = 38 - lift; hip, sho = (24-ext, hy), (45+ext, hy+.5)
    c.tube([(hip[0]-5, hy-3, 2.8), (hip[0]-13, hy-6+tail*.4, 2.6), (hip[0]-19, hy-11+tail, 2.5), (max(hip[0]-22, 3.5), hy-18+tail*1.3, 2.2)][::1], "B", 5, "S")
    c.leg((hip[0]+1, hy+2), H[1], H[1]-22, 8, 9, False); c.leg((sho[0]+1, hy+3), F[1], F[1]+6, 8, 9, False)
    sp = c.tube([(*hip, 8.6), ((hip[0]+sho[0])/2, hy-arch, 8.4), (*sho, 8.6)], "B")
    c.tube([(hip[0]+2, hy+5, 2.6), ((hip[0]+sho[0])/2, hy+5.5-arch*.8, 2.4), (sho[0], hy+5.5, 2.6)], "L")
    c.stripes(sp, (.06, .27, .48, .69))
    c.leg((hip[0], hy+2), H[0], H[0]-24, 8, 9, True, (6, 2.7)); c.leg((sho[0]-1, hy+3), F[0], F[0]+6, 8, 9)
    c.head(sho[0]+14, hy-11 + (1 if lift < 1 else 0)); return c.grid()
R = [run((-34, -22), (40, 52), 5, 0, 3, -2), run((14, 34), (12, 26), 3, 0, 1, 0), run((58, 72), (-40, -26), -.5, 3, -2, 2),
     run((66, 78), (-66, -52), -1, 5, -3, 3), run((34, 16), (-46, -62), 1, 2, 0, 1), run((-12, -30), (6, -12), 4, 1, 3, -1)]

def crouch(w):
    c = Cat(); hip, sho = (24, 42+w*0), (46, 49)
    c.tube([(18, 38, 2.8), (10, 33, 2.6), (7+w*3, 25, 2.5), (11+w*6, 18, 2.2)], "B", 5, "S")
    c.leg((27, 47), 40, -30, 7, 7, False); c.leg((49, 52), 80, 84, 7, 7, False)
    sp = c.tube([(24+w, 43, 9.4), (35, 45, 8.4), (46, 49, 8)], "B"); c.stripes(sp, (.06, .27, .48, .69))
    c.leg((23+w, 46), 48, -34, 8, 8, True, (6.6, 2.7)); c.leg((45, 53), 74, 88, 7, 7)
    c.head(58, 42); return c.grid()

def leap():
    c = Cat()
    c.tube([(17, 41, 2.8), (10, 45, 2.6), (5, 49, 2.4), (4, 54, 2.1)], "B", 5, "S")
    c.leg((23, 41), -38, -52, 9, 9, False); c.leg((46, 32), 104, 118, 9, 9, False)
    sp = c.tube([(22, 40, 8.4), (34, 33, 8), (45, 29, 8.4)], "B"); c.tube([(26, 45, 2.4), (37, 39, 2.2), (46, 35, 2.4)], "L"); c.stripes(sp, (.06, .27, .48, .69))
    c.leg((21, 42), -30, -60, 9, 9, True, (6, 2.7)); c.leg((45, 34), 82, 96, 9, 9)
    c.head(56, 19); return c.grid()

def sit(tail, look="sit", tilt=0):
    c = Cat()
    c.tube([(24, 55, 2.8), (15, 57, 2.6), (8, 54-tail, 2.5), (6+tail*.6, 46-tail*1.5, 2.2)], "B", 5, "S")
    c.leg((47, 40), 4, 2, 9, 9.4, False)
    sp = c.tube([(31, 49, 10), (37, 40, 9), (43, 33, 8)], "B"); c.stripes(sp, (.1, .34, .58, .8))
    c.tube([(47, 33, 3.6), (47, 41, 3.4), (44, 48, 2)], "L")
    c.dot(33, 51, 9.6, "b"); c.dot(33, 51, 8.7, "B"); c.stripes([(33+i*.2-2, 51, 8.6) for i in range(20)], (.1, .8), .5)
    c.dot(40, 58, 5, "W", 2.4)
    c.leg((43, 40), 6, 2, 9, 9.4); c.head(47, 21, look, tilt); return c.grid(2)
art = {"run": R, "crouch": [crouch(0), crouch(1)], "leap": [leap()], "sit": [sit(0), sit(3)], "blink": [sit(0, "blink")]}

if __name__ == "__main__":
    Path("art.json").write_text(json.dumps(art, indent=0), "utf-8")
    if len(sys.argv) > 1:                                  # contact sheet for checking the poses
        fr = sum(art.values(), []); sheet = Image.new("RGB", (GW*4, GH*3), "#31517f")
        for i, f in enumerate(fr):
            for y, row in enumerate(f):
                for x, ch in enumerate(row):
                    if ch != " ": sheet.putpixel((x+(i % 4)*GW, y+(i//4)*GH), ImageColor.getrgb(PAL[ch]))
        sheet.resize((GW*4*4, GH*3*4), Image.NEAREST).save(sys.argv[1])

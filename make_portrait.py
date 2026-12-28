"""One-off: turns the cat photo into black-and-white text characters (portrait.json). Needs Pillow and numpy.
  python make_portrait.py photo.jpg [full|bust] [out.json]"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
im = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("L")
view = sys.argv[2] if len(sys.argv) > 2 else "bust"
# outline of the cat, traced by hand on the 1512x2016 photo
CAT = [(726,376),(734,376),(748,387),(759,400),(774,420),(785,437),(797,451),(812,460),(835,461),(860,466),(876,470),(892,456),(910,440),(930,426),(948,417),(958,417),(957,428),(951,446),(945,465),(940,482),(937,500),(933,520),(928,540),(929,556),(926,574),(923,596),(917,612),(908,622),(910,645),(912,662),(908,690),(907,715),(902,740),(897,765),(884,790),(878,815),(866,842),(864,858),(854,882),(850,905),(842,930),(837,960),(834,985),(832,1010),(820,1026),(816,1050),(812,1064),(790,1064),(762,1052),(745,1034),(715,1026),(660,1020),(610,1008),(580,998),(560,978),(540,958),(532,930),(529,900),(531,870),(538,850),(550,820),(554,795),(564,765),(575,735),(588,708),(600,690),(622,665),(650,642),(678,626),(692,612),(700,595),(700,570),(699,540),(701,505),(706,478),(713,455),(712,430),(716,405),(721,388)]
def lift(poly, f, blur):                                  # brighten one area softly
    global im
    g = Image.new("L", im.size); ImageDraw.Draw(g).polygon(poly, fill=255)
    im = Image.composite(im.point(lambda z: min(255, int(z*f))), im, g.filter(ImageFilter.GaussianBlur(blur)))
lift([(850,480),(930,480),(925,610),(850,610),(845,560)], 1.35, 14)          # the shaded side of the face
lift([(775,533),(784,527),(796,530),(803,540),(800,549),(790,548),(779,543)], 1.45, 1.5)     # eyes
lift([(855,550),(862,542),(874,540),(884,543),(880,553),(870,558),(858,558)], 1.3, 1.5)
d = ImageDraw.Draw(im); d.line([(788,532),(789,544)], fill=20, width=5); d.line([(868,543),(867,554)], fill=20, width=5)   # pupils
COLS, CW, CH, ROWS = 160, 2, 2.8, 158
STEP, Y0 = {"full": (3.2, 366), "bust": (2.5, 364)}[view]
X0 = {"full": 742 - COLS*STEP/2, "bust": 570}[view]
box = (X0, Y0, X0 + COLS*STEP, Y0 + ROWS*STEP*CH/CW); K = 4; size = (COLS*K, ROWS*K)
a = np.asarray(im.resize(size, Image.LANCZOS, box=box), float)
B = lambda z, r: np.asarray(Image.fromarray(np.clip(z, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r)), float)
v = a + .45*(a - B(a, 45)) + 1.0*(a - B(a, 3))           # even out the light, then crisp fur and eyes
v = np.clip(v, 0, 255).reshape(ROWS, K, COLS, K).mean((1, 3)) / 255
m = Image.new("L", im.size); ImageDraw.Draw(m).polygon(CAT, fill=255)
cover = np.asarray(m.filter(ImageFilter.MinFilter(3)).resize((COLS, ROWS), Image.BOX, box=box), float)/255
lo, hi = np.percentile(v[cover > .5], (1, 99)); v = np.clip((v-lo)/(hi-lo), 0, 1)
v = .06 + .94*v**.95
if view == "bust": v *= np.clip((ROWS - np.arange(ROWS))/34, .0, 1)[:, None]*np.clip((np.arange(COLS)+1)/14, 0, 1)[None, :]      # fade out at the chest
RAMP = ".:-+=*coaexnO8#%&@"
rows, tone = [], []
for r in range(ROWS):
    s = t = ""
    for c in range(COLS):
        k = v[r, c]
        if cover[r, c] < .5 or k < .035: s += " "; t += " "; continue
        s += RAMP[min(int(k**.6*len(RAMP)), len(RAMP)-1)]; t += chr(97 + min(int(k*16), 15))
    rows.append(s); tone.append(t)
Path(sys.argv[3] if len(sys.argv) > 3 else "portrait.json").write_text(json.dumps({"rows": rows, "tone": tone}, indent=0), "utf-8"); print(COLS, "x", ROWS)

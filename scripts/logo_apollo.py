"""Logo Apollo Quiz : bleu vif et or, soleil souriant, laurier, étoiles (version gaie pour les 5-16 ans)."""
import math, sys
from PIL import Image, ImageDraw
sys.path.insert(0, ".")
from quizz.render.slides import police
S = 800; c = S / 2
OR = (255, 200, 40); OR_F = (190, 120, 10); BLANC = (255, 255, 255)

def feuille(cx, cy, L, W, ang):
    pts = [((k/20 - .5)*L, W/2*math.sin(math.pi*k/20)) for k in range(21)]
    pts += [((k/20 - .5)*L, -W/2*math.sin(math.pi*k/20)) for k in range(20, -1, -1)]
    a = math.radians(ang)
    return [(cx + x*math.cos(a) - y*math.sin(a), cy + x*math.sin(a) + y*math.cos(a)) for x, y in pts]

def laurier(d, cx, cy, r, col, bord, vert=None):
    for s in (-1, 1):
        pts = [(cx + s*r*math.sin(math.radians(98 + k*12.5)), cy - r*math.cos(math.radians(98 + k*12.5))) for k in range(12)]
        d.line(pts[1:], fill=bord, width=7, joint="curve")
        (x0, y0), (x1, y1) = pts[0], pts[1]  # feuille de bout, à la pointe de la branche
        t0 = math.degrees(math.atan2(y0 - y1, x0 - x1))
        d.polygon(feuille(x1 + math.cos(math.radians(t0))*26, y1 + math.sin(math.radians(t0))*26, 58, 24, t0),
                  fill=col, outline=bord)
        for i in range(1, len(pts)):
            (px, py), (x, y) = pts[i-1], pts[i]
            t = math.degrees(math.atan2(y - py, x - px))
            for side in (-1, 1):
                a = t + side*38
                d.polygon(feuille(x + math.cos(math.radians(a))*22, y + math.sin(math.radians(a))*22, 56, 24, a),
                          fill=col, outline=bord)

def etoile(d, cx, cy, r, col, bord):
    pts = [(cx + (r if k % 2 == 0 else r*.45)*math.cos(-math.pi/2 + k*math.pi/5),
            cy + (r if k % 2 == 0 else r*.45)*math.sin(-math.pi/2 + k*math.pi/5)) for k in range(10)]
    d.polygon(pts, fill=col, outline=bord, width=4)

def soleil(d, cx, cy, r, col, bord, n=12, visage=True):
    for k in range(n):
        a = 2*math.pi*k/n - math.pi/2; e = math.pi/n*.6
        d.polygon([(cx + r*1.02*math.cos(a-e), cy + r*1.02*math.sin(a-e)), (cx + r*1.42*math.cos(a), cy + r*1.42*math.sin(a)),
                   (cx + r*1.02*math.cos(a+e), cy + r*1.02*math.sin(a+e))], fill=col, outline=bord, width=3)
    d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=col, outline=bord, width=5)
    if visage:
        for ox in (-.35, .35):
            d.ellipse((cx + ox*r - r*.1, cy - r*.28, cx + ox*r + r*.1, cy - r*.04), fill=(60, 30, 90))
        d.arc((cx - r*.45, cy - r*.35, cx + r*.45, cy + r*.5), 25, 155, fill=(60, 30, 90), width=6)
        for ox in (-.55, .55):
            d.ellipse((cx + ox*r - r*.13, cy + r*.08, cx + ox*r + r*.13, cy + r*.26), fill=(255, 140, 120))

def texte(d, txt, y, col, bord, tmax, larg):
    t = tmax
    while d.textlength(txt, font=police(t)) > larg: t -= 4
    d.text((c, y), txt, font=police(t), fill=col, stroke_width=max(7, t//9), stroke_fill=bord, anchor="mm")

def logo(fond1, fond2, encre, avec_laurier=False, r_soleil=128):
    im = Image.new("RGB", (S, S), fond1); d = ImageDraw.Draw(im)
    for r in range(S//2, 0, -4):
        k = r/(S/2); d.ellipse((c-r, c-r, c+r, c+r), fill=tuple(int(fond2[i]*(1-k) + fond1[i]*k) for i in range(3)))
    d.ellipse((38, 38, S-38, S-38), outline=OR, width=16)
    for k in range(28):  # petites perles dorées
        a = 2*math.pi*k/28; x, y = c + 345*math.cos(a), c + 345*math.sin(a)
        d.ellipse((x-7, y-7, x+7, y+7), fill=BLANC)
    for (x, y, r, col) in ((170, 200, 30, BLANC), (640, 190, 36, OR), (125, 560, 20, OR), (680, 570, 22, BLANC),
                           (215, 120, 14, OR), (590, 110, 14, BLANC)):
        etoile(d, x, y, r, col, encre)
    y_sol = 248 if not avec_laurier else 205
    soleil(d, c, y_sol, r_soleil, OR, OR_F)
    if avec_laurier:
        laurier(d, c, c + 10, 262, OR, OR_F)
    texte(d, "APOLLO", c + 110, OR, encre, 165, 470)
    texte(d, "QUIZ", c + 232, BLANC, encre, 120, 290)
    return im

if __name__ == "__main__":
    a = logo((20, 70, 200), (70, 160, 255), (12, 30, 100))       # bleu vif
    b = logo((80, 50, 190), (60, 170, 255), (30, 20, 100))        # bleu-violet
    p = Image.new("RGB", (1660, 860), BLANC)
    p.paste(a, (30, 30)); p.paste(b, (840, 30))
    p.save(sys.argv[1] if len(sys.argv) > 1 else "apollo_gai.png")

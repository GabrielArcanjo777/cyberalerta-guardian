"""Desenha a Pausa, a fonte de títulos do CyberAlerta Guardian.

A ideia: golpe pede pressa, o Guardian pede uma pausa. Por isso as letras
redondas têm um corte no traço. Cada letra é um esqueleto de linhas e curvas;
o script engrossa o traço, faz o corte e grava o arquivo da fonte.

Uso:
    pip install fonttools brotli shapely
    python scripts/fonte/gerar_pausa.py
"""
from __future__ import annotations

import math
import unicodedata
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

RAIZ = Path(__file__).resolve().parents[2]
SAIDAS = [
    RAIZ / "frontend" / "app" / "fonts" / "pausa.woff2",
    RAIZ / "docs" / "assets" / "pausa.woff2",
    # O Android não lê woff2.
    RAIZ / "apps" / "android" / "app" / "src" / "main" / "res" / "font" / "pausa.ttf",
]

T = 112  # espessura do traço
M = T / 2
X = 510  # altura das minúsculas
CAP = 700  # altura das maiúsculas
ASC = 740
DESC = -190
CORTE = 34  # largura da pausa
JUNTA = T + CORTE / 2  # corte encostado na haste, sem deixar ponta
LADO = 50  # espaço de cada lado da letra


def arco(cx, cy, rx, ry, a0, a1, n=48):
    """Curva mais quadrada que uma elipse; ângulos em graus, sentido anti-horário."""
    k = 2 / 2.45
    pontos = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(a), math.sin(a)
        pontos.append((cx + rx * math.copysign(abs(c) ** k, c), cy + ry * math.copysign(abs(s) ** k, s)))
    return pontos


def traco(*pontos, t=T):
    return LineString(pontos).buffer(t / 2, cap_style="flat", join_style="mitre", mitre_limit=3)


def une(*formas):
    return unary_union(formas)


def corta(forma, x, y, angulo=0, largura=CORTE, comprimento=T * 2):
    """Abre a pausa: um retângulo vazio centrado em (x, y)."""
    faca = box(x - largura / 2, y - comprimento / 2, x + largura / 2, y + comprimento / 2)
    return forma.difference(affinity.rotate(faca, angulo, origin=(x, y)))


def ponto(x, y, lado=T * 1.14):
    return box(x - lado / 2, y - lado / 2, x + lado / 2, y + lado / 2)


def oval(w, h, y0=0):
    """Anel de largura w e altura h (medidas externas)."""
    return traco(*arco(w / 2, y0 + h / 2, w / 2 - M, h / 2 - M, 0, 180), *arco(w / 2, y0 + h / 2, w / 2 - M, h / 2 - M, 180, 360))


def haste(x, y0, y1):
    return traco((x, y0), (x, y1))


def diagonal(*pontos, folga=90):
    """Traço inclinado com as pontas esticadas, para o recorte sair reto."""
    pontos = list(pontos)
    for ponta, vizinho in ((0, 1), (-1, -2)):
        (x, y), (vx, vy) = pontos[ponta], pontos[vizinho]
        d = math.hypot(x - vx, y - vy)
        pontos[ponta] = (x + (x - vx) * folga / d, y + (y - vy) * folga / d)
    return traco(*pontos)


def minusculas():
    w = 470  # largura das redondas
    r = w / 2
    g = {}
    bojo = oval(w, X)
    dir_ = w - M
    # A pausa vai do topo até a metade, onde a barriga encosta de vez na haste.
    corte_dir = bojo.difference(box(w - T - CORTE, X / 2, w - T, X + 10))
    corte_esq = bojo.difference(box(T, X / 2, T + CORTE, X + 10))
    g["o"] = corta(bojo, r + 128, X - 62, -42)
    g["a"] = une(corte_dir, haste(dir_, 0, X))
    g["d"] = une(corte_dir, haste(dir_, 0, ASC))
    g["q"] = une(corte_dir, haste(dir_, DESC, X))
    g["b"] = une(corte_esq, haste(M, 0, ASC))
    g["p"] = une(corte_esq, haste(M, DESC, X))
    g["g"] = une(
        corte_dir,
        traco((dir_, X), (dir_, -30), *arco(r, -30, r - M, 110, 0, -150)),
    )
    g["c"] = traco(*arco(r, X / 2, r - M, X / 2 - M, 44, 316))
    g["e"] = corta(
        une(traco(*arco(r, X / 2, r - M, X / 2 - M, 0, 318)), traco((M, X / 2 - 8), (w, X / 2 - 8), t=T * 0.84)),
        JUNTA, X / 2 - 8, comprimento=T * 0.86,
    )
    arco_n = traco((M, X * 0.5), *arco(218, X * 0.56, 162, X * 0.44 - M, 180, 0), (380, 0))
    g["n"] = une(haste(M, 0, X), corta(arco_n, JUNTA, X - 66, 0, CORTE))
    g["h"] = une(haste(M, 0, ASC), corta(arco_n, JUNTA, X - 66, 0, CORTE))
    g["u"] = affinity.rotate(g["n"], 180, origin=(218, X / 2))
    m1 = traco((M, X * 0.5), *arco(196, X * 0.56, 140, X * 0.44 - M, 180, 0), (336, 0))
    m2 = affinity.translate(m1, 280).difference(box(270, X * 0.5, 280 + T + CORTE, X + 10))
    g["m"] = une(haste(M, 0, X), corta(m1, JUNTA, X - 66), m2)
    g["r"] = une(haste(M, 0, X), corta(traco((M, X * 0.5), *arco(211, X * 0.56, 155, X * 0.44 - M, 180, 62)), JUNTA, X - 66))
    g["i"] = une(haste(M, 0, X), ponto(M, X + 128))
    g["j"] = une(traco((110, X), (110, -40), *arco(20, -40, 90, 100, 0, -100)), ponto(110, X + 128))
    g["l"] = haste(M, 0, ASC)
    g["k"] = une(haste(M, 0, ASC), une(traco((400, X + 30), (90, 190)), traco((205, 300), (420, -30))).intersection(box(T + CORTE, 0, 600, X)))
    g["f"] = une(traco((130, 0), (130, 560), *arco(255, 560, 125, ASC - M - 560, 180, 90), (300, ASC - M)), traco((10, X - M), (290, X - M)))
    g["t"] = une(traco((130, 660), (130, 170), *arco(260, 170, 130, 170 - M, 180, 270), (315, M)), traco((10, X - M), (310, X - M)))
    meia = (X / 2 - M) / 2
    g["s"] = traco(*arco(200, X / 2 + meia, 144, meia, 32, 270), *arco(200, X / 2 - meia, 144, meia, 90, -148)[1:])
    corte = box(-100, 0, 1200, X)
    g["v"] = diagonal((40, X + 20), (225, 30), (410, X + 20)).intersection(corte)
    g["w"] = diagonal((40, X + 20), (190, 30), (345, X - 20), (500, 30), (650, X + 20)).intersection(corte)
    g["x"] = une(diagonal((30, -20), (410, X + 20)), diagonal((30, X + 20), (410, -20))).intersection(corte)
    g["y"] = une(traco((14, X + 82), (232, 40)), diagonal((420, X + 20), (150, DESC - 40))).intersection(box(-100, DESC, 800, X))
    g["z"] = une(traco((20, X - M), (400, X - M)), traco((10, M), (400, M)), traco((350, X - M), (60, M)))
    return g


def maiusculas():
    g = {}
    H = CAP
    w = 620
    r = w / 2
    anel = oval(w, H)
    corte = box(-200, 0, 1400, H)
    g["O"] = corta(anel, r + 178, H - 84, -44)
    g["Q"] = une(g["O"], traco((r + 60, 190), (w - 10, -40)))
    g["C"] = traco(*arco(r, H / 2, r - M, H / 2 - M, 46, 314))
    g["G"] = une(traco(*arco(r, H / 2, r - M, H / 2 - M, 46, 350)), traco((r + 20, H / 2 - 30), (w, H / 2 - 30)), traco((w - M, H / 2 - 30), (w - M, 150)))
    g["D"] = une(haste(M, 0, H), corta(traco((M, H - M), (270, H - M), *arco(270, H / 2, 280, H / 2 - M, 90, -90), (M, M)), JUNTA, H - M))
    g["A"] = une(
        traco((20, -30), (300, H + 10), (580, -30)),
        traco((120, 200), (480, 200), t=T * 0.9),
    ).intersection(corte)
    g["B"] = une(
        haste(M, 0, H),
        corta(traco((M, H - M), (290, H - M), *arco(290, 527, 150, 117, 90, -90), (M, 410)), JUNTA, H - M),
        traco((M, 385), (310, 385), *arco(310, 220.5, 175, 164.5, 90, -90), (M, M)),
    )
    g["E"] = une(haste(M, 0, H), traco((M, H - M), (440, H - M)), corta(traco((M, H / 2 + 10), (400, H / 2 + 10)), JUNTA, H / 2 + 10), traco((M, M), (450, M)))
    g["F"] = une(haste(M, 0, H), traco((M, H - M), (440, H - M)), corta(traco((M, H / 2 - 10), (390, H / 2 - 10)), JUNTA, H / 2 - 10))
    g["H"] = une(haste(M, 0, H), haste(510, 0, H), corta(traco((M, H / 2), (510, H / 2)), JUNTA, H / 2))
    g["I"] = haste(M, 0, H)
    g["J"] = traco((330, H), (330, 210), *arco(180, 210, 150, 210 - M, 0, -160))
    g["K"] = une(haste(M, 0, H), une(traco((520, H + 30), (90, 220)), traco((235, 390), (550, -30))).intersection(box(T + CORTE, 0, 900, H)))
    g["L"] = une(haste(M, 0, H), traco((M, M), (430, M)))
    g["M"] = une(haste(M, 0, H), haste(650, 0, H), diagonal((60, H + 20), (350, 190), (640, H + 20))).intersection(corte)
    g["N"] = une(haste(M, 0, H), haste(520, 0, H), diagonal((40, H + 20), (530, -20))).intersection(corte)
    g["P"] = une(haste(M, 0, H), corta(traco((M, H - M), (300, H - M), *arco(300, 467, 170, 177, 90, -90), (M, 290)), JUNTA, H - M))
    g["R"] = une(g["P"], traco((270, 300), (500, -30)).intersection(corte))
    meia = (H / 2 - M) / 2
    g["S"] = traco(*arco(255, H / 2 + meia, 199, meia, 34, 270), *arco(255, H / 2 - meia, 199, meia, 90, -146)[1:])
    g["T"] = une(haste(260, 0, H), traco((0, H - M), (520, H - M)))
    g["U"] = traco((M, H), (M, 260), *arco(283, 260, 227, 260 - M, 180, 360), (510, H))
    g["V"] = diagonal((30, H + 30), (290, 30), (550, H + 30)).intersection(corte)
    g["W"] = diagonal((30, H + 30), (225, 30), (440, H - 40), (655, 30), (850, H + 30)).intersection(corte)
    g["X"] = une(diagonal((20, -30), (540, H + 30)), diagonal((20, H + 30), (540, -30))).intersection(corte)
    g["Y"] = une(traco((20, H + 30), (275, 300), (530, H + 30)), haste(275, 0, 330)).intersection(corte)
    g["Z"] = une(traco((20, H - M), (510, H - M)), traco((10, M), (520, M)), traco((455, H - M), (70, M)))
    return g


def numeros():
    H = CAP
    corte = box(-200, 0, 1400, H)
    g = {}
    g["zero"] = corta(oval(510, H), 255 + 142, H - 82, -40)
    g["one"] = une(haste(210, 0, H), traco((10, 520), (190, H - 30))).intersection(corte)
    g["two"] = une(traco(*arco(235, 490, 180, 160, 165, 0), *arco(235, 490, 180, 160, 0, -38)[4:], (60, M + 20)), traco((10, M), (440, M))).intersection(corte)
    g["three"] = une(
        traco(*arco(220, 520, 165, 130, 150, -90)),
        traco(*arco(220, 218, 185, 168, 90, -150)),
        traco((150, 388), (230, 388)),
    )
    g["four"] = une(haste(370, 0, H), traco((380, H + 30), (60, 200)), traco((20, 185), (490, 185))).intersection(corte)
    g["five"] = une(traco((420, H - M), (90, H - M)), traco((95, H), (80, 360)), traco((70, 395), (230, 395), *arco(230, 222, 190, 173, 90, -150)))
    g["six"] = corta(une(oval(480, 440), traco(*arco(260, 330, 210, 320, 180, 78), t=T)), 330, 390, -30)
    g["seven"] = une(traco((10, H - M), (450, H - M)), traco((400, H - 30), (150, -30))).intersection(corte)
    g["eight"] = une(corta(oval(420, 370, H - 370), 210 + 104, H - 66, -40).buffer(0), affinity.translate(oval(480, 420), -30, 0))
    g["nine"] = affinity.rotate(g["six"], 180, origin=(240, H / 2))
    return g


def pontuacao():
    g = {}
    p = T * 1.14
    g["period"] = box(0, 0, p, p)
    g["comma"] = Polygon([(10, p), (10 + p, p), (10 + p, 20), (50, -110), (0, -110), (30, 0), (10, 0)])
    g["colon"] = une(box(0, 0, p, p), box(0, 330, p, 330 + p))
    g["semicolon"] = une(g["comma"], box(10, 330, 10 + p, 330 + p))
    g["exclam"] = une(box(0, 0, p, p), box(7, 200, 7 + T, CAP))
    g["question"] = une(box(150, 0, 150 + p, p), traco(*arco(210, 520, 160, 130, 165, -90), (207, 190)))
    g["hyphen"] = box(0, 230, 270, 230 + T * 0.9)
    g["endash"] = box(0, 230, 460, 230 + T * 0.9)
    g["emdash"] = box(0, 230, 760, 230 + T * 0.9)
    g["slash"] = traco((20, -80), (330, CAP + 40))
    g["parenleft"] = traco(*arco(260, 300, 210, 480, 120, 240))
    g["parenright"] = affinity.scale(g["parenleft"], -1, 1, origin=(130, 0))
    g["quotesingle"] = box(0, 470, 90, CAP)
    g["quotedbl"] = une(box(0, 470, 90, CAP), box(170, 470, 260, CAP))
    fecha = Polygon([(20, CAP), (120, CAP), (120, 600), (70, 480), (0, 480), (35, 600), (20, 600)])
    abre = affinity.rotate(fecha, 180, origin=(60, 590))
    g["quoteleft"], g["quoteright"] = abre, fecha
    g["quotedblleft"] = une(abre, affinity.translate(abre, 170))
    g["quotedblright"] = une(fecha, affinity.translate(fecha, 170))
    aro = traco(*arco(115, 150, 85, 115, 0, 180), *arco(115, 150, 85, 115, 180, 360), t=62)
    g["percent"] = une(
        affinity.translate(aro, 0, CAP - 300),
        affinity.translate(aro, 400, 0),
        traco((130, -30), (500, CAP + 30), t=62).intersection(box(0, 0, 900, CAP)),
    )
    g["dollar"] = None
    g["plus"] = une(box(0, 255, 400, 345), box(155, 100, 245, 500))
    g["equal"] = une(box(0, 160, 400, 250), box(0, 350, 400, 440))
    g["periodcentered"] = box(0, 250, p, 250 + p)
    return g


ACENTOS = {
    "acute": lambda: Polygon([(0, 0), (95, 0), (205, 150), (80, 150)]),
    "grave": lambda: Polygon([(205, 0), (110, 0), (0, 150), (125, 150)]),
    "circumflex": lambda: Polygon([(0, 0), (100, 0), (165, 70), (230, 0), (330, 0), (215, 150), (115, 150)]),
    "tilde": lambda: LineString([(20 + 300 * i / 40, 70 + 34 * math.sin(2 * math.pi * i / 40)) for i in range(41)]).buffer(40, cap_style="flat"),
    "dieresis": lambda: une(box(0, 20, 110, 130), box(190, 20, 300, 130)),
}
COMPOSTAS = {
    "áéíóú": "acute", "àèìòù": "grave", "âêîôû": "circumflex", "ãõñ": "tilde", "äëïöü": "dieresis",
}
NOMES = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
    ".": "period", ",": "comma", ":": "colon", ";": "semicolon", "!": "exclam", "?": "question", "-": "hyphen", "–": "endash", "—": "emdash",
    "/": "slash", "(": "parenleft", ")": "parenright", "'": "quotesingle", '"': "quotedbl", "‘": "quoteleft", "’": "quoteright",
    "“": "quotedblleft", "”": "quotedblright", "%": "percent", "$": "dollar", "+": "plus", "=": "equal", "·": "periodcentered",
}
# Ajuste entre pares que ficam abertos demais.
KERN = {("T", "aeocsuru"): -70, ("V", "aeo"): -45, ("Y", "aeou"): -70, ("A", "vVTY"): -45, ("L", "TVY"): -60, ("P", "a"): -35, ("r", "aoe"): -12, ("f", "aoe"): -14, ("v", "aeo"): -16, ("y", "aeo"): -16, ("F", "ao"): -30}


def desenhar():
    base = {**minusculas(), **maiusculas(), **numeros(), **pontuacao()}
    base["dollar"] = une(base["S"], box(255 - 38, -90, 255 + 38, CAP + 90))
    sem_ponto = haste(M, 0, X)
    glifos = {}
    for letras, acento in COMPOSTAS.items():
        for minuscula in letras:
            letra = unicodedata.normalize("NFD", minuscula)[0]
            for ch, corpo, topo in (
                (minuscula, sem_ponto if letra == "i" else base[letra], X + 62),
                (minuscula.upper(), base[letra.upper()], CAP + 45),
            ):
                marca = ACENTOS[acento]()
                x0, _, x1, _ = corpo.bounds
                m0, _, m1, _ = marca.bounds
                glifos[ch] = une(corpo, affinity.translate(marca, (x0 + x1) / 2 - (m0 + m1) / 2, topo))
    rabo = traco((0, 30), (0, -60), *arco(-40, -110, 62, 60, 60, -130), t=62)
    for ch, corpo in (("ç", base["c"]), ("Ç", base["C"])):
        x0, _, x1, _ = corpo.bounds
        glifos[ch] = une(corpo, affinity.translate(rabo, (x0 + x1) / 2 + 20, 0))
    return base, glifos


def contornos(forma):
    formas = forma.geoms if isinstance(forma, MultiPolygon) else [forma]
    pen = TTGlyphPen(None)
    for poligono in formas:
        if not isinstance(poligono, Polygon) or poligono.area < 60:
            continue
        poligono = orient(poligono.simplify(0.7), -1)
        for anel in [poligono.exterior, *poligono.interiors]:
            pontos = [(round(x), round(y)) for x, y in anel.coords[:-1]]
            pen.moveTo(pontos[0])
            for p in pontos[1:]:
                pen.lineTo(p)
            pen.closePath()
    return pen.glyph()


def main() -> None:
    base, compostas = desenhar()
    cmap, formas = {32: "space", 160: "space"}, {}
    for ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
        cmap[ord(ch)] = ch
        formas[ch] = base[ch]
    for ch, nome in NOMES.items():
        cmap[ord(ch)] = nome
        formas[nome] = base[nome]
    for ch, forma in compostas.items():
        nome = f"uni{ord(ch):04X}"
        cmap[ord(ch)] = nome
        formas[nome] = forma

    glifos, metricas = {".notdef": TTGlyphPen(None).glyph(), "space": TTGlyphPen(None).glyph()}, {".notdef": (400, 0), "space": (230, 0)}
    glifos[".notdef"] = contornos(box(50, 0, 350, CAP).difference(box(110, 60, 290, CAP - 60)))
    for nome, forma in formas.items():
        x0, _, x1, _ = forma.bounds
        reta = nome in "hnmuiIHMNlkK"
        lado = LADO if reta else LADO - 12
        if nome in "vwxyzAVWXYT":
            lado = 16
        glifos[nome] = contornos(affinity.translate(forma, lado - x0))
        direita = 16 if nome in "kK" else lado
        metricas[nome] = (round(x1 - x0 + lado + direita), round(lado))

    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glifos))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glifos)
    fb.setupHorizontalMetrics(metricas)
    fb.setupHorizontalHeader(ascent=930, descent=-240)
    fb.setupNameTable({"familyName": "Pausa", "styleName": "Bold", "uniqueFontIdentifier": "Pausa Bold 1.0", "fullName": "Pausa Bold", "psName": "Pausa-Bold", "version": "Version 1.0", "designer": "Gabriel Arcanjo", "description": "Fonte de titulos do CyberAlerta Guardian."})
    fb.setupOS2(sTypoAscender=930, sTypoDescender=-240, sTypoLineGap=0, usWinAscent=930, usWinDescent=240, usWeightClass=700, sxHeight=X, sCapHeight=CAP, fsSelection=0x20)
    fb.updateHead(macStyle=1)
    fb.setupPost()
    pares = "\n".join(f"  pos {a} {b} {v};" for (a, bs), v in KERN.items() for b in dict.fromkeys(bs))
    fb.addOpenTypeFeatures(f"feature kern {{\n{pares}\n}} kern;")
    for saida in SAIDAS:
        saida.parent.mkdir(parents=True, exist_ok=True)
        fb.font.flavor = "woff2" if saida.suffix == ".woff2" else None
        fb.font.save(saida)
        print(f"{saida.relative_to(RAIZ)}: {saida.stat().st_size / 1024:.1f} KB, {len(formas)} glifos")


if __name__ == "__main__":
    main()

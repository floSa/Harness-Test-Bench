"""Suite d'extraction gouvernée, version 4 : écriture à la main et passage au scanner.

Écriture à la main : polices manuscrites libres (polices/manuscrites/, licences OFL et Apache jointes),
une police et des réglages par scripteur (taille, inclinaison, pente de la ligne, encre, épaisseur), puis
des variations par mot (taille, ligne de base, rotation) et une déformation élastique douce qui rend
chaque lettre irrégulière. Tout est tiré d'une graine : deux rendus sont identiques.

Passage au scanner : page rendue en image, légère rotation, puis effets d'encre, de papier et de
numérisation d'Augraphy (licence MIT), compression JPEG.
"""
import contextlib
import io
import random
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ICI = Path(__file__).resolve().parent
POLICES = ICI / "polices" / "manuscrites"
# Écritures lisibles pour les valeurs ; écritures liées, plus difficiles, réservées aux signatures.
LISIBLES = ["Caveat.ttf", "Kalam-Light.ttf", "IndieFlower-Regular.ttf", "ShadowsIntoLight.ttf",
            "PatrickHand-Regular.ttf", "GochiHand-Regular.ttf", "JustAnotherHand-Regular.ttf",
            "ArchitectsDaughter-Regular.ttf", "GloriaHallelujah.ttf", "Handlee-Regular.ttf",
            "Mynerve-Regular.ttf", "SueEllenFrancisco-Regular.ttf", "ReenieBeanie.ttf", "NothingYouCouldDo.ttf"]
SIGNATURES = ["Cedarville-Cursive.ttf", "LaBelleAurore.ttf", "DawningofaNewDay.ttf", "Zeyada.ttf"]
# Taille apparente très différente d'une police à l'autre : facteur pour une hauteur d'écriture voisine.
ECHELLE = {"JustAnotherHand-Regular.ttf": 1.35, "SueEllenFrancisco-Regular.ttf": 1.4, "ReenieBeanie.ttf": 1.3,
           "ShadowsIntoLight.ttf": 1.05, "Caveat.ttf": 1.2, "NothingYouCouldDo.ttf": 0.95,
           "GloriaHallelujah.ttf": 0.85, "ArchitectsDaughter-Regular.ttf": 0.9}
ENCRES = [(0.06, 0.10, 0.45), (0.05, 0.05, 0.12), (0.08, 0.15, 0.52), (0.10, 0.10, 0.14), (0.02, 0.18, 0.46)]
DPI = 200
# Polices au trait fin : toujours épaissies, sinon le passage au scanner les efface.
FINES = {"ShadowsIntoLight.ttf", "ArchitectsDaughter-Regular.ttf", "Kalam-Light.ttf", "IndieFlower-Regular.ttf",
         "NothingYouCouldDo.ttf", "Handlee-Regular.ttf", "Mynerve-Regular.ttf"}


def scripteur(graine):
    """Réglages d'une personne : même police et même main pour tout ce qu'elle écrit."""
    r = random.Random(f"scripteur/{graine}")
    police = r.choice(LISIBLES)
    return {"police": police, "taille": r.uniform(11.5, 14.5), "inclinaison": r.uniform(-0.22, 0.12),
            "pente": r.uniform(-1.6, 1.6), "encre": r.choice(ENCRES), "epaisseur": 1 if police in FINES else r.choice([0, 0, 1]),
            "irregularite": r.uniform(0.7, 1.3), "signature": r.choice(SIGNATURES)}


def _police(nom, pt):
    return ImageFont.truetype(str(POLICES / nom), max(8, int(round(pt * ECHELLE.get(nom, 1.0) * DPI / 72))))


def _elastique(alpha, r, force, pas):
    """Déformation élastique douce : chaque trait se décale un peu, différemment partout."""
    h, w = alpha.shape
    g = np.random.default_rng(r.randrange(2**32))
    dx = cv2.GaussianBlur(g.uniform(-1, 1, (h, w)).astype(np.float32), (0, 0), pas) * force
    dy = cv2.GaussianBlur(g.uniform(-1, 1, (h, w)).astype(np.float32), (0, 0), pas) * force
    m = np.max(np.abs(dx)) or 1
    dx, dy = dx / m * force, dy / m * force
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(alpha, xs + dx, ys + dy, cv2.INTER_LINEAR, borderValue=0)


def _encrer(alpha, sc, r):
    """Couche d'encre : couleur du stylo, pression inégale (texture), bords légèrement adoucis."""
    g = np.random.default_rng(r.randrange(2**32))
    h, w = alpha.shape
    tex = cv2.GaussianBlur(g.uniform(0.86, 1.0, (h, w)).astype(np.float32), (0, 0), 1.2)
    a = np.clip(alpha.astype(np.float32) * tex, 0, 255).astype(np.uint8)
    rgb = np.zeros((h, w, 4), np.uint8)
    c = [int(255 * min(1, max(0, x + r.uniform(-0.04, 0.04)))) for x in sc["encre"]]
    rgb[..., 0], rgb[..., 1], rgb[..., 2], rgb[..., 3] = c[0], c[1], c[2], a
    return Image.fromarray(rgb, "RGBA")


def ecrire(texte, sc, graine, taille=None):
    """Image RGBA d'un texte écrit à la main ; renvoie (image, largeur en points, hauteur en points)."""
    r = random.Random(f"main/{graine}/{texte}")
    pt = (taille or sc["taille"])
    irr = sc["irregularite"]
    mots = texte.split(" ")
    rendus = []
    for m in mots:
        if not m:
            continue
        f = _police(sc["police"], pt * (1 + r.uniform(-0.06, 0.06) * irr))
        x0, y0, x1, y1 = f.getbbox(m)
        pad = int(f.size * 0.6)
        sep = "./:-,'\u2019"
        chiffre = any(c.isdigit() for c in m) or "'" in m or "\u2019" in m
        if chiffre:
            # Nombres, dates, adresses : lettre par lettre, un peu d'air autour des séparateurs (sinon
            # les points d'une adresse IP disparaissent dans certaines écritures).
            air = lambda i: int(f.size * 0.12) if (m[i] in sep or (i + 1 < len(m) and m[i + 1] in sep)) else 0
            larg_m = int(sum(f.getlength(c) + air(i) for i, c in enumerate(m))) + 2
            im = Image.new("L", (larg_m + 2 * pad, int(f.size * 1.9) + 2 * pad), 0)
            d, xc = ImageDraw.Draw(im), pad
            for i, c in enumerate(m):
                d.text((xc, pad), c, font=f, fill=255)
                xc += f.getlength(c) + air(i)
        else:
            im = Image.new("L", (x1 - x0 + 2 * pad, int(f.size * 1.9) + 2 * pad), 0)
            ImageDraw.Draw(im).text((pad - x0, pad), m, font=f, fill=255)
        if sc["epaisseur"]:
            im = im.filter(ImageFilter.MaxFilter(3))
        # Inclinaison de la main (cisaillement) et rotation propre au mot.
        sh = sc["inclinaison"] + r.uniform(-0.04, 0.04) * irr
        im = im.transform(im.size, Image.AFFINE, (1, sh, -sh * im.size[1] / 2, 0, 1, 0), Image.BICUBIC)
        im = im.rotate(r.uniform(-2.2, 2.2) * irr, Image.BICUBIC, expand=False)
        # Recadrage horizontal sur l'encre (la marge verticale garde la ligne de base commune).
        bb = im.getbbox()
        if bb:
            im = im.crop((max(0, bb[0] - 2), 0, min(im.size[0], bb[2] + 2), im.size[1]))
        rendus.append((im, f, r.uniform(-0.07, 0.07) * f.size * irr))
    if not rendus:
        rendus = [(Image.new("L", (10, 10), 0), _police(sc["police"], pt), 0)]
    espace = int(rendus[0][1].size * 0.32)
    xs_mots, x = [], 0
    for im, _, _ in rendus:          # positions d'abord : la toile contient le dernier mot en entier
        xs_mots.append(x)
        x += im.size[0] + espace + int(r.uniform(-0.25, 0.35) * espace)
    larg = xs_mots[-1] + rendus[-1][0].size[0] + 4
    pente = np.tan(np.radians(sc["pente"]))
    haut = max(im.size[1] for im, _, _ in rendus) + int(rendus[0][1].size * 0.6) + int(abs(pente) * larg)
    toile = Image.new("L", (larg, haut), 0)
    base = int(haut * 0.15) + (int(abs(pente) * larg) if pente < 0 else 0)
    for (im, f, dy), x in zip(rendus, xs_mots):
        y = int(base + dy + pente * x)
        toile.paste(im, (x, max(0, min(haut - im.size[1], y))), im)
    a = np.array(toile)
    a = _elastique(a, r, force=1.6 * irr, pas=6)
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    ys, xs = np.nonzero(a > 20)
    if len(xs):
        m = 6
        a = a[max(0, ys.min() - m):ys.max() + m, max(0, xs.min() - m):xs.max() + m]
    img = _encrer(a, sc, r)
    return img, img.size[0] * 72 / DPI, img.size[1] * 72 / DPI


def ecrire_lignes(texte, sc, graine, largeur_pt, taille=None):
    """Texte écrit à la main sur plusieurs lignes, coupées pour tenir dans largeur_pt."""
    mots = texte.split()
    lignes, cour = [], []
    for m in mots:
        essai = " ".join(cour + [m])
        if cour and ecrire(essai, sc, f"{graine}/mesure", taille)[1] > largeur_pt:
            lignes.append(" ".join(cour))
            cour = [m]
        else:
            cour.append(m)
    if cour:
        lignes.append(" ".join(cour))
    imgs = [ecrire(l, sc, f"{graine}/{k}", taille)[0] for k, l in enumerate(lignes)]
    inter = int(max(im.size[1] for im in imgs) * 0.85)
    toile = Image.new("RGBA", (max(im.size[0] for im in imgs) + 6, inter * (len(imgs) - 1) + imgs[-1].size[1] + 4),
                      (0, 0, 0, 0))
    for k, im in enumerate(imgs):
        toile.alpha_composite(im, (3, k * inter))
    return toile, toile.size[0] * 72 / DPI, toile.size[1] * 72 / DPI


def cases(texte, sc, graine, n=None, case_pt=13):
    """Champ en cases imprimées (une lettre par case), rempli à la main lettre par lettre."""
    r = random.Random(f"cases/{graine}/{texte}")
    n = max(n or len(texte), len(texte))
    c = int(case_pt * DPI / 72)
    toile = Image.new("RGBA", (c * n + 2, int(c * 1.25) + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(toile)
    gris = (110, 110, 110, 255)
    for k in range(n + 1):
        d.line([(k * c, int(c * 0.45)), (k * c, int(c * 1.25))], fill=gris, width=2)
    d.line([(0, int(c * 1.25)), (n * c, int(c * 1.25))], fill=gris, width=2)
    for k, ch in enumerate(texte):
        if ch == " ":
            continue
        im, _, _ = ecrire(ch, sc, f"{graine}/{k}", taille=case_pt * 1.15)
        im = im.rotate(r.uniform(-4, 4), Image.BICUBIC, expand=True)
        if im.size[1] > c * 1.1:
            im = im.resize((int(im.size[0] * c * 1.1 / im.size[1]), int(c * 1.1)), Image.LANCZOS)
        x = k * c + (c - im.size[0]) // 2 + r.randint(-3, 3)
        y = int(c * 1.2) - im.size[1] + r.randint(-4, 2)
        toile.alpha_composite(im, (max(0, x), max(0, y)))
    return toile, toile.size[0] * 72 / DPI, toile.size[1] * 72 / DPI


def croix(sc, graine, cote_pt=9):
    """Croix tracée à la main dans une case à cocher."""
    r = random.Random(f"croix/{graine}")
    c = int(cote_pt * 1.5 * DPI / 72)
    im = Image.new("L", (c, c), 0)
    d = ImageDraw.Draw(im)
    w = r.randint(3, 5)
    j = lambda: r.randint(-c // 10, c // 10)
    d.line([(c * 0.15 + j(), c * 0.15 + j()), (c * 0.85 + j(), c * 0.85 + j())], fill=255, width=w)
    d.line([(c * 0.85 + j(), c * 0.12 + j()), (c * 0.18 + j(), c * 0.88 + j())], fill=255, width=w)
    a = _elastique(np.array(im), r, force=2.0, pas=5)
    img = _encrer(a, sc, r)
    return img, cote_pt * 1.5, cote_pt * 1.5


def signature(sc, nom, graine):
    """Paraphe : nom dans une écriture liée, plus large et plus penchée, souligné d'un trait."""
    r = random.Random(f"signature/{graine}")
    s2 = dict(sc, police=sc["signature"], inclinaison=sc["inclinaison"] - 0.15, irregularite=1.5, epaisseur=1)
    im, l, h = ecrire(nom, s2, graine, taille=sc["taille"] * 1.8)
    w, hh = im.size
    toile = Image.new("RGBA", (w + 20, hh + 16), (0, 0, 0, 0))
    toile.alpha_composite(im, (10, 0))
    d = ImageDraw.Draw(toile)
    y = hh - r.randint(2, 8)
    c = tuple(int(255 * x) for x in sc["encre"]) + (230,)
    d.line([(r.randint(0, 20), y + r.randint(-3, 3)), (w + r.randint(0, 15), y - r.randint(4, 14))], fill=c, width=3)
    return toile, toile.size[0] * 72 / DPI, toile.size[1] * 72 / DPI


def png(img):
    f = io.BytesIO()
    img.save(f, format="PNG")
    f.seek(0)
    return f


# Passage au scanner -----------------------------------------------------------------------------

# Qualité de numérisation : propre (scanner de bureau récent), moyenne, dégradée (copie de copie,
# papier jauni, encre baveuse). La dégradée reste lisible : aucun effet ne masque le texte.
NIVEAUX = ["propre", "moyen", "degrade"]


def scanner(page_rgb, graine, niveau="moyen"):
    """Page numérisée : rotation légère, effets d'Augraphy (encre, papier, numérisation), JPEG."""
    import augraphy as ag
    r = random.Random(f"scanner/{graine}")
    np.random.seed(r.randrange(2**32))
    random.seed(r.randrange(2**32))
    im = page_rgb.convert("RGB")
    rot = {"propre": 0.4, "moyen": 0.9, "degrade": 1.6}[niveau]
    im = im.rotate(r.uniform(-rot, rot), Image.BICUBIC, expand=False, fillcolor=(255, 255, 255))
    if niveau == "propre":
        encre = [ag.InkBleed(intensity_range=(0.05, 0.12), kernel_size=(3, 3), severity=(0.1, 0.2), p=0.5)]
        papier = [ag.NoiseTexturize(sigma_range=(1, 2), turbulence_range=(2, 3), p=0.4)]
        apres = [ag.SubtleNoise(subtle_range=4, p=0.6)]
        qualite = (80, 90)
    elif niveau == "moyen":
        encre = [ag.InkBleed(intensity_range=(0.1, 0.25), kernel_size=(3, 3), severity=(0.2, 0.4), p=0.8),
                 ag.LowInkRandomLines(count_range=(3, 8), use_consistent_lines=False, noise_probability=0.1, p=0.4)]
        papier = [ag.ColorPaper(hue_range=(18, 32), saturation_range=(5, 15), p=0.5),
                  ag.NoiseTexturize(sigma_range=(1, 3), turbulence_range=(2, 4), p=0.6)]
        apres = [ag.SubtleNoise(subtle_range=8, p=0.8), ag.Brightness(brightness_range=(0.92, 1.05), p=0.6)]
        qualite = (68, 82)
    else:
        encre = [ag.InkBleed(intensity_range=(0.25, 0.45), kernel_size=(3, 5), severity=(0.35, 0.6), p=1.0),
                 ag.LowInkRandomLines(count_range=(2, 5), use_consistent_lines=False, noise_probability=0.1, p=0.5)]
        papier = [ag.ColorPaper(hue_range=(20, 32), saturation_range=(18, 40), p=0.9),
                  ag.NoiseTexturize(sigma_range=(4, 8), turbulence_range=(3, 6), p=0.9)]
        apres = [ag.SubtleNoise(subtle_range=14, p=1.0), ag.Brightness(brightness_range=(0.85, 1.0), p=0.8),
                 ag.Jpeg(quality_range=(40, 60), p=0.6)]
        qualite = (55, 68)
    pipeline = ag.AugraphyPipeline(ink_phase=encre, paper_phase=papier, post_phase=apres,
                                   random_seed=r.randrange(2**31))
    arr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    # Augraphy écrit un cache d'images dans le dossier courant : exécution dans un dossier temporaire.
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        out = pipeline(arr)
    out = out[0] if isinstance(out, tuple) else out
    if out.ndim == 2:
        out = cv2.cvtColor(out, cv2.COLOR_GRAY2BGR)
    pil = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
    f = io.BytesIO()
    if niveau == "degrade":
        pil = pil.filter(ImageFilter.GaussianBlur(r.uniform(0.3, 0.6)))
    pil.save(f, format="JPEG", quality=r.randint(*qualite), optimize=True)
    return f.getvalue()

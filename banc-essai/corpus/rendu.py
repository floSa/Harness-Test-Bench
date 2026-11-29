"""Corpus : rendu PDF d'un document à partir de ses zones et occurrences.

RenduBase : polices DejaVu (livrées avec matplotlib) pour écrire tels quels les caractères des pièges
(tirets, espaces fines, lettres cyrilliques, ligatures, caractères invisibles), quatre gabarits
(fiche, rapport, compact, bordereau), images posées par des flowables qui notent leur page et leur
cadre (plaque, logo, tampon, couche OCR, encart scanné), cadres GMAO et intervenant, erratum,
brouillon, notes, en-tête et pied de page.
Rendu : page d'entrée en grille (cases de tailles différentes, logo, cases vides), tableaux de mesures
à entrées multiples, schéma de principe, cases à cocher, texte rédigé en quatre sections et, pour le
corpus scanné, écriture à la main (manuscrit.py) et signatures manuscrites.
"""
import io
import os
import random
import re
from xml.sax.saxutils import escape

import matplotlib
import pymupdf
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import paragraph as _paragraphe
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

import dessins
import textes
import canon as cn
from document import VOISINS
import manuscrit as gm
import textes as tx
from reportlab.platypus import KeepTogether

_TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
for _nom in ["DejaVuSans", "DejaVuSans-Bold", "DejaVuSerif", "DejaVuSerif-Bold", "DejaVuSerif-Italic",
             "DejaVuSansMono", "DejaVuSansMono-Bold", "DejaVuSans-Oblique"]:
    pdfmetrics.registerFont(TTFont(_nom, os.path.join(_TTF, f"{_nom}.ttf")))


# Les espaces fines, de chiffre et insécables étroites sont des pièges : le découpage des mots des
# paragraphes de reportlab les remplacerait par des espaces ordinaires (str.split). L'espace insécable
# U+00A0 n'est pas employée : DejaVu la dessine avec le glyphe de l'espace, la couche texte la perdrait.
_ESPACES_GARDEES = "\u2007\u2009\u202f\u200b"
_wsc = "".join(c for c in _paragraphe._wsc if c not in _ESPACES_GARDEES)
_coupe = re.compile("[%s]+" % re.escape(_wsc)).split
_paragraphe._wsc_re_split = _coupe
_paragraphe.split = lambda text, delim=None: _coupe(text) if delim is None else text.split(delim)


def visuel(t):
    """Ce que l'œil voit d'une chaîne : caractères invisibles retirés, lettres d'autres alphabets
    remplacées par leur sosie latin (pour les images, qui n'ont pas de couche texte)."""
    return "".join(cn.VERS_LATIN.get(c, c) for c in t if c not in cn.INVISIBLES)


def _png(pil):
    f = io.BytesIO()
    pil.save(f, format="PNG")
    f.seek(0)
    return f


def manuscrit(texte, graine, taille=13):
    r = random.Random(graine)
    t = visuel(texte)
    l = stringWidth(t, "DejaVuSerif-Italic", taille) + 14
    angle = r.uniform(-3, 3)

    def dessin(c):
        c.translate(5, 7)
        c.rotate(angle)
        c.setFillColorRGB(0.08, 0.14, 0.55)
        c.setFont("DejaVuSerif-Italic", taille)
        c.drawString(0, 0, t)

    return dessins.raster(dessin, l, taille + 12, dpi=200, alpha=True), l, taille + 12


def frappe(texte, graine, police="DejaVuSansMono", taille=9.5):
    """Texte imprimé puis numérisé (pour la couche OCR) : image légèrement bruitée."""
    t = visuel(texte)
    l = stringWidth(t, police, taille) + 8

    def dessin(c):
        c.setFillColorRGB(0.12, 0.12, 0.12)
        c.setFont(police, taille)
        c.drawString(4, 4, t)

    img = dessins.raster(dessin, l, taille + 7, dpi=170)
    jpeg, _ = dessins.degrader(img, graine)
    return PILImage.open(io.BytesIO(jpeg)), l, taille + 7


def plaque(lignes):
    larg = max(230, max(stringWidth(visuel(x), "DejaVuSansMono", 8) for x in lignes) + 36)
    h = 22 + 12 * len(lignes)

    def dessin(c):
        c.setFillColorRGB(0.78, 0.79, 0.80)
        c.roundRect(1, 1, larg - 2, h - 2, 6, fill=1, stroke=0)
        c.setFillColorRGB(0.45, 0.46, 0.48)
        for x, y in [(9, 9), (larg - 9, 9), (9, h - 9), (larg - 9, h - 9)]:
            c.circle(x, y, 3, fill=1, stroke=0)
        c.setFillColorRGB(0.1, 0.1, 0.1)
        y = h - 18
        for i, l in enumerate(lignes):
            c.setFont("DejaVuSans-Bold" if i == 0 else "DejaVuSansMono", 9 if i == 0 else 8)
            c.drawString(18, y, visuel(l))
            y -= 12

    return dessins.raster(dessin, larg, h, dpi=150), larg, h


def tampon(lignes, couleur, graine):
    r = random.Random(graine)
    angle = r.uniform(-10, 10)
    larg = max(170, max(stringWidth(visuel(x), "DejaVuSans-Bold", 12) for x in lignes) + 30)

    def dessin(c):
        c.translate(larg / 2, 45)
        c.rotate(angle)
        c.setStrokeColorRGB(*couleur)
        c.setFillColorRGB(*couleur)
        c.setLineWidth(2)
        c.roundRect(-larg / 2 + 8, -32, larg - 16, 64, 8, fill=0, stroke=1)
        y = 10
        for i, l in enumerate(lignes):
            c.setFont("DejaVuSans-Bold", 14 if i == 0 else 12)
            c.drawCentredString(0, y, visuel(l))
            y -= 16

    return dessins.raster(dessin, larg, 90, dpi=150, alpha=True), larg, 90


class Trace(Flowable):
    """Enveloppe qui note la page et le cadre (coordonnées PyMuPDF) des occurrences dessinées."""

    def __init__(self, interne, ids, registre):
        super().__init__()
        self.interne, self.ids, self.registre = interne, ids, registre

    def wrap(self, aw, ah):
        self.w, self.h = self.interne.wrap(aw, ah)
        return self.w, self.h

    def drawOn(self, canvas, x, y, _sW=0):
        H = canvas._pagesize[1]
        page = canvas.getPageNumber() - 1
        # Coordonnées de page : une case de tableau est dessinée dans un repère translaté.
        # L'image intérieure applique son propre alignement (centrée par défaut) : même décalage ici.
        xa = self.interne._hAlignAdjust(x, _sW) if hasattr(self.interne, "_hAlignAdjust") else x
        a, b, c, d, e, f = canvas._currentMatrix
        x0, y0 = a * xa + c * y + e, b * xa + d * y + f
        for i in self.ids:
            self.registre.setdefault(i, []).append({"page": page, "cadre": [round(x0, 1), round(H - y0 - self.h, 1),
                                                                             round(x0 + self.w, 1), round(H - y0, 1)]})
        self.interne.drawOn(canvas, x, y, _sW)


class CoucheOCR(Flowable):
    """Image d'un texte numérisé, avec une couche texte invisible (celle d'une reconnaissance)."""

    def __init__(self, pil, l, h, couche, police="DejaVuSansMono", taille=9.5):
        super().__init__()
        self.pil, self.l, self.h, self.couche, self.police, self.taille = pil, l, h, couche, police, taille

    def wrap(self, aw, ah):
        return self.l, self.h

    def draw(self):
        c = self.canv
        from reportlab.lib.utils import ImageReader
        c.drawImage(ImageReader(_png(self.pil)), 0, 0, self.l, self.h)
        t = c.beginText(4, 4)
        t.setTextRenderMode(3)
        t.setFont(self.police, self.taille)
        t.textLine(self.couche)
        c.drawText(t)


class RenduBase:
    def __init__(self, doc, ct, graine):
        self.doc, self.ct, self.graine = doc, ct, graine
        self.z, self.occ = ct["zones"], ct["occ"]
        self.fr = doc["langue"] == "fr"
        self.presta = doc["prestataire"]
        self.r = random.Random(f"{graine}/{doc['id']}/rendu")
        self.police, self.gras = self.presta["police"]
        self.gabarit = doc["gabarit"]
        corps = 8.2 if self.gabarit == "compact" else self.r.choice([9, 9.5])
        self.corps = corps
        b = ParagraphStyle("b", fontName=self.police, fontSize=corps, leading=corps * 1.3)
        self.s = {"corps": b, "titre": ParagraphStyle("t", parent=b, fontName=self.gras, fontSize=corps + 4,
                                                      leading=(corps + 4) * 1.3),
                  "inter": ParagraphStyle("i", parent=b, fontName=self.gras, fontSize=corps + 1,
                                          leading=(corps + 1) * 1.4, spaceBefore=6, spaceAfter=3),
                  "case": ParagraphStyle("c", parent=b, fontSize=corps - 0.5, leading=(corps - 0.5) * 1.25),
                  "caseg": ParagraphStyle("cg", parent=b, fontName=self.gras, fontSize=corps - 0.5,
                                          leading=(corps - 0.5) * 1.25),
                  "petit": ParagraphStyle("p", parent=b, fontSize=corps - 1.5, leading=(corps - 1.5) * 1.3)}
        self.registre = {}
        self.couleur = colors.Color(*self.presta["couleur"])
        self.remplissage = self.r.sample(textes.REMPLISSAGE[doc["langue"]], len(textes.REMPLISSAGE[doc["langue"]]))
        self.n_img = 0

    def t(self, fr, en):
        return fr if self.fr else en

    def remplir(self, k):
        out = []
        for _ in range(k):
            if not self.remplissage:
                self.remplissage = self.r.sample(textes.REMPLISSAGE[self.doc["langue"]],
                                                 len(textes.REMPLISSAGE[self.doc["langue"]]))
            out.append(self.remplissage.pop())
        return out

    # Occurrences en flowables ---------------------------------------------------------------------

    def html(self, i):
        o = self.occ[i]
        t = escape(o["texte"])
        return f"<strike>{t}</strike>" if "barre" in o["contexte"] else t

    def fl(self, ids, style="case"):
        """Flowable d'une case : textes en paragraphe, images à côté."""
        morceaux = []
        textes_ = []
        for i in ids:
            o = self.occ[i]
            if o["mode"] == "texte":
                textes_.append(self.html(i))
                continue
            if textes_:
                morceaux.append(Paragraph("&nbsp;&nbsp;".join(textes_), self.s[style]))
                textes_ = []
            self.n_img += 1
            g = f"{self.graine}/{self.doc['id']}/img{self.n_img}"
            if o["mode"] == "manuscrit":
                pil, l, h = manuscrit(o["texte"], g)
                morceaux.append(Trace(Image(_png(pil), l, h), [i], self.registre))
            elif o["mode"] == "ocr":
                pil, l, h = frappe(o["texte"], g)
                morceaux.append(Trace(CoucheOCR(pil, l, h, o["couche"]), [i], self.registre))
            else:
                raise ValueError(o["mode"])
        if textes_:
            morceaux.append(Paragraph("&nbsp;&nbsp;".join(textes_), self.s[style]))
        if len(morceaux) == 1:
            return morceaux[0]
        t = Table([morceaux], hAlign="LEFT")
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        return t

    # Blocs ----------------------------------------------------------------------------------------

    def titre(self, fr, en):
        return Paragraph(escape(self.t(fr, en)), self.s["inter"])

    def table_lignes(self, lignes, largeur, colonnes=2):
        if not lignes:
            return []
        lignes = list(lignes)
        cel = [[Paragraph(escape(l["libelle"]), self.s["caseg"]), self.fl(l["occs"])] for l in lignes]
        if colonnes == 4:
            rows = []
            for k in range(0, len(cel), 2):
                a = cel[k]
                b = cel[k + 1] if k + 1 < len(cel) else ["", ""]
                rows.append(a + b)
            w = [largeur * 0.17, largeur * 0.33, largeur * 0.17, largeur * 0.33]
        else:
            rows = cel
            w = [largeur * 0.38, largeur * 0.62]
        t = Table(rows, colWidths=w, hAlign="LEFT")
        st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
              ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
        if self.gabarit in ("fiche", "bordereau"):
            st += [("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]
        elif self.gabarit == "compact":
            st += [("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.lightgrey)]
        t.setStyle(TableStyle(st))
        return [t, Spacer(1, 6)]

    def paragraphes_lignes(self, lignes):
        out = []
        for l in lignes:
            if all(self.occ[i]["mode"] == "texte" for i in l["occs"]):
                out.append(Paragraph(f"<font name='{self.gras}'>{escape(l['libelle'])}</font> : "
                                     + "&nbsp;&nbsp;".join(self.html(i) for i in l["occs"]), self.s["corps"]))
            else:
                out += self.table_lignes([l], 460)
        return out + [Spacer(1, 4)]

    def identification(self, largeur):
        lignes = self.melanger(self.z["identification"])
        if self.gabarit == "rapport":
            return [self.titre("Équipement et intervention", "Equipment and visit")] + self.paragraphes_lignes(lignes)
        col = 4 if self.gabarit in ("fiche", "compact") and largeur > 400 else 2
        return [self.titre("Identification", "Identification")] + self.table_lignes(lignes, largeur, col)

    def melanger(self, lignes):
        lignes = list(lignes)
        self.r.shuffle(lignes)
        return lignes

    def bloc_images(self):
        out = []
        cel = []
        if self.ct["plaque"]:
            ids = list(self.z["plaque"])
            lignes = [self.ct.get("plaque_entete", "")]
            for i in ids:
                o = self.occ[i]
                pref = "S/N " if o["cle"] == "numero_serie" else "Type "
                lignes.append(pref + o["texte"])
            lignes += [f"{self.t('Année', 'Year')} 20{self.r.randint(15, 24)}", "230 V  50 Hz"]
            pil, l, h = plaque(lignes)
            idp = ids + ([self.ct["id_plaque_constructeur"]] if self.ct.get("id_plaque_constructeur") is not None else [])
            cel.append(Trace(Image(_png(pil), l, h), idp, self.registre))
        for i in self.z["logo"]:
            o = self.occ[i]
            ent = {"nom": visuel(o["texte"]), "couleur": self.doc["constructeur"]["couleur"],
                   "style": self.doc["constructeur"]["style"]}
            pil = dessins.logo(ent)
            cel.append(Trace(Image(_png(pil), dessins.LOGO_L, dessins.LOGO_H), [i], self.registre))
        if cel:
            t = Table([cel], hAlign="LEFT")
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            out += [t, Spacer(1, 6)]
        return out

    def reseau(self, largeur):
        if not self.z["reseau"]:
            return []
        return [self.titre("Réseau de l'automate", "Controller network")] + self.table_lignes(
            self.melanger(self.z["reseau"]), largeur)

    def caracteristiques(self, largeur):
        return [self.titre("Caractéristiques", "Ratings")] + self.table_lignes(
            self.melanger(self.z["caracteristiques"]), largeur)

    def mesures(self, largeur):
        out = [self.titre("Mesures", "Measurements")]
        A, B = self.z["mesures"]["A"], self.z["mesures"]["B"]
        tables = [("A", A), ("B", B)] if A else [("B", B)]
        noms = {"A": self.t("Tableau 1 — relevé rapide", "Table 1 — quick check"),
                "B": self.t("Tableau 2 — relevé complet", "Table 2 — full check")}
        for k, lignes in tables:
            if A:
                out.append(Paragraph(escape(noms[k]), self.s["caseg"]))
            lignes = self.melanger(lignes)
            rows = [[Paragraph(escape(self.t("Grandeur", "Quantity")), self.s["caseg"]),
                     Paragraph(escape(self.t("Valeur", "Value")), self.s["caseg"])]]
            rows += [[Paragraph(escape(l["libelle"]), self.s["case"]), self.fl(l["occs"])] for l in lignes]
            t = Table(rows, colWidths=[largeur * 0.55, largeur * 0.45], hAlign="LEFT")
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                   ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.92, 0.92, 0.92)),
                                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            out += [t, Spacer(1, 5)]
        for dsg in self.z["designations"]:
            num = "1" if dsg["tableau"] == "A" else "2"
            out.append(Paragraph(escape(self.t(
                f"Pour la grandeur « {dsg['libelle']} », seule la valeur du tableau {num} fait foi.",
                f"For « {dsg['libelle']} », only the value in table {num} is authoritative.")), self.s["corps"]))
        return out + [Spacer(1, 4)]

    def cadres(self, largeur):
        out = []
        for c in self.z["cadres"]:
            rows = [[Paragraph(escape(self.t("Valeur préremplie (GMAO)", "Pre-filled value (CMMS)")), self.s["caseg"]),
                     Paragraph(escape(self.t("Valeur relevée par l'intervenant", "Value recorded by the technician")),
                               self.s["caseg"])],
                    [self.fl([c["gmao"]]), self.fl([c["intervenant"]])]]
            t = Table(rows, colWidths=[largeur * 0.5, largeur * 0.5], hAlign="LEFT")
            t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, self.couleur),
                                   ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.grey)]))
            out += [Paragraph(escape(c["libelle"]), self.s["caseg"]), t, Spacer(1, 6)]
        if out:
            out = [self.titre("Relevés", "Readings")] + out
        return out

    def encarts(self, largeur):
        out = []
        for e in self.z["encarts"]:
            ids = e["occs"]
            texte_l = e["libelle"] + " : " + "  ".join(visuel(self.occ[i]["texte"]) for i in ids)
            l = stringWidth(texte_l, "DejaVuSans", 10) + 30
            titre = self.t("Extrait du carnet de bord (copie numérisée)", "Logbook extract (scanned copy)")

            def dessin(c, texte_l=texte_l, titre=titre):
                c.setFillColorRGB(0.97, 0.96, 0.92)
                c.rect(0, 0, l, 44, fill=1, stroke=0)
                c.setFillColorRGB(0.15, 0.15, 0.15)
                c.setFont("DejaVuSans-Bold", 8)
                c.drawString(10, 30, titre)
                c.setFont("DejaVuSans", 10)
                c.drawString(10, 12, texte_l)

            img = dessins.raster(dessin, l, 44, dpi=150)
            jpeg, _ = dessins.degrader(img, f"{self.graine}/{self.doc['id']}/encart{len(out)}")
            pil = PILImage.open(io.BytesIO(jpeg))
            out += [Trace(Image(_png(pil), l, 44), ids, self.registre), Spacer(1, 6)]
        return out

    def phrase(self, e):
        o = [self.html(i) for i in e["occs"]]
        v = "&nbsp;&nbsp;".join(o)
        sem, lib = e["sem"], escape(e["libelle"])
        modeles = {
            "date_intervention": self.t("L'intervention sur site a eu lieu le {v}.", "The site visit took place on {v}."),
            "site": self.t("Elle s'est déroulée sur le site client {v}.", "Work was carried out at the customer site {v}."),
            "technicien": self.t("Elle a été conduite par {v}, technicien responsable.",
                                 "It was led by {v}, lead technician."),
            "modele": self.t("L'équipement concerné est de type {v}.", "The unit concerned is a type {v}."),
        }
        if e.get("phrase") == "semantique" and sem in modeles:
            return modeles[sem].format(v=v)
        return self.t(f"Pour mémoire, {lib[0].lower() + lib[1:]} : {v}.", f"For the record, {lib[0].lower() + lib[1:]}: {v}.")

    def recit(self):
        entrees = list(self.z["recit"]) + list(self.z["pour_memoire"])
        self.r.shuffle(entrees)
        out = [self.titre("Déroulement de l'intervention", "Course of the visit")]
        k = 2 if self.gabarit == "compact" else (5 if self.gabarit == "rapport" else 3)
        phrases = [escape(p) for p in self.remplir(k)]
        for e in entrees:
            phrases.insert(self.r.randint(0, len(phrases)), self.phrase(e))
        moitie = (len(phrases) + 1) // 2
        for bloc in (phrases[:moitie], phrases[moitie:]):
            if bloc:
                out.append(Paragraph(" ".join(bloc), self.s["corps"]))
                out.append(Spacer(1, 4))
        return out

    def conclusion(self, largeur):
        out = [self.titre("Conclusion et validation", "Conclusion and sign-off")]
        out += self.table_lignes(self.melanger(self.z["conclusion"]), largeur)
        for i in self.z["tampon"]:
            o = self.occ[i]
            pil, l, h = tampon([self.t("VALIDÉ LE", "APPROVED ON"), o["texte"]], (0.1, 0.25, 0.65),
                               f"{self.graine}/{self.doc['id']}/tampon")
            out += [Trace(Image(_png(pil), l * 0.8, h * 0.8), [i], self.registre), Spacer(1, 4)]
        rows = []
        for k, s in enumerate(self.z["signatures"]):
            sig = ""
            if s["signe"]:
                sig = Image(_png(dessins.signature(f"{self.graine}/{self.doc['id']}/sig{k}")), 90, 28)
            rows.append([Paragraph(escape(s["role"]), self.s["caseg"]), self.fl(s["occs"]), sig])
        if rows:
            t = Table(rows, colWidths=[largeur * 0.32, largeur * 0.38, largeur * 0.3], hAlign="LEFT")
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.lightgrey)]))
            out += [Paragraph(escape(self.t("Signatures", "Signatures")), self.s["caseg"]), t]
        return out

    def notes(self):
        out = []
        for n in self.z["notes"]:
            v = "&nbsp;&nbsp;".join(self.html(i) for i in n["occs"])
            out.append(Paragraph(f"({n['num']}) {escape(n['libelle'])} : {v}.", self.s["petit"]))
        if out:
            out = [Spacer(1, 6), Paragraph(escape(self.t("Notes", "Notes")), self.s["caseg"])] + out
        return out

    def annexes(self, largeur):
        out = []
        if self.z["erratum"]:
            out += [self.titre("Erratum", "Erratum")]
            for e in self.z["erratum"]:
                a, n = self.html(e["ancien"]), self.html(e["nouveau"])
                lib = escape(e["libelle"])
                out.append(Paragraph(self.t(
                    f"La valeur « {a} » indiquée pour « {lib} » dans le corps du rapport est erronée ; lire « {n} ».",
                    f"The value « {a} » given for « {lib} » in the body of the report is wrong; read « {n} »."),
                    self.s["corps"]))
        if self.z["brouillon"]:
            out += [self.titre("Annexe — projet de rapport (version non signée, remplacée par la présente)",
                               "Appendix — draft report (unsigned version, superseded by this one)")]
            out += self.table_lignes(self.z["brouillon"], largeur)
            out.append(Paragraph(escape(self.t("Projet non signé — sans valeur contractuelle.",
                                               "Unsigned draft — not binding.")), self.s["petit"]))
        return out

    # Pages ----------------------------------------------------------------------------------------

    def decor(self, c, doc_):
        L, H = c._pagesize
        c.saveState()
        c.setFillColor(self.couleur)
        c.setFont(self.gras, 11)
        c.drawString(36, H - 34, visuel(self.presta["nom"]))
        c.setFont(self.police, 8)
        c.setFillColor(colors.black)
        code = self.doc["v"]["reference_rapport"][0]
        import univers as gu
        titre = self.t(f"Rapport d'intervention — {gu.CODES_INTERVENTION[code][0]}",
                       f"Service report — {gu.CODES_INTERVENTION[code][1]}")
        c.drawRightString(L - 36, H - 34, titre)
        c.setStrokeColor(self.couleur)
        c.line(36, H - 40, L - 36, H - 40)
        morceaux = []
        for i in self.z["pied"]:
            o = self.occ[i]
            lib = {"reference_rapport": self.t("Réf.", "Ref."), "site": self.t("Site :", "Site:"),
                   "technicien": self.t("Intervenant :", "Technician:")}[o["cle"]]
            morceaux.append(f"{lib} {o['texte']}")
        morceaux.append(f"page {c.getPageNumber()}")
        c.setFont(self.police, 7.5)
        c.drawString(36, 22, "   —   ".join(morceaux))
        c.restoreState()

    def histoire(self, largeur):
        g = self.gabarit
        H = []
        H.append(Paragraph(escape(self.t("Rapport d'intervention", "Service report")), self.s["titre"]))
        H.append(Spacer(1, 4))
        if g == "rapport":
            H += self.recit() + self.identification(largeur) + self.bloc_images() + self.reseau(largeur) + \
                 self.caracteristiques(largeur) + self.mesures(largeur) + self.cadres(largeur) + self.encarts(largeur) + \
                 self.conclusion(largeur) + self.notes()
        elif g == "compact":
            H += self.identification(largeur) + self.bloc_images() + self.reseau(largeur) + \
                 self.mesures(largeur) + self.caracteristiques(largeur) + self.cadres(largeur) + self.encarts(largeur) + \
                 self.recit() + self.conclusion(largeur) + self.notes()
        elif g == "bordereau":
            gauche = self.identification(largeur * 0.52)
            droite = self.bloc_images() + self.reseau(largeur * 0.42) + self.caracteristiques(largeur * 0.42)
            t = Table([[gauche, droite]], colWidths=[largeur * 0.55, largeur * 0.45], hAlign="LEFT")
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            H += [t] + self.mesures(largeur * 0.7) + self.cadres(largeur * 0.7) + self.encarts(largeur) + \
                self.recit() + self.conclusion(largeur * 0.8) + self.notes()
        else:
            H += self.identification(largeur) + self.bloc_images() + self.reseau(largeur) + \
                 self.caracteristiques(largeur) + self.mesures(largeur) + self.cadres(largeur) + \
                 self.encarts(largeur) + self.recit() + self.conclusion(largeur) + self.notes()
        ann = self.annexes(largeur)
        if ann:
            H += [PageBreak()] + ann
        return H

    def rendre(self):
        taille = landscape(A4) if self.gabarit == "bordereau" else A4
        f = io.BytesIO()
        d = BaseDocTemplate(f, pagesize=taille, leftMargin=36, rightMargin=36, topMargin=52, bottomMargin=40,
                            invariant=1, title="", author="", subject="", creator="", producer="")
        L, H = taille
        d.addPageTemplates([PageTemplate("une", [Frame(36, 40, L - 72, H - 92, id="u")], onPage=self.decor)])
        hist = self.histoire(L - 72)
        d.build(hist)
        pdf = f.getvalue()
        n = len(pymupdf.open(stream=pdf, filetype="pdf"))
        return pdf, self.registre, n


NOMBRES = ("volume_dose_l", "debit_l_h", "pression_bar")
AVANT = {"volume_dose_l": "dose_avant", "debit_l_h": "debit_avant", "pression_bar": "pression_avant"}
GRANDEURS = {"volume_dose_l": ("Dose délivrée", "Delivered dose"), "debit_l_h": ("Débit", "Flow rate"),
             "pression_bar": ("Pression de service", "Operating pressure")}
LIB_SCHEMA = {"volume_dose_l": ("Dose réglée", "Dose set"), "debit_l_h": ("Q après réglage", "Q as left"),
              "pression_bar": ("P service", "P operating"), "adresse_automate": ("Automate — IP", "PLC — IP"),
              "tarage": ("Tarage soupape", "Relief valve"), "debit_max": ("Q max", "Q max"),
              "passerelle": ("Passerelle", "Gateway")}
CASES_VIDES = [("N° de lot", "Batch no."), ("Bon de livraison", "Delivery note"), ("Code chantier", "Job code"),
               ("Visa exploitant", "Operator initials"), ("Réserve client", "Customer remark"),
               ("Pièces jointes", "Attachments")]


class Rendu(RenduBase):
    def __init__(self, doc, ct, graine):
        super().__init__(doc, ct, graine)
        self.r4 = random.Random(f"{graine}/{doc['id']}/rendu4")
        self.scanne = doc["support"] == "scanne"
        self.main = self.z["main"]
        tech = doc["v"]["technicien"]
        self.sc_form = gm.scripteur(f"{graine}/{doc['id']}/{tech}")
        self.sc_autres = {}
        self.logo_p = dessins.logo(self.presta)
        self.gabarits_pris = {}

    def sc(self, qui):
        if qui not in self.sc_autres:
            self.sc_autres[qui] = gm.scripteur(f"{self.graine}/{self.doc['id']}/{qui}")
        return self.sc_autres[qui]

    # Cellules ---------------------------------------------------------------------------------

    def _image_main(self, o, maxl=210):
        self.n_img += 1
        g = f"{self.graine}/{self.doc['id']}/main{self.n_img}"
        texte = visuel(o["texte"])
        if o["zone"] == "signatures":
            sc = self.sc(o["texte"])
        elif o["zone"] == "corrections":
            sc = self.sc("correcteur")
        else:
            sc = self.sc_form
        if o["cle"] == "numero_serie" and o["zone"] == "identification" and len(texte) <= 14:
            pil, l, h = gm.cases(texte, sc, g)
        else:
            pil, l, h = gm.ecrire(texte, sc, g)
            if l * 0.8 > maxl and " " in texte:
                # Trop long pour la case : retour à la ligne plutôt qu'une écriture rétrécie illisible.
                pil, l, h = gm.ecrire_lignes(texte, sc, g, maxl / 0.9)
        if l > maxl:
            l, h = maxl, h * maxl / l
        return Image(_png(pil), l, h)

    def fl(self, ids, style="case", maxl=210):
        if not any(self.occ[i]["mode"] == "manuscrit" for i in ids):
            return super().fl(ids, style)
        morceaux = []
        part = maxl / len(ids)
        for i in ids:
            o = self.occ[i]
            if o["mode"] == "manuscrit":
                morceaux.append(Trace(self._image_main(o, part), [i], self.registre))
            else:
                morceaux.append(super().fl([i], style))
        if len(morceaux) == 1:
            return morceaux[0]
        t = Table([morceaux], hAlign="LEFT")
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        return t

    def petit_gris(self, texte):
        return Paragraph(f"<font color='#555555'>{escape(texte)}</font>", self.s["petit"])

    # Grille d'entrée ---------------------------------------------------------------------------

    def grille(self, largeur):
        """Grille de 12 colonnes : chaque case en occupe 3, 4 ou 6 ; logo du prestataire sur 3 × 2 ;
        la dernière case d'une ligne s'étire jusqu'au bord."""
        lignes = self.melanger(self.z["identification"])
        vides = self.r4.sample(CASES_VIDES, self.r4.randint(2, 3))
        items = [(l["libelle"], l["occs"]) for l in lignes] + [(self.t(*v), None) for v in vides]
        self.r4.shuffle(items)
        N, LOGO_LIGNES = 12, 2
        rows, fusions = [[""] * N], {}
        rows[0][0] = Image(_png(self.logo_p), 110, 36)
        r_idx, col, dernier = 0, 3, None
        for lib, occs in items:
            longueur = len(lib) + (sum(len(visuel(self.occ[i]["texte"])) for i in occs) if occs else 6)
            s = 3 if longueur < 26 else (4 if longueur < 40 else 6)
            s = s + self.r4.choice([0, 0, 1])
            if col + s > N:
                if dernier is not None:
                    fusions[dernier] = N - 1
                rows.append([""] * N)
                r_idx += 1
                col = 3 if r_idx < LOGO_LIGNES else 0
            s = min(s, N - col)
            val = self.fl(occs, maxl=largeur * s / N - 8) if occs else Spacer(1, 12)
            rows[r_idx][col] = [self.petit_gris(lib), val]
            fusions[(col, r_idx)] = col + s - 1
            dernier = (col, r_idx)
            col += s
        if dernier is not None:
            fusions[dernier] = N - 1
        while len(rows) < LOGO_LIGNES:
            rows.append([""] * N)
            fusions[(3, len(rows) - 1)] = N - 1
        spans = [("SPAN", (0, 0), (2, LOGO_LIGNES - 1))]
        spans += [("SPAN", (c0, rr), (c1, rr)) for (c0, rr), c1 in fusions.items() if c1 > c0]
        t = Table(rows, colWidths=[largeur / N] * N, hAlign="LEFT")
        st = [("GRID", (0, 0), (-1, -1), 0.5, colors.Color(0.35, 0.35, 0.35)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("VALIGN", (0, 0), (2, LOGO_LIGNES - 1), "MIDDLE")]
        t.setStyle(TableStyle(st + spans))
        return [t, Spacer(1, 6)] + self.corrections_de("identification")

    # Mesures ------------------------------------------------------------------------------------

    def mesures(self, largeur):
        out = [self.titre("Mesures", "Measurements")]
        A, B = self.z["mesures"]["A"], self.z["mesures"]["B"]
        tables = [("A", A), ("B", B)] if A else [("B", B)]
        noms = {"A": self.t("Tableau 1 — relevé rapide", "Table 1 — quick check"),
                "B": self.t("Tableau 2 — relevé complet", "Table 2 — full check")}
        for k, lignes in tables:
            if A:
                out.append(Paragraph(escape(noms[k]), self.s["caseg"]))
            out += self.tableau_croise(k, lignes, largeur)
        for dsg in self.z["designations"]:
            num = "1" if dsg["tableau"] == "A" else "2"
            out.append(Paragraph(escape(self.t(
                f"Pour la grandeur « {dsg['libelle']} », seule la valeur du tableau {num} fait foi.",
                f"For « {dsg['libelle']} », only the value in table {num} is authoritative.")), self.s["corps"]))
        return out + self.corrections_de("mesures") + [Spacer(1, 4)]

    def tableau_croise(self, k, lignes, largeur):
        """Grandeur × (avant réglage, après réglage) × (essais 1 à 3, moyenne) ; le bloc « après » est
        omis quand aucune grandeur n'y a de valeur dans ce tableau."""
        par = {l["sem"]: l for l in lignes}
        P = lambda t: Paragraph(escape(t), self.s["caseg"])
        e = self.t("Essai", "Run")
        grandeurs = [c for c in NOMBRES if par.get(AVANT[c]) or par.get(c)]
        apres = any(par.get(c) or self.z["essais"].get((k, c), {}).get("apres") for c in grandeurs)
        blocs = [("avant", self.t("Avant réglage", "As found"), self.t("Moy.", "Avg."))]
        if apres:
            blocs.append(("apres", self.t("Après réglage", "As left"), self.t("Moyenne retenue", "Average kept")))
        n = 4 * len(blocs)
        w_lib = largeur * (0.16 if apres else 0.3)
        w = (largeur - w_lib) / (n + 0.8 * len(blocs))
        largeurs = [w_lib] + ([w] * 3 + [w * 1.8]) * len(blocs)
        tete1, tete2 = [P(self.t("Grandeur", "Quantity"))], [""]
        for _, titre, moy in blocs:
            tete1 += [P(titre), "", "", ""]
            tete2 += [P(f"{e} 1"), P(f"{e} 2"), P(f"{e} 3"), P(moy)]
        rows = [tete1, tete2]
        for cle in grandeurs:
            es = self.z["essais"].get((k, cle), {})
            row = [Paragraph(escape(self.t(*GRANDEURS[cle])), self.s["case"])]
            for b, _, _ in blocs:
                ligne = par.get(AVANT[cle] if b == "avant" else cle)
                ids = es.get(b, [])
                row += [self.fl([i], style="petit", maxl=w - 4) for i in ids] or ["", "", ""]
                row.append(self.fl(ligne["occs"], style="petit", maxl=w * 1.8 - 4) if ligne else "")
            rows.append(row)
        t = Table(rows, colWidths=largeurs, hAlign="LEFT")
        st = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("SPAN", (0, 0), (0, 1)),
              ("BACKGROUND", (0, 0), (-1, 1), colors.Color(0.92, 0.92, 0.92)),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (-1, -1), "CENTER")]
        for b in range(len(blocs)):
            st.append(("SPAN", (1 + 4 * b, 0), (4 + 4 * b, 0)))
        if apres:
            st.append(("BACKGROUND", (8, 2), (8, -1), colors.Color(0.97, 0.97, 0.9)))
        t.setStyle(TableStyle(st))
        out = [t, Spacer(1, 5)]
        autres = [l for l in lignes if l["sem"] not in NOMBRES and l["sem"] not in AVANT.values()]
        if autres:
            out += self.table_lignes(autres, largeur)
        return out

    # Schéma, cases, corrections -----------------------------------------------------------------

    def schema(self, largeur):
        ids = list(self.z["schema"])
        if not ids:
            return []
        etiquettes = {}
        for i in ids:
            o = self.occ[i]
            cle = o["sem"] if o["sem"] in LIB_SCHEMA else o["cle"]
            etiquettes[cle] = (self.t(*LIB_SCHEMA[cle]), visuel(o["texte"]))
        L, H = 500, 250
        coul = self.presta["couleur"]

        def dessin(c):
            c.setLineWidth(1.4)
            c.setStrokeColorRGB(0.15, 0.15, 0.15)
            c.setFont("DejaVuSans", 8)
            # Bac, pompe doseuse, ligne, point d'injection.
            c.rect(20, 40, 70, 90)
            c.drawCentredString(55, 28, self.t("Bac produit", "Product tank"))
            c.line(90, 70, 170, 70)
            c.circle(200, 70, 30)
            c.drawCentredString(200, 30, self.t("Pompe doseuse", "Dosing pump"))
            c.line(230, 70, 470, 70)
            c.line(470, 70, 470, 40)
            c.drawCentredString(470, 28, self.t("Injection", "Injection"))
            # Manomètre, débitmètre, soupape.
            for x, sym in ((290, "PI"), (360, "FT"), (420, "PSV")):
                c.line(x, 70, x, 100)
                c.circle(x, 112, 12)
                c.drawCentredString(x, 109, sym)
            # Automate et réseau.
            c.setStrokeColorRGB(*coul)
            c.rect(300, 185, 120, 40)
            c.drawCentredString(360, 208, self.t("Automate", "PLC"))
            c.setDash(3, 2)
            c.line(300, 205, 200, 205)
            c.line(200, 205, 200, 100)
            c.line(420, 205, 470, 205)
            c.line(470, 205, 470, 225)
            c.setDash()
            c.setFillColorRGB(0.05, 0.05, 0.05)
            pos = {"pression_bar": (258, 132), "debit_l_h": (330, 132), "debit_max": (330, 155),
                   "tarage": (398, 132), "volume_dose_l": (110, 145), "adresse_automate": (302, 168),
                   "passerelle": (380, 232)}
            for cle, (lib, val) in etiquettes.items():
                x, y = pos[cle]
                c.setFont("DejaVuSans", 7)
                c.drawString(x, y + 9, lib)
                c.setFont("DejaVuSans-Bold", 8.5)
                c.drawString(x, y, val)

        pil = dessins.raster(dessin, L, H, dpi=170)
        l = min(largeur, 440)
        return [KeepTogether([self.titre("Schéma de principe", "Layout diagram"),
                              Trace(Image(_png(pil), l, H * l / L), ids, self.registre)]), Spacer(1, 6)]

    def case(self, coche, graine):
        cote = 9
        if not coche:
            pil = dessins.raster(lambda c: c.rect(1, 1, cote - 2, cote - 2), cote, cote, dpi=170)
            return Image(_png(pil), cote, cote)
        if self.scanne:
            boite = dessins.raster(lambda c: c.rect(1, 1, cote - 2, cote - 2), cote, cote, dpi=170).convert("RGBA")
            x, _, _ = gm.croix(self.sc_form, graine, cote)
            x = x.resize(boite.size)
            boite.alpha_composite(x)
            return Image(_png(boite), cote, cote)

        def d(c):
            c.rect(1, 1, cote - 2, cote - 2)
            c.setLineWidth(1.3)
            c.line(2, 2, cote - 2, cote - 2)
            c.line(2, cote - 2, cote - 2, 2)
        return Image(_png(dessins.raster(d, cote, cote, dpi=170)), cote, cote)

    def cases(self, largeur):
        out = []
        for c in self.z["cases"]:
            o = self.occ[c["occ"]]
            titre = self.t("Décision", "Decision") if c["sem"] == "statut" else self.t(
                "État à l'arrivée", "Status as found")
            rangee = [Paragraph(f"<font name='{self.gras}'>{escape(titre)}</font>", self.s["case"])]
            for s in cn.STATUTS:
                lib = cn.SYNONYMES_STATUT[s][self.doc["langue"]][0]
                coche = lib == o["texte"]
                img = self.case(coche, f"{self.graine}/{self.doc['id']}/croix{c['occ']}")
                rangee += [Trace(img, [c["occ"]], self.registre) if coche else img,
                           Paragraph(escape(lib), self.s["case"])]
            t = Table([rangee], colWidths=[largeur * 0.2] + [14, largeur * 0.2] * 3, hAlign="LEFT")
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
            out += [t, Spacer(1, 3)]
        return out

    def corrections_de(self, zone):
        out = []
        for c in self.z["corrections"]:
            if self.occ[c["annule"]]["zone"] != zone:
                continue
            o = self.occ[c["occ"]]
            texte = self.t(*tx.NOTE_MAIN).format(lib=c["libelle"], v=visuel(o["texte"]))
            pil, l, h = gm.ecrire(texte, self.sc("correcteur"), f"{self.graine}/{self.doc['id']}/note{c['occ']}")
            if l > 400:
                l, h = 400, h * 400 / l
            out += [Trace(Image(_png(pil), l, h), [c["occ"]], self.registre), Spacer(1, 4)]
        return out

    def reseau(self, largeur):
        return super().reseau(largeur) + self.corrections_de("reseau")

    # Texte rédigé -------------------------------------------------------------------------------

    def phrase4(self, e):
        langue = 1 if self.fr else 2
        if e.get("phrase") == "contradiction":
            gabarits = tx.CONTRADICTIONS[e["variante"]][langue - 1]
            deja = self.gabarits_pris.setdefault(e["variante"], [])
            libres = [x for x in gabarits if x not in deja] or gabarits
            g = self.r4.choice(libres)
            deja.append(g)
            x = self.html(e["occs"][0])
            v = self.html(e["occs"][1]) if len(e["occs"]) > 1 else ""
            return g.format(x=x, v=v, lib=escape(e["libelle"]))
        v = "&nbsp;&nbsp;".join(self.html(i) for i in e["occs"])
        if e.get("pour_memoire"):
            lib = escape(e["libelle"])
            return tx.POUR_MEMOIRE[langue].format(lib=lib[0].lower() + lib[1:], v=v)
        if e["sem"] in tx.PHRASES:
            g = self.r4.choice(tx.PHRASES[e["sem"]][langue])
            p = g.format(v=v)
            p = p[:-2] + "." if p.endswith("..") else p
            return p[0].upper() + p[1:] if p[0].islower() else p
        lib = escape(e["libelle"])
        return tx.POUR_MEMOIRE[langue].format(lib=lib[0].lower() + lib[1:], v=v)

    def sections(self):
        par = {s: [] for s in tx.SECTIONS}
        for e in self.z["recit"]:
            par[self.ct["section"](e)].append(e)
        for e in self.z["pour_memoire"]:
            par["observations"].append(dict(e, pour_memoire=True))
        return par

    def remplissage4(self, section, k):
        banque = list(tx.REMPLISSAGE_SECTIONS[section][self.doc["langue"]])
        self.r4.shuffle(banque)
        return banque[:k]

    def recit4(self, quelles):
        par = self.sections()
        nb = {"objet": (3, 1), "deroulement": (5, 4), "observations": (4, 2), "conclusion": (2, 1)}
        out = []
        for s in quelles:
            k_s, k_g = nb[s]
            phrases = [escape(p) for p in self.remplissage4(s, k_s) + self.remplir(k_g)]
            entrees = par[s]
            self.r4.shuffle(entrees)
            ids = []
            for e in entrees:
                phrases.insert(self.r4.randint(0, len(phrases)), self.phrase4(e))
                ids += e["occs"]
            out.append(self.titre(*tx.TITRES_SECTIONS[s]))
            if self.main.get("paragraphe_main") == s:
                titre = out.pop()
                para = self.paragraphe_main(phrases, ids)
                out += [KeepTogether([titre, para[0]])] + para[1:]
                continue
            moitie = (len(phrases) + 1) // 2
            for bloc in (phrases[:moitie], phrases[moitie:]):
                if bloc:
                    out += [Paragraph(" ".join(bloc), self.s["corps"]), Spacer(1, 4)]
        return out

    def paragraphe_main(self, phrases, ids, largeur=440):
        """Paragraphe écrit à la main : lignes coupées à la largeur, empilées dans une image."""
        import re
        from PIL import Image as PImage
        texte = re.sub(r"<[^>]+>", "", " ".join(phrases)).replace("&nbsp;", " ")
        texte = texte.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        sc = self.sc("observateur")
        mots, lignes, cour = texte.split(), [], ""
        cap = 74
        for m in mots:
            if len(cour) + len(m) + 1 > cap and cour:
                lignes.append(cour)
                cour = m
            else:
                cour = (cour + " " + m).strip()
        if cour:
            lignes.append(cour)
        imgs = [gm.ecrire(l, sc, f"{self.graine}/{self.doc['id']}/para{k}")[0] for k, l in enumerate(lignes)]
        interligne = int(max(im.size[1] for im in imgs) * 0.95)
        larg = max(im.size[0] for im in imgs)
        toile = PImage.new("RGBA", (larg + 20, interligne * len(imgs) + 20), (0, 0, 0, 0))
        for k, im in enumerate(imgs):
            toile.alpha_composite(im, (10 + self.r4.randint(0, 12), 10 + k * interligne))
        l = min(largeur, toile.size[0] * 72 / gm.DPI)
        h = toile.size[1] * 72 / gm.DPI * l / (toile.size[0] * 72 / gm.DPI)
        return [Trace(Image(_png(toile), l, h), ids, self.registre), Spacer(1, 6)]

    # Conclusion, signatures -------------------------------------------------------------------

    def conclusion4(self, largeur):
        out = [self.titre("Validation", "Sign-off")]
        out += self.table_lignes(self.melanger(self.z["conclusion"]), largeur) + self.corrections_de("conclusion")
        for i in self.z["tampon"]:
            o = self.occ[i]
            pil, l, h = tampon([self.t("VALIDÉ LE", "APPROVED ON"), o["texte"]], (0.1, 0.25, 0.65),
                               f"{self.graine}/{self.doc['id']}/tampon")
            out += [Trace(Image(_png(pil), l * 0.8, h * 0.8), [i], self.registre), Spacer(1, 4)]
        rows = []
        for k, s in enumerate(self.z["signatures"]):
            sig = ""
            if s["signe"]:
                nom = visuel(self.occ[s["occs"][0]]["texte"])
                if self.scanne and self.r4.random() < 0.6:
                    pil, l, h = gm.signature(self.sc(self.occ[s["occs"][0]]["texte"]), nom,
                                             f"{self.graine}/{self.doc['id']}/sig{k}")
                    l, h = (min(l, 120), h * min(l, 120) / l)
                    sig = Image(_png(pil), l, h)
                else:
                    sig = Image(_png(dessins.signature(f"{self.graine}/{self.doc['id']}/sig{k}")), 90, 28)
            rows.append([Paragraph(escape(s["role"]), self.s["caseg"]), self.fl(s["occs"], maxl=largeur * 0.36), sig])
        if rows:
            t = Table(rows, colWidths=[largeur * 0.3, largeur * 0.38, largeur * 0.32], hAlign="LEFT")
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.lightgrey)]))
            out += [Paragraph(escape(self.t("Signatures", "Signatures")), self.s["caseg"]), KeepTogether(t)]
        return out

    # Pages ----------------------------------------------------------------------------------------

    def histoire(self, largeur):
        g = self.gabarit
        T = [Paragraph(escape(self.t("Rapport d'intervention", "Service report")), self.s["titre"]), Spacer(1, 4)]
        commun = lambda: (self.bloc_images() + self.cadres(largeur) + self.encarts(largeur))
        if g == "rapport":
            H = T + self.recit4(["objet"]) + self.grille(largeur) + self.recit4(["deroulement"]) + \
                self.mesures(largeur) + self.schema(largeur) + self.caracteristiques(largeur) + self.reseau(largeur) + \
                commun() + self.recit4(["observations"]) + self.cases(largeur) + self.recit4(["conclusion"]) + \
                self.conclusion4(largeur) + self.notes()
        elif g == "compact":
            H = T + self.grille(largeur) + commun() + self.mesures(largeur) + self.reseau(largeur) + \
                self.caracteristiques(largeur) + self.schema(largeur) + \
                self.recit4(["objet", "deroulement", "observations"]) + self.cases(largeur) + \
                self.recit4(["conclusion"]) + self.conclusion4(largeur) + self.notes()
        elif g == "bordereau":
            H = T + self.grille(largeur) + commun() + self.mesures(largeur * 0.8) + self.schema(largeur) + \
                self.reseau(largeur * 0.6) + self.caracteristiques(largeur * 0.6) + \
                self.recit4(["objet", "deroulement", "observations"]) + self.cases(largeur) + \
                self.recit4(["conclusion"]) + self.conclusion4(largeur * 0.8) + self.notes()
        else:
            H = T + self.grille(largeur) + commun() + self.reseau(largeur) + self.caracteristiques(largeur) + \
                self.schema(largeur) + self.mesures(largeur) + self.recit4(["objet", "deroulement", "observations"]) + \
                self.cases(largeur) + self.recit4(["conclusion"]) + self.conclusion4(largeur) + self.notes()
        ann = self.annexes(largeur)
        if ann:
            from reportlab.platypus import PageBreak
            H += [PageBreak()] + ann
        return H

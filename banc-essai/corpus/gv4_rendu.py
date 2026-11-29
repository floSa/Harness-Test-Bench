"""Suite d'extraction gouvernée, version 4 : rendu PDF d'un document.

Reprend le rendu de la version 3 (polices, en-tête, pied de page, cadres GMAO et intervenant, encarts,
erratum, brouillon, notes) et ajoute les mises en page du premier corpus :
- page d'entrée en grille (cases de tailles différentes, libellé en petit en haut de case, logo dans une
  case, cases laissées vides) ;
- tableaux de mesures à entrées multiples (grandeur × avant ou après réglage × essais et moyenne) ;
- schéma de principe portant des valeurs ; cases à cocher ;
- texte rédigé en quatre sections, valeurs citées dans les phrases ;
- pour le corpus scanné : écriture à la main (gv_main) là où le plan la place, signatures manuscrites.
"""
import random
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import Image, KeepTogether, Paragraph, Spacer, Table, TableStyle

import dessins
import gv_canon as cn
import gv_main as gm
import gv4_textes as tx
import textes
from gv_rendu import Rendu, Trace, _png, visuel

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


class Rendu4(Rendu):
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
        banque = list(tx.REMPLISSAGE[section][self.doc["langue"]])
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
            out.append(self.titre(*tx.TITRES[s]))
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
            from gv_rendu import tampon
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

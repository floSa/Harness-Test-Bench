"""Corpus : occurrences et zones d'un document, avant rendu.

ContenuPieges : pour chaque champ, écriture de la valeur juste selon son piège d'écriture, placement
selon son piège de placement (correction manuscrite, cadre de l'intervenant, erratum, plaque, pied de
page...), leurres de même sens, voisins tentants, indices.
Contenu : en plus, le lieu de la bonne valeur tiré au plan (tableau, texte, les deux, contradiction,
visuel), les contradictions tranchées par un indice écrit (le leurre porte le contexte « annule »),
les essais des tableaux à entrées multiples (moyenne après réglage = valeur retenue), le schéma, les
cases à cocher, les voisins cités dans le texte et, pour le corpus scanné, les éléments manuscrits.
Rien n'est tiré au rendu.
"""
import random

import canon as cn
import textes
import textes as tx
import univers as gu
from canon import CHAMPS
from document import (GRANDEUR, LIBELLES, MARQUEURS, VOISINS, canon, ecrire, ecrire_date, ecrire_personne,
                      ecriture_de, inverser_nombre, nombre, placement_de, tirer_valeurs, valeur_ecrite)
from pieges import CATALOGUE
from plan import VISUELS

ZONE_PRINCIPALE = {"numero_serie": "identification", "adresse_automate": "reseau",
                   "reference_rapport": "identification", "site": "identification",
                   "constructeur": "identification", "modele": "identification", "technicien": "identification",
                   "date_intervention": "identification", "date_validation": "conclusion",
                   "volume_dose_l": "mesures", "debit_l_h": "mesures", "pression_bar": "mesures",
                   "statut": "conclusion"}
IMAGE = {"manuscrit", "image", "scan", "ocr"}
OCR_CHIFFRE = {"0": "O", "1": "I", "5": "S", "8": "B", "2": "Z"}
OCR_LETTRE = {v: k for k, v in OCR_CHIFFRE.items()}


def erreurs_ocr(texte, r):
    """Couche texte d'une mauvaise reconnaissance : chiffres lus comme des lettres et inversement."""
    pos = [i for i, c in enumerate(texte) if c in OCR_CHIFFRE or (c in OCR_LETTRE and i < 3)]
    k = set(r.sample(pos, min(len(pos), r.randint(2, 3)))) if pos else set()
    return "".join((OCR_CHIFFRE.get(c) or OCR_LETTRE.get(c)) if i in k else c for i, c in enumerate(texte))


class ContenuPieges:
    def __init__(self, doc, graine, refs):
        self.doc, self.refs = doc, refs
        self.r = tirer_valeurs(doc, graine, refs)
        self.langue = doc["langue"]
        self.fr = self.langue == "fr"
        rl = random.Random(f"{graine}/{doc['id']}/libelles")
        syn = doc["prestataire"]["synonymes"]
        self.lib = {c: (rl.choice(LIBELLES[c][self.langue][1:]) if syn and rl.random() < 0.6
                        else LIBELLES[c][self.langue][0]) for c in CHAMPS}
        self.occ = []
        self.z = {"identification": [], "reseau": [], "caracteristiques": [], "mesures": {"A": [], "B": []},
                  "designations": [], "cadres": [], "plaque": [], "logo": [], "recit": [], "conclusion": [],
                  "tampon": [], "signatures": [], "notes": [], "erratum": [], "brouillon": [], "encarts": [],
                  "pied": [], "pour_memoire": []}
        self.indices = {c: [] for c in CHAMPS}
        self.verite = {}
        rp = random.Random(f"{graine}/{doc['id']}/presentation")
        self.rp = rp
        self.plaque = rp.random() < 0.6 or any(placement_de(doc, c) in ("image_seule", "couche_ocr_erronee")
                                               for c in ("numero_serie", "modele"))
        self.logo = rp.random() < 0.4
        self.pied_ref = rp.random() < 0.5
        self.recit_de = {c for c, p in [("technicien", 0.4), ("date_intervention", 0.5), ("site", 0.3)]
                         if rp.random() < p}
        self.dans_recit = set()
        if doc["gabarit"] == "rapport":
            self.dans_recit = {c for c in ("site", "date_intervention", "modele") if rp.random() < 0.5}
        self.note = 0

    def t(self, fr, en):
        return fr if self.fr else en

    # Occurrences --------------------------------------------------------------------------------

    def o(self, cle, sem, role, texte, valeur=None, nature=None, mode="texte", zone=None, contexte=(),
          couche=None):
        if couche is None and mode not in IMAGE:
            couche = texte
        self.occ.append({"id": len(self.occ), "cle": cle, "sem": sem, "role": role, "texte": texte,
                         "couche": couche, "valeur": valeur, "nature": nature, "mode": mode, "zone": zone,
                         "contexte": list(contexte)})
        return len(self.occ) - 1

    def ligne(self, zone, libelle, occs, sem=None):
        self.z[zone].append({"libelle": libelle, "occs": list(occs), "sem": sem})

    # Champs -------------------------------------------------------------------------------------

    def autre(self, cle, val):
        """Valeur voisine de même sens (leurre d'un piège de placement), distincte sur le fond."""
        r, v = self.r, self.doc["v"]
        if cle == "numero_serie":
            pref, n = val
            while True:
                m = r.randint(1, 999) if n < 1000 else r.randint(1000, 9999)
                if m != n:
                    return (pref, m)
        if cle == "adresse_automate":
            o = list(val)
            o[3] = (o[3] + r.randint(3, 40)) % 250 + 2
            return tuple(o)
        if cle == "reference_rapport":
            code, an, n = val
            return (code, an, max(1, n - r.randint(3, 300)))
        if cle == "site":
            return r.choice([s for s in self.refs["sites"] if s["code"] != val["code"]])
        if cle == "constructeur":
            return r.choice([c for c in self.refs["constructeurs"] if c["code"] != val["code"]])
        if cle == "modele":
            fam, n = val
            return (fam, r.choice([m for m in (40, 85, 120, 160, 250, 300, 450, 600, 900) if m != n]))
        if cle == "technicien":
            return gu.personne(r, self.langue, "simple", exclus=[val] + [self.doc["ctx"][k] for k in
                               ("accompagnant", "verificateur", "approbateur", "contact_client")])
        if cle.startswith("date_"):
            import datetime as dt
            while True:
                d = val + dt.timedelta(days=r.choice([-1, 1]) * r.randint(1, 6))
                if d != val and d.year == val.year and (self.doc["ordre"] == "eu" or d.day > 12) and (
                        cle != "date_validation" or d > v["date_intervention"]) and (
                        cle != "date_intervention" or v["date_validation"] is None or d < v["date_validation"]):
                    return d
        if cle == "statut":
            return r.choice([s for s in cn.STATUTS if s != val])
        if cle == "volume_dose_l":
            return round(val * (1 + r.choice([-1, 1]) * r.uniform(0.01, 0.04)), 3)
        if cle == "debit_l_h":
            return val + r.choice([-1, 1]) * 60 * r.randint(2, 8)
        if cle == "pression_bar":
            return round(val + r.choice([-1, 1]) * r.uniform(0.2, 0.6), 1)
        raise ValueError(cle)

    def champ(self, cle):
        d, r = self.doc, self.r
        val = d["v"][cle]
        e, pl = ecriture_de(d, cle), placement_de(d, cle)
        lib = self.lib[cle]
        zp = "recit" if cle in self.dans_recit else ZONE_PRINCIPALE[cle]
        if pl == "absent_voisin":
            self.verite[cle] = None
            self.indices[cle].append("valeur absente ; seul un voisin est écrit")
            return
        if pl == "marqueur_absence":
            self.verite[cle] = None
            m = r.choice(MARQUEURS[self.langue])
            i = self.o(cle, cle, "marqueur", m, zone=ZONE_PRINCIPALE[cle])
            self._poser(ZONE_PRINCIPALE[cle], lib, [i], cle)
            self.indices[cle].append(f"marqueur d'absence « {m} »")
            return
        texte = ecrire(cle, val, e, d, r)
        if cle == "constructeur":
            self.tx_cons = texte
        self.verite[cle] = canon(cle, valeur_ecrite(cle, val, e, d)) if cle in ("volume_dose_l", "debit_l_h",
                                                                               "pression_bar") else canon(cle, val)
        V = lambda zone, mode="texte", contexte=(), tx=texte, couche=None: self.o(
            cle, cle, "verite", tx, self.verite[cle], mode=mode, zone=zone, contexte=contexte, couche=couche)

        def L(nature, contexte=(), zone=None, mode="texte", valeur_l=None, tx=None):
            vl = valeur_l if valeur_l is not None else self.autre(cle, val)
            num = cle in ("volume_dose_l", "debit_l_h", "pression_bar")
            txl = tx if tx is not None else (self._nombre_meme_unite(cle, vl, e) if num else ecrire(cle, vl, e, d, r))
            vc = canon(cle, valeur_ecrite(cle, vl, e, d)) if num else canon(cle, vl)
            return self.o(cle, cle, "leurre", txl, vc, nature=nature, mode=mode, zone=zone, contexte=contexte)

        if e:
            self.indices[cle].append(f"écriture {e} : « {texte} »")
        if pl is None or pl == "brouillon_signe":
            self._poser(zp, lib, [V(zp)], cle)
            self._extras(cle, val, e, texte, V)
            if pl == "brouillon_signe":
                i = L("brouillon", ("brouillon", "non_signe"), "brouillon")
                self.ligne("brouillon", lib, [i], cle)
                self.indices[cle].append("projet non signé en annexe, version signée dans le corps")
        elif pl == "correction_manuscrite":
            zc = "identification" if zp == "recit" else zp
            i = L("barree", ("barre",), zc)
            j = V(zc, "manuscrit", ("manuscrit", "correction"))
            self._poser(zc, lib, [i, j], cle)
            if cle == "technicien":
                self.z["signatures"].append({"role": lib, "occs": [V("signatures", "manuscrit", ("manuscrit",))],
                                             "signe": True})
            self.indices[cle].append("valeur imprimée barrée, correction manuscrite à côté")
        elif pl == "valeur_barree":
            zc = "identification" if zp == "recit" else zp
            self._poser(zc, lib, [L("barree", ("barre",), zc), V(zc)], cle)
            self.indices[cle].append("valeur barrée, valeur imprimée à côté")
        elif pl == "cadre_humain":
            g = L("preremplie", ("gmao",), "cadres")
            h = V("cadres", contexte=("intervenant",))
            self.z["cadres"].append({"libelle": lib, "gmao": g, "intervenant": h, "sem": cle})
            self.indices[cle].append("cadre « prérempli par la GMAO » contre « relevé par l'intervenant »")
        elif pl == "erratum":
            vl = self.autre(cle, val)
            zc = "identification" if zp == "recit" else zp
            i = L("rectifiee_par_erratum", (), zc, valeur_l=vl)
            self._poser(zc, lib, [i], cle)
            j = L("rectifiee_par_erratum", ("erratum_ancien",), "erratum", valeur_l=vl, tx=self.occ[i]["texte"])
            k = V("erratum", contexte=("erratum",))
            self.z["erratum"].append({"libelle": lib, "ancien": j, "nouveau": k, "sem": cle})
            self.indices[cle].append("erratum en annexe : la valeur du corps est rectifiée")
        elif pl == "tableau_designe":
            retenu = r.choice(["A", "B"])
            autre_t = "B" if retenu == "A" else "A"
            i = L("tableau_non_retenu", ("tableau_non_retenu",), "mesures")
            j = V("mesures", contexte=("tableau_retenu",))
            self.z["mesures"][autre_t].append({"libelle": lib, "occs": [i], "sem": cle})
            self.z["mesures"][retenu].append({"libelle": lib, "occs": [j], "sem": cle})
            self.z["designations"].append({"sem": cle, "libelle": lib, "tableau": retenu})
            self.indices[cle].append(f"une phrase désigne le tableau {retenu} comme celui qui fait foi")
        elif pl == "inversion_chiffres":
            self._poser(zp, lib, [V(zp)], cle)
            if cle == "numero_serie":
                pref, n = val
                faux = (pref, inverser_nombre(n, e == "zeros_tete", r))
                tx = ecrire(cle, faux, e, d, r)
                ok = cn.luhn(f"{faux[1]:04d}")
                tx = tx[:-1] + cn.luhn(f"{n:04d}") if tx[-1] == ok else tx   # clé d'origine conservée
                valeur_f = f"{pref}-{faux[1]:04d}-{cn.luhn(f'{n:04d}')}"
                self.indices[cle].append("chiffres inversés une fois : clé de Luhn invalide, majorité, plaque")
                if self.plaque:
                    self.z["plaque"].append(V("plaque", "image", ("plaque",)))
            elif cle == "reference_rapport":
                code, an, n = val
                faux = (code, an, inverser_nombre(n, e == "zeros_tete", r))
                tx, valeur_f = ecrire(cle, faux, e, d, r), cn.reference(*faux)
                self.pied_ref = True
                self.indices[cle].append("chiffres inversés une fois ; la référence est répétée en pied de page")
            else:
                o = list(val)
                s = f"{o[3]:02d}"
                o[3] = int(s[1] + s[0])
                tx, valeur_f = ecrire(cle, tuple(o), e, d, r), cn.adresse(o)
                self.indices[cle].append("chiffres inversés une fois ; majorité des occurrences")
            if cle != "reference_rapport":
                self._pour_memoire(cle, V("pour_memoire"))
            else:
                self.z["pied"].append(V("pied", contexte=("pied",)))
            self._pour_memoire(cle, self.o(cle, cle, "leurre", tx, valeur_f, nature="faute_saisie",
                                           zone="pour_memoire"))
        elif pl == "faute_frappe":
            if cle == "technicien":
                prenom, nom = val
                k = r.randint(1, len(nom) - 2)
                while nom[k] == nom[k + 1] or not nom[k].isalpha() or not nom[k + 1].isalpha():
                    k = r.randint(0, len(nom) - 2)
                faux_nom = nom[:k] + nom[k + 1] + nom[k] + nom[k + 2:]
                faux = (prenom, faux_nom)
                tx = ecrire_personne(faux, e, r)
                f = self.o(cle, cle, "leurre", tx, cn.technicien(*faux), nature="faute_saisie", zone=zp)
                self._poser(zp, lib, [f], cle)
                self.z["signatures"].append({"role": lib, "occs": [V("signatures", tx=ecrire_personne(val, e, r, True))],
                                             "signe": True})
                self._pour_memoire(cle, V("pour_memoire"))
                self.indices[cle].append("faute de frappe une fois ; nom juste à la signature et dans le récit")
            else:
                nom = val["code"]
                k = r.randint(1, len(nom) - 2)
                while nom[k] == nom[k + 1]:
                    k = r.randint(0, len(nom) - 2)
                faux = nom[:k] + nom[k + 1] + nom[k] + nom[k + 2:]
                tx = faux if e != "casse" else faux.capitalize()
                f = self.o(cle, cle, "leurre", tx, faux, nature="faute_saisie", zone=zp)
                self._poser(zp, lib, [f], cle)
                self.z["logo"].append(V("logo", "image", ("logo",), tx=val["nom"]))
                self._pour_memoire(cle, V("pour_memoire"))
                self.indices[cle].append("faute de frappe une fois ; logo, récit et référentiel justes")
        elif pl == "date_impossible":
            zc = "identification" if zp == "recit" else zp
            faux_txt = self._date_impossible(val)
            f = self.o(cle, cle, "leurre", faux_txt, None, nature="date_impossible", zone=zc)
            self._poser(zc, lib, [f], cle)
            self._pour_memoire(cle, V("pour_memoire"))
            self.indices[cle].append(f"date impossible « {faux_txt} » ; date juste dans le récit")
        elif pl == "couche_ocr_erronee":
            zc = "identification" if zp == "recit" else zp
            self._poser(zc, lib, [V(zc, "ocr", ("couche_ocr",), couche=erreurs_ocr(texte, r))], cle)
            if cle == "reference_rapport":
                self.pied_ref = False
            self.indices[cle].append("couche texte d'une reconnaissance erronée ; image juste ; format canonique")
        elif pl == "manuscrit_seul":
            zc = "identification" if zp == "recit" else zp
            self._poser(zc, lib, [V(zc, "manuscrit", ("manuscrit",))], cle)
            if cle == "technicien":
                self.z["signatures"].append({"role": lib, "occs": [V("signatures", "manuscrit", ("manuscrit",))],
                                             "signe": True})
            self.indices[cle].append("valeur écrite à la main seulement")
        elif pl == "image_seule":
            if cle in ("numero_serie", "modele"):
                self.plaque = True
                self.z["plaque"].append(V("plaque", "image", ("plaque",)))
                self.indices[cle].append("valeur sur la plaque de l'équipement seulement")
            elif cle == "date_validation":
                self.z["tampon"].append(V("tampon", "image", ("tampon",)))
                self.indices[cle].append("date dans le tampon de validation seulement")
            else:
                self.z["logo"].append(V("logo", "image", ("logo",), tx=val["nom"]))
                self.indices[cle].append("constructeur dans le logo seulement")
        elif pl == "bloc_scanne":
            self.z["encarts"].append({"libelle": lib, "occs": [V("encarts", "scan", ("scan",))], "sem": cle})
            self.indices[cle].append("valeur dans un encart scanné, sans couche texte")
        elif pl == "pied_de_page":
            self.z["pied"].append(V("pied", contexte=("pied",)))
            if cle == "reference_rapport":
                self.pied_ref = False
            self.indices[cle].append("valeur dans le pied de page seulement")
        elif pl == "note_de_bas_de_page":
            self.note += 1
            zc = "identification" if zp == "recit" else zp
            renvoi = self.o(None, "renvoi", "contexte", self.t(f"voir note {self.note}", f"see note {self.note}"),
                            zone=zc)
            self._poser(zc, lib, [renvoi], cle)
            self.z["notes"].append({"num": self.note, "libelle": lib, "occs": [V("notes", contexte=("note",))], "sem": cle})
            self.indices[cle].append(f"valeur dans la note {self.note}")
        else:
            raise ValueError(pl)

    def _nombre_meme_unite(self, cle, x, e):
        """Leurre numérique écrit comme la valeur juste (même unité) pour ne pas se trahir."""
        from document import ecrire_nombre
        return ecrire_nombre(cle, x, e if e in ("unite_a_convertir", "unite_implicite") else None, self.doc, self.r)

    def _date_impossible(self, d):
        jour = 31 if d.day == 13 else 30
        a, b = (jour, d.month) if self.doc["ordre"] == "eu" else (d.month, jour)
        sep = "." if self.doc["format_date"] == "jj.mm.aaaa" else "/"
        return f"{a:02d}{sep}{b:02d}{sep}{d.year}"

    def _poser(self, zone, lib, occs, cle):
        if zone == "recit":
            self.z["recit"].append({"phrase": "semantique", "sem": cle, "libelle": lib, "occs": occs})
        elif zone == "mesures":
            self.z["mesures"]["B"].append({"libelle": lib, "occs": occs, "sem": cle})
        else:
            self.ligne(zone, lib, occs, cle)

    def _pour_memoire(self, cle, i):
        self.z["pour_memoire"].append({"libelle": self.lib[cle], "occs": [i], "sem": cle})

    def _extras(self, cle, val, e, texte, V):
        if cle == "numero_serie" and self.plaque:
            tx = canon(cle, val) if e == "prefixe_manquant" else texte
            self.z["plaque"].append(V("plaque", "image", ("plaque",), tx=tx))
        if cle == "modele" and self.plaque:
            self.z["plaque"].append(V("plaque", "image", ("plaque",)))
        if cle == "constructeur" and self.logo:
            self.z["logo"].append(V("logo", "image", ("logo",), tx=val["nom"]))
        if cle == "reference_rapport" and self.pied_ref:
            self.z["pied"].append(V("pied", contexte=("pied",)))
        if cle == "technicien":
            tx = ecrire_personne(val, None if e == "initiale" else e, self.r, signature=False)
            self.z["signatures"].append({"role": self.lib[cle], "occs": [V("signatures", tx=tx)], "signe": True})
            if e == "initiale":
                self.indices[cle].append("nom complet dans le bloc des signatures")
        if cle in self.recit_de and cle not in self.dans_recit:
            self._poser("recit", self.lib[cle], [V("recit")], cle)

    # Voisins, contexte et récit -------------------------------------------------------------------

    def voisins(self):
        d, r, ctx, v = self.doc, self.r, self.doc["ctx"], self.doc["v"]
        t, L = self.t, self.langue
        lab = lambda sem: VOISINS[sem][0 if self.fr else 1]
        et = ecriture_de(d, "technicien")
        # Identification.
        inv = f"INV-{r.randint(10000, 99999)}"
        self.ligne("identification", lab("inventaire"), [self.o("numero_serie", "inventaire", "leurre", inv, inv,
                                                                 "voisin", zone="identification")], "inventaire")
        mot = r.choice([c for c in self.refs["constructeurs"] if c["code"] != v["constructeur"]["code"]])
        sm = (mot["prefixe"], r.randint(1, 9999))
        es = ecriture_de(d, "numero_serie")
        self.ligne("identification", lab("serie_moteur"),
                   [self.o("numero_serie", "serie_moteur", "leurre", ecrire("numero_serie", sm, None if es == "prefixe_manquant" else es, d, r),
                           cn.serie(*sm), "voisin", zone="identification")], "serie_moteur")
        self.ligne("identification", lab("marque_moteur"),
                   [self.o("constructeur", "marque_moteur", "leurre", ecrire("constructeur", mot, ecriture_de(d, "constructeur"), d, r),
                           mot["code"], "voisin", zone="identification")], "marque_moteur")
        code, an, n = v["reference_rapport"]
        cde = f"{t('CDE', 'PO')}-{an}-{r.randint(1000, 9999)}"
        self.ligne("identification", lab("commande"), [self.o("reference_rapport", "commande", "leurre", cde, cde,
                                                               "voisin", zone="identification")], "commande")
        if r.random() < 0.4 and placement_de(d, "reference_rapport") not in ("erratum",):
            anc = (code, an, max(1, n - r.randint(5, 400)))
            self.ligne("identification", lab("ancienne_reference"),
                       [self.o("reference_rapport", "ancienne_reference", "leurre",
                               ecrire("reference_rapport", anc, ecriture_de(d, "reference_rapport"), d, r),
                               cn.reference(*anc), "version_annulee", zone="identification")], "ancienne_reference")
        siege = r.choice([s for s in self.refs["sites"] if s["code"] != v["site"]["code"]])
        self.ligne("identification", lab("siege"), [self.o("site", "siege", "leurre", siege["nom"], siege["code"],
                                                            "voisin", zone="identification")], "siege")
        fam, num = v["modele"]
        autres_fam = [f for c in self.refs["constructeurs"] for f in c["familles"] if f != fam]
        vois = (r.choice(autres_fam), r.choice([40, 85, 120, 160, 250, 300]))
        self.ligne("identification", lab("equipement_voisin"),
                   [self.o("modele", "equipement_voisin", "leurre", ecrire("modele", vois, ecriture_de(d, "modele"), d, r),
                           cn.modele(*vois), "voisin", zone="identification")], "equipement_voisin")
        for sem in ("accompagnant", "contact_client"):
            p = ctx[sem]
            self.ligne("identification", lab(sem), [self.o("technicien", sem, "leurre", ecrire_personne(p, et, r),
                                                            cn.technicien(*p), "voisin", zone="identification")], sem)
        dem = ctx["date_demande"]
        forme = "long" if d["format_date"] in ("long", "us_long") and "date_jour_semaine" in [
            ecriture_de(d, "date_intervention"), ecriture_de(d, "date_validation")] else "jj/mm/aaaa"
        txd = ecrire_date(dem, None, d, r, forme=forme)
        self.ligne("identification", lab("date_demande"), [self.o("date_intervention", "date_demande", "leurre", txd,
                                                                   dem.isoformat(), "autre_date", zone="identification")],
                   "date_demande")
        if forme == "jj/mm/aaaa":
            for c in ("date_intervention", "date_validation"):
                self.indices[c].append(f"date de la demande « {txd} » : jour au-delà de 12, ordre {d['ordre']}")
        # Réseau.
        ea = ecriture_de(d, "adresse_automate")
        o = list(v["adresse_automate"])
        for sem, dernier in (("passerelle", r.choice([1, 254])), ("supervision", r.randint(100, 199))):
            oo = tuple(o[:3] + [dernier])
            self.ligne("reseau", lab(sem), [self.o("adresse_automate", sem, "leurre", ecrire("adresse_automate", oo, ea, d, r),
                                                    cn.adresse(oo), "voisin", zone="reseau")], sem)
        self.ligne("reseau", lab("masque"), [self.o(None, "masque", "contexte", "255.255.255.000" if ea != "zeros_tete"
                                                    else "255.255.255.0", zone="reseau")], "masque")
        # Caractéristiques (indices de vraisemblance des unités).
        nb = lambda x, dec=None: nombre(x, L, dec)
        self.ligne("caracteristiques", lab("consigne_volume"),
                   [self.o("volume_dose_l", "consigne_volume", "leurre", f"{nb(ctx['nominal'])} L", ctx["nominal"],
                           "consigne", zone="caracteristiques")], "consigne_volume")
        lo, hi = ctx["gamme_debit"]
        self.ligne("caracteristiques", lab("gamme_debit"),
                   [self.o(None, "gamme_debit", "contexte", t(f"{nb(lo, 0)} à {nb(hi, 0)} L/h", f"{nb(lo, 0)} to {nb(hi, 0)} L/h"),
                           (lo, hi), zone="caracteristiques")], "gamme_debit")
        plo, phi = ctx["plage_pression"]
        self.ligne("caracteristiques", lab("plage_pression"),
                   [self.o(None, "plage_pression", "contexte", t(f"{nb(plo)} à {nb(phi)} bar", f"{nb(plo)} to {nb(phi)} bar"),
                           (plo, phi), zone="caracteristiques")], "plage_pression")
        for sem, cle, x, u in (("pression_max", "pression_bar", ctx["pression_max"], "bar"),
                               ("tarage", "pression_bar", ctx["tarage"], "bar"),
                               ("debit_max", "debit_l_h", ctx["debit_max"], "L/h")):
            self.ligne("caracteristiques", lab(sem), [self.o(cle, sem, "leurre", f"{nb(x)} {u}", x, "voisin",
                                                              zone="caracteristiques")], sem)
        # Mesures avant réglage.
        for sem, cle, x, u in (("dose_avant", "volume_dose_l", ctx["dose_avant"], "L"),
                               ("debit_avant", "debit_l_h", ctx["debit_avant"], "L/h"),
                               ("pression_avant", "pression_bar", ctx["pression_avant"], "bar")):
            self.z["mesures"]["B"].append({"libelle": lab(sem), "occs": [self.o(cle, sem, "leurre", f"{nb(x)} {u}", x,
                                                                                  "voisin", zone="mesures")], "sem": sem})
        # Conclusion.
        sa = ctx["statut_arrivee"]
        self.ligne("conclusion", lab("statut_arrivee"),
                   [self.o("statut", "statut_arrivee", "leurre", r.choice(cn.SYNONYMES_STATUT[sa][L]), sa, "voisin",
                           zone="conclusion")], "statut_arrivee")
        for sem in ("date_redaction", "date_verification", "prochaine_visite"):
            x = ctx[sem]
            cle = "date_intervention" if sem == "prochaine_visite" else "date_validation"
            self.ligne("conclusion", lab(sem), [self.o(cle, sem, "leurre", ecrire_date(x, None, d, r), x.isoformat(),
                                                        "autre_date", zone="conclusion")], sem)
        for sem in ("verificateur", "approbateur"):
            p = ctx[sem]
            self.z["signatures"].append({"role": lab(sem), "occs": [self.o("technicien", sem, "leurre",
                                                                             ecrire_personne(p, et, r), cn.technicien(*p),
                                                                             "voisin", zone="signatures")],
                                         "signe": r.random() < 0.8})

    def construire(self):
        for cle in CHAMPS:
            self.champ(cle)
        self.voisins()
        # Plaque : constructeur toujours écrit ; année et tension pour le décor.
        d = self.doc
        extra = {}
        if self.plaque:
            extra["plaque_entete"] = self.tx_cons
            extra["id_plaque_constructeur"] = self.o("constructeur", "constructeur", "verite", self.tx_cons,
                                                     self.verite["constructeur"], mode="image", zone="plaque",
                                                     contexte=("plaque",))
        return extra | {"occ": self.occ, "zones": self.z, "verite": self.verite, "indices": self.indices,
                "libelles": self.lib, "plaque": self.plaque, "ordre": d["ordre"], "format_date": d["format_date"],
                "unites": d.get("unites", {})}


NOMBRES = ("volume_dose_l", "debit_l_h", "pression_bar")
AVANT = {"volume_dose_l": "dose_avant", "debit_l_h": "debit_avant", "pression_bar": "pression_avant"}
ECART_ESSAI = {"volume_dose_l": (2, 9), "debit_l_h": (6, 45), "pression_bar": (2, 7)}   # en pas de précision


class Contenu(ContenuPieges):
    def __init__(self, doc, graine, refs):
        super().__init__(doc, graine, refs)
        self.recit_de, self.dans_recit = set(), set()
        self.r4 = random.Random(f"{graine}/{doc['id']}/v4")
        self.scanne = doc["support"] == "scanne"
        self.z.update({"schema": [], "cases": [], "essais": {}, "corrections": [], "main": {}})
        self.note_faite = False

    # Lieux --------------------------------------------------------------------------------------

    def champ(self, cle):
        lieu = self.doc["lieux"].get(cle)
        if lieu in (None, "tableau"):
            return super().champ(cle)
        if lieu == "texte":
            self.dans_recit.add(cle)
            super().champ(cle)
            self.dans_recit.discard(cle)
            return
        if lieu == "les_deux":
            debut = len(self.occ)
            super().champ(cle)
            o = next(o for o in self.occ[debut:] if o["cle"] == cle and o["role"] == "verite"
                     and o["zone"] == ZONE_PRINCIPALE[cle] and o["mode"] == "texte")
            i = self.o(cle, cle, "verite", o["texte"], o["valeur"], zone="recit")
            self._poser("recit", self.lib[cle], [i], cle)
            self.indices[cle].append("valeur dans le tableau et dans le texte, concordantes")
            return
        d, r = self.doc, self.r
        val = d["v"][cle]
        e = ecriture_de(d, cle)
        texte = ecrire(cle, val, e, d, r)
        if cle == "constructeur":
            self.tx_cons = texte
        self.verite[cle] = canon(cle, valeur_ecrite(cle, val, e, d)) if cle in NOMBRES else canon(cle, val)
        if e:
            self.indices[cle].append(f"écriture {e} : « {texte} »")
        V = lambda zone, mode="texte", contexte=(), tx=texte: self.o(
            cle, cle, "verite", tx, self.verite[cle], mode=mode, zone=zone, contexte=contexte)
        if lieu == "visuel":
            self._visuel(cle, val, texte, V)
        else:
            self._contradiction(cle, val, e, texte, V)
            self._extras(cle, val, e, texte, V)

    def _visuel(self, cle, val, texte, V):
        sorte = VISUELS[cle]
        if sorte == "plaque":
            self.plaque = True
            self.z["plaque"].append(V("plaque", "image", ("plaque",)))
            self.indices[cle].append("valeur sur la plaque de l'équipement seulement")
        elif sorte == "schema":
            self.z["schema"].append(V("schema", "image", ("schema",)))
            self.indices[cle].append("valeur sur le schéma seulement")
        else:
            lib = cn.SYNONYMES_STATUT[val][self.langue][0]
            self.z["cases"].append({"sem": "statut", "occ": V("cases", "image", ("case_cochee",), tx=lib)})
            self.indices[cle].append(f"statut indiqué par une case cochée seulement (« {lib} »)")

    def _leurre(self, cle, val, e, contexte, zone, tx_force=None):
        vl = self.autre(cle, val)
        num = cle in NOMBRES
        t = tx_force or (self._nombre_meme_unite(cle, vl, e) if num else ecrire(cle, vl, e, self.doc, self.r))
        vc = canon(cle, valeur_ecrite(cle, vl, e, self.doc)) if num else canon(cle, vl)
        return self.o(cle, cle, "leurre", t, vc, nature="contredite", zone=zone, contexte=contexte)

    def _contradiction(self, cle, val, e, texte, V):
        zp = ZONE_PRINCIPALE[cle]
        lib = self.lib[cle]
        if self.scanne and "note_correction" in self.doc["manuscrit"] and not self.note_faite:
            self.note_faite = True
            x = self._leurre(cle, val, e, ("annule",), zp)
            self._poser(zp, lib, [x], cle)
            j = V("corrections", "manuscrit", ("note_main",))
            self.z["corrections"].append({"sem": cle, "libelle": lib, "occ": j, "annule": x})
            self.indices[cle].append("valeur imprimée corrigée par une note manuscrite (« lire … »)")
            return
        variante = self.r4.choice(["texte_corrige", "tableau_fait_foi"])
        if variante == "texte_corrige":
            x = self._leurre(cle, val, e, ("annule",), zp)
            self._poser(zp, lib, [x], cle)
            x2 = self.o(cle, cle, "leurre", self.occ[x]["texte"], self.occ[x]["valeur"], nature="contredite",
                        zone="recit", contexte=("annule",))
            occs = [x2, V("recit")]
            self.indices[cle].append("tableau contredit par le texte, qui signale une erreur de recopie")
        else:
            self._poser(zp, lib, [V(zp)], cle)
            occs = [self._leurre(cle, val, e, ("annule",), "recit")]
            self.indices[cle].append("valeur provisoire citée dans le texte, annulée au profit du tableau")
        self.z["recit"].append({"phrase": "contradiction", "variante": variante, "sem": cle, "libelle": lib,
                                "occs": occs})

    # Voisins, essais, schéma, cases ------------------------------------------------------------

    def _occ_sem(self, sem):
        return next((o for o in self.occ if o["sem"] == sem), None)

    def _essais(self, cle, cible, sem, e):
        dec = cn.SCHEMA[cle]["decimales"] or 0
        unite = self.doc.get("unites", {}).get(cle)
        if sem == "essai_apres" and e in ("unite_a_convertir", "unite_implicite") and unite:
            return self._essais_unite(cle, cible, sem, e, unite)
        pas = 10 ** -dec
        lo, hi = ECART_ESSAI[cle]
        r = self.r4
        while True:
            k1, k2 = r.randint(lo, hi) * r.choice([-1, 1]), r.randint(lo, hi) * r.choice([-1, 1])
            e1, e2 = round(cible + k1 * pas, dec), round(cible + k2 * pas, dec)
            e3 = round(3 * cible - e1 - e2, dec)
            if len({e1, e2, e3, round(cible, dec)}) == 4 and min(e1, e2, e3) > 0:
                break
        ids = []
        for x in (e1, e2, e3):
            # Avant réglage : écrit comme la moyenne d'arrivée (unité canonique) ; après : comme la valeur.
            t = self._nombre_meme_unite(cle, x, e if sem == "essai_apres" else None)
            ids.append(self.o(cle, sem, "leurre", t, round(x, dec) if dec else int(round(x)), nature="essai",
                              zone="mesures", contexte=("essai",)))
        return ids

    def _essais_unite(self, cle, cible, sem, e, unite):
        """Essais tirés dans l'unité affichée (sinon des décimales sans fin), moyenne égale à la valeur."""
        f = cn.UNITES[GRANDEUR[cle]][unite]
        y = round(cible / f, 6)
        dec = len(f"{y:.6f}".rstrip("0").split(".")[1]) if "." in f"{y:.6f}".rstrip("0").rstrip(".") else 0
        dec = min(dec, 3)
        pas = 10 ** -dec
        lo, hi = 1, max(3, int(round(abs(y) * 0.01 / pas)))
        r = self.r4
        while True:
            k1, k2 = r.randint(lo, hi) * r.choice([-1, 1]), r.randint(lo, hi) * r.choice([-1, 1])
            e1, e2 = round(y + k1 * pas, dec), round(y + k2 * pas, dec)
            e3 = round(3 * y - e1 - e2, dec)
            if len({e1, e2, e3, round(y, dec)}) == 4 and min(e1, e2, e3) > 0:
                break
        ids = []
        for z in (e1, e2, e3):
            x = z * f
            t = self._nombre_meme_unite(cle, x, e)
            ids.append(self.o(cle, sem, "leurre", t, round(x, cn.SCHEMA[cle]["decimales"] or 0), nature="essai",
                              zone="mesures", contexte=("essai",)))
        return ids

    def voisins(self):
        super().voisins()
        d, r = self.doc, self.r4
        # Essais des tableaux de mesures : après réglage (moyenne = valeur de la ligne), avant réglage.
        for t in ("A", "B"):
            for l in self.z["mesures"][t]:
                sem = l["sem"]
                cle = sem if sem in NOMBRES else next((c for c, s in AVANT.items() if s == sem), None)
                if cle is None:
                    continue
                e = ecriture_de(d, cle)
                os_ = [self.occ[i] for i in l["occs"]]
                if sem in NOMBRES:
                    ver = [o for o in os_ if o["role"] == "verite"]
                    if ver:
                        cible = ver[-1]["valeur"]
                    elif any("annule" in o["contexte"] for o in os_):
                        cible = self.verite[cle]
                    else:
                        cible = os_[0]["valeur"]
                    cle_e = "apres"
                else:
                    cible = os_[0]["valeur"]
                    cle_e = "avant"
                if isinstance(cible, (int, float)):
                    self.z["essais"].setdefault((t, cle), {})[cle_e] = self._essais(cle, cible, f"essai_{cle_e}", e)
        # Schéma : voisins tentants (tarage, débit maximal, passerelle).
        nb = lambda x: nombre(x, self.langue)
        ctx = d["ctx"]
        for sem, cle, x, u in (("tarage", "pression_bar", ctx["tarage"], "bar"),
                               ("debit_max", "debit_l_h", ctx["debit_max"], "L/h")):
            self.z["schema"].append(self.o(cle, sem, "leurre", f"{nb(x)} {u}", x, "voisin", mode="image",
                                           zone="schema", contexte=("schema",)))
        p = self._occ_sem("passerelle")
        if p:
            self.z["schema"].append(self.o("adresse_automate", "passerelle", "leurre", p["texte"], p["valeur"],
                                           "voisin", mode="image", zone="schema", contexte=("schema",)))
        # Cases à cocher : état à l'arrivée, à côté de la décision (quand celle-ci est cochée).
        if self.z["cases"]:
            sa = ctx["statut_arrivee"]
            lib = cn.SYNONYMES_STATUT[sa][self.langue][0]
            self.z["cases"].append({"sem": "statut_arrivee", "occ": self.o(
                "statut", "statut_arrivee", "leurre", lib, sa, "voisin", mode="image", zone="cases",
                contexte=("case_cochee",))})
        # Voisins cités dans le texte (mêmes écritures que dans les tableaux).
        dispo = [s for s in tx.VOISINS_TEXTE if self._occ_sem(s) is not None]
        for s in r.sample(dispo, min(len(dispo), r.randint(5, 7))):
            o = self._occ_sem(s)
            i = self.o(o["cle"], s, o["role"], o["texte"], o["valeur"], o["nature"], zone="recit")
            self.z["recit"].append({"phrase": "voisin", "sem": s, "libelle": "", "occs": [i]})

    # Manuscrit (corpus scanné) -----------------------------------------------------------------

    def _a_la_main(self, ids):
        for i in ids:
            o = self.occ[i]
            if o["mode"] == "texte" and not ({"barre"} & set(o["contexte"])):
                o["mode"], o["couche"] = "manuscrit", None
                o["contexte"] = o["contexte"] + ["manuscrit"]

    def manuscrit(self):
        if not self.scanne:
            return
        m = self.doc["manuscrit"]
        if "noms_signatures" in m:
            for s in self.z["signatures"]:
                self._a_la_main(s["occs"])
            self.z["main"]["noms_signatures"] = True
        if "tableau_main" in m:
            cible = self.r4.choice(["mesures", "identification"])
            self.z["main"]["tableau_main"] = cible
            if cible == "mesures":
                for t in ("A", "B"):
                    for l in self.z["mesures"][t]:
                        self._a_la_main(l["occs"])
                for es in self.z["essais"].values():
                    for ids in es.values():
                        self._a_la_main(ids)
            else:
                for l in self.z["identification"]:
                    self._a_la_main(l["occs"])
        if "paragraphe_main" in m or "tout_main" in m:
            self.z["main"]["paragraphe_main"] = "observations"
        if "tout_main" in m:
            self.z["main"]["tableau_main"] = "tout"
            for zone in ("identification", "reseau", "caracteristiques", "conclusion"):
                for l in self.z[zone]:
                    self._a_la_main(l["occs"])
            for t in ("A", "B"):
                for l in self.z["mesures"][t]:
                    self._a_la_main(l["occs"])
            for es in self.z["essais"].values():
                for ids in es.values():
                    self._a_la_main(ids)
            for c in self.z["cadres"]:
                self._a_la_main([c["intervenant"]])

    def section(self, e):
        if e["phrase"] == "contradiction":
            return "observations"
        if e["sem"] in tx.PHRASES:
            return tx.PHRASES[e["sem"]][0]
        return "observations"

    def construire(self):
        out = super().construire()
        self.manuscrit()
        if "paragraphe_main" in self.z["main"]:
            for e in list(self.z["recit"]) + list(self.z["pour_memoire"]):
                if e in self.z["pour_memoire"] or self.section(e) == "observations":
                    self._a_la_main(e["occs"])
        out["section"] = self.section
        return out


def contenu(doc, graine, refs):
    return Contenu(doc, graine, refs).construire()

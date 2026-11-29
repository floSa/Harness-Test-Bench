"""Suite d'extraction gouvernée, version 4 : occurrences et zones d'un document (avant rendu).

Reprend la version 3 (écritures, pièges de placement, leurres, voisins) et ajoute :
- le lieu de la bonne valeur tiré au plan (tableau, texte, les deux, contradiction, visuel) ;
- les contradictions entre tableau et texte, chacune tranchée par un indice écrit dans le document
  (le leurre porte le contexte « annule », la solution de référence l'écarte) ;
- les essais des tableaux à entrées multiples (moyenne des essais après réglage = valeur retenue) ;
- le schéma, les cases à cocher, les voisins cités dans le texte ;
- pour le corpus scanné, les éléments manuscrits du plan (noms des signataires, tableau rempli à la
  main, note qui corrige une valeur, paragraphe écrit à la main).
"""
import random

import gv_canon as cn
import gv4_textes as tx
from gv_contenu import ZONE_PRINCIPALE, Contenu
from gv_document import GRANDEUR, canon, ecrire, ecriture_de, nombre, valeur_ecrite
from gv4_plan import VISUELS

NOMBRES = ("volume_dose_l", "debit_l_h", "pression_bar")
AVANT = {"volume_dose_l": "dose_avant", "debit_l_h": "debit_avant", "pression_bar": "pression_avant"}
ECART_ESSAI = {"volume_dose_l": (2, 9), "debit_l_h": (6, 45), "pression_bar": (2, 7)}   # en pas de précision


class Contenu4(Contenu):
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


def contenu4(doc, graine, refs):
    return Contenu4(doc, graine, refs).construire()

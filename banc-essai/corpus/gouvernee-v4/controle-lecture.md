# Contrôle de lisibilité du corpus scanné (OCR)

Généré par `gv4_lecture.py`. Tesseract (OCRmyPDF, français et anglais) relit les 100 documents scannés ; chaque valeur juste imprimée est cherchée dans le texte reconnu (tirets confondus ; pour les nombres, sans l'unité si elle est mal reconnue). L'écriture à la main n'est pas couverte : elle est relue à l'œil.

| Critère | propre | moyen | degrade |
|---|---|---|---|
| Valeurs imprimées, exact | 701 | 264 | 38 |
| Valeurs imprimées, approche | 15 | 4 | 0 |
| Valeurs imprimées, manquant | 1 | 2 | 0 |
| Part lue (exact ou approché) | 99,9 % | 99,3 % | 100,0 % |

Champs dont aucune écriture juste n'est lue par l'OCR et qui n'ont pas d'autre écriture (image, manuscrit) : 3.

| Document | Scan | Champ | Écritures |
|---|---|---|---|
| scn-039 | moyen | `site` | Saint-Euvert-sur-Aurette |
| scn-027 | moyen | `debit_l_h` | 3 720 L/h |
| scn-066 | propre | `volume_dose_l` | 0,332 × 10³ ml |

Valeurs imprimées non retrouvées : 3 (détail par zone ci-dessous).

| Zone | Valeurs non retrouvées |
|---|---|
| identification | 1 |
| cadres | 1 |
| mesures | 1 |

## Relecture à l'œil

- Les 3 valeurs imprimées non retrouvées par l'OCR ont été vérifiées sur les pages scannées : toutes lisibles (`scn-039` site « Saint-Euvert-sur-Aurette », `scn-027` débit « 3 720 L/h » dans le cadre de l'intervenant, `scn-066` « 0,332 × 10³ ml », lu « 0,332 x 10? mI » par Tesseract). Ce sont des erreurs du moteur, pas du document.
- Écriture à la main : les 299 valeurs justes manuscrites hors paragraphe des 100 documents scannés ont été découpées dans les pages scannées et comparées une à une à la valeur attendue. Défauts relevés puis corrigés avant la génération finale : nombre en toutes lettres rétréci pour tenir dans une case (désormais sur plusieurs lignes), dernière lettre d'une ligne parfois coupée, points d'adresse IP et apostrophes trop discrets (lettre par lettre, avec de l'air autour des séparateurs), encre claire pâlie sur les scans dégradés (encre renforcée).

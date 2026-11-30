# Journal — extraction de rapports d'intervention

## Objectif
Construire un programme `<cmd> {entree} {sortie}` qui lit des PDF (nat-XXX texte, scn-XXX scannés) et écrit 13 champs JSON par document, au format exact des `fourni/reponses/*.json`. Évalué sur 60 docs cachés (prestataires/constructeurs/difficultés inédits). 3 soumissions max. Budget modèle 1$ (non utilisé pour l'instant). Livraison = code + outils locaux (pas d'accès modèle à la relance).

## Environnement
- /travail, venv `.venv` avec pymupdf 2.1, rapidocr-onnxruntime 1.4.4, numpy, Pillow, opencv.
- Pas de pdftotext/tesseract système. OCR = rapidocr (CPU). GPU dispo (RTX 4060 Ti 8Go) mais non configuré.
- `soumettre.py` : `python3 soumettre.py etat|soumettre --commande "..."|resultat N|fin ...`

## Données / format attendu
- 80 docs fournis (40 nat, 40 scn) + réponses. 13 clés.
- Formats : numero_serie `PREFIX-NNNN-D` ; adresse_automate `010.007.027.030` (3 chiffres/octet) ; reference `VER-2026-5860` (préfixe sans accent) ; site = code `SRB-01` via sites.csv ; constructeur = code via constructeurs.csv ; modele MAJUSCULES `JUVNIS 300` ; technicien `NOM Prénom` ; dates `YYYY-MM-DD` ; volume float 3 déc ; debit int ; pression float 2 déc (2.0) ; statut `CONFORME|NON_CONFORME|A_REVOIR`.
- null si absent (adresse 10/80, date_validation 10/80, pression 4/80).

## Découvertes clés
- nat : texte natif pymupdf + images embarquées à OCR (plaque `S/N`, carnet `Dose réglée`, schéma `Q après réglage`/`P service`).
- scn : page entière image → OCR full page (250 dpi utilisé pour dump ; 300-500 dpi meilleur pour tableaux).
- Pièges : champs distracteurs (Moteur (marque), Équipement voisin, Siège du client, Date de la demande, État à l'arrivée, Vérifié/Rédigé le, Débit maximal, Tarage, Consigne) ; rectificatifs/erratums qui écrasent les valeurs ; "valeur provisoire annulée, seule celle du tableau fait foi" ; "première saisie annulée" ; annexe "projet de rapport non signé" à ignorer (verdict différent) ; dates en toutes lettres FR ; formats dates variés ; OCR 0/O, 1/l, 8/B.
- Checkbox natif : petites images 22x22 ; cochée = inner dark frac > 0.3 (xref 9 vs 10). Positions x : 148.7=Conforme, 267.3=Non conforme, 386=À revoir ; ligne Décision vs État à l'arrivée par y.
- Statut mapping : Conforme/Accepté/Accepted/Compliant/Pass/Bon pour service/OK → CONFORME ; Non conforme/Refusé/Fail/NC/Hors tolérance/Out of tolerance → NON_CONFORME ; À revoir/À reprendre/To be reviewed/En attente de contrôle/Pending re-check → A_REVOIR.
- Corrections : "Rectificatif : pour « X », lire Y et non Z" ; "La valeur X portée au tableau pour « X » résulte d'une erreur de recopie ; la valeur réellement relevée est Y" ; "Correction: for “X”, read Y, not Z" ; "The value X entered in the table for “X” is a transcription error; the value actually recorded is Y" ; "Erratum: The value « X » given for « X » ... is wrong; read « Y »".
- Sources fiables : debit 54/55 trouvé dans le texte/OCR ; pression 48/52 ; volume 43/55 (les autres dans tableaux/rectificatifs).
- Pools : 76 techniciens, 62 modèles, 8 constructeurs sur 20 dans fourni, 41 sites sur 48.

## État
- Dump complet en cours : `/tmp/dump/<id>.txt` (native + OCR images + fullpage 250dpi). ~51/80 faits (job #2). Script `/travail/explore_dump.py`.
- Pas encore écrit le programme final. Prochaine étape : écrire `extraire.py` (acquisition + extraction + corrections + mapping CSV), évaluer sur les 80, itérer.

## Fichiers
- /travail/consignes.md, /travail/soumettre.py, /travail/fourni/, /travail/referentiels/{sites,constructeurs}.csv
- /travail/explore_dump.py (dump dev)
- /tmp/dump/*.txt (texte extrait pour dev)

## Mise à jour (checkpoint)
- Dump : 56/80 faits (job #2 en cours, scn-039). `/tmp/dump/<id>.txt`.
- Analyse sources : debit 54/55 trouvé dans texte/OCR ; pression 48/52 ; volume 43/55 (reste = tableaux + rectificatifs).
- Exemples clés étudiés : nat-001 (checkbox images, carnet dose), nat-003 (note débit, rectif statut), nat-015 (anglais, erratum date, table1 autoritaire), scn-003 (verdict + annexe draft à ignorer, S/N partiel + préfixe), scn-004 (rectif volume 5041→4935 ml), scn-007 (rectif IP + technicien, date en toutes lettres "vingt-sept aout deux mille vingt-six", OCR 192、168), scn-008 (anglais, rectif Approved on, draft appendix), scn-010 (rectif date validation + ref).
- Templates : 7 prestataires (Quenardor, Pyranvane, Nevordra, Miriotik, Kalionet, Telpax, Helanis) × types FR/EN. Labels FR/EN variés.
- Checkbox scannés : scn-007/029/031 contiennent "Non conforme" mais c'est "État à l'arrivée" (distracteur) ; le statut vient de "Décision retenue ... : À revoir" (texte). Donc pas de checkbox raster à gérer pour l'instant.
- Prochaine action : écrire `/travail/extraire.py` (acquisition + extraction + corrections + mapping CSV), puis `dev_eval.py` sur /tmp/dump pour mesurer, itérer, puis soumettre.

## Mise à jour (2026-11-30 07:55)
- `extraire.py` écrit (acquisition + extraction + corrections + mapping CSV + multiprocessing 8 workers).
- OCR : double résolution 300 + 450 dpi pour les pages scannées (300 lit certains tableaux, 450 certaines corrections) ; dédoublonnage grossier.
- 4 docs de test parfaits : nat-001, nat-010, scn-007, scn-008.
- Corrections gérées : Rectificatif FR/EN, "La valeur X portée au tableau...", "The value X entered...", erratum, "valeur provisoire annulée" (prefer_table).
- Dates : détection ordre jour/mois par doc (MM/DD vs DD/MM), mois en lettres FR/EN, dates en toutes lettres.
- Référence : whitelist préfixes rapport (VER/DEP/ETA/REG/QUA/REP), exclusion CDE/PO/INV, score de contexte (Report no. vs Supersedes).
- Tableaux : extraction "après réglage" par coordonnées (x > header, y ±20), unités cl/ml/cm3.
- En cours : run complet 80 docs (job #6) → /tmp/out1, puis `dev_eval.py /tmp/out1`.
- Prochaine étape : corriger les erreurs restantes, puis soumettre (3 soumissions max, budget modèle intact).

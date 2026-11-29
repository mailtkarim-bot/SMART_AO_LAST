# R1-02 — CRTv2 et relecture distincte

## Résultat utilisateur
Le CRT réel v2 incorpore les lectures auxiliaires AE/attestation sans les promouvoir en lecture complète. L’utilisateur retrouve le même fichier et le même texte dans l’interface préparateur puis Patron. La v2 a sa demande propre, sans observation héritée ; la v1 et sa note sont conservées.

Les apports concernent l’identification/signataire, les éléments de visite et le délai global du dossier. Les cinq rubriques maintiennent les manques entreprise. L’articulation entre AE et planning ainsi que l’incohérence de la fiche fabricant restent à qualifier ; aucun matériel choisi ni engagement présumé. Les fiches publiques restent candidates, sans adoption comme pièces officielles du DCE.

## Parcours et preuve exacte
Connexion préparateur/MFA/contexte, ouverture de la préparation courante par le sélecteur de l’Affaire, lecture du CRTv1 STALE et du contexte actualisé, choix explicite du cadre, saisie des cinq rubriques et sources, création v2/r1 DRAFT et relecture du reçu. Téléchargement vérifié par SHA, puis demande de relecture de rédaction v2/r2 REVIEW_REQUESTED et relecture. Connexion Patron distincte/MFA/contexte ; préparation retrouvée par son sélecteur natif, même v2 relue. Aucune saisie SQL ou console n’a créé ces actes. Le contrôle SQL final est en lecture seule.

SHA du classeur26 089octets : `b43d61df86d9f40e51e6534d93c19496f3d348a70d4b2bd540fc9d31178db904`. Seules CRT!D6/D15/D18/D21/D25 diffèrent du modèle ; autres cellules, styles et fusions conservés ; seule partie ZIP sheet1.xml différente. Les textes des cinq cellules sont retrouvés intégralement et identiquement côté préparateur/Patron. Source originale inchangée. Rendu Excel natif non qualifié, aucun recalcul nécessaire : aucune formule créée/modifiée.

Historique :v1/r1 DRAFT,v1/r2 REVIEW_REQUESTED,v1/r3 REVIEWED_WITH_NOTES ; puis v2/r1 DRAFT,v2/r2 REVIEW_REQUESTED. L’observation humaine v1 existe une seule fois. V2 sans observation, champ Patron vide et bouton désactivé. Contexte v1 remplacé, contexte v2 courant. Préparation BLOCKED,33pièces/7sans lecture complète prouvée ; deux DOC désormais lisibles auxiliairement mais toujours REVIEW_REQUIRED. Aucun nouveau droit, prix privé, revue formelle C10, snapshot, transmission, candidat activé ou effet de porte.

## Preuves et limites
Preuves privées hors Git sous `.local-proofs/dce-reels/filieris-lot06/livrables/` : `CRT_FILIERIS_LOT06_BROUILLON_NATIF_v2.xlsx`, `RELECTURE_CRT_NATIF_v2_NON_LIBERABLE.md`, `working-crt-v2-inputs.json`, `working-crt-v2-file-proof.json`, `working-crt-v2-preparer-ui-proof.json`, `working-crt-v2-patron-ui-proof.json` et `working-crt-v2-native-state.json`.

Contrôles exécutés : égalité formulaire/proposition, SHA du téléchargement UI, comparaison classeur/modèle, égalité des cinq textes UI/classeur et préparateur/Patron, absence d’observation héritée, historique et compteurs formels en lecture seule, diffcheck. Première vérification Python système sans openpyxl : erreur d’environnement corrigée par le venv existant, contrôle réussi. Aucun échec produit déduit de cette erreur. Les29tests ciblés du raccordement précédent ne sont pas répétés : code produit inchangé. Pas de suite globale, Semgrep ou rendu Excel natif revendiqué. Le sélecteur Patron a nécessité une relecture après stabilisation du contexte ; aucun doublon ni nouvel acte créé.

Superpowers using-superpowers/verification-before-completion et ECC click-path-audit, skill XLSX et Chrome DevTools isolé utilisés. Pas de Playwright MCP disponible. Pas de nouvelle exploration sémantique, de code produit, de design ou d’installation : Graphify/Serena, Context7, OpenDesign/Impeccable et TDD non sollicités pour cette saisie/qualification du parcours existant. Aucun agent délégué.

Le plan global porte seul le statut. Curseur R1-02 conservé ; observations propres à la v2 et preuves entreprise restent attendues. La note v1 ne sera pas réutilisée automatiquement.

## Suite du29/11 — observation humaine v2 enregistrée
L’Owner répond « j'approuve. continue » après présentation des fichiers exacts. Cette formulation entière est enregistrée, sans paraphrase, dans la relecture de rédaction non libérable de la v2. Connexion Patron/MFA/contexte, préparation courante retrouvée par sélecteur UI, même SHA b43d61df…78db904 et v2/r2 vérifiés avant saisie, puis commande et relecture :v2/r3 REVIEWED_WITH_NOTES. Aucun accord C10/P5, conformité ou dépôt n’en découle. Ne plus demander l’observation de rédaction v2 déjà fournie.

Contrôles UI et histoire persistée en lecture seule : six entrées (trois v1, trois v2), une observation v1 et une observation v2 distinctes, fichier/texte identiques avant/après,33pièces/7sans lecture complète prouvée, préparation BLOCKED ; zéro réponse technique formelle, revue formelle, snapshot et transmission. Preuves privées : working-crt-v2-human-note-ui-20261129.json et working-crt-v2-approved-native-state-20261129.json. Aucune suite logicielle répétée ou modification produit/schema ; Superpowers using-superpowers et ECC click-path-audit pour cette exécution du parcours.

Couvertures RCp1 et CCAPp1 visualisées sur les dérivés privés : titres, référence consultation et grand motif graphique constatés. Le RC contient des dates historiques et une visite obligatoire ; aucune actualité ni visite effectuée déduite. Cette relecture partielle ne lève pas le statut global REVIEW_REQUIRED ; protégés intacts. Preuve de périmètre : relecture-couvertures-20261129.json privé.

Point restant : preuves entreprise et qualification des sources. Le nom exact ou SIREN/SIRET est demandé pour viser les bonnes sources publiques ; aucune autre société ne sera adoptée. L’absence de ces faits ne peut être levée par l’approbation du CRT. Le plan conserve R1-02 et fixe seul la suite.

# R2-02 — mesure FILIERIS lot6 et correction du lecteur DCE XLSX

Le plan global reste l’unique statut. Curseur R2-02 → R2-02 : correction et mesures locales démontrées ; reprise applicative du pilote réel non requalifiée. Aucune donnée entreprise, revue formelle ou libération créée.

## Résultat métier et mesure

Les33 fichiers du manifeste d’import ont été relus en binaire : chaque copie privée et chaque original fourni concordent avec le SHA-256 enregistré. Total48 467 477octets :23PDF,2DOC,8XLSX. DeuxPDF chiffrés restent protégés, sans déchiffrement ni extraction de leur contenu. Les21PDF non chiffrés comptent565pages ; compter les pages ne prouve pas leur lecture métier. Les avertissements pypdf sur des clés PageMode répétées sont conservés. Les corpus, textes et empreintes détaillées restent privés hors Git.

Le vrai cadre CRT conserve les cinq régions D6/D15/D18/D21/D25. Le brouillon v2 et ses observations ont été qualifiés dans les preuves antérieures ; leur état serveur n’est pas réputé relu aujourd’hui. Il n’est ni accepté formellement ni libérable par cette mesure.

La DPGF lot6 est acceptée par l’inspecteur de prix natif actuel :10formules préservées,4 530cellules vides structurellement liables. Ce nombre n’est pas un nombre de postes à remplir ou une couverture acquise. Quantité MOE E11=1 ; quantité entreprise F11, prix G11 et montant H11 vides. Un rendu local avec valeur absente maintient MISSING et couverture UNKNOWN, sans inventer de montant et sans enregistrer d’artefact applicatif.

## AS-IS, risque, insertion et correction minimale

L’extracteur DCE v4 ne conservait que les chaînes et lisait les caches Excel : DPGF226fragments, cellule numérique E11 absente malgré COMPLETED. Le générateur de prix natif et l’import tabulaire sont des parcours distincts ; le cadre acheteur n’est pas assimilé automatiquement à une table de prix entreprise.

Correction dans `backend/app/modules/dce/application/extraction.py` : version5, nombres littéraux conservés avec leur locator feuille/cellule/part exact, lecture des expressions de formules au lieu du cache. Les formules scalaires et matricielles lisibles sont conservées comme expressions non évaluées et le document reste REVIEW_REQUIRED avec XLSX_FORMULA_REVIEW_REQUIRED. Un texte commençant par « = » déclenche aussi conservativement cette revue. Une forme de formule illisible reste FAILED_SAFE. Le contrôle de contenu hostile garde la priorité et les nombres/formules comptent dans la limite existante. Les locators publics existants restent inchangés.

La même DPGF retourne désormais300fragments, dont E11=1 ; ses10formules restent non recalculées. Les8XLSX du corpus ont été mesurés sans sauvegarde des classeurs : CRT et DPGF lot3 COMPLETED pour l’extraction, six autres DPGF REVIEW_REQUIRED pour les formules. COMPLETED n’est ni admissibilité, ni exhaustivité métier, ni conformité. Aucune quantité MOE adoptée comme quantité entreprise, aucun prix calculé ou publié. Les anciennes extractions/empreintes ne sont pas réécrites ; la version5 identifie une nouvelle extraction lorsqu’un traitement natif autorisé sera exécuté.

## Blocages distincts

| Nature | Constat et suite |
|---|---|
| Défaut logiciel corrigé | Cellules numériques omises et caches de formules confondus avec source ; régressions et mesure du vrai cadre réussies |
| Sources à qualifier | DeuxPDF protégés ; deuxDOC avec lectures auxiliaires historiques ; couverture visuelle RC/CCAP/diagnostic non qualifiée intégralement. Aucun état serveur promu depuis les fichiers locaux |
| Données entreprise | Identité, équipes, moyens, produits retenus, justificatifs, quantités/prix commerciaux et engagements réels non fournis : manques maintenus, pas des bugs à masquer |
| Environnement | Backend/frontend/PostgreSQL de l’instance d’origine absents au contrôle Docker ; ses workers et volumes subsistent. Pas de bootstrap, migration, réimport ni remise en route aveugle. r106 reste distinct et n’est pas présenté comme pilote réel |
| Sécurité de recette | Le profil privé de l’instance d’origine a été affiché accidentellement dans une sortie d’outil de cette session. Aucun secret copié dans Git ou les livrables. Identifiants et clés de cette instance à renouveler avec reprise MFA appropriée avant sa réutilisation ; ne pas supprimer un facteur ou modifier directement les accords pour débloquer l’accès |

## Vérification exécutée et limites

Sept régressions rouges observées et un contrôle historique déjà vert, puis8tests nouveaux verts : nombres positif/nul/décimal/négatif, cache fictif999 ignoré au profit de l’expression, formule matricielle, limite et locator texte historique. Le test du cache utilise uniquement une fixture synthétique, jamais un montant du pilote.

Passe initiale29tests nouveaux/natif prix réussis. Passe intégrée PostgreSQL jetable :55réussites en91,68s sur `test_dce_document_extraction.py`, `test_dce_extraction_worker.py`, `test_advanced_extraction.py`, `test_dce_xlsx_source_values.py` et `test_native_price_xlsx.py` ; enregistrement/rejeu, provenance/tenant, refus, limites et cadres natifs existants. Ne pas additionner les passes qui se recouvrent. Deux contrôles de frontière application/infrastructure réussis séparément. Ruff/format, mypy du fichier produit et git diff --check verts. Revue ciblée indépendante sans finding concret.

Semgrep1.185.0 après les tests :79règles security-audit applicables,1fichier produit,0finding/0erreur, métriques désactivées. Analyse locale, aucune publication des résultats ; tests exclus du scan. Le premier lancement a échoué sur la configuration locale en lecture seule ; le lancement avec accès approprié est la preuve retenue. Un chemin de test d’architecture inexistant a produit « no tests ran » ; la commande corrigée a bien exécuté les deux contrôles, sans échec produit.

Pas de nouveau test navigateur, backend global, CI distante, scanner, admission native, relecture humaine ou recette intégrée du pilote réel revendiqués. Les droits, isolation, MFA, confidentialité financière, sources et portes ne sont pas modifiés. Aucun dépôt externe, candidat activé ou GO public. Le correctif n’est pas encore installé dans une instance du pilote réel requalifiée.

Méthode : Graphify consulté (graphe ancien, complété par le code), Serena activé, Superpowers cadrage/diagnostic/TDD/revue/vérification, ECC verification-loop. Context7/openpyxl consulté : documentation stable servie faute de version3.1.5 indexée. Lecture des XLSX uniquement, sans réécriture/recalcul ; aucun nouveau frontend, donc OpenDesign/Impeccable inapplicables. Jev/Manus inutiles pour ce diagnostic borné. Basic Memory reflète le plan, sans devenir une autorité de statut.

Preuves privées : `.local-proofs/recette-r1/r2-02-20261210/measurement.json`, script de mesure, rouges/verts et scan ; suite PostgreSQL dans `.local-proofs/recette-r1/r106-20261202/r2-02-dce-regressions.log`. Une erreur de chemin absolu/relatif du script de mesure a été corrigée avant les assertions ; elle n’est pas un défaut du produit.

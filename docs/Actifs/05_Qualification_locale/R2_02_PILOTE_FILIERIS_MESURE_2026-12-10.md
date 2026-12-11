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

## Reprise sécurisée du11/12 — accès technique restauré, MFA préservé

Le cluster PostgreSQL16 existant a été contrôlé puis remis en route sans bootstrap, restauration en place ou migration : schéma20261129_0154, Affaire FILIERIS retrouvée, un tenant et trois facteurs TOTP actifs. Les deux workers d’origine ont été arrêtés avant maintenance et restent arrêtés ; les ressources r106 n’ont pas été modifiées. Une sauvegarde privée pg_dump de1 940 155octets a été cataloguée puis réellement restaurée dans un PostgreSQL jetable pour qualifier la procédure.

La rotation a été exercée sur cette copie : rollback volontaire puis commit, nouveau mot de passe accepté/ancien refusé, sessions révoquées, trois facteurs rechiffrés par MultiFernet.rotate avec les mêmes identifiants, états, dates et dernier pas utilisé ;180autres tables comparées par effectif et empreinte. Aucun OTP calculé. Un test synthétique de rechiffrement a eu son rouge comportemental réel puis son vert ; une première absence de fichier était seulement une erreur de préparation. La qualification initiale a aussi refusé un échappement SQL incorrect, corrigé et requalifié sur copie avant origine.

La revue de sécurité a demandé la synchronisation durable du journal avant commit. Le fichier puis son répertoire sont désormais synchronisés par fsync avant la transaction et après chaque installation atomique ; aucune panne physique n’est prétendue testée. La revue ciblée a confirmé cette correction. Le journal privé contient les nouveaux paramètres pour une reprise technique, jamais une autorisation métier ; ne pas rejouer aveuglément la rotation. Les anciens secrets des sauvegardes restent des éléments historiques privés et ne doivent pas redevenir la configuration active.

Application sur l’origine : quatre secrets exposés renouvelés (mot de passe Patron, accès PostgreSQL, signature JWT, chiffrement TOTP),24anciennes sessions révoquées et familles/jetons de renouvellement révoqués. Ancien accès PostgreSQL explicitement refusé après commit ; aucune ancienne clé JWT de vérification conservée. Les trois facteurs restent actifs et leurs codes de récupération sont conservés. Profil, fichier Compose et identifiants ont été remplacés en mode privé ; aucun secret imprimé ou ajouté à Git pendant cette reprise. L’URL des identifiants est alignée sur127.0.0.1:5174.

Image backend canonique `54ee9c22c194433499f687832a9f2246450f2403daf2a55237291e9fd3a0ea7e`, issue du code282a422 ; extracteur v5 installé avec SHA source84910020666d95d1a09394df5a64c33f944de86616fa682ddcb1d4528efcc5f3 identique au checkout. Frontend c6fd56af réutilisé après comparaison Git des sources inchangées. Application et liveness200 sur http://127.0.0.1:5174 ; readiness503 car scanner non démarré. Pas de nouvelles admissions qualifiées.

Les deux cadres admis ont été relus depuis le stockage privé de cette instance par le lecteur installé, en prévisualisation technique sans enregistrement : mêmes SHA CRT/DPGF que les originaux, CRT16fragments/COMPLETED, DPGF300fragments/REVIEW_REQUIRED avec E11=1 et formule à revoir. Cette vérification ne remplace pas le parcours UI et ne crée pas une extraction courante, une réponse v3 ou un prix. Les180tables protégées restent identiques après redémarrage et connexion ;0nouvelle extraction ou acte métier, trois facteurs toujours actifs.

Chrome DevTools local isolé a vérifié la connexion avec les nouveaux identifiants. L’interface impose ensuite « Validez votre second facteur », avec données métier masquées, aucun code saisi et aucun dossier FILIERIS affiché. Cette porte est conservée. La session de vérification a été déconnectée. L’autorisation antérieure de calcul MFA en mémoire était explicitement limitée à r106 ; elle n’est pas étendue à l’instance d’origine par supposition. Prochain acte d’accès : validation MFA du titulaire ou autorisation distincte de calcul éphémère pour cette seule instance. Ce n’est ni une revue Patron, ni une libération de prix, ni un GO.

Contrôles de maintenance : test synthétique de rechiffrement vert, restauration/rollback/commit sur copie, empreintes180tables, revue ciblée et Ruff du helper ; Semgrep1.185.0/79règles/1helper privé effectivement scanné/0finding/0erreur, métriques désactivées. Aucun nouveau code produit ; les55tests DCE et2frontières du10/12 ne sont pas présentés comme relancés. Documentation Cryptography consultée pour MultiFernet.rotate et conservation du timestamp ; Context7 SQLAlchemy2.0.55 servi pour2.0.52 sur l’échappement DBAPI. Un lancement MCP sandboxé a fermé sa connexion, puis une session sans entrée interactive a été remplacée par une session TTY ; défauts d’outils distincts du produit. Aucun Playwright, design UI, live, service payant ou dépôt externe.

Preuves privées supplémentaires : `.local-proofs/recette-r1/r2-02-20261211/` — préconditions, sauvegarde, qualification de rotation, reçu d’application, empreintes, image installée, prévisualisation technique et assertions de porte MFA. Profils, clés et journaux de reprise restent hors Git. Curseur R2-02 → R2-02 : accès technique restauré ; parcours DCE → CRT/DPGF dans l’interface encore en attente MFA.

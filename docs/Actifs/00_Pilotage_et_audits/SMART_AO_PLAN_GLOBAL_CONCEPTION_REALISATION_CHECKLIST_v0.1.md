# SMART AO — Plan de livraison vers un usage opérationnel

**Réorganisé le :** 12 novembre 2026, sur demande Owner.
**Statut global :** socle Git intégré et qualifié techniquement ; recette utilisateur complète et exploitation réelle non démontrées.
**Tranche active :** R1 — parcours utilisateur complet local.
**Prochaine étape unique :** R1 — qualifier le parcours utilisateur complet sur le socle figé, corriger ses blocages puis livrer une recette locale reproductible sans console ni SQL.

Ce fichier est l’unique statut opérationnel. L’ancien plan est conservé intégralement dans [l’historique](../../Archive/00_Pilotage/PLAN_GLOBAL_HISTORIQUE_AVANT_RECADRAGE_2026-11-12.md). Les cahiers v3.1 restent les autorités de périmètre et de droits. Les bilans et recettes datés sont des preuves, pas des files de tâches concurrentes.

## Vision et définition de « opérationnel »

Une PME doit pouvoir ouvrir une Affaire depuis une opportunité, adopter son profil entreprise, recevoir et remplacer un DCE, traiter les risques, décider humainement, chiffrer, construire un pli contrôlé, puis retrouver les engagements vendus dans la passation, les changements et la clôture. Les rôles, sources, versions, inconnus et responsabilités doivent rester compréhensibles durant ce parcours.

Trois niveaux, sans les confondre :

| Niveau | Résultat mesurable | Situation actuelle |
|---|---|---|
| Utilisable localement | Installation reproductible sur une machine propre ; un utilisateur suit le parcours sans API manuelle ni manipulation SQL, avec aide minimale | Fonctions et recettes présentes ; cette recette utilisateur complète n’est pas acquise |
| Pilote encadré | Corpus autorisé représentatif, plusieurs utilisateurs/rôles, erreurs et reprises maîtrisées, sauvegarde/restauration démontrée | Non qualifié ; autorisations de corpus et environnement à obtenir à ce jalon |
| Exploitable en production | Installation, sécurité, supervision, sauvegardes restaurables, support et critères métier acceptés par l’Owner | Non démontré ; aucun déploiement ni GO public autorisé par la seule demande de nettoyage Git |

**Disponibilité :** le socle de recette est disponible. L’usage local complet se démontre en R1 ; la date du pilote et de la production reste à établir après les recettes R1/R2. Le premier passage utilisateur R1 doit produire les blocages mesurés et une estimation en fourchette ; aucun délai d’usage n’est déduit des seuls résultats CI.

## État fonctionnel consolidé

Les preuves détaillées sont indexées dans [l’index actif](../00_INDEX_DOCUMENTATION_ACTIVE.md) et la [fiche des livrables](LIVRABLES_METIER_ET_PREUVES_2026-10-19.md). « Présent » ne signifie pas complet, conforme ni prêt pour la production.

| Parcours | Acquis localement | Ce qui reste à démontrer ou compléter |
|---|---|---|
| L01 Opportunité → Affaire | Qualification humaine, motifs/inconnus, prévention de doublons, scénario synthétique | Entrée utilisateur complète ; collecte live hors autorisation actuelle |
| L02 Entreprise → profil → adoption | Pièces sourcées, publication/adoption explicite, états de validité et historique | Configuration compréhensible et données représentatives ; validité externe non certifiée |
| L03 DCE et rectificatif | Inventaire lot/version, reçus/exclus/non lus/manquants, invalidation | Réception simple par l’utilisateur, formats/corpus représentatifs et erreurs opérables |
| L04 Analyse | Douze axes et traitements humains sourcés | Exhaustivité automatique non prouvée ; ne pas relancer OCR/retrieval comme projet autonome sans déficit mesuré |
| L05 Décision | Carte d’engagement et décision Patron, conditions et reprise après DCE changé | Cohérence du parcours complet et intelligibilité des conditions |
| L06 Prix | Import, cellules/unités, rapprochement partenaires, coûts partagés, publication et nouvelles revues | Produit financier destiné à l’acheteur distinct des données internes ; couverture économique complète non présumée |
| L07 Capacité/cash | Capacités datées, flux déclarés, provenance et requalification ; inconnus/historique | Recette intégrée sans expertise technique ; pas de disponibilité garantie ni de trésorerie bancaire |
| L08 Réponse/pli | Rédaction sourcée, annexes, revues, manifeste/P5 exact, reconstruction ; flux privés exclus dans les recettes | Pièce financière exportable à cadrer et coder ; offre complète et conformité/signatures non établies |
| L09 Passation | Sources/engagements/manques, reçus distincts, confidentialité synthétique | Réception métier par un conducteur dans le parcours utilisateur complet |
| L10 Changements | Événements, revues et actions sur sources exactes ; anciens actes à revoir | Source A1 courante absente du parcours couplé : C3 refusé/C4 UNKNOWN ; positif C3 séparé ne ferme pas cette continuité |
| L11 Clôture | Réception/réserves/paiements déclarés, invalidation/requalification, refus et histoire | Une invalidation est simulée par insertion SQL dans la recette ; pas une nouvelle passation humaine validée, ni règlement juridique certain |
| T01–T03 Garanties | Nombreux refus, isolation, idempotence, reprise après réponse perdue, tests locaux | Reprise durable après reload/crash réel, matrice de sécurité consolidée et restauration ; couverture non universelle |

Les derniers travaux L09–L11 ont essentiellement raccordé des tests existants. Ils ne doivent plus devenir une nouvelle boucle L01→L11 à chaque précision. Leur valeur est conservée ; leur portée reste bornée.

## Reprise immédiate

Poursuivre R1 dans le checkout principal, branche `codex/r1-user-acceptance-20261113`. Référence de recette : `r0-recette-20261112` ; les corrections R1 sont distinctes de ce socle. Continuer le parcours utilisateur complet et corriger ensemble ses blocages. Ne pas relancer la boucle L01–L11 ni recommencer le démarrage et les comptes déjà exercés. Point courant : préparation V2 et brouillon natif relus après rectificatif ; chiffrage privé créé, retrouvé sans UUID après reload, publié et rouvert en lecture seule. Poursuivre contributions/réponse et prix publiable avant pli/passation/clôture. Le contenu et le geste de publication de la pièce de prix acheteur ont été soumis à l’Owner ; aucune réponse ni autorisation d’export implicite.

## Séquence de codage active V3.1

**Point consolidé du16/11 :** sélection explicite des preuves, type METHOD_NOTE et lecture du dernier acte humain livrés ; plan natif29 exigences /1 proposition /28 liens absents. Brouillon de travail non admissible v1 sauvegardé et restauré ; v2 créé puis repris après perte réelle du retour201 par le même corps,200/replayed=true, sans v3. Création formelle toujours bloquée. Les paragraphes ci-dessous expliquent les blocages et corrections de cette passe ; ils ne sont pas de nouvelles tranches. Poursuivre la réponse admissible et le contenu de prix publiable, puis pli/passation/clôture ; ne pas recommencer les comptes/DCE ni créer de variantes de qualification. R1 reste ouvert. Preuves dans le relevé unique.


Corrections de préparation acquises le16/11 : sélection explicite des pièces de capacité, famille fermée METHOD_NOTE avec migration0148 sans perte d’historique, lecture du dernier acte de vérification, et brouillon de travail séparé restaurable. Ces travaux sont décrits dans le relevé R1 ; ils ne sont plus une file d’implémentation à rejouer. L’acceptation de la note synthétique est limitée à l’acte explicitement autorisé ;28 liens entreprise restent absents et la réponse formelle est refusée.

Travail courant : finir le parcours utilisateur intégré. Le bouton « Ouvrir un chiffrage » était visible au Collaborateur et au délégué malgré l’absence de sa destination privée. Régression reproduite, correctif par rôle dans App, sans modifier droits ni backend : administrateur vers chiffrage, Collaborateur vers préparation, délégué vers Affaires. Qualification native du Préparateur et881 tests frontend/4 ignorés acquis ; types/lint/build et Semgrep ciblé sans constat. Voir le relevé unique pour les limites du parcours délégué et de la recette complète. Le choix de la pièce de prix a été présenté à nouveau à l’Owner : sélection explicite de ventes publiées ou saisie commerciale séparée ; aucune option n’est retenue implicitement. Ne pas fabriquer les28 justificatifs ni rattacher la note générique pour débloquer la réponse admissible.

Une seule file de livraison :

- [x] R0 — socle intégré sur main et figé : `r0-recette-20261112` (`ad2a0b42c5a1768df1f2de7de00e7a9f2af5c83d`).

  Inventorier branches/worktrees/WIP ; conserver les variantes ; exclure archives et état local des commits ; contrôler secrets et dépendances ; consolider, committer et pousser sans force. Vérifier la CI réelle, corriger ses échecs bloquants et figer un SHA. Sortie : principal propre, intégration distante explicitement constatée, commandes reproductibles, preuves liées au SHA. **Clôture R0 :** PR #1 fusionnée ; huit jobs CI verts,4254 tests backend réussis, couverture agrégée89,16 % pour seuil85,50 %. Frontend805 tests réussis/4 ignorés, types/lint/audits et scans des deux images verts. Arbre de main intégré identique à celui testé. Les variantes historiques sont conservées ; principal propre avant le suivi documentaire de clôture.
- [>] R1 — qualifier le parcours utilisateur complet sur le socle figé, corriger ses blocages puis livrer une recette locale reproductible sans console ni SQL.

  Depuis un démarrage propre : Patron + Préparateur + Conducteur, une Affaire de bout en bout, un remplacement de DCE/prix, une perte de réponse et une reprise. Faire l’inventaire des blocages utilisateur, corriger ensemble les blocages d’un même parcours puis rejouer une fois. Inclure la décision sur la pièce de prix publiable et le rattachement A1/C3 si nécessaires à cette première promesse. Sortie : démonstration reproductible sans console/API/SQL manuels, liste courte des limitations acceptées, guide de démarrage exact.
- [ ] **R2 — Pilote représentatif et fiabilité.** Après autorisation du corpus/environnement : jeux représentatifs séparés des jeux de développement, rôles/permissions, gros fichiers et erreurs, reprise durable, données obsolètes, sauvegarde/restauration. Corriger les échecs mesurés ; ne pas optimiser des scores sans lien avec une tâche utilisateur. Sortie : recettes métier signées par l’Owner, échecs critiques fermés et budget d’exploitation mesuré.
- [ ] **R3 — Exploitation encadrée.** Préparer une livraison versionnée et un runbook ; déployer seulement après autorisation explicite. Prouver migrations, restauration, supervision/alertes, authentification, gestion des incidents et droits sur les données. Sortie : décision Owner d’ouverture du pilote/production sur preuves, pas sur le nombre de tests.

**Ordre après chaque livraison :** finir les critères du jalon actif ; fermer ses blocages ; seulement alors activer le jalon suivant. Une sous-tâche terminée ne déplace pas le marqueur. Un besoin découvert devient un défaut rattaché au jalon, avec impact utilisateur et preuve de sortie, pas automatiquement une nouvelle tranche documentaire.

### Preuves R0 et ordre de travail R1

[CI43328769583](https://github.com/mailtkarim-bot/SMART_AO_LAST/actions/runs/43328769583) : quatre partitions PostgreSQL isolées,4254 tests, union exacte des550 modules, source Git identique, agrégateur fail-closed et seuil global inchangé. Partition la plus longue :23min28 ; le job séquentiel antérieur était interrompu à45min/67 %. Les15 garde-fous de partition et de couverture incluent une preuve CLI complète et les refus UNKNOWN.

R1 commence par une recette depuis un démarrage propre avec les trois rôles, un DCE synthétique, son remplacement et une reprise. Produire une liste finie de défauts avec effet utilisateur et reproduction, puis donner une fourchette d’effort sur ces seuls défauts. Les manques déjà repérés (pièce de prix publiable, continuité A1/C3, reprise durable) se traitent selon leur rôle dans ce parcours, dans les modules natifs. La sortie reste un parcours démontré sans console/API/SQL manuels, avec limitations acceptées ; une nouvelle variante de test ne clôt pas R1.

### R1 — premier passage depuis un environnement vierge

AS-IS vérifié sur main16f4874 et branche `codex/r1-user-acceptance-20261113` : CI documentaire R0 désormais verte. Premier écran observé en Chrome DevTools : URL API + UUID tenant exigés ; README ne lance pas de frontend ni ne fournit de commande de premier compte. Le service natif TenantBootstrapService existe, sans commande d’installation trouvée. Le navigateur vise localhost8000, sans CORS backend, alors que le proxy Vite ne couvre que/api et pas la disponibilité.

Risques : interaction avec le PostgreSQL historique sur5432, provisionnement en double, cookies/CSRF/MFA non exercés, scanner absent, faux parcours obtenu par SQL/API manuels. Insertion : sélection d’origine API et proxy existants, composition locale, bootstrap natif d’installation ; pas de nouveau rôle ni de contournement d’autorisation.

Plan minimal : corriger l’accès par une origine commune avec tests rouges/verts ; fournir un démarrage synthétique isolé et le premier compte via le service natif, puis suivre les trois présentations métier par l’interface ; relever et corriger ensemble les blocages de prix/pli/passation/reprise effectivement observés. Tests : installation refusée hors profil local/synthétique ou sur état étranger, reprise sans doublon, sources et actes conservés ; session après rechargement, permissions/tenant, remplacement DCE/prix et perte de réponse. R1 reste actif jusqu’à la recette complète sans console/SQL. OpenDesign local accessible via son MCP avec URL explicite du daemon ; catalogue courant et projet SMART AO existant consultés, référence CYTD Owner maintenue. Aucun changement de palette/typo ni qualification visuelle globale revendiqué.

Premiers résultats R1 : origine API/proxy corrigés après3 tests rouges,61 tests ciblés verts et typage. Lanceur `make recette` créé avec état0700/fichiers0600, Docker Unix local uniquement, projet/volumes identifiés, services réels et MFA activée ;13 tests de garde-fous et4 tests PostgreSQL de bootstrap/rejeu/rollback/suspension verts. Pile synthétique saine, login natif et enrôlement TOTP par les formulaires puis confirmation de contexte réussis ; aucun accord métier ni dossier prérempli par SQL.

Blocage utilisateur reproduit à la première création : le contrat natif MANUAL exige `origin_rationale`, absent du type TS et du formulaire ; les références affichées mélangeaient périmètres et justification incompatible avec SINGLE_LOT. Formulaire corrigé par mode, motif manuel humain requis, serveur inchangé ;7 régressions rouges puis64 tests ciblés verts. La création est maintenant prouvée dans le navigateur natif, puis la consultation déclarée, relue et rattachée explicitement. Huit pièces synthétiques ont été transférées, contrôlées par ClamAV, admises et rattachées en une version exacte ; le traitement déterministe natif les montre toutes lues, avec classification partielle visible. Les comptes collaborateurs/invitations ne sont pas encore accessibles dans l’App inspectée ; ce manque reste à raccorder par le parcours natif après le premier passage Patron.

Le [relevé unique R1](../05_Qualification_locale/RECETTE_UTILISATEUR_R1_2026-11-13.md) consolide les défauts du premier passage et leurs preuves : consultation sur révisions exactes et reprise après refus certain, traitement sur événements persistés avec inbox native,9 tests de traitement et14 de rattachement PostgreSQL. La revue a fait corriger la course avec suspension du tenant. R1 reste ouvert : invitation/acceptation/affectation des collaborateurs, parcours aval, remplacement et reprise intégrés ne sont pas démontrés ; aucune clôture déduite des sous-tâches.

Le14/11, les deux collaborateurs synthétiques ont accepté leurs invitations et enrôlé chacun leur MFA ; affectations explicites créées (Préparateur8 droits, Conducteur6 droits), puis DCE courant relu par le Préparateur :8 extractions et9 exigences à confirmer. Un défaut de cache au changement de session a été reproduit et corrigé avec générations de portée : suite frontend97 fichiers/843 réussis/4 ignorés et revue ciblée, puis preuve native sans Affaire avant affectation. Le passage a révélé des droits de tâches/préparation existants mais absents de la liste attribuable : rapprochement des contrats et parcours d’amendement humain testés (17 contrats,60 régressions backend concernées,61 frontend/2 ignorés, types1291 fichiers verts). Image locale installée et révisions natives0→1 relues : Préparateur15 droits et Conducteur8 ; aucune extension automatique. Le Préparateur ne rencontre plus les refus de tâches/moyens ; admission Patron et prix privés masqués. Ouverture initiale du wizard raccordée aux références serveur sans UUID saisi ni SQL : première évaluation native puis relecture automatique. Perte réelle de réponse après HTTP201, reprise strictement identique HTTP200/replayed=true, une évaluation révision1 relue, `BLOCKED` avec manques conservés.49 tests backend et148 frontend/2 ignorés concernés, suite frontend98 fichiers/849 réussis/4 ignorés, types1292 fichiers. Création de tâche raccordée aux exigences relues : tâche du lot1 créée0, prise en charge1, résultat sourcé2 avec manques UNKNOWN, clôturée3 ; réévaluation de préparation2,1 tâche/9 exigences, toujours `BLOCKED` (`DCE_NOT_READY`, `REQUIREMENT_UNCONFIRMED`). Suite frontend99 fichiers/852 réussis/4 ignorés, types1292 et lint verts. Restent la qualification des nouvelles sources et les confirmations humaines, puis le parcours aval. R1 reste ouvert, sans intégration ni push R1 à ce stade.

Le14/11, reprise native après rectificatif synthétique effectivement exercée : huit nouvelles pièces explicitement titrées, version `674f8317-4761-4d8b-87c8-404dcfc6a187`, traitement `CLASSIFIED` / `READY_FOR_ANALYSIS`,29 confirmations individuelles de source par les formulaires sous identité de recette. La V1 partielle reste historique. Nouvelle préparation V2 `0040a0d5-19e6-5a35-a947-8e179922c340`, évaluation1 `READY`, retrouvée après reload et redémarrage des services ; brouillon technique natif v1 généré et aperçu relu sur V2. Cet état ne signifie ni réponse complète, ni conformité, ni accord Owner réel. La tâche V1 reste visible dans la liste historique de l’Affaire ; aucun résultat de tâche nouveau n’est déduit. Deux blocages corrigés ensemble : projection cockpit/journal refusant des droits déjà attribuables (HTTP500), et proxy Nginx conservant une ancienne IP backend (HTTP502 après remplacement).58 tests d’affectation,15 de recette/runtime, types/lint/format1292 fichiers, scans ciblés et exercice DNS avec changement d’IP sans redémarrage du proxy réussis. Les preuves détaillées et leurs limites sont dans le relevé R1. Restent contributions/capacités, chiffrage et prix publiable, réponse/pli exact, passation/A1C3/clôture, puis recette finale indépendante et CI. **R1 reste actif**, sans clôture ni promotion de porte.

Le14/11, une fonction utilisable de reprise du chiffrage est codée dans les modules natifs : liste de brouillons/publications par Affaire, métadonnées fermées sans montants, maximum50 avec couverture partielle, Patron administrateur/capacité financière et tenant contrôlés avant résolution, réponse `no-store`. Dans l’App, sélection explicite et relecture exacte, protection des réponses tardives et des intentions de publication/scénario incertaines. Parcours réel sans UUID saisi : brouillon privé `98c7884c-854e-43da-bd2e-b7f3ceb9ebf4`, ligne déclarée1, reload/reprise, publication2, nouveau reload et réouverture en lecture seule ; marge inconnue conservée pour les coûts absents.38 tests backend réussis ; suite frontend finale100 fichiers/862 réussis/4 ignorés,134 ciblés/3 ignorés ; contrôles types/lint/build et scans ciblés sans erreur. La preuve détaillée et le rejeu par interface sont dans le relevé R1. Ce résultat n’est pas une pièce de prix acheteur : le choix de publication reste explicitement à cadrer selon le bilan actif. **R1 reste actif** ; les contributions, le pli exact et la suite Conducteur/clôture ne sont pas déclarés livrés par cette seule fonction.

Le15/11, le lancement standard produit ses pièces synthétiques reproductibles depuis le dépôt :16 DOCX en deux versions, manifeste et consigne, paquet privé0600 nommé par contenu et publié sans écraser un fichier existant. Deux `make recette` réussis sur l’installation possédée ; profil, identifiants et corpus identiques, paquet non réécrit. Reconnexion après expiration401, TOTP et sélection du rapport publié2 démontrent la conservation des données.17 tests de lanceur/runtime, types/lint/format/scans ciblés et revue verts. Le [guide du parcours local](../05_Qualification_locale/GUIDE_R1_PARCOURS_LOCAL.md) fournit les gestes sans console/API/SQL pour l’utilisateur après préparation technique. Limites explicites : pas de nouvelle installation indépendante, ni réadmission du nouveau paquet dans cette passe, ni preuve de rendu bureautique ou de reproductibilité entre versions de dépendances. **R1 reste actif**, sans clôture déduite de ces corrections ; prix publiable et parcours aval toujours à poursuivre.

## Travail restant : catégories non interchangeables

1. **Code à compléter :** publication sûre des éléments financiers destinés à l’acheteur, continuité A1/C3 manquante dans le parcours couplé, reprise durable lorsque l’intention doit survivre à un redémarrage. Examiner les modules existants avant tout nouveau registre.
2. **Qualification produit :** lancement et parcours utilisateur complet, corpus représentatif, erreurs/récupération et exploitation. Les tests HTTP synthétiques ne prouvent pas à eux seuls une bonne utilisabilité.
3. **Entrées et actes humains :** pièces, validités, signatures, responsables, dates, preuves et réserves. Ne pas les inventer pour faire passer la recette.
4. **Reports Owner PF31-09 :** moteur juridique/calendaire, sanctions quantitatives, DGD/règlement structuré, cash portefeuille, assurance/HSE automatisés, MIRP avancé, multimétier/private corpus. Maintenus hors de la première promesse.

## Discipline de temps et de crédits

- Une session commence par le plan, l’inventaire Git et le dernier relevé de preuve ; pas par une relecture intégrale des cahiers ou de tous les journaux. Recherche ciblée, puis lecture des seuls contrats affectés.
- Une livraison = un résultat métier démontrable. Les qualifications élémentaires restent des sous-tâches internes ; ne pas demander « continue » entre elles.
- Avant de coder : au plus un cadrage court indiquant le manque, le point d’insertion, les risques et les assertions. Pas de nouveau plan parallèle si celui-ci suffit.
- Tests ciblés pendant l’implémentation ; régression du périmètre à la fin ; suite globale au jalon d’intégration ou si l’impact la justifie. Pas de répétition sans changement ou échec nouveau.
- Une revue ciblée, corrections regroupées, une vérification finale. Pas de générations/agents redondants pour le même sujet.
- Conserver les preuves brutes localement ; un dossier synthétique par jalon, pas un nouveau document pour chaque petit test. Basic Memory est le miroir du plan et des décisions durables, pas un journal de commandes.
- Rapporter : fonction utilisable gagnée, blocages restants, contrôles réellement exécutés, coût/temps observé si disponible, prochaine action exacte. Ne pas inventer un nombre de tokens ou une estimation de crédits indisponible.
- Arrêter une investigation après deux essais sans information nouvelle : expliciter le blocage et traiter le travail indépendant. Ne jamais retirer un contrôle critique pour économiser des crédits.

## Git, historique et autorités

La demande Owner du12/11 autorise consolidation, commits, intégration et push. Elle remplace l’ancienne interdiction de push pour cette opération. Elle n’autorise ni force-push, ni suppression aveugle des variantes, ni dépôt externe de données réelles, ni GO public du logiciel.

Les anciens worktrees ne sont pas une file parallèle de fonctionnalités : leurs commits sont vérifiés par ascendance, leurs WIP par contenu. Une variante obsolète se conserve comme preuve et se classe explicitement ; elle ne remplace pas silencieusement le code plus récent. Ne pas confondre « branche fusionnée » et « fichiers non commités intégrés ».

Les sauvegardes `.local-proofs/`, corpus privés, secrets, caches et états d’outils restent hors Git. Aucun `git add -A` non inspecté. Le journal antérieur est conservé, les contradictions de statut sont résolues par ce plan daté.

## Relevé de la réorientation du12/11

Début de l’opération : branche `codex/reconcile-smartao-20261009`, HEAD `30f2693`,13 commits d’avance sur origin/main et aucun commit distant manquant. Dix worktrees secondaires étaient présents, dont sept avec WIP divergents. Clôture : PR #1 fusionnée, principal sur main, tag de recette publié ; les dix worktrees secondaires sont propres. Les variantes sont sauvegardées et committées localement, sans réintroduction aveugle des anciens contenus. Les contrôles et limites restent détaillés dans le relevé de revue.

Prochaine étape : R1 — qualifier le parcours utilisateur complet sur le socle figé, corriger ses blocages puis livrer une recette locale reproductible sans console ni SQL.

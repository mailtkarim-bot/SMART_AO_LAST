# R1 — prescriptions à relire et cadre acheteur XLSX

Preuve technique locale du 26 novembre 2026. Le plan global conserve seul le statut et le curseur **R1-01**. Cette preuve ne clôture pas le parcours réel.

## Comportement livré dans le code

L'analyse déterministe version12 conserve les signaux d'un document dont le contexte de liste n'est pas résolu sous `UNSPECIFIED`, avec citation exacte, offsets et marqueur de revue. Le contrôle serveur recalcule la projection entière : une obligation forcée, un marqueur retiré ou une observation omise sont refusés. Les projections historiques restent inchangées. Limite conservatrice : le contexte incertain affecte tout le document, faute de portée de liste prouvée. L'état de revue du contexte reste visible dans la lecture DCE et dans les manques de la réponse.

Le cadre acheteur XLSX possède une voie native distincte : inspection des cellules vides, choix explicite de régions avec empreinte XML, remplissage à partir d'une réponse Markdown exacte déjà relue, puis nouvelle revue du classeur produit. Lecture, téléchargement, régénération, snapshot, manifeste, ZIP et passation conservent le format et les octets exacts. Les textes et manques restent littéraux ; aucune formule n'est exécutée. Une revue du Markdown ne vaut pas acceptation du XLSX.

Le lecteur refuse notamment formules, macros, relations externes, parties opaques, contenu caché, archives ambiguës, cellules dupliquées ou hors structure, régions non vides et empreintes divergentes. Les deux derniers défauts ont été trouvés en revue indépendante puis couverts par des régressions. Le contrôle du texte source dans la passation XLSX reste `UNKNOWN` lorsqu'une preuve brute ne suffit pas ; aucune conformité acheteur n'est déduite.

Migration additive `20261123_0152` : ajout du format XLSX et de sa provenance, sans réécriture des anciens documents. Le downgrade refuse de perdre une histoire XLSX et conserve la tête après ce refus.

## Défaut révélé par le corpus réel

La première reprise v12 a été refusée par `DCE_ANALYSIS_CONTEXT_PROJECTION_REQUIRED`. Un seul des391 extraits bornés présentait des espaces de bord : la validation de commande les retirait, alors que les offsets et la projection attendue les conservaient. Régression synthétique observée rouge (1 échec,4 réussites), puis correction minimale : retrait des espaces avec déplacement des bornes **en octets**, uniquement pour ces nouveaux extraits bornés. Le contrôle serveur n'a pas été relâché. Les sources réelles et leurs extraits restent privés, hors Git.

## Vérifications exécutées

| Périmètre | Résultat | Portée et limite |
|---|---|---|
| Backend intégré ciblé avant le dernier correctif |556 réussites,1 avertissement| DCE, préparation, contributions, cadres, refus API, schéma ; pas toute la suite backend |
| Frontend complet |929 réussites,4 ignorés|107 fichiers ; aucun succès revendiqué pour les4 ignorés |
| Cadres et migration |22 réussites| Chaînes synthétiques DOCX/XLSX, annexes, ZIP exact et conducteur ; ne qualifie pas le CRT réel |
| Parser XLSX |12 réussites| Refus de contenu actif/ambigu, préservation des cellules et parties non choisies |
| Dernier correctif, domaine |50 réussites| Citations bornées, normalisation et règles historiques |
| Dernier correctif, PostgreSQL jetable |33 réussites puis2 cas v12 réussis| Analyse/matérialisation ; extrait long enregistré, promotion forgée refusée, rejeu sans doublon |
| Propagation du contexte dans la rédaction |12 réussites| Le besoin de relecture ne disparaît pas du texte exact |
| Qualité |Types, ESLint, Ruff, build et diff-check réussis| Contrôles ciblés du changement ; pas de nouvelle campagne globale après le correctif borné |
| Sécurité |Semgrep1.185,99 règles,37 fichiers de production,0 finding| Résultats locaux, métriques désactivées ; ce n'est pas une certification |

Les logs détaillés restent locaux sous `/tmp/r1-*` et sont fragiles. Les preuves réelles restent sous `.local-proofs/dce-reels/filieris-lot06/livrables/`. Le dump avant migration a été créé en0600 et son catalogue relu ; une restauration complète n'a pas été exercée.

## Frontière utilisateur restante

La recette réelle a été migrée en152 puis redémarrée avec le correctif. Lecture persistée :33 documents, ancien run11 `FAILED_SAFE` conservé, nouveau run12 `COMPLETED`,391 observations (389 `UNSPECIFIED`,2 `REQUIRED_SIGNAL` lexicaux). La matérialisation a été enregistrée. Dans Chrome DevTools :391 à confirmer,0 confirmés,33 pièces connues,26 extractions et7 pièces sans extraction prouvée ; projection utilisateur `REVIEW_REQUIRED`, avertissement de contexte et couverture partielle visibles. Six assertions DOM ont été enregistrées. Une première assertion de recette attendait à tort le statut technique COMPLETED dans l'interface ; elle a été corrigée pour vérifier REVIEW_REQUIRED, sans changement du produit. La reprise technique a employé les services système audités via CLI : elle ne démontre pas une relance utilisateur autonome sans console.

La voie XLSX formelle conserve ses prérequis : réponse source exacte admissible et relue. Le dossier réel comporte encore sept pièces sans extraction native prouvée et des faits entreprise non fournis. La proposition CRT locale ne doit donc pas être présentée comme revue, transmise ou libérable dans l'application. Le pont de relecture de rédaction non libérable, annoncé pour ce cas partiel, **reste à implémenter et à qualifier** ; les tests de la voie formelle ne le prouvent pas. Aucun acte humain réel n'a été exécuté à sa place.

Méthode effectivement appliquée : Superpowers cadrage, plan, diagnostic, TDD et vérification ; ECC sécurité et verification-loop ; Graphify puis navigation ciblée/Serena ; OpenDesign Local et Impeccable sur les composants existants ; skills PDF/XLSX pour les artefacts locaux. Chrome DevTools sert à la preuve navigateur, aucun Playwright MCP n'étant disponible. Jev, Manus et de nouveaux agents d'implémentation n'apportaient pas de preuve nécessaire à cette correction bornée.

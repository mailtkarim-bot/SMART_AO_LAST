# R1 — relecture de rédaction du CRT Excel non libérable

Preuve du26 novembre2026. Le plan global conserve seul le statut et le curseur. La demande Owner porte sur le CRT réel avec les sept pièces non lues visibles, sans rendre le dossier admissible au dépôt.

## Périmètre et décision technique

La voie formelle XLSX exige une réponse Markdown exacte admissible et déjà relue. Elle ne doit pas être assouplie pour traiter un DCE partiel. Le nouveau registre `working_buyer_response_revisions`, distinct des réponses C10 et des documents générés admissibles, permet de sauvegarder une rédaction et de la présenter au Patron sans document qualifié fictif, sans READY et sans accord transféré.

Les insertions sont limitées aux commandes et au handler de préparation, à l’adaptateur de sources, au modèle et à la migration153, aux routes de préparation et aux composants existants du wizard et de la revue. Aucune dépendance ajoutée ; aucun changement P0–P7, candidat ou moteur juridique.

## Contrat utilisateur implémenté

1. Le rédacteur relit l’inventaire DCE exact, dont les états de lecture et les raisons de refus. Il choisit explicitement le cadre et ses cellules vides, écrit sa proposition, ses manques et son repère déclaré, puis sélectionne la pièce source avec son empreinte.
2. Le serveur vérifie l’Affaire/version DCE applicable, les métadonnées, le cadre, les cellules et les octets des références déclarées. Les pages/repères restent **déclarés**, pas qualifiés automatiquement. La lecture d’un original pour son SHA ne signifie pas que son contenu est compris ou son extraction complète. Limite de relecture :20Mo par référence ; les limites du parser XLSX existant restent inchangées.
3. Chaque version conserve ses octets, son contexte canonique SHA, ses champs et son auteur. Le classeur inclut les manques et la mention non libérable. Le texte saisi conserve ses espaces ; seules les notes vides sont refusées. Les cellules non choisies et les parties du modèle restent préservées.
4. La demande cible la version et l’empreinte exactes. Le Patron peut enregistrer des observations de rédaction : `DRAFT → REVIEW_REQUESTED → REVIEWED_WITH_NOTES`. Aucun état ACCEPTED et aucun effet de porte. La nouvelle version repart à DRAFT, sans note ni accord hérités ; les révisions d’événements progressent sur toute l’histoire.
5. Un changement de contexte invalide les nouveaux actes sur la cible. L’ancien fichier et son histoire restent lisibles comme historiques ; la demande ou la relecture exige des sources courantes relues. Le registre n’est pas une source reconnue par la revue formelle C10 ou par P5.
6. L’interface conserve une intention inconnue en mémoire sous tenant/acteur/rôle, Affaire et package, réessaie la même commande, puis vérifie cible, provenance et champs avant de libérer l’intention. Un refus de validation avant commande est distinct d’une réponse perdue ; sa clôture explicite exige une lecture serveur. Le téléchargement vérifie le SHA du fichier.

Les droits de rédaction ne donnent pas implicitement la lecture DCE : `CASE_DCE_READ` est exigé dans la classification native `INTERNAL_OPERATIONAL`, comme la route de lecture existante. Les nouvelles écritures exigent la MFA récente. Le Collaborateur rédige et demande ; le Patron seul enregistre les observations. Aucun accès financier n’est accordé par ce registre.

## Vérifications exécutées

| Vérification | Résultat et portée |
|---|---|
| Backend intégré PostgreSQL |48 réussites,1 avertissement de dépréciation : registre, préparation/revue, cadres DOCX/XLSX, prix, bibliothèque ; pas toute la suite backend |
| Dernier alignement des droits |3 rouges avec le périmètre natif INTERNAL_OPERATIONAL, puis3 verts ; aucune extension des droits ou du formulaire d’affectation |
| Architecture et contrats purs |90 réussites ; séparation du handler transactionnel et de l’adaptateur de sources, exactitude du texte, octets altérés refusés et enregistrement des routes |
| Frontend complet |935 réussites,4 ignorés,108 fichiers ; les ignorés ne sont pas qualifiés |
| API/UI ciblés |73 réussites au dernier raccordement, après60 sur API et formulaires : reprise après réponse perdue, changement d’Owner, sources obsolètes, rôle Patron, refus de validation et résultat incompatible |
| Historique et migration |UPDATE/DELETE refusés ; downgrade153→152 refusé si histoire présente, données et tête conservées ; une nouvelle version reste DRAFT |
| Qualité |Ruff, types, ESLint, build et diff-check verts ; avertissement de taille de bundle existant conservé |
| Sécurité |Semgrep1.185,99 règles,17 fichiers de production,0 finding ; contrôle supplémentaire du seul alignement de droits. Résultats locaux, métriques désactivées ; scan final après ajustements |
| Revue indépendante |Lecture seule, aucun finding restant confirmé ; elle ne remplace pas les tests ou les actes Owner |
| Design |OpenDesign Local : catalogue et contexte CYTD existant consultés ; composants existants réutilisés. Impeccable detect : aucun finding mécanique |

Les rouges de développement ont précédé les corrections : absence du registre, perte des espaces, lecture d’un résultat de cible différente, absence du contrôle de lecture DCE et de MFA, révisions d’événements répétées. Deux violations d’architecture ont été corrigées par séparation des responsabilités, sans ajouter d’exception aux tests. Un premier runner UI a lancé trop largement la suite et a été arrêté ; une autre tentative a rencontré un timeout de worker. Ces incidents d’outillage ne sont pas des échecs produit ; les exécutions ciblée puis complète ci-dessus ont été relancées correctement avec un seul worker.

## Recette réelle et limite de preuve

Migration153 appliquée à la recette locale après un dump privé en0600 dont le catalogue a été relu. Restauration complète non exercée. Les originaux et propositions réels restent sous `.local-proofs/dce-reels/filieris-lot06/`, hors Git et hors contexte de build. Les empreintes des dix fichiers backend/migration de l’image ont été comparées au code avant migration ; le correctif final de classification est reconstruit, ses dix empreintes sont à nouveau concordantes et le backend corrigé est actif. Le point d’entrée est également testé avec une préparation BLOCKED et zéro document/brouillon formel : il précède la transmission, sans en reprendre les prérequis.

**La création de l’affectation technique du préparateur à l’Affaire réelle a été refusée par le contrôle automatique d’approbation avant exécution.** Motif : elle modifie durablement les droits d’un membre et nécessitait une autorisation explicite. Le formulaire natif est préparé avec sept droits uniquement (DCE, tâches en lecture/préparation, préparation, rédaction, demande de revue, accusé de réception), classification INTERNAL_OPERATIONAL. Une question d’autorisation explicite est en attente ; aucune affectation ni décision de relecture réelle n’est déclarée créée par cet essai.

La création, le téléchargement exact et la demande de relecture du CRT réel restent donc **à prouver après cette autorisation**, pas à déduire des fixtures. Les sept pièces non lues et les faits entreprise non fournis restent UNKNOWN. La mise en page Excel native, la conformité, les signatures, le dépôt externe, la restauration complète et toute qualification de production ne sont pas prouvés.

Méthode : Superpowers cadrage borné, plan, TDD et revue ; ECC sécurité et vérification. Graphify et Serena pour l’orientation, Context7 pour le contrat de validation FastAPI ; Chrome DevTools pour les formulaires locaux (aucun Playwright MCP disponible). Jev/Manus et de nouveaux agents d’implémentation n’étaient pas nécessaires ; une seule revue indépendante en lecture seule a été utilisée.


## Suite réelle du27/11 — ne pas reprendre l’ancien blocage d’accès

L’Owner a explicitement autorisé les sept droits locaux, appliqués et relus sans extension. Le CRT réel est désormais sauvegardé, téléchargé et en relecture de rédaction demandée, retrouvé côté Patron. Les deux défauts révélés par la recette réelle et leurs corrections sont documentés dans [la preuve du27/11](R1_CRT_REEL_RELECTURE_NATIVE_2026-11-27.md). Le refus d’accès et l’absence de preuve réelle décrits ci-dessus restent l’état historique du26/11, sans nouvelle autorisation à redemander. Aucune décision humaine sur la réponse n’est déduite de l’autorisation d’accès.

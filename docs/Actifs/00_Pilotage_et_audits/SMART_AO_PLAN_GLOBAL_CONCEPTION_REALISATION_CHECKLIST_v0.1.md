# SMART AO — Plan de codage et de livraison

**Révisé le :**16 novembre2026, à la demande Owner : remettre le plan à jour et le suivre jusqu’aux résultats complets.
**Statut global :** R0 clos ; R1 incomplet ; pilote et production non qualifiés.
**Actualisé le :**21 novembre2026 — Prix libéré raccordé au manifeste/P5/ZIP ; sélecteurs préparation/snapshot/prix livrés ; recette positive encore ouverte.
**Jalon actif :** R1 — parcours utilisateur complet local.
**Seul bloc actif :** A — offre jusqu’au pli exact.
**Prochaine étape unique :** R1 — qualifier la réponse acheteur et l’acte humain de libération du prix versionné pour constituer le pli exact, avec sources et manques explicites.

Ce fichier est l’unique statut opérationnel. Basic Memory en est le miroir. Le [relevé R1](../05_Qualification_locale/RECETTE_UTILISATEUR_R1_2026-11-13.md) contient les preuves datées et le [guide](../05_Qualification_locale/GUIDE_R1_PARCOURS_LOCAL.md) les gestes utilisateur. Ils ne constituent pas des files de travail concurrentes. L’[état du plan avant ce recentrage](../../Archive/00_Pilotage/PLAN_GLOBAL_AVANT_RECENTRAGE_R1_2026-11-16.md) est conservé ; ses consignes déjà exécutées ne sont plus à reprendre.

## Vision et sortie du projet

Une PME doit pouvoir ouvrir une Affaire, recevoir son DCE et ses rectificatifs, traiter les risques, décider humainement, chiffrer, construire un pli exact puis retrouver les engagements dans la passation, l’exécution et la clôture. Les sources, droits, inconnus et actes restent visibles tout au long du parcours.

| Jalon | Critère de sortie | Statut |
|---|---|---|
| R0 — socle traçable | Intégration Git vérifiée, CI, version de recette figée | Clos sur `r0-recette-20261112` ; PR1 fusionnée,8 jobs verts,4254 backend et805 frontend/4 ignorés à ce socle historique |
| R1 — usage local complet | Trois rôles, une Affaire de bout en bout, remplacement DCE/prix et reprise, sans API/SQL métier manuels ; limitations exactes acceptées | En cours : bloc A actif, B et C à démontrer |
| R2 — pilote représentatif | Corpus/environnement autorisés, robustesse, sources périmées, gros fichiers, sauvegarde/restauration et budget mesuré | Non commencé |
| R3 — exploitation encadrée | Sécurité, migrations, restauration, supervision, support et décision Owner d’ouverture sur preuves | Non commencé ; aucun déploiement ni GO public |

La date d’usage local complet se fixe à l’issue de R1 ; aucun délai de production n’est déduit des nombres de tests. Les L01–L11 et T01–T03 restent le périmètre fonctionnel des cahiers, pas une boucle de tâches à recommencer.

## Reprise immédiate

Checkout principal, branche `codex/r1-user-acceptance-20261113`. Dernière vérification avant cette révision : propre sur `5e98bbcb6a9100f2634a574d975a9edf90380b00`. Recontrôler Git et le WIP à chaque reprise. Les corrections R1 sont distinctes du socle R0 ; leur présence ne qualifie pas la recette complète.

Conserver l’Affaire et les comptes synthétiques existants. DCE V2 admis et signaux confirmés ; préparation et brouillon de travail v2 retrouvables ; chiffrage privé publié relisible depuis son catalogue. Les versions privées de prix sont maintenant sauvegardables, retrouvables après reload et téléchargeables avec leur SHA exact. Le travail continue sur leur libération commerciale explicite et le raccordement réponse/pli ; ces versions privées ne constituent pas un prix publié ni une pièce admise. La base locale est en150 avec histoire privée non vide : préserver le code correspondant et ne pas forcer un retour de migration. Ne pas recommencer installation, MFA, comptes ou DCE pour une correction locale.

## Séquence de codage active V3.1

Une unité d’acceptation est un bloc complet ci-dessous. Les adaptateurs, formulaires, assertions et migrations sont ses sous-tâches ; ils ne déplacent pas seuls le marqueur actif.

| Bloc R1 | Résultat utilisateur à livrer | Condition de clôture | État |
|---|---|---|---|
| A — offre jusqu’au pli exact | Réponse et prix versionnés, relus humainement, assemblés avec pièces/signatures et manques visibles ; reconstruction après source remplacée | Le Patron retrouve les octets exacts, leurs sources et le manifeste ; revue/P5 portent sur cette version ; remplacement invalide les anciens accords ; un positif synthétique et les refus sont exercés par interface | **ACTIF** |
| B — continuité jusqu’à la clôture | Le Conducteur retrouve la passation exacte ; changements/actions, réception, réserves et paiement restent rattachés et reprenables | Même Affaire et même pli issus de A ; continuité A1/C3 effectivement exercée ; clôture/requalification et histoire sans SQL de fabrication ni exposition financière privée | À suivre après A |
| C — recette intégrée reproductible | Une personne suit le guide depuis un démarrage propre avec les trois rôles et retrouve le résultat après interruptions | Parcours A+B rejoué, remplacement DCE/prix et perte de réponse inclus ; aucune API/SQL métier manuelle ; contrôles d’intégration pertinents et état Git/CI exacts ; liste courte de limites acceptées | À suivre après B |

### A — contrat d’implémentation et liste fermée des restes

| Réf. | Reste à réaliser | Points d’insertion et preuves attendues |
|---|---|---|
| A1 | **Privé réalisé :** enregistrer/retrouver les versions et leurs octets. **Acte commercial implémenté :** décision persistée sur les deux empreintes et le contexte courant. **Raccordé :** sélection explicite et inclusion commerciale vers A3 ; positif navigateur encore ouvert | Réutiliser l’aperçu et les services financiers Patron ; source PUBLISHED/révision/hash relus, stockage privé append-only, liste/relecture par Affaire, formulaire natif sans UUID ; retry, concurrence, reload, tenant/rôle/MFA et sources discordantes |
| A2 | **Raccordé :** retrouver la préparation par Affaire, ouvrir sa revue et sélectionner un snapshot transmis sans UUID. **Ouvert :** réponse admissible avec sources et actes exacts | Modules natifs Préparation/Submission, writer et revues existants ; ne pas abaisser l’admission formelle du plan UNKNOWN ; montrer chaque manque et chaque acte nécessaire ; compléter les raccordements UI réellement absents |
| A3 | **Implémenté et testé :** prix commercial sélectionné, manifeste, P5 exact, ZIP et refus/reconstruction après sources remplacées. **Ouvert :** positif natif de la même Affaire | Manifeste et lecteurs de source partagés, vérification des octets, revue Patron et P5 exacts, nouveau paquet/version ; aucune reprise d’accord antérieur, aucun coût/marge/cash interne transmis |

**Point courant A1 (21/11).** Enregistrement/relecture/catalogue/fichier exact privés et histoire versionnée réalisés ; preuve native v1→reload→v2 avec v1 inchangée. Retry/OCC/révocation/isolation et migration149 qualifiés ; source publiée immuable conservée. Le prix reste FINANCIAL_PRIVATE, HT/prix unitaire UNKNOWN si absents, sans acte commercial ni effet P5. [Preuves et limites](../05_Qualification_locale/RECETTE_UTILISATEUR_R1_2026-11-13.md). A1 n’est pas assimilé à la clôture de A.

**Acte commercial exact implémenté (21/11).** La revue relit la dernière version et le dernier publié dans un même snapshot ; l’acte exige confirmation explicite, motif, SHA privé, SHA commercial et révision de l’Affaire. Stockage append-only, reprise idempotente et contrôle des droits avant restitution d’un reçu. Remplacement du publié ou de version, contexte modifié et prix incomplet sont refusés.73 tests backend ciblés,907 frontend/4 ignorés, types/lint et Semgrep ciblé verts. Ce reçu ne constitue pas une admission au pli ni P5. Le refus natif sur la version synthétique incomplète est observé ; le parcours navigateur positif et A3 restent à qualifier.

**Raccordements A2/A3 (21/11).** Le Patron retrouve les préparations de l’Affaire avec DCE courant/historique et révision ; ce choix est réutilisable en Revue et dans Dépôt. Le snapshot transmis et l’acte de prix sont choisis séparément. Tout changement de préparation, y compris A→B→A, efface les deux choix. Le manifeste fige seulement les octets commerciaux ; P5 exige son SHA exact et l’export recontrôle document/publié/DCE/périmètre/révision. Les anciens accords ne sont pas transférés au paquet reconstruit.152 backend ciblés et913 frontend/4 ignorés ; détails et limites dans le relevé unique.

**Frontière native observée.** La préparation V2 est retrouvée sans UUID, révision5. Le brouillon de travail reste non admissible ; aucun snapshot n’a été transmis et aucun acte commercial n’existe dans cette base. HT/prix unitaire sont UNKNOWN. Après expiration de MFA, le catalogue refuse la lecture ; après renouvellement, ses lectures, celles des snapshots et des prix réussissent et montrent les manques. Ce n’est pas un pli complet ni une validation humaine.

**Prochain travail dans A :** poursuivre la réponse sourcée depuis les exigences exactes et les justificatifs disponibles, sans affecter la note de méthode aux28 autres exigences. Les données HT/prix unitaire fictives doivent être déclarées, puis la revue et la libération portent sur les octets exacts. Compléter/transmettre un snapshot revu et exercer le pli natif ; ne pas recommencer les catalogues ou la sauvegarde privée. A, R1, B et C ne sont pas clos par les seules preuves automatisées.

**Choix d’implémentation réversible :** préparer le parcours depuis les ventes explicitement cochées du publié. Une préférence technique n’est pas une décision Owner de libération financière. La désignation acheteur, le lot, HT et le prix unitaire doivent être relus ; les absences restent UNKNOWN. La publication commerciale est un acte humain séparé sur des octets/hash exacts. Présenter cet objet concret pour décision si son périmètre reste ouvert ; ne pas répéter une question abstraite comme préalable à tout travail privé autorisé.

### B — restes à vérifier dans la même recette

Passation issue du pli A exact → reçu Conducteur → changements/actions → réception/réserves/paiement → remplacement de source et requalification humaine. Les fonctions présentes et leurs recettes anciennes sont des points de départ, pas des preuves de cette continuité. Corriger les raccordements ou refus réellement observés ensemble. A1/C3 doit être prouvé sur une source courante du parcours, sans insertion SQL ni héritage d’un accord. Les montants et flux FINANCIAL_PRIVATE ne sont pas transmis au Conducteur.

### C — preuve finale et décision sur R1

L’ingénieur peut utiliser le lanceur et une base de tests jetable explicite pour préparer l’environnement. Tous les gestes métier de la recette se font dans l’interface et le gestionnaire de fichiers. Regrouper les défauts d’une même traversée, les corriger puis rejouer le parcours affecté une fois. Exécuter la passe d’intégration au bon moment, après le code pertinent ; publier une branche ou intégrer main seulement en distinguant ces opérations et leurs preuves. R1 ne se ferme qu’après le résultat complet, avec limites identifiées et acceptées ; R2 ne démarre pas sur un aperçu, un nombre de tests ou une hypothèse de conformité.

## Acquis réutilisables et blocages exacts

| Catégorie | État vérifié / traitement |
|---|---|
| Acquis de recette | Lanceur local, comptes/MFA, invitations/affectations, réception DCE et rectificatif, préparation/tâches, catalogue du chiffrage et publié, sélection explicite des preuves, brouillon de travail restauré, aperçu privé de prix et reprise sans doublon ; voir le relevé R1 pour les limites de chaque preuve |
| Manques à coder | A1–A3, puis les raccordements de B constatés dans le même parcours ; enfin la recette et l’intégration C. Un aperçu de prix non sauvegardé ne remplit pas A1 |
| Données et actes manquants | Plan de réponse actuel :29 exigences,1 proposition liée,28 liens entreprise absents. Les manques restent visibles ; la note de méthode n’est pas une preuve générique. L’acceptation Owner de cette note précise ne vaut pas pour d’autres pièces. Demander uniquement l’acte ou la donnée réellement nécessaire, avec objet/source exacts préparés |
| Reports Owner / hors autorisation locale | Corpus réel, live, VPS, dépôt externe, P3 réel, activation de candidat et GO public. Ces reports restent distincts des défauts logiciels à coder |

## Règles de progression et économie de vérification

- Un seul bloc actif. Finir son contrat ou nommer un blocage réel, son objet exact, son responsable et le travail indépendant encore possible.
- Ne pas clore une tâche utilisateur après un adaptateur, un aperçu ou une variante de test. Ne pas inventer de nouveau chantier documentaire pour chaque constat.
- Les décisions techniques réversibles se prennent dans le périmètre autorisé. Les validations humaines et libérations de données restent explicites, sans transfert d’accord ni conformité présumée.
- Tests ciblés après changement ; suite plus large après correction, échec ou intégration. Pas de répétition d’une suite inchangée pour produire un nouveau compteur. Revue, types/lint/build, sécurité et migrations selon le périmètre ; toute preuve non exécutée reste signalée.
- Après une vraie livraison : cocher son résultat ici, inscrire commit/preuve/limites ci-dessous et synchroniser le miroir. La réponse utilisateur nomme le résultat obtenu, le reste exact et copie la prochaine étape active.

## Journal de preuves et liens d’autorité

| Date / référence | Preuve et portée |
|---|---|
|12/11 — R0 | PR1, tag `r0-recette-20261112`, CI43328769583 : [preuves historiques](../../Archive/00_Pilotage/PLAN_GLOBAL_AVANT_RECENTRAGE_R1_2026-11-16.md) ; ne qualifient pas le WIP R1 |
|13–16/11 — R1 | [Relevé unique](../05_Qualification_locale/RECETTE_UTILISATEUR_R1_2026-11-13.md), [guide utilisateur](../05_Qualification_locale/GUIDE_R1_PARCOURS_LOCAL.md) ; dernier code contrôlé `5e98bbc`, checkout propre avant recentrage |
|16/11 — recentrage Owner | Commit c0f47a5 : trois blocs A/B/C, liste finie A1–A3 et critères de sortie ; aucun acquis reclassé en parcours complet |
|21/11 — sources et pli | Sélecteurs natifs préparation/snapshot/prix, octets commerciaux dans manifeste/ZIP et vérifications P5/export ;152 backend ciblés,913 frontend/4 ignorés. Natif : sources manquantes visibles, MFA expirée refusée puis reprise. Positif natif et clôture A/R1 non démontrés |
|21/11 — acte exact | Migration150, décision Patron liée aux octets et au contexte, refus et retry ;73 backend ciblés et907 frontend/4 ignorés. A2/A3 ouverts ; aucun acte P5 ni effet externe |
|21/11 — A1 privé | Sauvegarde/relecture/histoire/fichier, reprise native et protections qualifiées ;78 backend,904 frontend/4 ignorés, types/lint/build. Voir le relevé unique ; aucune clôture A/R1 ni publication commerciale |

Autorités de périmètre et invariants : [Owner Freeze v3.1](../01_Cahiers_des_charges/SMART_AO_Cahier_Directeur_Produit_Metier_OWNER_FREEZE_v3.1.md), [Métier Master v3.1](../01_Cahiers_des_charges/SMART_AO_CAHIER_DIRECTEUR_METIER_MASTER_v3.1.md), [Technique v3.1](../01_Cahiers_des_charges/SMART_AO_CAHIER_TECHNIQUE_EXECUTION_v3.1.md), [index actif](../00_INDEX_DOCUMENTATION_ACTIVE.md). Les anciennes recettes L01–L11/T01–T03 sont historiques ; le plan conserve seul le statut.

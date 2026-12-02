# R1-05 — continuité du pli natif vers les opérations

## Contrat et analyse initiale
AS-IS : le pli exact contient le XLSX natif libéré ; la passation vérifie l'autorisation P5, le manifeste et les octets techniques. Sa projection fermée exclut le prix et les identifiants financiers. La revalidation courante ne relit pas la pièce de prix libérée. Changements et clôture utilisent déjà cette revalidation via `operational_change_sources.context_state`.

Risque : après nouvelle version native, ancien prix périmé mais passation encore présentée comme courante ; nouveaux actes fondés sur une offre qui n'est plus exportable. Le contrôle ne doit révéler aucun motif financier détaillé au Conducteur.

Points d'insertion : `case_handover_handler.py` et `infrastructure/operational_handover.py`, avec le résolveur existant `submission/infrastructure/buyer_price.py`. Aucun schéma, droit, porte ou interface nouvelle. Les plis historiques sans prix libéré gardent leur comportement.

Plan minimal (Superpowers brainstorming/writing-plans/TDD et ECC product-capability/verification-loop) :
- [x] Reproduire le remplacement d'une DPGF et le maintien indu de l'ancienne passation.
- [x] Revalider la pièce exacte avant nouvelle passation ; motif fermé en lecture courante, sans détail privé.
- [x] Prouver ancien pli refusé, nouveau P5 et nouvelle passation distincte, aucun reçu hérité, propagation aux changements/clôture.
- [x] Vérifier les suites de continuité, permissions, inconnus, lint/types/architecture et Semgrep ; mettre à jour le plan et son miroir sur le résultat réellement prouvé.

Tests : scénario natif PostgreSQL jetable (55449), continuité HTTP existante même Affaire et deux versions, refus et confidentialité. Aucun prix/attribution/acte réel du pilote ; les actes sont des fixtures de test. La recette réelle demeure distincte.

## Correction et preuve de régression
La régression rouge vérifiée porte sur le motif manquant après remplacement : `OFFER_PACKAGE_REVIEW_REQUIRED` absent de la passation. Un premier lancement sans réseau n'a pas accédé à PostgreSQL ; un premier scénario contenait un lot de fixture absent. Ces erreurs de préparation ne sont pas la preuve rouge. `red-corrected.log` contient l'échec métier retenu ; `green.log` la première réussite de la correction.

Le handler de création relit la pièce libérée exacte par le résolveur du pli. Un échec métier devient `HANDOVER_OFFER_PACKAGE_REVIEW_REQUIRED`, sans détail privé. La projection courante ajoute seulement `OFFER_PACKAGE_REVIEW_REQUIRED` : son empreinte change, donc les réceptions de dossier et les contextes d'exécution antérieurs ne sont plus courants. Le même état est utilisé par les changements et le dossier de clôture. Les données historiques ne sont pas réécrites, les vues restent fermées et aucun accord n'est copié.

Le scénario natif vérifie aussi : nouveau pli avec P5 distinct, nouvelle passation sans reçu hérité, ancien pli refusé, contexte d'action à revoir et absence d'identifiant financier dans la projection. La recette intégrée réutilise les handlers HTTP existants de passation, changements/actions et clôture ; seule la préparation des prix de fixture utilise le service natif et un stockage de test. Elle ne constitue pas une preuve navigateur du parcours complet.

Deux assertions de fixtures ont été adaptées au manifeste : présence explicite du fichier `RELEASED_BUYER_PRICE` et exclusion des données financières privées plutôt que de tous les montants commerciaux libérés. Les contrôles de SHA des fichiers ZIP, de cash privé, des rôles, du rejeu et des actes distincts restent en place. Les premières recettes arrêtées sur ces assertions ne sont pas retenues comme réussies.

## Contrôles et limites
Contrôles déjà exécutés :37 tests applicatifs/HTTP,35 tests frontend ciblés,86 architecture, Ruff et mypy des deux fichiers de production. Le premier lot applicatif sous sandbox a été interrompu à31tests sans bilan ; seule la relance locale autorisée avec37réussites est retenue. Aucun changement UI : OpenDesign/Impeccable non requis pour cette correction serveur. Graphify et Serena activés pour l'exploration ; Context7 non nécessaire pour une nouvelle bibliothèque ; Jev/Manus non utilisés, investigation bornée et vérifiée directement.

Limites : aucune offre ou attribution réelle, aucune transmission au conducteur réel, aucun règlement ou effet juridique acquis, aucun déploiement externe. Les montants restent déclarés ; les manques restent visibles. Les suites complètes du dépôt et la qualification navigateur complète ne sont pas revendiquées sur ce diff.

Bilan final :33 tests de persistance/passation/clôture réussis, puis recette native complète1/1 réussie en107,65s après adaptation des fixtures ;37applicatifs/API,35frontend ciblés et86architecture. Ruff/mypy2sources verts ; Semgrep1.185.0,2fichiers de production,0finding/0erreur, métriques désactivées. Aucun nouveau schéma ou composant UI ; build frontend inchangé, non relancé. Revue ciblée de correction, lisibilité, architecture, sécurité et coût : réutilisation du résolveur exact, contrôles tenant/Affaire existants et motif fermé ; aucun nouveau port ou dépendance. Le coût de relecture native reste borné par les limites XLSX existantes.

Curseur logiciel R1-05 → R1-06. La chaîne services/HTTP prouve la continuité ; elle ne remplace pas la recette navigateur/installation/restauration des trois rôles, attendue en R1-06. R1 et le dossier réel ne sont pas clos.

## Installation locale
Image backend `284e930b4ede` construite puis backend et workers recréés sans suppression de volumes ni migration. Backend/frontend/PostgreSQL/ClamAV sains, workers démarrés. Les SHA des deux modules installés concordent avec les sources qualifiées. Schéma inchangé154 ; lecture réelle des registres :0artefact natif,0libération native,0passation et0pli. Preuves privées `runtime-code-proof.json`, `services.json`, `real-register-counts.txt`, `image.log` et `up.log` sous `.local-proofs/recette-r1/r105-native-20261202/`. Aucun déploiement externe ni acceptation réelle.

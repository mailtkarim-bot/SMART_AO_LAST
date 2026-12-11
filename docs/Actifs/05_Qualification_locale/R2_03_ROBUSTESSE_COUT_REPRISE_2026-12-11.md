# R2-03 — robustesse, coût et reprise du pilote local

Le plan global porte seul le statut. Ce relevé distingue le pilote de lecture existant, ses limites d’exploitation, les contrôles CI et une ouverture de production. Aucun GO public, dépôt externe, accord Patron ou prix réel n’est déduit de ces contrôles.

## Faits obtenus

Le parcours réel FILIERIS lot6 reste celui de R2-02 :33pièces,8lectures à qualifier,391exigences à confirmer, CRTv2 historique et aucun chiffrage réel. Les manques ne sont pas remplacés par des fixtures. L’autorisation explicite de MFA éphémère pour l’origine reste une autorisation d’accès technique seulement.

La sauvegarde native `scripts/local_recovery.py` a été exercée et réellement restaurée sur un PostgreSQL isolé sans réseau, sans restauration en place. Première passe :186tables/5 741lignes,58fichiers restaurés,52objets propres référencés comparés par empreinte ; restauration25,389s. Ce nombre d’objets couvre l’instance et ne désigne pas52nouvelles pièces du lot6. Le gel suivant sur l’image66f5dbe8 a restauré186tables/5 761lignes,58fichiers/52objets propres ; sauvegarde14,992s, restauration6,239s, base compressée1 965 453octets et quarantaine41 700 625octets. Il précède le dernier correctif de provenance ; ne pas le présenter comme installation de l’image candidate6cecb175. Les manifestes et profils restent privés, jamais dans Git.

Les deux workers de l’origine ont été recréés avec les accès renouvelés. Avant démarrage :0admission en attente,0objet DCE/C5 à expirer et0message de rétention à traiter. Aucun traitement historique n’a été forcé. L’inbox du DCE réel conserve son échec terminal antérieur,3tentatives et code DCE_PROCESSING_FAILED ; sa cause détaillée n’est pas reconstituée par supposition. Il n’est pas changé en SUCCEEDED. Les tests de worker couvrent séparément les reprises et refus sur PostgreSQL jetable dans la CI.

## Défauts constatés et corrections

### Contrôles CI

La CI manuelle du commit5783871, run264, a réellement échoué :26erreurs mypy dans15fichiers ; audit des dépendances frontend ; scan d’image. Les partitions backend bloquées par quality étaient SKIPPED, pas réussies.

Le commit80bb0f2 rend explicites les types de collections et les types JSON produits en interne, distingue une variable de commande d’un dictionnaire sérialisé et type les doubles de test. Aucune validation runtime, provenance, permission, signature ou porte supprimée ; pas de type-ignore global. Mypy1332fichiers, Ruff et format globaux sont verts.34tests ciblés sont verts ; ne pas additionner les passes de tests qui se recouvrent.

Verrous actualisés sans nouvelle dépendance directe : filelock4.5.0, soupsieve4.1.4, cross-spawn7.1.2, surcharges minimatch11.0.10. La résolution a aussi actualisé le pair de tests @testing-library/dom10.4.2 ; package.json est inchangé. Audit frontend final :0vulnérabilité de tout niveau. Les [avis cross-spawn](https://github.com/advisories/GHSA-w3gc-668g-rf8f), [minimatch](https://github.com/advisories/GHSA-3924-r96c-gp9w), [Soup Sieve](https://github.com/advisories/GHSA-mmhr-3c5m-f64f) et [filelock](https://github.com/advisories/GHSA-fmp2-7mgr-gp5h) ont été consultés ; aucun seuil d’audit assoupli. Les contraintes directes Python sont inchangées ; seuls les deux packages Python ciblés ont changé de version.

Le scan suivant a isolé les deux occurrences de CVE-2023-49092 dans les outils de build uv/uvx de l’image, et non dans une logique métier. Le commita9f07d8 les retire du Python global après installation des dépendances. Les services continuent d’utiliser le venv. Rouge observé sur l’absence attendue des outils, puis exercice jetable et vraie reconstruction verts. Image finale : UID10001, uv/uvx et pip absents, uvicorn/alembic présents. Une première simulation avait utilisé l’utilisateur runtime au lieu du root de construction ; son refus de permission n’était pas un défaut produit.

49tests de contrat Docker/ops sont verts après adaptation du harnais à plusieurs instructions RUN et remise à jour de la référence locale de schéma dans le runbook préparatoire. La régression de routage santé est incluse dans cette passe. La revue indépendante, initialement indisponible pour quota, a ensuite examiné les diffs et n’a identifié aucun défaut important ; revue statique, pas une substitution aux exécutions.

### Sonde de liveness

L’exercice d’arrêt a reproduit un faux positif : le frontend envoyait `/healthz/live` au fallback SPA et répondait HTML200 lorsque le backend était arrêté. Le correctif9b21162 ajoute la route exacte vers le backend, comme readiness. Rouge du contrat observé,49tests verts, nginx-t et installation locale vérifiés. Aucun composant HTML/JSX/CSS n’est modifié.

Le frontend garde sa propre sonde `/healthz`. Après correction : cette sonde reste200 ; `/healthz/live` rend le JSON du backend et ne sert plus la SPA ; `/healthz/ready` reste503 tant que ClamAV est arrêté. Les premières attentes de reprise fondées sur le faux200 ne sont pas présentées comme réussies. Un timeout pendant l’arrêt reste un résultat inconnu, jamais une donnée courante validée.

## Mesures locales bornées

Ces mesures concernent cette machine et ce dossier. Elles ne sont ni un SLA, ni un test de charge industrielle, ni une promesse pour un autre corpus.

| Lecture HTTP protégée | Échantillons séquentiels | Médiane | Maximum séquentiel | Maximum à3requêtes concurrentes | Taille de réponse |
|---|---:|---:|---:|---:|---:|
| Lecture DCE |4|133,401ms|135,334ms|347,088ms|515 057octets|
| Brouillons CRT |4|81,393ms|93,840ms|252,743ms|194 494octets|
| Inspection cadre DPGF |4|131,847ms|132,383ms|824,807ms|634 880octets|

Concurrence mesurée :3requêtes, une seule session Patron. Ce n’est pas une preuve de trois utilisateurs simultanés. Les corps canoniques sont identiques aux lectures de référence, y compris après redémarrage. Refus réels :401sans session,404Affaire inconnue ; la preuve tenant étranger relève des tests isolés existants, pas d’un faux tenant créé sur le pilote. Timeout contrôlé observé. Aucun POST métier dans l’exercice ; login, MFA et logout techniques seulement.

Après arrêt et redémarrage du seul backend :7,446s observées entre la fin de la commande de démarrage et les trois lectures vérifiées. Le temps d’arrêt volontaire et l’attente du refus réseau ne sont pas inclus. Les3résultats sont strictement identiques ; aucun accord ou source n’a été reconstitué par supposition.

Lecture déterministe des deux cadres, séparée du HTTP : premier parse CRT23,447ms/16fragments, DPGF168,018ms/300fragments ;10lectures chaudes et4lectures à2threads avec projections identiques. Pic du processus118,23MiB ; durée de mesure1,464s après imports, processus complet9,045s. Cette mesure a été faite sur l’image54ee9c22, dont le lecteur v5 est inchangé dans l’image finale. Elle ne mesure ni rendu navigateur, ni OCR, ni modèle IA ou ClamAV.

Coût produit observé dans ces exercices : aucun appel externe applicatif payant, aucun candidat IA activé. Des téléchargements de dépendances et la CI GitHub ont été utilisés. Aucun coût monétaire, nombre de crédits Codex consommés ou solde hebdomadaire n’est disponible ici : ces valeurs restent UNKNOWN. Les durées, tailles et limites mesurées ne sont pas converties en montant inventé.

## Limites et reports à garder visibles

- Scanner : non démarré. La mémoire disponible a fluctué fortement, avec swap saturé lors du cadrage ; les applications personnelles n’ont pas été fermées. La [documentation ClamAV Docker](https://docs.clamav.net/manual/Installing/Docker.html) recommande3GiB minimum et décrit le pic de rechargement des signatures. Nous n’avons pas qualifié un fonctionnement sûr de cet ensemble sur la charge courante. Aucune nouvelle admission n’est qualifiée, aucun antivirus contourné, readiness503 conservée.
- Traitement automatique du DCE : l’échec terminal historique reste en place. Cause technique détaillée UNKNOWN ; ne pas l’imputer automatiquement à une pièce ou à une personne. Les lectures partielles fonctionnent et restent identifiées. Diagnostic/reprise opérationnelle de ce cas à instruire avant de promettre une chaîne autonome continue.
- Données et actes du dossier :8sources à qualifier,391exigences à confirmer, identité/pièces/moyens entreprise et prix réels manquants. Nouvelle rédaction et revues propres aux versions après remplacement des sources ; aucune approbation v2 transférée.
- Reports produit PF31-09 inchangés : juridique/calendrier validé, DGD/règlement structuré, trésorerie portefeuille, assurances/HSE automatiques, MIRP avancé, extension corpus/métiers ; pas de réintégration implicite dans R2.
- Tests de longue durée, panne machine physique, RPO/RTO d’exploitation, haute charge et toutes les topologies ne sont pas déduits de ces essais. La restauration exacte porte sur les instantanés fermés ; la perte potentielle depuis une sauvegarde future n’est pas nulle par garantie.
- Branche de recette publiée et installation locale sont distinctes de main, d’un VPS et d’une acceptation formelle Owner. Aucun main fusionné ou environnement externe déployé dans cette tranche.

## Traçabilité de vérification

Semgrep1.185.0 :6sources Python modifiées,79règles security-audit applicables,0finding/0erreur, métriques désactivées ; le retrait des outils est également contrôlé par l’assertion du vrai build et le scan d’image CI. Une copie de logs CI via shell a été refusée car le texte contenait des commandes de build ; l’outil de fichiers a enregistré ces données sans les exécuter. Les erreurs de préparation du harnais et de téléchargement restent séparées des échecs produit.

La CI266 sur a9f07d8 a terminé avec19échecs : neuf échecs DOCX liés à la provenance v5, quatre au harnais de nom de base de bootstrap, trois à un ancien point d’injection de confidentialité, un à une version d’analyse attendue périmée, un à une tête Alembic attendue périmée et un à l’ancien format du curseur. Les contrôles ne sont pas supprimés pour obtenir un vert.

Le défaut de provenance a été corrigé : le lecteur n’acceptait les cellules DOCX que pour le parseur déterministev4, alors que v5 ne change que XLSX. Le commit063fa9a ajoute explicitementv5 aux côtés dev4 ; v3, v6 et parseurs étrangers restent refusés. Tenant, statut COMPLETED, hashes et contexte intercellules inconnu restent contrôlés. Rouge ciblé observé, puis33tests cellules/DOCX et13tests PostgreSQL DOCX/bootstrap verts. Quatre autres cas migration/confidentialité ont passé sur PostgreSQL jetable. Le harnais bootstrap n’accepte que l’URL exacte du moteur explicitement jetable ; le garde-fou de la vraie recette reste inchangé et ses refus sont testés séparément. Le contrat de plan vérifie désormais l’unicité du marqueur en tableau et l’accord curseur/livraison/prochaine étape, au lieu d’imposer l’ancien format.

La [CI267 complète sur063fa9a](https://github.com/mailtkarim-bot/SMART_AO_LAST/actions/runs/48808502262) est VERTE :4partitions backend disjointes,1128+1070+1271+1126=4 595tests réussis ; frontend985réussis/4ignorés sur112fichiers ; quality et scans d’images réussis. Ce sont des preuves de code/CI, pas la preuve d’une installation sur le pilote. Le nouveau backend6cecb175 a été construit avec le correctif de provenance ; son installation finale n’a pas été exécutée.

Méthode : Superpowers cadrage/plan, diagnostic, preuve rouge/verte et vérification ; ECC verification-loop et revue sécurité ciblée. Graphify consulté ; Serena activé pour le dépôt. Context7 consulté pour les outils uv/pnpm et le client HTTP. OpenDesign/Impeccable sans objet : pas d’édition visuelle. Le client de test loopback a transmis explicitement son cookie CSRF natif pour reproduire l’exception localhost du navigateur ; aucun attribut Secure ou contrôle serveur n’a été modifié. Jev/Manus non nécessaires.

Preuves privées : `.local-proofs/recette-r1/r2-03-20261211/` — restauration initiale/finale, audits, logs CI, images, lectures/concurrence, exercice d’arrêt/reprise et refus. Les profils, clés, objets et archives du pilote sont hors Git.


## Point d’arrêt historique — revue automatique indisponible

La revue automatique d’approbation a échoué pour quota au moment de la commande d’installation du backend6cecb175 et des workers. Le service indique une reprise à19h01 ; fuseau non fourni par le message. L’action n’a pas été exécutée, ce n’est pas une détermination de dangerosité, et aucun autre outil ou transport n’a été utilisé pour la contourner.

Dernier runtime vérifié : backend/workers66f5dbe81d82a9cf4b84aecba9b81fae93ad3ca0e87354421fbfd82de6bda68d ; frontendad1d92a0b80c47a8fcb6e03fa5608aaf9ccb1c8c0f44fe12dc260745727051e1. Candidate construite et validée en CI :6cecb175b229df971310792cf939a7523a0f7383fd24f5790ebf8eb41e267497, code063fa9a. Ne pas confondre le tag local candidat avec l’image attachée aux conteneurs déjà démarrés.

Reste technique concret : installation avec contrôle préalable des ressources, du tag attendu, des sources et des clés effectives ; vérification de reprise sur cette image puis gel final. Le script privé `install_qualified.py` est préparé et compilé sans exécution. Aucune nouvelle autorisation Owner métier n’est demandée pour résoudre un quota d’outil.

Le plan et ce bilan sont enregistrés localement mais non commités pour ce dernier état. Le miroir Basic Memory n’a pas été synchronisé : son CLI nécessite un accès hors workspace soumis à la revue indisponible et aucun outil MCP de note n’est disponible dans cette session. Le plan du dépôt reste l’autorité ; reprendre la synchronisation après rétablissement du service. R2-03 reste EN COURS, sans promotion vers R3 ni GO public.


## Gel local vérifié après rétablissement de la revue —11/12

La revue automatique est redevenue accessible après le délai annoncé. Préconditions relues : checkout principal sur063fa9a, image candidate exacte, files vides, échec terminal historique inchangé ; aucune action refusée n’a été contournée. La procédure préparée a alors été exécutée, avec contrôle préalable du tag, des sources et des clés effectives en mémoire.

Installation effective : backend et deux workers sur6cecb175b229df971310792cf939a7523a0f7383fd24f5790ebf8eb41e267497 ; frontendad1d92a0b80c47a8fcb6e03fa5608aaf9ccb1c8c0f44fe12dc260745727051e1. Les quatre sources critiques contrôlées correspondent au checkout ; outils uv/uvx absents. La comparaison des paquets OS et assets web entre frontend scanné et route corrigée est identique, hors configuration de sonde. La CI267 complète, verte sur063fa9a, inclut le correctif de sonde et le correctif de provenance.

Les trois lectures protégées ont été revérifiées sur cette image avec le MFA éphémère autorisé : mêmes corps canoniques que la référence, avant/après redémarrage.401sans session,404Affaire inconnue, timeout conservé comme résultat inconnu pendant l’arrêt ;7,483s observées après retour de la commande de démarrage, trois vérifications comprises. Les échantillons de performance précédents n’ont pas été réexécutés : ils restent datés sur66f5dbe8, avec égalité des charges métier confirmée. Aucun POST métier, aucune nouvelle décision ou source commerciale ; session de vérification déconnectée.

Gel actuel via la commande native :186tables/5 767lignes,58fichiers restaurés et52objets propres vérifiés ; sauvegarde15,591s, restauration isolée9,723s ; base compressée1 965 937octets, quarantaine41 700 625octets. Les variations de lignes entre gels concernent les sessions/audits techniques. Le contrôle indépendant des tables conserve les175tables métier inchangées et les seuls ajouts d’extraction attendus de R2-02. Aucune restauration en place ou migration. Reçu privé `qualified-freeze-receipt.json` avec images, source063fa9a et empreinte du manifeste55d0b33aa953bc60d56c992ec5509a9321cbe72d79582cfb23b4f3f48c5e80ab.

**Bilan d’ingénierie : gel de lecture/reprise locale qualifié avec réserves.** R2-03 peut être clos dans ce périmètre. Cela ne qualifie pas les nouvelles admissions, l’analyse automatique complète du DCE, le dossier réel, ses prix/signatures, une conformité ou l’exploitation publique. Scanner toujours arrêté/readiness503 ; traitement historique FAILED/3 avec cause détaillée UNKNOWN ; manques entreprise, huit lectures et391exigences conservés. Les sauvegardes demeurent locales privées ; perte de machine, sauvegarde hors machine et exploitation supervisée ne sont pas déduites de la copie isolée.

**Code restant à instruire :** diagnostic opérateur et reprise contrôlée d’un traitement DCE terminal, sans effacer l’historique ni recommencer des effets acquis. **Données/actes Owner distincts :** sources accessibles et qualifications humaines, faits entreprise, chiffrage et nouvelles revues exactes. **Réserve d’environnement :** capacité mémoire/antivirus à qualifier avant toute nouvelle admission ; elle ne bloque pas le prochain chantier de diagnostic sur les dossiers déjà admis.

La prochaine tranche et son curseur restent exclusivement dans le plan global. Preuves supplémentaires : `qualified-installed.json`, `qualified-http-result.json`, `qualified-recovery-result.json`, `qualified-freeze-receipt.json`. Le blocage de revue ci-dessus est historique et résolu pour l’installation ; la synchronisation documentaire et du miroir clôt la reprise.

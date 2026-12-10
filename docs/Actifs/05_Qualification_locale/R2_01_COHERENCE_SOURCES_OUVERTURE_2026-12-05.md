# R2-01 — cohérence des sources à l’ouverture et à la reprise

Le plan global porte seul le statut et le curseur. Périmètre : lectures exactes analyse/capacité et références de passation ; aucun acte, source, droit, porte, hash ou schéma changé par cette correction. Le pilote réel n’est pas utilisé pour provoquer une contention.

## Problème et correction

Sur R106, l’ouverture simultanée de panneaux pouvait retourner DECISION_SOURCE_REVIEW_REQUIRED et rendre le reçu historique jusqu’à relecture, sans remplacement de source. Les lecteurs prenaient des verrous exclusifs NOWAIT sur les mêmes lignes. Deux transactions de lecture se refusaient donc mutuellement.

`analysis_reference.py`, `capacity_reference.py` et `handover_reader.condition_options` utilisent maintenant des verrous partagés NOWAIT pour ces lectures. Ils restent détenus pendant la transaction et excluent les écrivains. Les filtres tenant/Affaire/version/hash, les relectures ORM, les exceptions, le cache limité à la transaction et ses invalidations sont conservés. Aucun état CURRENT n’est forcé et aucune commande n’est relancée automatiquement.

L’audit a identifié deux gardes mutatrices reposant sur l’exclusion incidente des clés étrangères : `risk_repository.case_uses_dce_version` et `risk_requirement_repository.case_uses_dce_version`. Elles verrouillent désormais explicitement l’Affaire avant vérification et création de risque/lien. Les autres chemins examinés prennent déjà leurs verrous exclusifs : déclarations humaines, capacité, extraction/classification/matérialisation DCE, rectificatif et transitions de risque. Cet audit borné ne prétend pas inventorier toute écriture du produit.

## Preuves exécutées

- Deux vrais rouges analyse : deuxième lecture False et lecteur contractuel refusé. Deux vrais rouges capacité sur Affaire avec DCE courant : deuxième lecture False et lecteur contractuel refusé. Puis16tests PostgreSQL verts.
- Deux tests d’exclusion spécifiques à une exigence DCE verts. Deux autres rouges vérifient les gardes de risque/lien sous lecteur vérifié (DID NOT RAISE), puis2verts après verrou exclusif explicite. La limite100ms est locale à la transaction de test, pas ajoutée à l’application.
- Suite intégrée106réussites/312,85s : analyse, décision/carte, capacité, remplacement de capacité/P5, passation et clôture couplée. Cette passe précède le complément aux deux gardes d’écriture.
- Passe finale76réussites/61,15s après ce complément :20cas de concurrence et régressions analyse/risques/liens. Écrivain actif : validation refusée ; lecteur vérifié : écrivain exclu ; reprise après libération ; vrai remplacement DCE/capacité : ancienne référence refusée ; tenant/Affaire/hash/révision/cache/flush/transaction séparés.
- 92API/architecture réussis. Ruff/format7fichiers et mypy5fichiers de production verts ; diff/check sans erreur. Aucun frontend ou schéma modifié, aucune suite frontend ni backend global relancée.
- Semgrep1.185.0 :79règles appliquées à5fichiers de production,0finding/0erreur, métriques désactivées ; tests exclus du scan de production. Résultat examiné, pas une garantie de sécurité exhaustive. Revue indépendante ciblée sans défaut concret après compléments.

Les échecs de préparation restent distincts : une fixture capacité sans DCE refusait déjà la première lecture ; elle a été remplacée par le workflow natif avant preuve rouge de concurrence. Un nom d’adaptateur de lien erroné dans le test a été corrigé avant son vrai rouge. Un chemin mypy erroné a été corrigé, puis la passe5fichiers a réussi. Aucun de ces appels ne constitue un bug produit démontré.

## Complément révélé par la première preuve native

Sur l’image15968ea/3f3a2a03, P7 et son reçu étaient courants dès ouverture, mais GET changements/clôture renvoyaient500 sur des lectures simultanées. Les traces identifient un verrou exclusif dans `operational_change_sources.declared_contract`. Cette image n’a donc pas qualifié la tranche entière.

Le résolveur interne reçoit maintenant un mode de verrou explicite : les commandes conservent le défaut exclusif ; `context_state` transmet son mode et la clôture demande une lecture partagée. Les lecteurs verrouillent Case puis Instrument en partagé, afin de conserver la protection du handler de remplacement (Case exclusif). Un SAVEPOINT et une traduction limitée aux SQLSTATE55P03/40001 permettent le refus contrôlé sans invalider la transaction ; autres erreurs propagées, aucun état CURRENT forcé.

Cinq nouveaux rouges réels puis5verts vérifient deux contextes, les lecteurs de changements et clôture, un écrivain actif et le défaut exclusif des commandes. Suite élargie :27réussis et1échec de préparation dans le sixième cas ; ce dernier a été corrigé (clé primaire de fixture puis type AMENDMENT), relancé seul et réussi. Le handler natif reste bloqué pendant la lecture, réussit après libération puis invalide l’ancien contexte. Le runner initial avec1échec n’est pas présenté comme PASS. Ruff/format10fichiers, mypy7sources, Semgrep1.185.0/79règles/7sources/0finding/0erreur ; revue ciblée sans défaut concret.

## Complément authentification révélé le10/12

Après reprise des images, C1 et clôture répondaient200, mais une première lecture P7 Patron renvoyait500. La trace PostgreSQL prouve un deadlock entre le JOIN FOR UPDATE de `AuthenticationContextResolver` (session/adhésion/identité) et les gardes Owner SHARE de lecture du prix. Cette ouverture n’a pas qualifié la tranche.

La résolution verrouille désormais explicitement Session UPDATE, puis Membership SHARE, puis Identity SHARE, avec les mêmes prédicats tenant/identité et validations. Les références restent protégées des modifications pendant la résolution ; aucune lecture MVCC non protégée n’a été retenue. Le point d’entrée public conserve sa signature et n’autorise qu’un retry intégral après rollback sur40P01/40001, avec nouveau décodage JWT et nouvel instant serveur. Il ne rejoue jamais un acte métier ; autres erreurs et deuxième conflit propagés. Aucun contrôle MFA, rôle, version, état, expiry ou scope supprimé.

Quatre vrais rouges (garde Owner et retry) ont précédé le correctif. Passe initiale15réussites, puis61contrôles de sécurité/authentification réussis203,39s : gardes Owner réelles, états Identity et Membership après attente de writer, suspension native réellement bloquée puis ancien jeton refusé après commit, MFA/token_version conservés, horloge renouvelée, borne d’un retry et absence de retry sur erreur étrangère. Les SQLSTATE de retry sont injectés de façon déterministe ; le cycle complet de deadlock n’est pas recréé dans ces tests. Les logs de la preuve native gardent la cause réelle. Ruff/format/mypy et Semgrep auth1fichier sans finding/erreur ; revue sécurité ciblée favorable. Code figé dans dd3b519.

## Installation et preuve navigateur

Preuve finale effectuée le10/12, en lectures seules sur le code dd3b519. Le plan porte le passage à R2-02, pas ce relevé daté. Le code initial des lecteurs est figé dans7bd410f ; les gardes dans15968ea ; le complément contrats/lecteurs dans eafb3b5. Image complète6e4d815caefed30b95941369dd52155d2efa7dd57cae3ab84ee26dbf9054342b construite et services r106 démarrés le05/12. La vérification navigateur finale a été empêchée par une expiration de quota du contrôle automatique d’approbation ; aucune action refusée n’a été contournée. Le frontend source est inchangé.

L’initialisation npx du MCP Chrome a expiré avant liste de pages. La configuration et le paquet installé1.12.0 ont été vérifiés ; le même point d’entrée est lancé directement avec Node, mêmes arguments, sans installation ou second MCP. Initialisation/liste de pages réussies. Les profils et calculs MFA r106 autorisés restent privés ; aucun secret exporté. Ce défaut d’outil est séparé des tests et du produit.

## Limites et invariants

Les vrais changements ou écritures concurrentes restent refusés. Des sources réelles manquantes restent UNKNOWN/PARTIAL/REVIEW_REQUIRED ; les accords métier et reçus ne sont pas transférés. Pas de calcul juridique, paiement réel, signature, dépôt externe, activation de candidat ou GO public. Les scénarios négatifs utilisent uniquement PostgreSQL jetable et sources synthétiques ; aucune écriture du pilote FILIERIS.

Le scanner r106 reste arrêté : cette qualification de lecture ne prouve pas une nouvelle admission de document. Les volumes d’origine sont conservés ; les conteneurs backend/scanner d’origine étaient absents le10/12 et n’ont pas été remis en route. Ni haute charge soutenue, ni toutes les topologies de base, ni crash serveur/commit interrompu, ni CI distante ne sont déduits de cette passe. L’avertissement existant Starlette/httpx reste signalé.

Sources : Graphify puis Serena pour les appelants ; Superpowers diagnostic/exécution/TDD/revue/vérification et ECC verification-loop. Context7 consulté pour les verrous SQLAlchemy : version2.0.52 demandée, documentation2.0.55 servie, comportement validé sur PostgreSQL réel ([documentation SQLAlchemy consultée](https://github.com/sqlalchemy/sqlalchemy/blob/rel_2_0_55/doc/build/changelog/migration_09.rst)). Aucun nouveau design : OpenDesign/Impeccable non relancés. Jev/Manus non sollicités pour ce correctif borné.

Preuves privées : `.local-proofs/recette-r1/r2-01-20261205/` et journaux `r2-*.log` sous le dossier de preuves R106 du02/12. Aucun secret, profil ou document réel dans Git.


### Reprise du10/12 — environnement à reconstituer

HEAD eafb3b5 vérifié, code inchangé ; seul ce relevé était non suivi. Les anciens conteneurs backend/frontend/PostgreSQL r106 et les images PostgreSQL/frontend n’étaient plus présents ; les deux workers et les volumes r106 subsistaient. Profil/labels et cluster PostgreSQL16 existant vérifiés en lecture seule, sans afficher de secret. Les ressources de l’origine n’ont pas été remises en route. Récupération de l’image PostgreSQL épinglée et reconstruction frontend depuis lockfile inchangé en cours ; aucune réinitialisation/aucun reset/clean/stash. Les commandes interrompues sont vérifiées avant reprise. Aucune nouvelle réussite navigateur n’est déduite de ces opérations techniques. Les preuves de tests du05/12 ne sont pas présentées comme relancées le10/12.


## Résultat intégré du10/12

Après le complément d’authentification, image canonique backend/workers b9f2816b66df505646dcf956231bce1e6792397222ff8299c58807f1363d122f installée,8fichiers sources comparés SHA-256 au checkout : identiques. Frontend reconstruit c6fd56af80ee4bd9d36e89e5a7084502565f9da1e9eeccb824bff7f40eae3fe7, même bundle index-N6IJ67pk.js. PostgreSQL épinglé récupéré, cluster existant et schéma154 conservés ; ni bootstrap, migration, reset ni restauration en place.

Trois contextes Chrome isolés, connexions/MFA/contexte natifs séparés : première ouverture puis rechargement de la même Affaire. P7v2 et reçu WITH_GAPS CURRENT, changements CURRENT et manques présents aux trois rôles ; clôture Patron200, règlement/effet juridique UNKNOWN. Le SHA de vue2fb26985296bc0b6c80d4bccbe1ab22a65ce8d144a80698f9d192fffe04459da reste affiché aux collaborateurs ; l’interface Patron ne l’affiche pas dans ce panneau, son reçu reste courant. Rapport privé et formulaires financiers absents des collaborateurs. Aucun clic « Relire » pour obtenir ces résultats.

Les timings natifs montrent des GET P7/C1 chevauchants dans les six vues vérifiées. Les métadonnées des navigations conservées ne montrent ni erreur sur les endpoints P7/C1/clôture, ni POST métier. Un incident ERR_NETWORK_CHANGED a affecté21autreslectures Owner pendant un reload ; la carte correspondante est restée UNKNOWN. Une reprise Owner supplémentaire sur réseau stabilisé a retrouvé les mêmes vues sans alerte. Cet incident est conservé, pas transformé en nouvelle correction logicielle ou en échec serveur masqué.

Assertions vérifiées : `qualification-result-dec10.json`, `verified-network-dec10.json`, `verified-all-navigation-dec10.json`, huit empreintes installées et fichiers `view-verified-*-dec10-*.json`, sous le répertoire privé de preuve. Dernières réponses sources200,0POSTmétier. Les deux alertes Conducteur hors droits restent visibles ; aucun droit ajouté. La readiness ClamAV et de nouvelles admissions ne sont pas qualifiées, scanner absent/arrêté. Chrome DevTools, pas Playwright ni audit WCAG complet. Code des huit sources, MFA et revocation restent soumis aux limites explicites des suites précédentes ; aucun backend global nouveau ou CI distant déduit.

Résultat métier : ouvrir et reprendre l’Affaire retrouve les mêmes états de sources et reçus sans les faux périmés/500 de contention observés. Aucune source inconnue, signature, conformité ou décision réelle n’est promue. R2-01 est qualifié localement, le prochain résultat utilisateur est celui de R2-02 dans le plan unique.

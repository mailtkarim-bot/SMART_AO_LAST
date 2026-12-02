# R1-06 — livraison locale reproductible

## Contrat de sortie et périmètre
Une personne doit retrouver une version locale, ses sources et ses trois rôles, reprendre après interruption, puis suivre le parcours sans console/SQL métier. Les actes humains et les manques du dossier réel restent distincts. R1-06 reste actif tant que la recette navigateur complète et ses limites ne sont pas présentées sur preuves.

## Plan de réalisation
- [x] Inspection du lanceur, des volumes, des contrats de reprise et du guide existants : lancement local disponible, sauvegarde locale complète/exercice de restauration absents.
- [x] Fournir sauvegarde cohérente et restauration isolée sans écrasement de l'installation courante.
- [x] Qualifier un démarrage neuf distinct, ses volumes/ports et la connexion Patron jusqu’au MFA.
- [x] Activer le MFA technique de recette sur demande explicite de l’utilisateur, sans export du secret ; confirmer le contexte et accéder au cockpit Patron.
- [ ] Reprendre les trois rôles dans l’interface et qualifier leur reprise après expiration de session.
- [ ] Consolider le jeu de référence, le scénario à manques et la recette navigateur complète ; corriger ses blocages.
- [ ] Figer la version de recette et présenter les limites/acceptation locale. Aucun GO public.

## Sauvegarde et restauration livrées
`scripts/local_recovery.py` réutilise le profil privé/labels du lanceur et l'extracteur `ops/verify_quarantine_restore.py`. `make recette-sauvegarde` arrête brièvement les seuls écrivains qui étaient en marche, produit un dump PostgreSQL, le volume privé complet et le profil nécessaire aux clés chiffrantes, puis redémarre les identifiants de conteneurs d'origine, y compris sur erreur. Aucun accord ou dossier n'est prérempli.

Les répertoires sont privés0700, fichiers0600 et hors Git. Le manifeste contient les SHA des trois fichiers, les identifiants d'images locales, le HEAD observé, les empreintes de toutes les lignes et les références de sources. Ce paquet contient des secrets et des pièces privées : il n'est ni chiffré au repos par cet outil, ni destiné au chat, Git ou à un partage externe. Les permissions locales ne remplacent pas un chiffrement de disque.

`verify` contrôle le paquet ; ce n'est pas une restauration. `restore-check` crée un PostgreSQL neuf, sans réseau externe ni port publié, restaure le dump, compare toutes les tables/lignes et extrait les fichiers dans un dossier temporaire protégé. Leurs sources sont vérifiées par SHA. Seul l'identifiant du conteneur effectivement créé peut être supprimé ; aucune cible de recette existante n'est acceptée. Les images sont utilisées par identifiant, sans téléchargement automatique. L'image backend et l'image PostgreSQL doivent encore être présentes localement ; aucun paquet hors ligne de ces images n'est livré ici.

## Preuves techniques
TDD : outil absent → huit échecs attendus → tests verts. Exercice réel : sauvegarde obtenue, mais Compose start refusait la reprise car un ancien conteneur migrate avait été supprimé. Les services ont été immédiatement rétablis directement, puis une régression rouge a prouvé le problème de commande ; correction par redémarrage des seuls IDs capturés. Un échec de préparation de ce test (import) est séparé de la preuve rouge corrigée. Nouveau test rouge/vert pour interdire le téléchargement d'image.

Exercice réussi :186tables,5401lignes identiques,58fichiers restaurés,52sources vérifiées par SHA. Cible jetable supprimée, installation d'origine revenue saine. Les empreintes incluent historique, identités et secrets MFA chiffrés ; cela ne remplace pas une connexion MFA après restauration. La première sauvegarde dont le redémarrage a échoué reste conservée, jamais présentée comme exercice entièrement réussi.

Preuves privées : `.local-proofs/recette-r1/r106-20261202/` ; paquet privé sous `.local-proofs/recette-r1/backups/`.38tests ciblés de reprise/lanceur/extraction réussis,86architecture, Ruff et mypy ciblés. Aucune modification UI/schema/droits/gates. Build/frontend et recette navigateur complète non rejoués sur ce changement strictement opérationnel.

## Méthode et limites
Superpowers using-superpowers/brainstorming/TDD, ECC production-audit (limité à la livraison locale) et verification-loop ; Graphify/Serena pour l'orientation. Pas de nouvelle bibliothèque ou service ; Context7 non requis pour une API nouvelle, options Docker vérifiées par le CLI installé. OpenDesign/Impeccable non déclenchés : aucun changement visible d'interface. Jev/Manus non nécessaires à ce contrôle borné. Aucun Playwright MCP disponible ; les preuves navigateur à venir devront être nommées Chrome DevTools, pas Playwright.

Curseur R1-06 → R1-06. Reprise technique livrée, pas de clôture de R1. Code restant : isoler et qualifier le démarrage d'une recette distincte, puis corriger les blocages utilisateur constatés. Preuve manquante : recette complète des trois rôles et reprise à l'écran. Dossier réel : faits entreprise/prix et actes restent inconnus ou séparés ; aucun consentement n'est fabriqué ou hérité.

## Installation distincte et point de recette
Lanceur complété avec `--instance`, ports locaux distincts et paramètres privés conservés entre reprises. Un changement de ports, nom de chemin étranger ou port réservé est refusé. Les identifiants affichent l'URL de leur propre instance. `compose.recette.yml` conserve les ports historiques par défaut ; aucun volume de l'installation d'origine n'est réutilisé. La commande de sauvegarde accepte le même nom d'instance. Tests rouges puis verts sur isolation, ports immuables, chemins étrangers et sélection de reprise.38tests ciblés réussis, Ruff/mypy2scripts.

Démarrage neuf `r106` sur127.0.0.1:5175/PostgreSQL55450 : migrations et bootstrap natif terminés, backend/frontend/PG/scanner/workers sains, identifiants privés et corpus de référence produits. Aucun dossier, affectation, acte métier ou MFA prérempli. Chrome DevTools : connexion Patron acceptée et écran MFA atteint ; activation non confirmée. Aucune capture contenant URI/code MFA conservée. Le connecteur direct manquait de racines pour les fichiers privés ; le MCP configuré a été réouvert avec la racine explicite, sans second MCP installé.

**Limite bloquante de recette humaine :** la revue automatique a refusé la sauvegarde durable de l'URI otpauth dans un fichier de preuve, car elle contient le secret MFA. Cette action n'a pas été exécutée et n'a pas été contournée. Seuls des booléens de présence d'écran sont enregistrés. L'utilisateur doit enrôler lui-même le second facteur dans l'interface pour continuer la recette ; aucun accord métier n'est demandé ou hérité. Les trois rôles et le parcours intégral à l'écran restent NON EXÉCUTÉS sur cette installation.

Ressources : environ1,5Gio disponibles avant le deuxième démarrage. Les scanners réels ont donc été qualifiés successivement : arrêt temporaire du scanner d'origine, démarrage neuf réussi, puis arrêt de celui de r106 et rétablissement du scanner d'origine. Les deux volumes de signatures restent conservés. L'instance r106 reste accessible pour la connexion, mais sa nouvelle admission DCE n'est pas prête tant que son scanner est arrêté ; aucune capacité de concurrence de deux installations complètes n'est revendiquée.

Bilan final :124tests réussis (38lancement/reprise/extraction,86architecture), Ruff et mypy2scripts verts. Semgrep1.185.0,2scripts,0finding/0erreur, métriques désactivées ; aucune preuve de sécurité globale déduite. Revue ciblée : chemins/ports fermés, labels et ressources locales conservés, redémarrage exact sur erreur, restauration uniquement vers un ID nouvellement créé. La configuration des ports est protégée par le verrou de démarrage : deux lancements ne peuvent pas se remplacer leurs choix ; régression rouge puis verte. Reprise de la sélection `r106` vérifiée avec les ports conservés sans redémarrer ses services. Aucun frontend modifié ; ni CI complète, ni intégration main, ni acceptation R1 acquise.

## Suite autorisée — MFA de recette activé
Après demande explicite « stp fais ca toi meme », connexion Patron, nouvel enrôlement, confirmation TOTP et confirmation du contexte réalisés dans l'interface de r106. Le code a été calculé éphémèrement dans la page avec Web Crypto, puis saisi dans le formulaire natif. Aucun secret/URI n'est retourné au modèle, exporté ou conservé dans une preuve ; la copie durable précédemment refusée n'a pas été rejouée. Le serveur accepte l'activation et le contexte ; le cockpit « Accueil » est accessible, l'URI d'enrôlement n'est plus affichée. Preuve privée limitée aux booléens/portée : `mfa-confirmed-proof.json`. Aucun appel API métier, accord, prix ou pli créé.

Cette vérification concerne la session de recette courante : aucun téléphone ou authentificateur personnel de l'utilisateur n'est configuré par cet exercice ; la possession d'un second facteur par l'utilisateur et une nouvelle connexion après expiration ne sont pas qualifiées. R1-06 reste actif pour les trois rôles et le parcours complet ; ne plus présenter le MFA de cette session comme une attente Owner. Aucun code produit ou schéma changé, suites longues non rejouées pour cette mise à jour de preuve/statut.

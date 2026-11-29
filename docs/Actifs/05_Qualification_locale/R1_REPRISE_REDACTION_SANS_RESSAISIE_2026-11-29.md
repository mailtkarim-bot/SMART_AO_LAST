# R1 — reprendre la rédaction sans ressaisie

## Fait métier et périmètre
Après une nouvelle lecture de source, le formulaire repartait vide ; la création réelle du CRTv2 avait nécessité la ressaisie des cinq rubriques. L’interface permet désormais de reprendre explicitement les textes/manques d’une version précédente dans le cadre acheteur courant inchangé. Aucun enregistrement ou accord n’est copié. Les données entreprise absentes restent des manques du dossier, séparés de ce défaut logiciel corrigé.

L’utilisateur choisit d’abord le cadre puis actionne « Reprendre les textes de la version précédente ». Le logiciel refuse un cadre ou une région différente, conserve seulement les références dont ID/SHA existent dans le contexte courant et efface source/empreinte/repère remplacés. Il conserve le texte proposé et les manques ; une source effacée impose un nouveau choix et un nouveau repère avant sauvegarde. La reprise ne peut pas écraser des champs déjà sélectionnés ni une intention incertaine. La sauvegarde CREATE, la demande et l’observation sont toujours distinctes, sur la nouvelle version seulement. Le serveur existant continue de vérifier tenant, droits, MFA, révision, sources/octet et absence de données financières privées.

## Code et contrôles
Production : `web/src/features/wizard/WorkingBuyerPanel.tsx` (fonction de reprise et bouton existant secondary-button) ; régressions dans `WorkingBuyerPanel.test.tsx`. Aucun contrat API, schéma, migration, dépendance ou porte modifié.

TDD : trois tests ajoutés et observés rouges (bouton absent) avant code ; sept tests du module verts après implémentation ; deux cas ajoutés pour protéger saisie/intention et empreinte de cellule. Suite finale :109fichiers,947tests réussis,4ignorés, deux workers,103,20s. Les tests couvrent copie sans écriture, contexte courant sans note héritée, source remplacée/repère effacés et sauvegarde bloquée, cadre/cellule incompatibles, saisie/intention incertaine. Tests existants rôle/périmètre, rejeu et historique conservés. Un premier lancement général après implémentation a signalé plusieurs délais dépassés autour d’une rupture de transport ; pas de résultat global complet retenu pour ce lancement. Relance bornée positive sans élargir les seuils.

Build (types inclus), typecheck séparé, lint et diffcheck réussis. Avertissement bundle supérieur500Ko conservé, aucune modification de bundling hors périmètre. Semgrep1.185.0,22règles security-audit,1fichier production,100%lignes analysées,0finding et0erreur ; métriques désactivées, aucun envoi de résultats. Pas de suite backend répétée, code serveur inchangé.

## Preuve utilisateur locale
Frontend recette reconstruit/recréé uniquement, aucun volume/backend changé. Chrome DevTools isolé : connexion préparateur/MFA, Affaire réelle et préparation courante ouvertes via UI, lecture du CRT, choix du cadre, reprise. Les cinq textes/manques/sources/repères du formulaire correspondent aux entrées natives v2. Bouton désactivé après reprise ; aucun enregistrement effectué. Révision native v2/r3 et notes v1/v2 inchangées, préparation BLOCKED et zéro revue formelle/snapshot/transmission vérifiés en lecture seule. Les sept pièces à qualifier restent visibles.

Bureau1897px et mobile390px : bouton contenu dans le viewport, screenshots inspectés. Preuves privées sous `.local-proofs/dce-reels/filieris-lot06/livrables/` : `resume-writing-desktop-proof.json`, `resume-writing-mobile-proof.json`, captures correspondantes et état natif v2. Aucun corpus réel ajouté à Git. Les captures ne remplacent pas les assertions de formulaire/histoire.

## Méthode et limites
Superpowers using-superpowers/brainstorming/writing-plans/TDD/verification-before-completion ; ECC product-capability/verification-loop ; Graphify consulté avant recherche, Serena activée ; OpenDesign Local catalogue317ressources/contexte CYTD existant consultés, sans génération Cloud ; Impeccable context/craft-floor/detect (aucun constat) et relecture ciblée du diff. Revue d’intégration effectuée dans le fil principal, sans agent délégué. Context7 non sollicité : aucune nouvelle API/librairie, uniquement les motifs React déjà testés. Aucun Playwright MCP ; preuve Chrome DevTools, sans appeler cela Playwright.

Ce résultat ne clôture pas la recette formelle R1-02 du dossier réel et ne prouve pas ses faits entreprise. Cadre acheteur modifié : reprise automatique volontairement refusée ; l’utilisateur doit choisir/revoir les cellules. L’exactitude sémantique des textes copiés demeure à relire. Aucun droit supplémentaire, prix certain, conformité, candidat, GO ou effet externe.

Le plan seul porte le statut : reprise livrée ; R1-02 en attente dossier et non clos ; développement R1-03 actif pour le prix commercial versionné. Le manque de données réelles ne suspend pas le développement indépendant.

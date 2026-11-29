# R1-03 — prix commercial versionné et reprise de l’acte exact

## Résultat métier
Le parcours existant conserve les lignes de ventes choisies d’un chiffrage publié, leurs sources/révisions, les hypothèses HT et les manques. Une version privée n’est pas un prix libéré. Les octets commerciaux n’existent que lorsque quantité/unité/HT/prix et rapprochement sont établis ; leur relecture porte une empreinte distincte du brouillon privé. La libération exige un motif, une confirmation humaine, la même version, les deux SHA et la révision Affaire, avec sources toujours courantes.

Le défaut corrigé concernait la réponse réseau perdue : la fermeture du panneau perdait l’intention de libération incertaine et pouvait conduire à ressaisir une autre décision. L’application conserve désormais cette intention exacte en mémoire jusqu’au reçu vérifié ou au refus métier définitif. La réouverture du même prix propose son rejeu ; aucune décision, justification ou empreinte n’est recréée. Une autre session/Affaire/version/empreinte ne reçoit pas cette intention.

Après une écriture incertaine, un refus d’accès au nouvel essai ne prouve pas que la première écriture a échoué : 401/403/404 conservent l’intention, masquent le contenu commercial et empêchent une nouvelle décision. Un refus métier définitif (par exemple source remplacée) retire l’intention et exige une nouvelle lecture. Le serveur garde l’autorité sur tenant, rôle, MFA, idempotence, source et version ; aucun accord CRT n’est réutilisé.

## Insertion et preuves
`BuyerPriceCommercialReview.tsx` gère la reprise ; `BuyerPriceDraftsPanel.tsx` reçoit explicitement le registre mémoire de `App.tsx`, typé dans `buyerPriceTypes.ts`. Pas de nouvelle dépendance, API, migration ou stockage persistant navigateur. Le registre requis évite un appelant qui perdrait silencieusement la mémoire lors d’un démontage. Tests dans `BuyerPriceReleaseResumption.test.tsx` et `BuyerPriceDraftsPanel.test.tsx` ; les autres parcours de prix restent inchangés.

TDD : trois régressions rouges sur la perte d’intention, puis trois rouges pour les refus d’accès sur résultat incertain ; contrôle supplémentaire rouge sur le masquage du contenu privé avant sa correction. Cibles finales :30tests UI verts sur quatre fichiers. Les cas couvrent démontage/remontage, même payload, succès/rejeu, refus métier, séparation session/Affaire/version/SHA, conservation après refus d’accès et masquage du contenu. Le test du panneau complet quitte/retrouve la version avant reprise, sans nouvelle confirmation.

Chaîne PostgreSQL/API :28tests verts sur base jetable55449, dont aperçu privé incomplet, exclusion des données privées dans les octets commerciaux, versions successives, sources modifiées, acteurs non autorisés/MFA, tenant étranger, historique append-only, concurrence et acte exact/rejeu. Un avertissement Starlette de dépréciation subsiste. Aucun prix ou acte du dossier réel n’a été ajouté/libéré. Les confirmations de test sont des fixtures, jamais des actes Owner du dossier réel.

## Limites et suite
La reprise mémoire résiste à la navigation dans l’application, pas à son rechargement complet : l’historique serveur reste à relire après redémarrage. Aucun chiffrage réel, prix certain, cash certain, conformité juridique, GO, P5 ou dépôt externe n’est déduit. Le JSON commercial reste un artefact interne ; son adéquation au format acheteur n’est pas présumée et appartient au contrôle du pli. Le guide R1 indique les gestes sans console/SQL.

Méthode : Superpowers using-superpowers/brainstorming/systematic-debugging/TDD ; ECC verification-loop ; Graphify avant recherche ; OpenDesign Local catalogue/contexte CYTD et Impeccable context/craft-floor/detect. Aucun outil de génération Cloud, agent délégué ou nouveau design. Context7 non requis : aucune nouvelle API/librairie, reprise des motifs React/Map existants. Aucune libération d’un prix réel dans le navigateur revendiquée ; preuve nominale via tests de composants et vraie chaîne HTTP/PostgreSQL isolée.

Le plan global porte seul le statut et le prochain travail. Les justificatifs entreprise manquants du dossier ne suspendent pas ce développement logiciel.

## Vérification finale
Suite frontend finale :110fichiers,953tests verts,4ignorés,165,48s avec deux workers. Les30tests ciblés et28backend sont positifs ; types/lint/build/diffcheck positifs. Impeccable detect vide sur App et les deux panneaux. Avertissements bundle supérieur500Ko et dépréciation Starlette conservés, hors périmètre. Frontend recette reconstruit seul ; SHA du bundle servi égal au build local. Contrôle natif en lecture seule :0brouillon prix et0acte de libération dans l’Affaire réelle du lot06. Aucune validation humaine réelle du prix n’est revendiquée. Preuve privée `.local-proofs/recette-r1/r103-price-no-real-release-and-runtime.json`.

Le défaut a été démontré rouge avant code ; la suite intermédiaire950verts précédait les trois contrôles complémentaires de refus d’accès. La suite finale953est celle retenue sur le code final. Les octets, permissions et modèles serveur sont exercés via HTTP et PostgreSQL isolés, pas par un mock de domaine ; les composants React couvrent les transitions UI. Pas de parcours navigateur natif libérant un prix réel, pas de déploiement.

Qualification technique R1-03 acquise dans ces limites ; recette commerciale réelle ouverte. Le plan passe le travail de développement à R1-04, sans lever une porte ou inventer un prix.

Sécurité : Semgrep1.185.0,22règles security-audit sur les quatre fichiers production, aucun finding. Une règle (`javascript.lang.security.audit.unknown-value-with-script-tag.unknown-value-with-script-tag`) a initialement expiré sur App.tsx ; relance de ce seul fichier avec30secondes par règle :0finding et0erreur. Les trois autres fichiers étaient entièrement analysés sans erreur. Pas d’exclusion ajoutée ni résultat envoyé à un service distant. L’aide du CLI a rencontré une erreur cmdliner ; le paramètre a été vérifié dans la [référence officielle Semgrep](https://docs.semgrep.dev/cli-reference) avant relance. Aucun problème produit déduit de cet incident d’outil.

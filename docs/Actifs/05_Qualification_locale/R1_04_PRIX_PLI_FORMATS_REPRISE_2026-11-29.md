# R1-04 — prix exact, formats et reconstruction

## Résultat logiciel
Le prix libéré est déjà lié à un manifeste puis au ZIP par ses octets commerciaux exacts, version et empreinte. La qualification confirme le refus d’un prix/source remplacé et la reconstruction d’un nouveau paquet sans reprise de l’autorisation P5. Les prix privés internes ne deviennent pas un prix commercial par l’approbation du CRT.

Le défaut corrigé : le contrôle des formats traitait mémoire/KBIS/conditionnement mais pas le prix libéré. Désormais une consigne RC littérale et sourcée visant « le fichier de prix » ou « le prix commercial » est comparée au seul fichier RELEASED_BUYER_PRICE du pli. JSON explicite peut donner une concordance observée ; XLSX face au JSON donne un écart. Prix absent ou obsolète, source non confirmée, lot/portée incertains, négation, condition, troncature et demandes contradictoires restent manquants ou UNKNOWN selon leur preuve. Une consigne de nom complet ne devient pas une exigence MIME par son extension. « Excel » n’est pas complété en XLSX ; DPGF/BPU ne sont pas assimilés au JSON.

Aucune de ces observations ne prouve applicabilité ou conformité et aucune ne crée un acte P5, une signature ou un dépôt. Le format est un constat, pas une nouvelle porte automatique.

## Fichiers et contrats
Comparateur `backend/app/modules/submission/application/buyer_file_comparison.py` ; contrat de sortie `submission/public/final_control_contracts.py` : portée BUYER_PRICE et format JSON ajoutés. Type frontend `web/src/shared/types.ts` aligné, y compris XLSX déjà présent côté serveur mais omis côté frontend. Libellé dans `BuyerFormatComparisons.tsx`. Tests dans `test_buyer_file_comparison.py` et `BuyerPriceFormats.test.tsx`. Aucune migration, dépendance, permission ou modification de manifeste/commande de libération.

## Preuves exécutées
TDD :9tests backend et2UI rouges avant correction. Module de comparaison final39tests verts ; cibles UI17verts sur4fichiers. Suite backend ciblée92verts/1dépréciation Starlette en522,13s : comparaisons, contrôle final, paquets, prix libérés et sources remplacées, parcours natifs de réimport/reconstruction et rapprochements acheteur. Les scénarios prix/ZIP et réimport natif sont identifiés comme familles de preuves, pas un dépôt externe ou une offre réelle.

Les assertions portent notamment sur manifeste/SHA/octet du prix dans le ZIP, absence de gross_margin dans le prix commercial, refus de l’ancien export après remplacement, nouveau manifeste différent et NOT_AUTHORIZED, nouveau P5 exact requis, contrôles de signature/conformité UNKNOWN et contrôles de lecture sans effet métier. Les changements publication/version de prix/périmètre/DCE sont exercés. Aucun candidat réel activé.

Frontend complet :111fichiers,955tests réussis,4ignorés,212,95s avec2workers. Types/lint/build et diffcheck verts ; Ruff et format check sur3fichiers Python verts ; mypy2sources sans erreur. Une ligne Ruff trop longue a été scindée sans changer la regex. Semgrep1.185.0,99règles security-audit/4fichiers production,0finding et0erreur, lignes analysées100%, aucune exclusion ajoutée et aucun résultat envoyé à distance. Impeccable detect vide sur le composant. Avertissements bundle500Ko et dépréciation Starlette conservés, hors périmètre.

Backend et frontend locaux reconstruits, healthy ; SHA des deux modules serveur et du bundle servis identiques au checkout/build. Lecture seule du pilote réel :0acte prix et0paquet de dépôt. Preuve privée `.local-proofs/recette-r1/r104-runtime-and-real-state.json`. Aucun prix, paquet ou accord réel créé pour cette recette. Les tests métier s’exécutent sur PostgreSQL jetable55449, pas sur la base réelle55448.

## Manque à coder, distinct des données
Le pilote contient un cadre DPGF lot06 XLSX, avec dix formules. La lecture ciblée du RCp11 impose le cadre Excel. Le chemin de prix commercial actuel produit uniquement buyer-price.json ; le générateur de DPGF native et sa chaîne de relecture/libération/intégration ne sont donc pas livrés. L’original n’a pas été modifié. Détails et empreintes privés dans `.local-proofs/dce-reels/filieris-lot06/livrables/r104-native-price-template-gap.json` ; aucune pièce réelle ajoutée à Git.

Ce manque est logiciel, pas une attente d’identité entreprise. Priorité suivante : écrire dans le cadre acheteur natif avec sources/bindings exacts, préserver et qualifier les formules/octets, obtenir une relecture propre de cette nouvelle pièce, puis l’intégrer au pli sans transférer un accord JSON ou CRT. Les montants réels absents resteront manquants ; aucun prix ne sera inventé.

R1-04 reste ouvert. La qualification du prix JSON/ZIP et son nouveau contrôle ne suffisent pas à déclarer une DPGF acheteur livrée, une recette complète ou une conformité.

## Méthode et limites
Superpowers using-superpowers/brainstorming/writing-plans/TDD et ECC product-capability/verification-loop ; Graphify consulté avant recherches ; OpenDesign Local catalogue317/contexte CYTD existant, Impeccable craft-floor/detect. Pas de nouveau design, Cloud, agent délégué, API fournisseur ou bibliothèque ; Context7/Manus/Jev non nécessaires. Serena non sollicitée pour la navigation de ces fonctions déjà localisées. Pas de preuve navigateur libérant un prix réel : composants UI et chaîne serveur isolée qualifiés, runtime installé comparé aux sources. Aucun effet externe, GO ou transfert d’accord.

Le plan global reste seul statut et porte la prochaine tranche de codage native.

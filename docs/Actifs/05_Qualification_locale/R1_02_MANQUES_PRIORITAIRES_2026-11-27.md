# R1-02 — manques prioritaires du CRT réel

Qualification du27 novembre2026. Le plan global conserve seul le statut R1-02. Aucune observation humaine n’est déduite de « ok, continue » ; la question explicite de relecture reste ouverte.

## Résultat dans le logiciel

Le panneau existant du CRT expose désormais une suite à donner pour chaque diagnostic de lecture, puis les manques entreprise déclarés par cellule. Cette restitution est en lecture seule : elle ne change ni l’extraction, ni les droits, ni l’admissibilité, ni une porte. Elle ne constitue pas un audit exhaustif ou une résolution automatique.

Le dossier réel affiche sept pièces : deux formats non lus par le logiciel, deux documents protégés et trois lectures à qualifier. Les cinq manques entreprise sont repris littéralement de la version enregistrée : équipe/CV/habilitations/moyens, matériels/produits/fiches, organisation/procédures/interfaces, durées/ressources/engagements de délai, justificatifs/filières/référent RSE. Aucun de ces éléments n’est inventé ou déclaré fourni.

Les diagnostics inconnus restent « Cause non qualifiée ». La catégorie vient seulement du code source enregistré, jamais d’une supposition sur le nom de fichier. Les anciennes versions conservent leurs manques déclarés ; une relecture ne les efface pas.

## Ce qui bloque encore la voie formelle

Le code de préparation exige une extraction courante COMPLETED liée au SHA pour chaque pièce, une classification admissible, l’analyse et la matérialisation courantes, puis les confirmations humaines requises. Le registre de travail ne remplace aucune de ces preuves. Les motifs réels restent `DCE_NOT_READY` et `REQUIREMENT_UNCONFIRMED` ;391 exigences sont à confirmer.

- **Limite logicielle de format :** deux originaux DOC ne sont pas lus par la chaîne approuvée. Aucun convertisseur local antiword/LibreOffice n’est disponible dans cette session. Ils restent conservés, sans conversion ni statut forcés ; un export lisible sourcé ou une prise en charge bornée reste à qualifier.
- **Source/accès :** les deux diagnostics DOCUMENT_PROTECTED nécessitent une version ou un accès lisible autorisé. Aucune protection n’est retirée automatiquement.
- **Lecture à qualifier :** les trois PDF signalés pour grandes images ne sont pas considérés entièrement lus à partir du seul texte disponible. Il faut qualifier une relecture ou un traitement borné ; aucune exhaustivité n’est présumée.
- **Informations entreprise :** les pièces et faits réels manquants restent à fournir et à adopter selon leurs droits. Les anciens documents synthétiques ne sont pas des preuves de cette Affaire.
- **Acte humain :** l’observation sur le CRT exact n’a pas encore été fournie. Même « relu sans observation » ne qualifierait pas les pièces ou la conformité.

Ces catégories expliquent les suites possibles, sans garantir qu’un seul apport suffira à rendre le dossier READY. Le calendrier historique de la consultation n’est pas remplacé par une date actuelle.

## Mise en œuvre et preuves

Changement limité à `WorkingBuyerPanel.tsx` et à la projection pure `workingBuyerGaps.ts`, avec leurs tests. Aucun backend, migration, dépendance, fichier XLSX, snapshot ou accord modifié. Les composants et styles existants sont réutilisés après consultation OpenDesign Local ; Impeccable detect n’a pas signalé de problème mécanique.

TDD : import de la projection absente et affichage manquant observés rouges, puis28 tests ciblés verts. Types et ESLint verts. Suite frontend complète :942 réussites,4 ignorés,109 fichiers. Pas de nouvelle suite backend, son code n’ayant pas changé. Semgrep1.185 :22 règles sur les deux fichiers modifiés,0 finding ; analyse locale et métriques désactivées, aucun résultat envoyé à un service distant.

La recette Chrome DevTools, sous le compte Patron et sur l’Affaire réelle, retrouve les sept pièces dans les catégories2/2/3 et les cinq manques exacts. Le SHA du classeur reste identique, `v1/r2 REVIEW_REQUESTED` est conservé, l’observation humaine est vide et son bouton désactivé. La preuve privée `r1-02-manques-native-proof-20261127.json` reste sous `.local-proofs/dce-reels/filieris-lot06/livrables/`, hors Git. Aucun Playwright MCP disponible, aucune preuve Playwright revendiquée.

Une erreur d’échappement du premier appel d’assertion navigateur a empêché son exécution ; l’assertion a été relancée depuis un fichier JS puis vérifiée. Ce n’est pas un échec produit et aucun état métier n’en a résulté.

Méthode : Superpowers cadrage/TDD, ECC vérification, Graphify et Serena pour le cadrage, OpenDesign Local/Impeccable pour l’interface, Chrome DevTools pour la recette. Aucun nouveau contrat de bibliothèque à rechercher ; Context7, Jev, Manus et une nouvelle délégation n’étaient pas nécessaires.


Le chemin d’un dossier entreprise réel a été demandé à l’Owner pour traiter les cinq familles de manques. Tant qu’il n’est pas fourni, les informations restent absentes ; le répertoire de consultation n’est pas assimilé à une preuve des capacités de l’entreprise.


## Observation humaine explicitement fournie et enregistrée

L’Owner a ensuite écrit exactement « Relu sans observation — non libérable ». Le formulaire Patron a relu le CRT natif v1 à son SHA exact, puis enregistré cette formulation sans ajout. Le reçu a été relu depuis le serveur et l’histoire ouverte dans l’interface : `v1/r3 REVIEWED_WITH_NOTES`, après les révisions DRAFT puis REVIEW_REQUESTED. Une seule note humaine est présente et une seule version de fichier est conservée.

La vérification de persistance et de l’interface confirme le même SHA, les sept pièces non lues et les cinq manques entreprise, une préparation toujours BLOCKED et zéro réponse technique formelle/revue C10/snapshot/transmission. L’acte de rédaction ne qualifie pas les pièces ou la conformité et ne permet aucun dépôt.

Preuves privées : `r1-02-human-note-state-20261127.json`, `r1-02-human-note-ui-proof-20261127.json` et instantané natif dans le dossier de livrables local. Aucun code, schéma ou classeur n’a été modifié pour enregistrer cet acte ; les contrôles pertinents sont le reçu, son readback, l’égalité des empreintes et les invariants de persistance, sans relance des suites logicielles inchangées.

Un appel de lecture a rencontré un timeout du contrôle automatique ; une reprise de cette lecture seule a réussi. Aucune écriture n’a été rejouée à l’aveugle. Les sept droits d’accès restent déjà autorisés, sans nouvelle demande.

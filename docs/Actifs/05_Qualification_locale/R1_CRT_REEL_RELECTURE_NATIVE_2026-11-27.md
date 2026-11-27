# R1-01 — CRT réel en relecture de rédaction native

Recette du27 novembre2026 sur FILIERIS Guesnain, lot06. Le plan global reste l’unique statut. Ce résultat porte sur une **proposition non libérable**, pas sur une réponse formelle admissible C10/P5.

## Résultat utilisateur constaté

Depuis les formulaires natifs, le compte préparateur local a enregistré les cinq rubriques du cadre acheteur original : moyens, matériaux, méthode, délais et RSE. Le CRT v1 est sauvegardé, téléchargeable et retrouvé côté Patron par le sélecteur des préparations de l’Affaire, sans identifiant saisi depuis une console ou SQL. Sa demande de relecture est enregistrée : `v1/r1 DRAFT → v1/r2 REVIEW_REQUESTED`.

Le texte intégral affiché côté préparateur puis Patron est identique à celui du classeur téléchargé :7165 caractères, cinq blocs de manques et cinq mentions non libérables. Les33 pièces sont connues, dont sept sans lecture native prouvée, toujours visibles. Les pages et repères sont déclarés ; ils ne deviennent pas des citations qualifiées par cette opération.

Le téléchargement natif a vérifié le SHA, puis sa copie privée a été contrôlée : seules D6,D15,D18,D21,D25 changent ; toutes les autres valeurs de cellules, styles et fusions sont conservés. Seule `xl/worksheets/sheet1.xml` diffère dans l’archive XLSX. Le modèle d’origine reste intact. L’observation technique du Blob téléchargé n’a capturé ni jeton ni en-tête et a été supprimée après contrôle.

La préparation reste `BLOCKED`, révision3, avec `DCE_NOT_READY` et `REQUIREMENT_UNCONFIRMED`. Aucun brouillon technique formel, revue C10, snapshot ou transmission n’est créé pour cette préparation. Les deux révisions du registre de travail portent le même fichier et n’ont aucune observation humaine. Le formulaire Patron d’observations est vide ; son bouton est désactivé. Aucune acceptation, activation de candidat, libération ou action externe n’a été exécutée.

## Autorisation d’accès appliquée

L’Owner a explicitement répondu « J’autorise ces sept droits locaux ». Une lecture préalable a trouvé zéro affectation et zéro préparation pour cette Affaire. L’affectation a ensuite été créée depuis le formulaire, puis son unicité et ses sept actions exactes ont été vérifiées : lecture DCE, lecture/préparation des tâches, déclaration de préparation, rédaction des pièces, demande de revue et accusé de réception d’affectation. Aucun droit supplémentaire ou financier. Le droit d’accusé n’a pas été utilisé pour inventer un engagement métier.

La création de la préparation et du CRT, leur consultation, le téléchargement et la demande de relecture ont employé l’interface. Les contrôles techniques de persistance ont seulement relu la base locale ; aucune écriture SQL n’a créé ces objets.

## Défauts corrigés sur le chemin réel

**AS-IS :** l’adaptateur importait `DceDocumentClassificationRecord` du module des runs de classification, au lieu du module qui déclare effectivement le modèle. Les fixtures remplaçaient cet adaptateur et avaient masqué l’import erroné. La réponse HTTP du nouveau registre avait aussi un vocabulaire incomplet : le code résultat était dans le champ `status`, et son type d’agrégat manquait.

**Risques et insertions :** ouverture en500 ; écriture réussie mais réponse500 après commit, pouvant provoquer une recréation si l’intention était abandonnée. Les corrections touchent uniquement `working_buyer_sources.py` et les vocabulaires fermés de `public/contracts.py`. Aucune migration ni relaxation de porte.

**Plan minimal exécuté :** reproduction rouge de l’adaptateur sans mock et de la vraie route HTTP, correction des imports et de l’enveloppe, tests verts, reconstruction locale puis reprise des mêmes objets. Le test HTTP couvre maintenant201, statut SUCCEEDED, code résultat, rejeu200 et une seule révision créée.

Un refus403 d’écriture a respecté le step-up récent. Après MFA fraîche vérifiée, la même intention a été reprise. La création a été commitée malgré la réponse500 : l’interface l’a conservée comme inconnue puis a relu la cible/provenance exacte, sans créer de doublon. Après correction du contrat, la demande de relecture a reçu un succès normal puis a été relue.

Le texte de travail provient de la proposition privée v3. Elle conserve les cinq rubriques de la v2 ; une mention ambiguë de la proposition de planning a été supprimée dans un nouveau payload, sans modifier une consigne acheteur ni le garde financier. Aucun fait entreprise n’est inventé.

## Preuves et vérifications

- Régressions rouges observées : import du modèle ; réponse HTTP500 au lieu de201 après commit.
- Neuf tests ciblés verts : adaptateur réel sans mock du modèle, réponse/rejeu HTTP, fichier, sources, rôles, histoire et refus du registre. Un avertissement de dépréciation TestClient, sans changement de dépendance.
- 86 contrôles d’architecture verts ; Ruff et diff-check verts. Trente tests backend intégrés supplémentaires couvrant préparation et cadres formels passent, avec le même avertissement de dépréciation ; ce n’est pas toute la suite backend.
- Semgrep1.185 :79 règles sur les deux fichiers de production modifiés,0 finding, après tests et avec métriques désactivées. Aucun résultat envoyé à un service distant.
- Chrome DevTools : parcours réel et assertions sur versions, SHA, texte entier, sept pièces non lues, absence d’observation humaine et de bouton Accepter dans ce registre. Aucun Playwright MCP disponible ; aucune preuve Playwright revendiquée.

Les preuves privées sont sous `.local-proofs/dce-reels/filieris-lot06/livrables/` : `working-crt-native-state-20261127.json`, `working-crt-native-verification-20261127.json`, preuves UI préparateur/Patron, et instantanés de la demande. Le fichier `CRT_FILIERIS_LOT06_BROUILLON_NATIF_v1.xlsx` et sa copie de lecture `RELECTURE_CRT_NATIF_v1_NON_LIBERABLE.md` restent hors Git, comme les originaux et les profils d’authentification.

## Limites et suite

Pas de décision humaine sur le texte, de validation des pièces, d’analyse exhaustive, de rendu Excel natif qualifié, de signature ou de conformité présumée. Les faits entreprise restent non fournis. La voie formelle doit toujours satisfaire ses propres sources et actes ; ce registre ne lui transfère aucun accord. La sauvegarde locale antérieure est conservée, sans prétendre qu’une restauration complète a été exercée.

La suite est la relecture humaine du fichier exact et le traitement explicite des manques. Le curseur ne clôture ni R1, ni l’offre acheteur, ni le logiciel entier.

Méthode appliquée : Superpowers diagnostic/TDD/vérification, ECC vérification et sécurité ; Graphify et Serena pour le code. Pas de changement visuel ni de nouvel usage de bibliothèque : OpenDesign, Impeccable et Context7 n’étaient pas requis pour ces deux correctifs backend. Aucun besoin de Jev, Manus ou de nouvelle délégation sur ces correctifs bornés.

# Guide du parcours local synthétique R1

Guide actualisé le16 novembre2026. Le [plan global](../00_Pilotage_et_audits/SMART_AO_PLAN_GLOBAL_CONCEPTION_REALISATION_CHECKLIST_v0.1.md) porte seul le statut ; ce guide n’annonce pas une clôture R1. Les preuves et défauts sont dans le [relevé unique](RECETTE_UTILISATEUR_R1_2026-11-13.md).

## Préparation technique par l’ingénieur

Depuis le checkout principal, avec Python3, Make et Docker local disponibles :

```bash
make recette
```

Le lanceur utilise le profil privé existant ou crée celui de cette installation. Il refuse un Docker distant et les ressources étrangères ; il conserve les autres services et les volumes existants. Il démarre l’application, sa base dédiée et ClamAV réel. Aucun dossier métier, affectation, accord ou second facteur n’est prérempli.

La sortie indique trois chemins, sans afficher de mot de passe :

- l’application sur `http://localhost:5174` ;
- le fichier privé `.local-proofs/recette-r1/credentials.json`, à consulter localement pour la première connexion Patron ;
- le paquet privé `.local-proofs/recette-r1/corpus-synthetique-r1-<empreinte>.zip`.

Ce paquet est construit depuis les textes de développement versionnés. Il contient deux dossiers de huit DOCX DCE, `v1` et `v2`, une note distincte `entreprise/methode.docx`, un manifeste d’empreintes et une consigne. La note entreprise ne doit pas être importée dans le DCE acheteur. Il ne contient ni secret ni donnée réelle. Il est reproductible dans l’environnement de dépendances figé ; l’identité des octets entre versions différentes de python-docx n’est pas démontrée. Un paquet déjà présent et modifié est refusé, pas écrasé. Ne pas supprimer le profil ni les volumes pour recommencer une recette.

## Parcours utilisateur — navigateur et gestionnaire de fichiers

Les étapes suivantes ne demandent aucune commande console, requête SQL ou API manuelle.

1. **Connexion Patron.** Ouvrir l’application et renseigner les identifiants du fichier privé. Enrôler son application d’authentification, confirmer le code TOTP puis le contexte entreprise/rôle. Ne pas publier le secret TOTP ou les codes de récupération.
2. **Affaire.** Créer une nouvelle Affaire synthétique, périmètre « Lot unique », référence `1`, origine manuelle avec motif explicite. Pour une reprise, sélectionner l’Affaire existante au lieu d’en créer une autre.
3. **Consultation.** Depuis l’espace DCE, déclarer une consultation synthétique, relire sa fiche puis confirmer son rattachement à l’Affaire avec un motif. Cela n’admet pas de DCE implicitement.
4. **Premières pièces.** Décompresser le paquet avec le gestionnaire de fichiers. Sélectionner uniquement les huit DOCX du dossier `v1` dans « Document DCE », puis utiliser le bouton d’admission. Ne pas transférer le ZIP regroupant les deux versions. Attendre le traitement ; les pièces non classifiées et les inconnus restent visibles.
5. **Comptes de recette.** Inviter deux personnes synthétiques, choisir explicitement le profil opérationnel Responsable et faire accepter chaque invitation avec son propre mot de passe. Chacune enrôle son propre TOTP. Aucun email réel n’est envoyé par la recette. Une invitation ou un compte actif n’attribue pas l’Affaire.
6. **Affectations.** Le Patron choisit séparément le Préparateur et le Conducteur, les dates, l’Affaire et les droits nécessaires dans les contrôles natifs. Relire le résultat et l’historique. Ne jamais donner de droits financiers au Collaborateur. Le Conducteur peut être affecté sans qu’une passation soit déjà disponible.
7. **Rectificatif.** Sur une nouvelle Affaire de recette ayant reçu V1, le Patron sélectionne les huit fichiers `v2`, choisit « Rectification », relit le prédécesseur et sa révision, motive et confirme le remplacement. Ne pas réimporter V1 sur une Affaire déjà passée à V2. V2 introduit des titres explicites et un inventaire rédigé en annexe ; elle ne corrige pas rétroactivement V1 et ne constitue pas une pièce de prix.
8. **Relecture humaine.** Après traitement, relire les textes, lots et références des signaux sur la carte d’engagement. Confirmer un signal seulement après sa relecture exacte. Ces confirmations ne prouvent ni présence des justificatifs, ni validité, ni conformité, ni accord de décision.
9. **Bibliothèque et préparation.** Le Patron déclare une fiche entreprise synthétique et ajoute la note du paquet en choisissant le type « Note de méthode ». Les identifiants de cette fiche sont des données de développement, pas un enregistrement officiel. Après scan, la pièce reste `PENDING` : relire son contenu et son empreinte avant de choisir explicitement un résultat de vérification interne. Sans décision humaine, ne pas la tenir pour validée. Une version de capacité ne rattache que les pièces cochées ; changer de capacité retire ce choix. Une pièce devenue invalide peut être décochée, mais ne peut pas être nouvellement sélectionnée. Une note ne prouve ni assurance, qualification, disponibilité ou engagement, et n’est pas exportée automatiquement en annexe. Comme Préparateur, confirmer son contexte, sélectionner l’Affaire, utiliser « Reprendre ma préparation » puis « Relire ma préparation » et le démarrage sourcé proposé par le serveur. Aucun UUID de package n’est à inventer. Les tâches de l’Affaire restent historiques ; leurs résultats ne valent pas traitement des nouvelles sources. Compléter tâches, manques et contributions explicitement. Un brouillon technique généré reste soumis à revue. Quand le plan comporte des sources entreprise manquantes, rédiger les contributions et leurs manques puis choisir « Enregistrer le brouillon de travail ». Ce brouillon est versionné, restauré à la réouverture de la même préparation et marqué « non admissible ». Il ne peut pas être soumis à une revue formelle ni utilisé pour un pli. Le bouton de création formelle reste bloqué. Un plan inconnu ne devient pas une réponse complète.
10. **Chiffrage privé.** Comme Patron, cliquer « Ouvrir un chiffrage ». Créer un brouillon ou sélectionner un chiffrage existant dans la liste puis l’ouvrir. Renseigner uniquement des valeurs déclarées synthétiques. Un coût absent reste absent ; il n’est pas à remplacer par zéro pour obtenir une marge. La publication est un acte séparé qui fige la révision relue et ne produit pas de pièce de prix acheteur. Après relecture du publié, l’administrateur peut préparer un aperçu privé : cocher les seules ventes souhaitées, renseigner lot et libellé acheteur, laisser HT/prix unitaire inconnus si non établis, puis calculer. Relire les manques et l’empreinte. Modifier une saisie retire l’ancien aperçu. Cet aperçu n’est pas sauvegardé après rechargement et ne produit ni pièce téléchargeable ni acte de publication.
11. **Reprise.** Recharger la page, confirmer le contexte, sélectionner la même Affaire et retrouver le chiffrage dans la liste. Le publié se rouvre en lecture seule. Le Préparateur retrouve sa préparation depuis les références serveur. Si un acte affiche `UNKNOWN`, utiliser sa reprise exacte ; ne pas supposer son échec ni créer un deuxième acte équivalent.

## Frontière de la démonstration actuelle

Ce chemin est raccordé jusqu’à la préparation, au brouillon de travail sourcé avec manques sauvegardés et restaurés, au chiffrage privé publié et à leur reprise locale. Le nouveau paquet déterministe est vérifié par parsing Word, empreintes et classifieur natif ; son admission complète dans une nouvelle Affaire n’a pas été rejouée dans cette passe. Le passage natif V1/V2 antérieur utilisait des DOCX privés issus des mêmes textes et est distingué dans le relevé.

La réponse acheteur admissible avec justificatifs complets, la pièce de prix publiable, le pli exact, les actes Patron/P5 et la suite Conducteur/exécution/clôture doivent encore être parcourus dans R1. Leur présence dans les menus ne les rend pas qualifiés. Le choix de construction de la pièce de prix est toujours ouvert ; les coûts, marges et flux privés ne sont pas exportés implicitement. Aucun dépôt externe, conformité présumée, promotion de porte ou GO public.

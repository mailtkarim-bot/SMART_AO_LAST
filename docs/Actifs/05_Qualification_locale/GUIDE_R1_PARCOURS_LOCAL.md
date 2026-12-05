# Guide du parcours local synthétique R1

Guide actualisé le3 décembre2026. Le [plan global](../00_Pilotage_et_audits/SMART_AO_PLAN_GLOBAL_CONCEPTION_REALISATION_CHECKLIST_v0.1.md) porte seul le statut ; ce guide n’annonce pas une clôture R1. Les preuves et défauts sont dans le [relevé unique](RECETTE_UTILISATEUR_R1_2026-11-13.md).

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

Le paquet courant contient33 fichiers sources manifestés : les17 anciens DOCX sont conservés, deux jeux distincts `reference-v1/` et `reference-v2/` contiennent chacun RC, CCAP, CCTP, inventaire, CRT.xlsx et DPGF.xlsx ; `entreprise/` contient aussi deux sources de prix déclarés et une proposition de méthode. `reference-sources.json` expose les hypothèses de développement. Aucun de ces fichiers n’est une pièce réelle. Décompresser le paquet : ne jamais importer le ZIP global ni les pièces entreprise dans le DCE.

Pour la recette native courante, importer les six fichiers de `reference-v1`, puis les six de `reference-v2` comme rectificatif explicite. V1 conserve volontairement un intitulé RC insuffisant ; V2 le clarifie, sans reclasser V1 ni transférer ses confirmations. Le scénario V2 comporte des consignes XLSX explicites et une échéance2099 purement synthétique. Les confirmations humaines restent nécessaires. Les cellules CRT B5:B7 et DPGF F7:H7/H9 restent vides jusqu’à la rédaction/liaison explicite. Les fichiers `entreprise/reference-prix-vN.xlsx` sont des sources C08, jamais des cadres acheteur. Aucun accord ou montant réel n’est prérempli.

Une installation distincte est disponible par `python3 scripts/local_acceptance.py --instance r106 --http-port 5175 --postgres-port 55450`. Elle conserve son propre profil privé sous `.local-proofs/recette-r1/instances/r106/`. Ne pas supprimer le profil ou les volumes pour reprendre. La reproductibilité des octets est testée avec les dépendances installées ; elle n’est pas revendiquée entre versions de bibliothèques. Un paquet existant altéré est refusé, jamais écrasé.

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
10. **Chiffrage privé.** Comme Patron, cliquer « Ouvrir un chiffrage ». Créer un brouillon ou sélectionner un chiffrage existant dans la liste puis l’ouvrir. Renseigner uniquement des valeurs déclarées synthétiques. Un coût absent reste absent ; il n’est pas à remplacer par zéro pour obtenir une marge. La publication est un acte séparé qui fige la révision relue et ne produit pas de pièce de prix acheteur. Après relecture du publié, l’administrateur peut préparer un aperçu privé : cocher les seules ventes souhaitées, renseigner lot et libellé acheteur, laisser HT/prix unitaire inconnus si non établis, puis calculer. Relire les manques et l’empreinte. Modifier une saisie retire l’ancien aperçu. Le calcul seul reste éphémère ; utilisez l’enregistrement privé ci-dessous pour conserver ses octets. Il ne vaut pas publication commerciale.
11. **Versions privées de prix.** Comme Patron administrateur, après le calcul, utiliser « Enregistrer le brouillon privé ». Attendre la confirmation d’enregistrement et sa relecture. Le contenu et les manques sont conservés dans une version privée. Le catalogue « Versions privées de prix » permet de choisir puis ouvrir une version de l’Affaire sans saisir d’UUID ni rouvrir son chiffrage. Pour modifier, relire une version, ouvrir le publié souhaité, cocher les ventes et renseigner les textes puis enregistrer une version supplémentaire. Ouvrir le choix de catalogue avant d’enregistrer ; un échec de lecture conserve le dernier document réellement ouvert. « Préparer un nouveau brouillon privé » est l’action explicite pour démarrer un autre document. Le bouton de téléchargement vérifie le SHA-256 avant de demander le fichier `prix-prive-vN.json` au navigateur. Ce JSON est un brouillon privé de préparation, pas un format de remise acheteur qualifié, une pièce admise du pli ou une validation de prix. HT/prix unitaire absents restent UNKNOWN ; aucun accord n’est transféré.
12. **Acte Patron sur le prix.** Depuis une version ouverte, demander la relecture commerciale. Elle est refusée si le prix HT, les unités ou les montants sont inconnus, ou si la source/version a changé. Sur une relecture complète, contrôler les octets et leur empreinte, saisir le motif et cocher personnellement la confirmation avant d’enregistrer la libération. Un reçu et un historique sont consultables ; après perte de réponse, reprendre le même acte. Toute modification exige une nouvelle relecture. Cet acte reste distinct de l’admission au pli et de P5 ; il ne transmet aucun flux, coût ou marge privés.
13. **Reprise.** Recharger la page, confirmer le contexte, sélectionner la même Affaire et retrouver le chiffrage dans la liste. Le publié se rouvre en lecture seule. Les versions privées de prix se retrouvent dans leur catalogue après rechargement, même sans chiffrage ouvert. Le Préparateur retrouve sa préparation depuis les références serveur. Si un acte affiche `UNKNOWN`, utiliser sa reprise exacte ; ne pas supposer son échec ni créer un deuxième acte équivalent.

14. **Retrouver la préparation côté Patron.** Dans Revue ou Dépôt, « Retrouver les préparations de l’Affaire » affiche les20 préparations récentes avec leur DCE courant/historique et leur révision. Choisir la préparation dans la liste ; aucun UUID n’est à recopier. Dans Revue, charger ensuite les brouillons/revues et constater les manques. Si la lecture est refusée après expiration MFA, renouveler le step-up puis relancer la lecture ; aucun accord n’est créé.
15. **Choisir les sources du pli.** Dans Dépôt, relire les snapshots transmis, leur manifeste et leur SHA, puis choisir le snapshot exact. Relire les prix libérés et sélectionner l’acte voulu séparément. Les listes ne choisissent aucune source automatiquement. Changer de préparation retire réellement les deux choix, même en revenant à la première. Sans snapshot ou acte courant, les manques restent affichés. Préparer le paquet conserve les revues et portes existantes. Le prix sélectionné apparaît comme `buyer-price.json` avec son SHA et sa taille ; ce JSON n’est pas présumé conforme au format demandé par l’acheteur. Revoir le manifeste et enregistrer P5 sur son SHA exact avant tout export local. Après remplacement de source, l’ancien export est refusé ; nouvelle revue/acte et nouveau paquet sont nécessaires, sans reprise de P5.

### Reprise d’un acte de prix après réponse incertaine

Après une réponse perdue, ne pas confirmer un nouvel acte. Vous pouvez quitter le panneau puis retrouver la même version privée dans le catalogue : « Réessayer le même acte du Patron » reprend la commande et les empreintes d’origine, sans recopier la décision sur une autre version. Cette mémoire dure tant que l’application reste ouverte. Un changement d’Affaire, session, version ou empreinte ne propose pas cette intention dans la nouvelle portée.

Si le nouvel essai est refusé par l’accès/MFA alors que le premier résultat reste inconnu, les octets commerciaux sont masqués et l’intention est conservée. Renouveler l’accès puis reprendre la même intention ; le refus d’accès ne prouve pas l’échec du premier acte. Un refus métier définitif impose au contraire une nouvelle lecture. Après fermeture/rechargement complet de l’application, relire l’historique serveur des actes avant toute nouvelle décision : aucune persistance de l’intention dans le stockage navigateur n’est revendiquée. Ces étapes ne libèrent aucun prix réel sans décision humaine propre à ses octets.

### Contrôler le format du prix dans le pli exact

Dans le contrôle final, relire les sources et la rubrique « Formats demandés et pli exact ». Une consigne RC explicite visant le fichier de prix est comparée uniquement au prix libéré du manifeste : format différent, fichier absent ou source obsolète restent visibles. JSON peut concorder avec une demande JSON explicite, mais cela ne donne ni conformité ni P5. « Excel », les formulations ambiguës et les autres cadres financiers ne sont pas convertis ou assimilés automatiquement.

Le fichier buyer-price.json ne remplace pas un cadre DPGF acheteur natif. La production DPGF native est codée et testée depuis le02/12 ; sa recette navigateur complète et les montants du pilote réel restent distincts. Aucun ZIP ne vaut offre conforme. La présence d’un écart ou d’un UNKNOWN ne doit pas être masquée par une ancienne autorisation : après remplacement, relire les sources et reconstruire selon les actes exigés.

## Frontière de la démonstration actuelle

Ce chemin est raccordé jusqu’à la préparation, au brouillon de travail sourcé avec manques sauvegardés et restaurés, au chiffrage privé publié, aux versions privées de prix et à leur reprise locale. Le nouveau paquet déterministe est vérifié par parsing Word, empreintes et classifieur natif ; son admission complète dans une nouvelle Affaire n’a pas été rejouée dans cette passe. Le passage natif V1/V2 antérieur utilisait des DOCX privés issus des mêmes textes et est distingué dans le relevé.

Les raccordements préparation/snapshot/prix et le prix commercial dans le manifeste/P5/ZIP sont codés et testés. La réponse acheteur admissible, les actes humains et le pli exact de cette Affaire doivent encore être parcourus nativement, puis la suite Conducteur/exécution/clôture. Leur présence dans les menus ne les rend pas qualifiés. Le positif natif avec les octets commerciaux libérés reste ouvert ; les coûts, marges et flux privés ne sont pas exportés implicitement. Aucun dépôt externe, conformité présumée, promotion de porte ou GO public.


### Relecture de l’exigence pendant la rédaction

Dans le plan de réponse ou une contribution, « Relire le texte acheteur » demande seulement l’extrait exact de cette exigence. La lecture applique les droits DCE de l’Affaire, vérifie sa version et sa provenance, puis affiche l’extrait ; elle ne recopie rien dans la contribution et ne valide ni preuve ni couverture. Si l’extrait est inconnu, remplacé ou dépasse la limite de lecture, UNKNOWN reste visible. Ne pas remplacer cette absence par une reformulation inventée. La lecture globale DCE conserve son ancien contrat sans texte.

Le curseur de développement est uniquement dans le plan global : R1-01 à R1-06. Ce guide ne constitue pas un second statut d’avancement.


### Pièce de candidature de travail et réponse v3 —22 novembre

Dans Entreprise, choisir « Pièce de candidature non financière ». Le libellé et le fichier restent obligatoires ; l’échéance documentaire peut rester vide et sera UNKNOWN. Le délai technique de téléversement est distinct et ne devient pas la validité du document. Les formats annoncés sont PDF, DOCX et XLSX ; le TXT n’est pas pris en charge par le contrôle serveur et a été retiré du sélecteur.

La source synthétique `backend/tests/fixtures/r1_enterprise/dc1.txt` décrit une fiche DC1 de travail, sans valeur officielle, avec signature, pouvoirs et dates inconnus. Pour la recette native, la version Word standard est conservée localement dans `.local-proofs/recette-r1/dc1-synthetique-r1-office.docx`. Son import réussi ne l’a pas validée : elle reste PENDING, sans validité présumée ni utilisation automatique comme preuve.

Le Préparateur retrouve la réponse de travail v3 dans sa préparation courante :29 rubriques,27 textes proposés et29 manques. Après reload, reprendre la préparation depuis les références serveur et ouvrir le Wizard ; les champs sauvegardés sont restaurés. La fixture `backend/tests/fixtures/r1_enterprise/reponse_lot1_dce_v2.json` conserve les propositions par extrait acheteur exact. Les deux rubriques réservées au Patron restent à instruire, sans contenu économique ni opération externe. Le brouillon conserve l’étiquette non admissible ; aucune revue ou transmission formelle n’est déduite de l’enregistrement.

## Parcours de référence r106 — sources et actes distincts

Ces étapes utilisent uniquement l’instance et les pièces synthétiques de recette ; elles ne créent aucun accord sur le pilote réel. Le [relevé R1-06](R1_06_LIVRAISON_LOCALE_2026-12-02.md) distingue ce qui a été observé de la chaîne encore ouverte. Aucun SQL métier ou identifiant extrait de la base n’est nécessaire.

1. Patron : créer l’Affaire et sa consultation déclarées de recette. Inviter deux collaborateurs, accepter les invitations et connecter chaque compte dans son propre contexte navigateur. Affecter explicitement le Préparateur et le Conducteur avec les seuls droits utiles. Une invitation ne crée pas l’affectation. Les comptes de recette ont le profil serveur RESPONSABLE ; leurs actions diffèrent par affectation. Aucun droit financier n’est transmis au Conducteur.
2. Admettre les six pièces `reference-v1`, lire ses manques, puis importer `reference-v2` comme rectificatif. Relire le DCE courant et confirmer seulement les citations exactes dans la carte d’engagement. Les six pièces lisibles et sept confirmations rendent la préparation de référence READY ; elles ne prouvent pas l’exhaustivité du DCE. Ne pas reclasser V1 ou transférer ses actes.
3. Préparateur : relire et démarrer la préparation courante, générer le document technique, composer le plan complet avec « Consigne acheteur — DCE exact » pour les consignes du RC/CCAP. Rédiger les contributions et leurs manques ; les faits entreprise restent UNKNOWN. Les éléments économiques sont réservés au Patron. Patron : retrouver la préparation par le sélecteur, relire le brouillon exact et enregistrer une revue propre à son SHA.
4. Préparateur : choisir ce brouillon, lire les cadres XLSX, sélectionner CRT.xlsx et lier B5 à Méthodologie, B6 à Planning, B7 à Risques. Les autres cellules restent intactes. Confirmer ces choix et créer le classeur. Patron : télécharger/vérifier et relire ce nouveau XLSX, demander puis décider sa revue distincte. Préparateur : sélectionner le XLSX, créer le snapshot et le transmettre. Après conflit de révision, relire le package avant une nouvelle intention ; aucun double effet n’est déduit d’un message.
5. Patron : créer le brouillon financier de cette Affaire, importer `entreprise/reference-prix-v2.xlsx`, relire le batch puis commiter sa seule ligne valide. Vérifier3u/360EUR et publier. Les autres catégories restent UNKNOWN. Déclarer explicitement le prix unitaire120EUR HT et le lot1 dans l’aperçu privé ; choisir « Préparer la DPGF native avec ces prix ». Inspecter DPGF.xlsx et lier F7/quantité, G7/unitaire HT, H7/total de ligne, H9/total de sélection. Télécharger/vérifier, relire les cellules et enregistrer un acte natif distinct. L’accord CRT ne libère pas ce fichier.
6. Patron : traiter les points critiques et préparer les douze axes avec notes/actions pour les inconnus ; la revue nécessite une nouvelle justification et une nouvelle confirmation. La décision motivée sur la carte reste un acte distinct lié à ses références gelées. Les décisions positives utilisées par l’ingénieur dans r106 sont marquées **GO de recette uniquement**, jamais GO public ou accord réel.
7. Dans le pli, retrouver la préparation, relire et choisir le snapshot transmis et l’acte XLSX de prix courant. Préparer puis relire le manifeste et le contrôle final ; UNKNOWN, pièces sans lien, signature et pouvoirs restent visibles. L’autorisation P5 et l’export local sont distincts ; ne pas saisir de preuve de dépôt ou demander une signature externe pour cette recette. Après remplacement, reconstruire et revoir les nouvelles sources, sans reprendre les accords anciens.

Pour reprendre un pli après fermeture/rechargement : se connecter, valider le MFA et le contexte, sélectionner l’Affaire puis ouvrir Dépôt. « Retrouver les plis de l’Affaire » relit les20versions les plus récentes. Choisir le pli dans « Pli existant à reprendre » remplit sa référence et sa version ; aucun UUID n’est à rechercher hors interface. Relire ensuite son manifeste et « Contrôler les pièces du paquet exact ». Un acte P5 historique n’est affiché qu’après lecture serveur ; l’export n’est pas présumé. Une autre sélection retire les preuves/export affichés et écarte les réponses tardives de l’ancien pli. La liste reste bornée à20 ; les sources du pli choisi doivent toujours être recontrôlées avant usage.

Une absence de scanner bloque normalement l’import : l’ingénieur doit rétablir le service, pas changer le filtre. Le renouvellement d’accès doit relire le CSRF courant avant de rejouer le même POST MFA ; un facteur absent ou un refus serveur ne sont jamais contournés. L’ingénieur a une autorisation MFA limitée aux comptes techniques r106 ; elle ne s’étend pas au pilote réel.

## Pièce de prix dans le cadre DPGF natif

1. Comme Patron administrateur, ouvrir un chiffrage publié de l’Affaire. Déclarer les seules ventes souhaitées, lot/libellé acheteur, nature HT et prix unitaire ; calculer l’aperçu privé et relire les manques. Choisir « Préparer la DPGF native avec ces prix » : ce choix ne génère ni accord ni fichier libéré.
2. Dans « DPGF native · versions et revue », relire les cadres reçus, choisir explicitement celui du lot et l’inspecter. Les repères de cellules et formules sont lus, pas exécutés. Le choix d’un cadre ne confirme pas son adéquation.
3. Rattacher les cellules vides aux lignes de prix et au type de valeur. Pour un sous-total, choisir explicitement ses lignes ; sans groupe, le total porte sur les seules lignes de la sélection. Les références répétées ou étrangères sont refusées. Les formules et leurs entrées restent protégées. Générer puis relire la version exacte. Une valeur inconnue reste vide et signalée, jamais zéro.
4. Télécharger et vérifier le XLSX exact, puis l’ouvrir et le relire. Contrôler aussi les lignes hors liaisons, la devise, les formules source et le format acheteur : couverture/conformité demeurent UNKNOWN. Sans manques sélectionnés et avec source courante, saisir le motif et confirmer l’acte natif propre à cette version. Aucun acte JSON/CRT n’est copié.
5. Dans le pli, relire les prix libérés et choisir l’acte natif affiché XLSX. Relire le manifeste : `buyer-price.xlsx`, SHA/taille exacts. P5 est un autre acte portant sur ce manifeste. Après remplacement de source, produire/revoir une nouvelle version native, son acte et le nouveau paquet ; l’ancien P5 ne revient pas.
6. En cas de réponse perdue, reprendre la génération ou l’acte conservé, sans nouvelle saisie d’accord ; retrouver la pièce attendue ou l’historique. Cette mémoire dure pendant la navigation app, pas après rechargement complet : relire l’historique serveur après redémarrage. Aucun export n’est un dépôt externe.

Limites natives actuelles : EUR sans conversion, cellules vides explicites, arithmétique locale/sommes scalaires et métadonnées passives reconnues, formules source conservées sans recalcul, précision Excel bornée. Un autre cadre/devise/formule doit rester refusé ou à qualifier. Les montants absents du pilote réel ne sont pas fabriqués pour poursuivre le développement.

## Du pli exact à la clôture

1. Après le P5 propre au pli courant et une attribution réellement sourcée, le Patron sélectionne ce pli dans la passation, rapproche explicitement ses engagements techniques et le contrat, puis publie la revue opérationnelle. P7 ne vaut pas ordre de service.
2. Le Responsable affecté relit le document technique exact et les manques, puis accuse réception de cette seule version. Le ZIP et les données financières restent privés.
3. Chaque changement référence la passation exacte ; applicabilité, impacts et actions sont des déclarations humaines distinctes. Sans source courante, arrêter la nouvelle action et reprendre les sources.
4. Dans le dossier de clôture, relire actions, réception, réserves et paiement déclaré avec leurs preuves ; UNKNOWN ne vaut ni réception acquise ni encaissement certain.
5. Après remplacement du prix natif, l'ancien pli est à revoir : nouvelle DPGF, libération, P5 et passation avec relecture propre. Les anciens reçus/actions restent historiques ou à revoir ; ils ne sont pas transférés. La recette intégrée services/HTTP du02/12 est qualifiée ; la démonstration complète à l'écran appartient à R1-06.

## Sauvegarde et exercice de restauration locale — opérateur technique

Ces commandes ne sont pas des gestes métier et ne modifient aucune porte. Fermer les formulaires en cours avant la sauvegarde : le backend et ses workers sont brièvement arrêtés, puis les seuls conteneurs précédemment en marche redémarrent. La base et les volumes ne sont ni supprimés ni réinitialisés.

```bash
make recette-sauvegarde
python3 scripts/local_recovery.py verify CHEMIN_PRIVE_DU_PAQUET
python3 scripts/local_recovery.py restore-check CHEMIN_PRIVE_DU_PAQUET
```

Remplacer le chemin par celui affiché par la sauvegarde, sous `.local-proofs/recette-r1/backups/`. `verify` contrôle seulement les fichiers et leurs empreintes. `restore-check` restaure dans un PostgreSQL temporaire sans port ni réseau externe, compare les données et sources, puis supprime cette seule cible. Il ne remplace jamais l'installation courante et ne prétend pas tester l'interface. Aucune restauration en place n'est proposée.

Conserver le paquet privé et les images Docker indiquées dans son manifeste : l'exercice refuse de télécharger une image manquante. Le paquet contient le profil chiffrant et les données privées ;0600/0700, hors Git et partage, sans chiffrement de paquet ajouté. Ne pas supprimer le profil courant ni les volumes pour reprendre. Après redémarrage, retrouver le contexte, la même Affaire et l'historique ; réauthentification et nouvelle MFA peuvent être nécessaires.

## Installation de recette distincte

Pour vérifier un démarrage neuf sans réinitialiser l'installation conservée :

```bash
python3 scripts/local_acceptance.py --instance r106 --http-port 5175 --postgres-port 55450
```

Le profil et les secrets sont créés sous `.local-proofs/recette-r1/instances/r106/`, avec une base et des volumes propres. L'application est sur `http://127.0.0.1:5175`. Reprendre ensuite avec `python3 scripts/local_acceptance.py --instance r106` : les ports enregistrés sont réutilisés ; leur changement est refusé. Les ports de l'installation conservée et de la base de tests sont réservés. Ne pas mélanger les profils navigateur des installations : les cookies peuvent être partagés entre ports d'un même hôte.

Pour sauvegarder cette installation nommée, utiliser `python3 scripts/local_recovery.py --instance r106 backup`. Aucun dossier, accord, second facteur ou affectation n'est prérempli. Consulter ses propres identifiants privés, se connecter, puis enrôler personnellement TOTP dans l'interface. Les codes et URI MFA restent hors du chat et des fichiers de preuve. La recette des invitations et des trois rôles suit les gestes du guide, sans SQL métier.

Sur la machine qualifiée le02/12, deux scanners ClamAV ne sont pas maintenus simultanément en raison de la mémoire disponible. Le démarrage neuf a été vérifié avec son scanner réel, puis le scanner de l'installation d'origine a été rétabli. Le scanner de `r106` est arrêté : l'accès de connexion reste disponible, mais aucune admission de document n'est qualifiée dans cet état. Avant une recette DCE sur cette instance, l'opérateur doit organiser à nouveau l'alternance des scanners. Ne pas interpréter la disponibilité de la page de connexion comme une admission DCE prête.


## Reprise qualifiée du parcours R106 —05/12

Le scénario logiciel a été parcouru jusqu’à la sortie déclarée avec une réserve ouverte, sans console ni SQL métier. Il utilise une consultation de référence déclarée ; le pilote réel FILIERIS et ses justificatifs restent distincts. Pour le retrouver, choisir l’Affaire « R1-06 — parcours de référence déclaré » dans la recette5175. Ne pas recréer les actes pour consulter le résultat.

1. Patron : retrouver le pli v2 dans « Retrouver les plis » puis relire son manifeste et le contrôle final. Le prix remplacé exige une nouvelle DPGF, sa libération propre et un nouveau P5 même si les montants sont identiques.
2. Passation : relire les sources ; la v2 liée au pli reconstruit montre ses manques et sa référence contractuelle de scénario, sans signature réelle. Conducteur affecté : relire cette seule passation et son document technique, puis retrouver son reçu WITH_GAPS. Aucun prix ni ZIP financier transmis.
3. Changements : « Relire les changements et sources ». Revue et action sont reliées au nouveau contexte ; l’origine historique demeure visible. La réalisation C5 et les impacts sans sources restent UNKNOWN. Un conflit409 de sources impose une relecture et un consentement frais ; aucune répétition automatique d’acte.
4. « Réception, réserves et paiement » : réception de scénario avec réserve, réserve documentaire encore ouverte, cycle sans facture/encaissement, puis « Sortie et REX ». La sortie indique explicitement que l’obligation reste ouverte ; elle ne prouve aucun effet juridique ni solde.
5. Après expiration : se reconnecter, valider MFA et confirmer le contexte. Relire le dossier avant un acte. Un formulaire préparé avant interruption n’est pas une preuve d’enregistrement.

Le logiciel ne fournit pas les pièces entreprise réelles, une signature, une attribution ou un paiement. Absence d’engagement A1 sourcé : aucun impact C3 attribué artificiellement. La suite est le gel de cette version et sa recette utilisateur avec ces limites, pas une nouvelle variante de qualification de la même chaîne.

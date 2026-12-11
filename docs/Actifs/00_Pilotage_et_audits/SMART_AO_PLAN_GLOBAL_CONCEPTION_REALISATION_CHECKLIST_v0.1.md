# SMART AO — Plan de codage et de livraison

**Révisé le :** 11 décembre2026, backend validé installé, reprise et gel local vérifiés ; R2 clos localement avec réserves, R3-01 actif sans GO public.
**État :** R1/R2 qualifiés techniquement en local avec réserves ; R3-01 actif ; nouvelles admissions, dossier réel et production non qualifiés.
**Jalon actif :** R3 — exploitation locale encadrée, en développement ; R2 clos dans son périmètre de lecture/reprise avec réserves.
**Seule livraison active de développement :** R3-01 — diagnostic opérateur et reprise contrôlée des traitements DCE en échec.
**Prochaine étape unique :** R3-01 — livrer le diagnostic opérateur et la reprise contrôlée des traitements DCE en échec, avec motifs et refus visibles, sans réécriture de l’historique ni effet externe ni GO public.

Ce plan est l’unique statut opérationnel. Les trois cahiers v3.1 définissent les exigences ; les recettes datées prouvent des comportements sur une version ; Basic Memory reflète ce plan. Un chapitre du cahier ou un test réussi ne signifie pas qu’une fonction est livrée à l’utilisateur. Aucune mesure vérifiée ne permet d’annoncer « 100 % codé ».

## Curseur de réalisation — à conserver à chaque reprise

**Curseur actif de développement : R3-01. R2-03 qualifié localement après installation et gel de063fa9a, réserves d’admission et d’exploitation conservées. R2-02 qualifié localement le11/12 sur le parcours réel à manques, sans prix ou accord inventé. R2-01 qualifié localement le10/12 ; vues et reçus exacts retrouvés dès ouverture et après rechargement, avec refus réels conservés. R1-06 est clos techniquement avec réserves le05/12, sur instruction de statuer localement et cadrer R2.** R1-05 est qualifié côté logiciel par une chaîne native complète services/HTTP/PostgreSQL et composants ; la chaîne navigateur des trois rôles a atteint la sortie déclarée le05/12 sur le scénario R106 avec réserve ouverte ; son gel et sa recette opérateur sont vérifiés ; l’acceptation formelle Owner du dossier réel reste distincte. R1-04 est livré côté logiciel natif dans les limites du relevé02/12 ; aucun prix ou pli réel n’est déclaré accepté. R1-03 est qualifié au niveau logiciel par composants/HTTP/PostgreSQL ; aucun prix réel du pilote n’est libéré et sa recette commerciale reste ouverte. R1-02 reste non clos pour la recette formelle du dossier réel : les sources et preuves entreprise manquantes ne sont pas réputées acquises. Le déplacement du travail de code suit le recentrage Owner du29/11 ; il ne valide pas le dossier réel. Ce repère décrit le travail restant de R1, pas un pourcentage du logiciel. Une étape ne passe à « validée » qu’après son résultat utilisateur ; du code ou un test intermédiaire ne déplace pas le curseur.

| Ordre | État | Résultat métier à obtenir | Condition pour passer à la suivante |
|---|---|---|---|
| R1-01 | VALIDÉ LOCAL — RÉDACTION NON LIBÉRABLE | Rédiger le CRT acheteur réel, avec références et manques compréhensibles | Cinq rubriques sauvegardées, fichier exact et texte retrouvés côté Patron, demande de relecture de rédaction enregistrée ; aucune source inconnue promue. La revue formelle C10 reste distincte |
| R1-02 | EN ATTENTE DOSSIER — NON CLOS | Traiter la relecture humaine puis préparer la revue formelle et son snapshot exact | Observations et sources qualifiées sans accord hérité ; snapshot/transmission formels seulement après leurs prérequis, avec actes et reçus exacts |
| R1-03 | QUALIFIÉ LOGICIEL — RECETTE RÉELLE OUVERTE | Relire et libérer le prix commercial versionné | Données de prix réelles fournies ou hypothèses déclarées, octets relus, acte humain distinct et retrouvé |
| R1-04 | LIVRÉ LOCAL — NATIF ; RECETTE RÉELLE OUVERTE | Construire le pli exact et le reconstruire après remplacement | Manifeste/ZIP exact, nouveau P5 autorisé humainement, aucun accord ancien transféré |
| R1-05 | QUALIFIÉ LOCAL — SCÉNARIO UI À MANQUES | Suivre la même Affaire de la passation à la clôture | Conducteur, engagements, changements/actions, réception/réserves/paiement déclaré, confidentialité vérifiée |
| R1-06 | CLOS TECHNIQUE LOCAL — AVEC RÉSERVES | Livrer la version locale reproductible | Installation, trois rôles, reprises, contrôles d’intégration et limites acceptées |

**Règle de reprise :** lire le curseur actif R2 ci-dessous, le dernier résultat et le prochain travail précis avant de coder. À chaque compte rendu : « curseur avant → curseur après », résultat obtenu et obstacle exact. Si une donnée/validation Owner manque, la nommer sans déclarer l’étape terminée ni refaire le code déjà livré. Une modification de ce tableau et de la prochaine étape se fait ensemble, dans ce seul plan et son miroir.

**Recherche autonome du 28/11 :** trois PDF techniques officiels URA/Legrand récupérés, contrôlés par signature PDF et SHA-256, conservés en preuves privées avec URLs. Ils restent candidats, sans fait entreprise ni conformité déduite. PLACE refuse l’accès direct ; DC1/DC2 officiels refusent le téléchargement HTTP403. Essai de lecteur DOC temporaire isolé : montage illisible, aucune lecture revendiquée. Aucun statut source, CRT, accord ou porte modifié. Curseur R1-02 → R1-02. Voir `R1_02_RECHERCHE_SOURCES_PUBLIQUES_2026-11-28.md`. Suite : les deux DOC sont désormais lisibles en texte auxiliaire via lecteur isolé stdin ; originaux SHA inchangés, statuts natifs toujours inchangés. AE par lot et attestation de visite identifiés ; faits entreprise/signatures restent manquants. Incohérence IP55/IP40 de la fiche114001 signalée, sans produit retenu.

**Résultat natif du 28/11 — lectures DOC raccordées :** AE185fragments et attestation11fragments enregistrés via le dispatcher existant, SHA source/repères de lignes, statut REVIEW_REQUIRED. Rejeu exact des deux commandes sans doublon. Préparation BLOCKED ; CRTv1/r3/note historique inchangés, contexte courant désormais différent : nouvelle version et relecture nécessaires. Zéro snapshot/transmission ;29tests ciblés verts, aucune modification du code produit. Curseur R1-02 → R1-02. Code restant identifié : aucun pour cet enregistrement existant ; preuve manquante : lecture complète/cases/signatures et cinq autres pièces ; faits entreprise UNKNOWN. Aucun nouvel acte Owner demandé pour v1.

**Preuve de création du CRTv2,28/11 :** les nouvelles lectures AE/attestation sont intégrées aux cinq rubriques du CRT réel. Création préparateur par interface :v2/r1 DRAFT, puis demande distincte v2/r2 REVIEW_REQUESTED. Même texte/SHA relus préparateur et Patron ; champ humain v2 vide et bouton d’enregistrement désactivé. V1/r3/note exacte conservés en historique STALE, sans transfert. Classeur26 089octets ; seules D6/D15/D18/D21/D25 modifiées, autres cellules/styles/fusions préservés et original inchangé. Préparation BLOCKED ;33pièces/7sans lecture complète prouvée ; zéro revue formelle/snapshot/transmission. Code produit et schéma inchangés ; aucun nouvel adaptateur. Curseur R1-02 → R1-02. Acte Owner restant : observations propres à cette v2, non déduites du « continue » ou de la note v1. Preuves dans `R1_02_CRT_V2_RELECTURE_DISTINCTE_2026-11-28.md` ; classeur et lecture exacte privés hors Git.

**Dernier résultat natif,29/11 — observation v2 enregistrée :** l’Owner a explicitement répondu « j'approuve. continue » au CRTv2 exact. Formulation entière enregistrée via le formulaire Patron après MFA et contrôle du même SHA :v2/r3 REVIEWED_WITH_NOTES. Un seul acte v2, note v1 séparée, texte/classeur inchangés.33pièces/7sans lecture complète prouvée, préparation BLOCKED, zéro revue formelle/snapshot/transmission. Deux couvertures RC/CCAP visualisées seulement, sans statut promu ; PDF protégés intacts. **L’acte Owner de rédaction v2 est levé : ne plus le redemander.** Le point restant est documentaire/métier : identité entreprise candidate non fournie (nom/SIREN demandé pour cibler la recherche), justificatifs réels et sources à qualifier ; ni DCE ni fiches fabricant ne prouvent les capacités entreprise. Code produit/schema inchangés ; contrôles UI/histoire/octets positifs. Curseur R1-02 → R1-02, pas de conformité ni porte déduite.

## Recentrage logiciel du29/11 — ne plus confondre données et code

L’Owner demande de distinguer les blocages et de poursuivre le premier chantier réalisable. Les données absentes ne suspendent plus la file de développement ; elles restent visibles dans le dossier réel. L’identité entreprise ne sera pas redemandée comme préalable à ce chantier.

| Constat vérifié | Nature | Traitement |
|---|---|---|
| Identité, équipes, CV/habilitations, produits retenus et moyens entreprise absents | Donnée du dossier | UNKNOWN/manques visibles ; aucune identité ou capacité inventée |
| PDF protégés et lectures partielles | Source/preuve | Protections et REVIEW_REQUIRED conservés ; pas une panne du logiciel |
| Observation CRTv2 déjà enregistrée | Acte reçu | Ne plus demander cet acte ; ne pas le transférer à une autre version |
| Formulaire vide après remplacement de sources, ressaisie des cinq rubriques pour v2 | Fonction manquante du logiciel | LIVRÉ LOCAL : reprise explicite des textes/manques dans le cadre courant inchangé, sans écriture automatique |

**Résultat livré — reprise sans ressaisie :** bouton natif après choix explicite du cadre. Les textes et manques sont copiés sans observation, revue ou écriture ; les sources absentes/remplacées et leurs repères sont vidés ; cadre/régions différents refusés ; saisie en cours et intention incertaine protégées. Preuve native : cinq rubriques v2 reprises dans le formulaire, contenu identique, bureau/mobile ; aucune v3 créée, v2/r3 et deux notes historiques inchangés. Tests : trois régressions rouges, puis947verts/4ignorés sur109fichiers avec deux workers ; build/types/lint verts, Semgrep1.185/22règles/1fichier/0finding. Une exécution générale perturbée avait signalé des délais dépassés ; la relance bornée est la preuve complète retenue. Voir `R1_REPRISE_REDACTION_SANS_RESSAISIE_2026-11-29.md`.

**Ordre fixé à la livraison précédente :** développement R1-02 → R1-03, recette réelle R1-02 toujours ouverte. Les manques du dossier sont conservés, sans nouvelle demande automatique d’approbation. Le parcours de prix a ensuite été qualifié ci-dessous ; le curseur courant fixe désormais R1-04 pli exact, puis R1-05 chantier/clôture et R1-06 livraison locale reproductible. Une fonction existante est vérifiée et corrigée si nécessaire, pas recodée par principe. Aucun pourcentage global ou date de production n’est inventé.

**Cadrage conservé du chantier désormais livré — AS-IS :** le registre versionné et le serveur savent créer une nouvelle version avec le contexte courant et sans accord hérité ; l’interface ne sait pas reprendre la saisie passée. **Risques :** ancienne source réattribuée, cadre différent, note humaine copiée, écriture involontaire ou écrasement d’une intention incertaine. **Insertion :** WorkingBuyerPanel et ses tests ; aucun changement API/schema/gate. **Plan minimal :** action explicite après choix du cadre ; copie texte/manques seulement si cadre exact et régions compatibles ; sources et repères réinitialisés quand ID/SHA absents du contexte courant ; enregistrement/relecture restent des actes séparés. **Tests :** copie sans écriture, CREATE sur contexte courant sans note, source remplacée effacée et sauvegarde bloquée, cadre modifié refusé, intention incertaine protégée, isolement par rôle/périmètre. Tests rouges avant implémentation. OpenDesign Local/CYTD existant consulté ; aucun nouveau prototype ou palette.

## R1-03 — parcours logiciel qualifié du29/11

**Résultat utilisateur livré :** après réponse perdue, quitter/retrouver le même prix conserve la commande de libération exacte, ses deux empreintes, son motif et sa confirmation initiale. Une autre portée ne reprend pas cette intention. Après résultat incertain, un refus d’accès/MFA conserve l’intention sans créer une nouvelle décision et masque le prix ; un refus métier définitif impose une nouvelle lecture. Aucun stockage navigateur persistant, nouvel accord réel ou transfert d’approbation CRT. L’aperçu avec manques, les versions privées, les octets commerciaux filtrés, l’acte et les refus ont été qualifiés ensemble :28tests backend sur base jetable,30ciblés UI puis953verts/4ignorés sur110fichiers. Types/lint/build/diffcheck verts, frontend local reconstruit et bundle identique au build. Semgrep1.185/22règles/4fichiers :0finding ; timeout initial d’une règle sur App résolu par relance ciblée,0erreur finale. Le pilote réel conserve0brouillon prix/0acte prix : ses montants ne sont pas inventés. Preuves et limites : `R1_03_PRIX_VERSIONNE_REPRISE_2026-11-29.md` ; guide de reprise sans console/SQL actualisé.

**Suite :** développement R1-03 → R1-04, sans déclarer le prix réel validé ou le JSON conforme au format acheteur. R1-02 reste en attente des preuves du dossier. Le travail suivant est l’intégration exacte réponse/prix/annexes dans le pli et ses refus de reprise après changement, pas une nouvelle demande automatique d’approbation.

**Cadrage avant correction — AS-IS :** le prix commercial possède aperçu privé sourcé, versions, octets/SHA commerciaux relus, refus des manques, acte Patron et contrôle de source courante. Douze tests applicatifs initiaux verts. Défaut reproduit : l’acte incertain est conservé uniquement dans l’état du panneau ; sa fermeture perd l’intention. Trois régressions rouges après démontage/remontage, isolement de portée et refus repris.

**Risques :** double acte après réponse perdue, confirmation reprise sur autre version/tenant/session, perte des empreintes ou motif réinventé. **Insertion :** mémoire app de même type que les autres intentions, BuyerPriceDraftsPanel et BuyerPriceCommercialReview ; aucun changement API/schema/porte ni données réelles à fabriquer. **Plan minimal :** intention exacte mémorisée avant requête, reprise à la même portée seulement, retrait après reçu exact ou refus définitif ; pas de stockage navigateur persistant ou texte commercial conservé. **Preuves :** tests UI nominal/incertain/refus/portée, chaîne PostgreSQL/API existante complète, contrôle des manques/sources et revue indépendante du prix sans accord CRT. Une reprise d’intention n’est pas une nouvelle approbation. Aucun acte libérant un prix réel n’est autorisé par l’approbation du CRTv2.

## R1-04 — preuve du29/11 avant livraison native

**Résultat livré :** contrôle des consignes explicites « fichier de prix »/« prix commercial », ciblant uniquement RELEASED_BUYER_PRICE. Format JSON observé, demande XLSX en écart ; prix absent signalé, prix obsolète non promu. Ambiguïtés/consignes non confirmées/contradictions restent UNKNOWN. Ni DPGF ni BPU assimilés au JSON, aucun « Excel » complété en XLSX. Types frontend alignés sur XLSX/JSON et libellé prix ajouté au contrôle existant, sans modification des portes.

- [x] Qualifier prix libéré → manifeste/ZIP exact, source remplacée refusée et nouveau paquet sans P5 hérité.
- [x] Coder et tester le rapprochement de format du prix, avec source/ancre/SHA et refus d’inférence.
- [x] Vérifier92tests backend,955frontend verts/4ignorés, types/lint/build/mypy ciblé/diffcheck ; Semgrep1.185/99règles/4fichiers/0finding/0erreur. Runtime local comparé au code ; aucun prix ni pli du pilote créé.
- [x] Produire la pièce de prix native : livré au02/12, voir résultat ci-dessous. **Constat antérieur du29/11, résolu :** le producteur actuel n’exporte que buyer-price.json ; le pilote exige une DPGF Excel et dispose déjà du cadre lot06 (dix formules), sans modification de l’original. Ce n’est pas un justificatif entreprise à demander ni un report Owner.

**Curseur au29/11 : R1-04 → R1-04.** La chaîne JSON seule ne livrait pas le cadre acheteur ; cette preuve datée ne clôturait pas R1-04. Le résultat natif02/12 ci-dessous résout ce manque de code, sans fabriquer le prix réel. Preuves : `R1_04_PRIX_PLI_FORMATS_REPRISE_2026-11-29.md` et preuve privée r104-native-price-template-gap.json. Aucun acte réel, conformité ou GO présumé.

**Cadrage avant correction — AS-IS :** prix libéré déjà lié au manifeste/ZIP exact ; anciens prix/exports refusés après remplacement, nouveau paquet sans P5 repris. Le contrôle de formats ne compare que mémoire/KBIS/conditionnement : le prix est présent dans les fichiers mais sa consigne explicite reste UNKNOWN. Le type frontend omet aussi XLSX déjà accepté par le backend.

**Résultat visé :** sur le pli exact, comparer une consigne littérale sourcée du « fichier de prix »/« prix commercial » à ses seuls octets libérés ; montrer JSON/XLSX différent ou concordance observée, sans assimiler le JSON à une DPGF, compléter « Excel » en XLSX ou attribuer conformité/P5. **Risques :** ancien prix considéré courant, rapprochement d’un autre document financier, ambiguïté/contradiction arbitrée automatiquement, type frontend incomplet. **Insertion minimale :** comparateur de formats existant, contrat de sortie, types/label UI et tests ; aucune migration ou modification des portes. **Preuves :** tests rouges9backend/2UI, prix absent/obsolète, sources/lot non confirmés, ambiguïtés/contradictions/nom de fichier ; puis chaîne exacte manifeste/ZIP/reconstruction et suite pertinente. Sources d’entreprise et approbations CRT restent distinctes de P5.

## R1-04 — réalisation du prix natif

**AS-IS :** le prix JSON et le CRT ne constituent pas la DPGF. Le cadre réel a10formules locales de quantités MOE, dont2matricielles ; aucune ne dépend des cellules de prix entreprise. **Risques :** modifier un prix/formule source, copier une approbation JSON, exposer coûts privés ou exporter un prix périmé. **Insertion :** renderer numérique dédié avec garde de package existante opt-in strict, versions natives/actes séparés append-only, même publication financière source, UI Patron et résolveur de prix du pli. Le CRT conserve son refus de formules.

**Plan minimal :** génération versionnée depuis chiffrage publié et liaisons explicites cellule/source/type de valeur ; cellules inconnues laissées vides avec manques ; formules locales conservées sans exécution, entrées dépendantes non modifiables ; relecture/téléchargement SHA du XLSX ; libération propre puis ZIP sous buyer-price.xlsx ; source remplacée => nouveau natif/acte/paquet. Aucun montant réel fabriqué. **Tests :** renderer rouge avant code, nominal/refus/limites/formules/precision ; PostgreSQL/version/rejeu/rôles/tenant/concurrence/migration/histoire ; UI sans libération automatique ; prix natif exact dans ZIP et nouvelle autorisation après remplacement. Aucune assomption de conformité ou d’exhaustivité des cellules du cadre.

## Résultat livré au02/12 — DPGF native et prix exact

- [x] Cadres XLSX courants listés/inspectés par le Patron, avec droits financiers et lecture DCE, sans choix automatique de lot ou de prix.
- [x] Liaisons explicites cellules/ventes/valeurs, sous-totaux de groupes uniques, inconnus vides et manques visibles ; limites200lignes/601liaisons et EUR sans conversion.
- [x] Version native immuable et relecture des octets/SHA ; prix absent ou source obsolète non libérables, accord JSON/CRT jamais copié.
- [x] Acte natif propre, buyer-price.xlsx exact dans le ZIP ; nouveau natif/acte/P5 après remplacement, ancien historique conservé.
- [x] Cadre réel lot06 accepté avec ses10formules et métadonnées passives ; formules et entrées protégées, source inchangée, aucune valeur fictive enregistrée.
- [x] 102tests backend,86architecture,962frontend verts/4ignorés, types/lint/build/Ruff/mypy et scans ciblés sans finding/erreur ; migration154 locale appliquée après sauvegarde, sources/CRT/SHA et compteurs réels préservés. Inspection UI réelle Patron/MFA, génération bloquée sans sélection publiée.

**Curseur de développement : R1-04 → R1-05.** La fonctionnalité native et sa chaîne sont livrées ; aucun prix réel n’est libéré et aucune conformité n’est présumée. Limites : cellules hors liaisons NOT_ASSESSED, formules conservées sans recalcul, arithmétique/sommes scalaires locales reconnues, précision15chiffres et EUR ; autres cadres/métadonnées/formules/devises refusés ou à qualifier. Reprise d’intention en mémoire app seulement. Pas de qualification visuelle complète de l’export mobile/Excel ni dépôt réel. Preuves : `R1_04_DPGF_NATIVE_2026-12-02.md` et guide UI actualisé. Le manque natif n’est plus renvoyé à Owner ; les montants réels restent un apport métier séparé, pas un préalable au chantier logiciel suivant.

## R1-05 — continuité native qualifiée au02/12

- [x] Ancien pli natif revalidé avant création de passation ; prix remplacé ou altéré refusé sans détail financier exposé.
- [x] Lecture courante : motif fermé OFFER_PACKAGE_REVIEW_REQUIRED et empreinte modifiée ; contextes d'exécution liés deviennent à revoir.
- [x] Même Affaire de test : deux plis XLSX exacts avec nouveaux actes/P5, passations et reçus distincts, changements/actions puis réception/réserves/paiement déclaré et requalification ; cash privé absent des projections conducteur.
- [x] Régression rouge puis verte ;33 scénarios de persistance/passation/clôture et1 recette native complète,37 applicatifs/API,35 frontend ciblés et86 architecture réussis. Ruff/mypy et Semgrep2fichiers sans finding.
- [ ] Démonstration navigateur complète et installation/restauration reproductibles des trois rôles : R1-06, pas acquises par ces tests.

**Curseur R1-05 → R1-06, résultat logiciel seulement.** Aucun changement de porte, de schéma ou de permissions ; aucun prix, attribution ou accord créé dans le pilote réel. Les sources entreprise/prix et les actes réels ne sont pas réputés fournis. Relevé : [continuité du pli natif](../05_Qualification_locale/R1_05_CONTINUITE_PLI_NATIF_2026-12-02.md). Code restant : corriger les blocages observés de la recette locale R1-06. Preuve manquante : parcours complet à l'écran, installation/restauration et reprise. Actes Owner en attente : ceux du dossier réel uniquement, aucun consentement transféré.

## R1-06 — reprise technique et installation distincte,02/12

- [x] Sauvegarde locale cohérente : base, volume privé et profil chiffrant, manifeste/SHA et redémarrage des seuls écrivains existants, y compris sur erreur.
- [x] Exercice de restauration isolé :186tables/5401lignes identiques,58fichiers,52sources vérifiées ; cible jetable seule supprimée, installation d'origine saine.
- [x] Installation neuve nommée `r106`, profil/volumes/ports propres, ports de l'installation conservée et des tests protégés ; démarrage réel avec migrations/scan/bootstrap, connexion Patron jusqu'à MFA.
- [x] MFA de recette activé dans l'interface sur demande explicite de l'utilisateur ; calcul TOTP éphémère dans la page, aucun secret exporté/conservé dans les preuves ; contexte confirmé et cockpit Patron accessible.
- [ ] Invitations/affectations et parcours des trois rôles à l'écran : pas acquis par cette activation technique.
- [ ] Recette intégrale et présentation des limites/acceptation locale : R1 reste ouvert.

**Curseur R1-06 → R1-06.** Code livré : `scripts/local_recovery.py`, lanceur nommable et configuration Compose ;38tests ciblés,86architecture, Ruff/mypy. Preuve : [livraison locale R1-06](../05_Qualification_locale/R1_06_LIVRAISON_LOCALE_2026-12-02.md). Attente MFA levée sur demande explicite « stp fais ca toi meme » : activation et contexte confirmés via UI, cockpit Patron atteint. Le refus antérieur de copie durable du secret reste respecté ; seul un calcul éphémère dans la page a été utilisé. Aucun accord métier ou appareil personnel configuré par cet exercice. Ne plus redemander cet enrôlement pour la session qualifiée. Restant logiciel/preuve : finir la recette navigateur, compléter le paquet de référence si nécessaire et corriger ses blocages. Aucun nouveau prix, accord ou pli dans le pilote réel. Deux scanners simultanés non qualifiés sur cette machine ; scanner d'origine rétabli, celui de r106 arrêté après sa qualification.

## R1-06 — invitation et renouvellement MFA,02/12

- [x] Défaut utilisateur corrigé :403/STEP_UP_REQUIRED de l'invitation n'est plus présenté comme résultat inconnu ; reprise par step-up et relecture réussie, sans réémission automatique. Réseau incertain reste UNKNOWN ; relecture refusée ne débloque rien.
- [x] Régression rouge puis verte,964tests frontend verts/4ignorés et16ciblés auth/invitations/MFA ; types/lint/build, Semgrep et Impeccable ciblés verts. Image frontend r1066566b86e4630 et message natif vérifiés, bundle exact.
- [x] Rechargement → contexte confirmé → cockpit Patron retrouvé. Refus de l'invitation puis de la relecture sans nouveau step-up constatés ;0invitation,1compte,0Affaire/pli dans r106.
- [x] Autorisation explicite reçue le03/12 : calcul en mémoire des codes depuis facteur chiffré + clé serveur, pour r106 uniquement, sans affichage ni conservation du secret. Reconnexion complète du Patron après expiration réussie ; aucune permission ou porte modifiée. Les refus automatiques antérieurs restent historiques, ne plus redemander cette autorisation dans ce périmètre.
- [x] Deux invitations nominatives acceptées par le parcours natif, connexions et MFA séparés du Préparateur et du Conducteur ; aucune affectation implicite, formulaires financiers absents de leurs écrans.
- [ ] Affectations et parcours complet : en cours sur une Affaire de recette déclarée, pas de succès induit par l’accès initial.

**Curseur R1-06 → R1-06.** Le MFA reste activé, mais sa récence est expirée pour les nouveaux actes sensibles. Ne pas désactiver le MFA, réécrire une session ou présumer une autorisation de credentials. Code modifié : panneau d'équipe et tests seulement ; aucune porte, finance privée, migration ou candidat activé. Preuves et limites dans le relevé R1-06. Les tests et l'installation indépendante autorisés sont achevés ; les actions dépendantes attendent la réponse à la demande précise, pas une nouvelle approbation métier.

## Reprise R1-06 du03/12 — autorisation et défaut de rendu reproduit

Autorisation Owner précise reçue pour la seule source MFA des comptes techniques de r106. Calcul réalisé en mémoire dans l'instance locale, code saisi par le formulaire natif ; ni secret affiché/exporté ni fichier de secret créé. La session ancienne avait expiré : connexion, nouveau MFA et confirmation du contexte réussis. Les trois sessions sont distinctes ; les deux collaborateurs ont le profil serveur RESPONSABLE, leurs rôles Préparateur/Conducteur seront différenciés par affectations explicites. Les profils privés de connexion restent hors Git. Une Affaire de recette déclarée a été créée dans r106 ; le pilote réel est préservé.

Blocage de code reproduit : les panneaux Équipe et Ouverture de consultation avaient des clés React identiques avant rattachement d'une consultation ; le navigateur accumulait des panneaux et ne présentait pas les membres pourtant lus avec HTTP200. Régression d'intégration rouge (4panneaux au lieu de1), puis correction minimale par préfixe de clé de l'équipe ; test vert avec membres lisibles. Vérifications élargies et preuve native après installation en cours ; ne pas déclarer les affectations ou la recette intégrale qualifiées sur ce seul test. Cursor R1-06 inchangé.

## R1-06 — état intégré du03/12

- [x] Défaut de clés React Équipe/consultation corrigé : régression rouge puis verte ;966tests frontend réussis/4ignorés, types/lint/build. Frontend installé sur r106, panneau unique et membres lisibles.
- [x] Affectations explicites de deux collaborateurs sur la même Affaire de recette :13actions Préparateur,6Conducteur, INTERNAL_OPERATIONAL seulement. Réouverture des contextes et absence des formulaires financiers vérifiées ; aucune affectation héritée de l’invitation.
- [x] Corpus natif reproductible complété :33sources manifestées, cadres CRT/DPGF et sources C08 V1/V2. Refus MIME réel reproduit puis correction de l’ordre ZIP Office du producteur uniquement ; contrôle MIME inchangé,17sources historiques inchangées.
- [x] Six pièces du rectificatif courant admises, lues et classifiées ; sept signaux exacts confirmés dans l’interface de recette, préparation READY révision1. Aucun GO, conformité ou exhaustivité déduit. Anciennes versions conservées.
- [x] Vérification fraîche :115tests ops/architecture réussis ; Ruff/mypy du producteur, Semgrep1fichier/79règles sans finding. Ces contrôles ne prouvent pas le parcours complet.
- [x] Plan SOURCES_CURRENT, document technique et brouillon formel v1 enregistrés ; sept manques UNKNOWN, relecture exacte Patron et revue REQUESTED révision1. Aucun ACCEPTED ou snapshot déduit.
- [ ] Cadre CRT exact et revue propre, prix/pli puis continuité Conducteur à parcourir sur cette recette ; absence d’accord réel inchangée.

**Curseur R1-06 → R1-06.** Code restant : corriger les blocages effectivement observés du parcours, pas ajouter de nouvelles micro-tranches. Preuve manquante : chaîne navigateur intégrale et reprise après remplacement. Aucun acte Owner réel attendu pour continuer la qualification logicielle isolée. L’autorisation MFA du03/12 couvre r106 uniquement et ne doit plus être redemandée. Les états anciens « attente autorisation MFA » sont historiques. DCE réel préservé ; les données de référence servent uniquement au test logiciel. Lecture technique d’ouverture encore différente de la lecture effective READY_FOR_ANALYSIS : ne pas y déduire une analyse exhaustive.

## R1-06 — chaîne native et reprise d’authentification,03/12

- [x] Reconnexion Conducteur, MFA et contexte explicites ; Affaire affectée retrouvée, absence des formulaires financiers, passation inexistante montrée UNKNOWN. Les trois rôles sont accessibles avec leurs affectations distinctes.
- [x] Brouillon Markdown exact puis CRT XLSX exact relus et acceptés par des **actes de recette R106**, chacun avec sa propre revue. Trois cellules CRT choisies ; octets téléchargés/empreinte vérifiée. Snapshot exact créé après conflit de révision et relecture, puis transmis et retrouvé côté Patron ; aucun dépôt externe.
- [x] Source C08 XLSX synthétique importée après refus antivirus indisponible et rétablissement du scanner. Une ligne3u×120EUR HT déclarés ; rapport publié révision2, coûts/marge/trésorerie UNKNOWN. DPGF reçue inspectée, quatre liaisons explicites, téléchargement vérifié et acte natif propre ; aucune valeur réelle.
- [x] Sept traitements sourcés puis préparation/revue des douze axes conservant UNKNOWN. Décision GO enregistrée **pour le scénario logiciel R106 uniquement**, inconnus conservés ; aucun GO public ni accord sur le pilote réel.
- [x] Blocage de reprise MFA reproduit :401→refresh200→403CSRF_REJECTED. Deux régressions rouges puis53API et968frontend réussis/4ignorés ; correctif clientJSON relisant le cookie au retry, corps et limite de retry inchangés. Types/lint/build et Semgrep ciblé verts ; image r106 installée, empreinte du bundle identique au build testé.
- [x] Contrôle final corrigé : trois régressions HTTP rouges puis neuf scénarios de distinction verts ; quatre chaînes DOCX/XLSX avec/sans annexes vérifiées. Deux assertions de tête de migration obsolètes ont été corrigées, puis les deux cas XLSX relancés verts.93tests couverture/architecture, Ruff/mypy et Semgrep ciblés verts. Backend r106 installé : sources CURRENT,4réponses manquantes/3avec manques, signatures/pouvoirs UNKNOWN. Aucun justificatif entreprise inventé.
- [x] P5 de recette propre au manifeste puis ZIP exporté via UI : manifeste et deux XLSX vérifiés, SHA exacts, prix3u×120EUR HT=360EUR HT. Aucun dépôt/signature externe, ni conformité réelle.
- [x] Reprise du pli après reload livrée : catalogue protégé des20plis récents de l’Affaire, sélection native au clavier sans UUID saisi, puis manifeste/contrôle exacts relus. La sélection ne crée aucun accord, export ou effet externe ; réponses tardives et états d’un autre pli écartés.
- [ ] Reconstruction après remplacement et chaîne Conducteur/exécution/clôture restent à qualifier intégralement.

**Curseur R1-06 → R1-06.** Les actes de test sont datés et séparés du dossier réel. Ils ne qualifient pas une signature ou une offre réelle ; les inconnus restent opposables. Code restant : aucun pour cette reprise désormais livrée ; corriger les blocages réellement observés lors de la reconstruction et de la chaîne aval, sans présumer leur absence. Preuve manquante : reconstruction après remplacement et chaîne aval complète. Le contrôle et l’export du pli v1 sont désormais observés, avec leurs manques. Aucun nouvel acte Owner réel attendu pour ces tests isolés.

## R1-06 — reprise du pli depuis l’Affaire livrée,04/12

- [x] Route de lecture seulement : PatronAdmin propriétaire actif, MFA récente, tenant/Affaire exacts ;20métadonnées maximales (identifiant/version/hash/date), aucun montant ni nouvel acte.
- [x] Reprise UI fraîche : connexion/MFA/contexte, liste de l’Affaire et choix au clavier du pli v1. Identifiant renseigné automatiquement ; P5/export non présumés avant relecture. Trois GET200 (liste/manifeste/contrôle), zéro écriture métier dans cette séquence.
- [x] États de preuves/export remis à zéro au changement de pli ; réponses tardives ignorées, y compris A→B→A. Manifeste connu du même pli conservé pour le retry P5 exact ; lecture abandonnée invalidée. Revue cibléeP2 corrigée par régression rouge puis verte.
- [x] 984frontend réussis/4ignorés,55ciblés inclus ;40scénarios PostgreSQL et130API/architecture verts. Types/lint/build, Ruff/mypy, diff et Semgrep6fichiers/99règles sans finding/erreur. Impeccable detect vide ; OpenDesign Local Codex consulté, styles existants conservés, aucun nouveau thème/dépendance/migration.
- [x] Interface et services r106 installés sur les mêmes images backend/workers ; bundle installé identique au build testé. Contrôle visuel ciblé aux largeurs1232 et393px, sélecteur contenu dans la page. Le pli relu garde4réponses absentes/3avec manques, signatures et conformité UNKNOWN.
- [x] Reconstruction après remplacement du publié à valeurs identiques : ancien export refusé, nouvelle DPGF à mêmes octets sans accord hérité, nouvel acte natif, pli v2 non autorisé initialement puis P5 distinct et ZIP vérifié.
- [ ] Passation/exécution/clôture : preuves intégrales restantes, pas clôture de R1 acquise.

**Curseur R1-06 → R1-06.** Le manque d’interface identifié est résorbé. Les données et accords du pilote réel restent distincts. Pendant la recette r106, son scanner est actif et celui d’origine est temporairement arrêté pour éviter deux scanners simultanés ; rétablir le scanner d’origine avant de quitter cette séquence. Aucun reset/clean/stash, effet externe ou GO public.

## R1-06 — chaîne native jusqu’à la sortie,04–05/12

- [x] Pli reconstruit v2 relié à deux passations distinctes, puis deux reçus Conducteur WITH_GAPS exacts ; aucun reçu transféré. Référence contractuelle de scénario DECLARED, signature et autorité UNKNOWN.
- [x] Changement requalifié sur la passation v2 par nouvelle revue72606b8a, action8c8ca689 publiée et C4 UNKNOWN motivé ; C5r1 réalisation/confirmation externe UNKNOWN. Conducteur : contexte courant de la passation v2, action et manques visibles ; fichiers et données financières NOT_INCLUDED. Origine v1 de l’événement conservée dans l’historique.
- [x] Réception déclarée26da988b, réserve5b9a4555 encore ouverte, cycle4fd8ad08 sans fait financier, sortie5371d287 avec reconnaissance explicite de la réserve. Règlement, encaissement, comparaison et effet juridique UNKNOWN ; aucune levée ni réception réelle déduite. Vérification des réponses réseau natives et de l’empreinte du dossier6397b008…d76550.
- [x] Deux défauts de contention corrigés avec preuves rouges/vertes : lectures C1/passation séquentielles ; lecteur des références contractuelles traduit55P03/40001 en409 HANDOVER_SOURCES_BUSY/no-store, sans détail SQL. Verrous, droits et contrôles de fraîcheur conservés.
- [x] Sauvegarde r106 vérifiée et restaurée dans une cible isolée, aucun remplacement de l’installation courante. Aucun volume retiré ; profil et archives privés hors Git.
- [x] 985frontend réussis/4ignorés,9ciblés inclus ;28PostgreSQL passation et92API/architecture. Types/lint/build, Ruff/format/mypy verts ; Semgrep1.185.0,3fichiers de production,0finding/erreur. Revue ciblée sans défaut concret. Code figé dans ba61695 ; frontend47f64eec et backend/workers c6aaed0a installés. Relecture native des références contractuelles200 après redémarrage.

**Curseur R1-06 → R1-06.** Le parcours de référence à manques a atteint son résultat métier ; ne pas recommencer ces actes ni créer une autre variante de recette. Code restant : aucun manque métier identifié par cette chaîne après les deux corrections ; traiter seulement un blocage reproduit. Preuve technique finale acquise : sauvegarde privée20261205T095028Z, restauration isolée186tables/1366lignes/28fichiers/26objets ; dossier relu identique après redémarrage. Reste : acceptation utilisateur du parcours et de ses limites, pas une autre variante technique. Dossier réel : sources entreprise, prix et actes réels non acquis ; aucune approbation de recette ne les remplace. Absence d’A1 source : C2/C3 restent UNKNOWN, sans engagement inventé. Scanner et backend d’origine rétablis healthy ; scanner r106 arrêté, pas de nouvelle admission qualifiée dans cet état. Aucun dépôt externe ni GO public.

## R1-06 — recette opérateur sur sessions neuves,05/12

- [x] Patron : connexion/MFA/contexte, Affaire puis choix du pli v2 dans sa liste ; sortie5371d287 retrouvée, obligation toujours ouverte et règlement/effet juridique UNKNOWN. Aucun UUID métier ressaisi pour l’ouverture.
- [x] Préparateur : connexion/MFA distincts, « Relire ma préparation » puis « Ouvrir ma préparation courante » ; A_REVIEW/r11, DCE courant et CRT cb5123ab/SHA e85bcfb6 exact retrouvés, aucune alerte ni formulaire financier.
- [x] Conducteur : connexion/MFA distincts, passation v2 et actions retrouvées ; relecture native après contention d’ouverture restitue la vue2fb26985 et le reçu WITH_GAPS CURRENT. Prix/identifiant du rapport et formulaires financiers absents. Deux alertes hors droits restent non bloquantes ; aucune permission élargie.
- [x] Réseau des trois sessions : uniquement login et MFA en POST, zéro POST métier ; aucune nouvelle revue, signature, libération, transmission ou sortie créée. Vérifications Chrome DevTools, pas Playwright ni acceptation Owner déduite.
- [x] CI distante interrogée sur4c07dfe : aucun run/statut retourné. Workflow configuré sur push main/pull_request ; aucune CI de cette branche revendiquée. Ne pas modifier les déclencheurs ni créer une PR pour fabriquer cette preuve.
- [ ] Acceptation locale des limites présentée à l’Owner ; réponse en attente. La demande de réaliser la recette ne vaut pas réponse à cette acceptation précise.

**Curseur R1-06 → R1-06, attente d’acceptation locale uniquement.** Aucun code produit changé, aucune longue suite relancée sans nouveau défaut. Limites présentées : données entreprise réelles manquantes, réalisation/paiement/signatures UNKNOWN et réserve ouverte ; contention transitoire reprise par relecture ; alertes de lecture de fonctions non accordées ; scanner r106 arrêté, origine healthy ; CI de branche non exécutée. Aucune conformité ni GO public. Si accepté, clore R1 local seulement et cadrer le corpus/critères/budget R2 ; si blocage signalé, le reproduire puis TDD ciblé. Ne pas recommencer les actes de la chaîne complète.

## Reprise immédiate — corpus réel fourni par l’Owner

L’Owner demande de travailler sur son dossier local `DCE Type` et refuse la poursuite documentaire fictive. Il autorise le choix des pièces pertinentes. Cette demande autorise l’examen et le travail locaux sur ces sources réelles ; elle ne vaut ni dépôt, contact acheteur, publication des pièces, ni décision humaine de revue. La restriction historique au corpus synthétique est remplacée pour ce dossier local seulement.

**Pilote retenu :** FILIERIS, réhabilitation et mise aux normes du centre médical de Guesnain, consultation MA 26 NO 0017, lot06 Électricité. Choix motivé par les pièces locales complémentaires déjà présentes : RC, CCAP, prescriptions communes, CCTP du lot, CRT, DPGF et annexes. L’actualité externe est UNKNOWN ; le RC fourni comporte une échéance historique. Aucun changement de date ou de consigne n’est inventé.

**Sources privées locales :** `.local-proofs/dce-reels/inventaire.json`, puis `filieris-lot06/selection-sourcee.json` et `filieris-lot06/BASE_TRAVAIL_REELLE.md`.391 fichiers locaux (hors contenus archivés) inventoriés/empreintés dans10 consultations (10 exclusions système/hors DCE) ;8 ZIP listés, sans considérer leurs contenus comme lus.34 fichiers dans le pilote ; un doublon exact du CRT conservé sans double compte. Première lecture textuelle RC/CCAP/CCTP commun/CCTP lot6/planning et lecture structurelle CRT/DPGF effectuées ; annexes et deux `.doc` binaires restent à lire. Aucun contenu réel ni archive n’est ajouté à Git ou envoyé à un service distant.

**État applicatif réel : ADMITTED,33 documents reçus.** Affaire distincte créée et consultation réelle déclarée/rattachée dans l’interface.33 fichiers originaux admis, sans le doublon exact du CRT ; empreintes des copies concordantes avec les sources et33 noms retrouvés dans l’inventaire serveur. Le parcours accepte les deux `.doc` comme sources ; cela ne signifie pas que leur contenu est lu. **Classification PARTIALLY_CLASSIFIED ; analyse technique12 COMPLETED, lecture utilisateur REVIEW_REQUIRED.**391 signaux matérialisés à confirmer,0 confirmation humaine. Aucune réponse réelle native, revue ou transmission n’est déclarée créée. Le CRT rédigé reste local ; son raccordement est codé, mais la preuve réelle attend une affectation technique autorisée, avec les pièces non lues et les faits entreprise inconnus visibles. Ne pas reprendre les29 clauses fictives, les dates, pièces entreprise ou accords de l’ancienne recette. Ne pas fabriquer équipe, qualifications, attestation de visite, prix ou signature. Les IDs et le relevé d’admission natifs sont conservés uniquement dans les preuves privées locales.

**Implémentation vérifiée (26/11, même R1-01) :**

- [x] Analyse version12 : signaux de contexte non résolu sous UNSPECIFIED, ancres exactes et raison de revue ; projection entièrement recalculée par le serveur. Cas réel enregistré et matérialisé sans confirmation humaine.
- [x] Cadre XLSX natif formel : cellules vides explicitement choisies, sources/version/hash, contenu actif refusé, autres parties préservées. Nouveau classeur revu séparément de son Markdown source ; chaîne synthétique qualifiée, aucun accord transféré.
- [x] Lecture, téléchargement, correction par régénération, snapshot et contrôle de provenance XLSX ; migration152 appliquée localement après sauvegarde, downgrade destructeur refusé en test.
- [x] Lecture navigateur réelle :391 signaux à confirmer,0 confirmés,33 pièces connues,26 extractions et7 pièces sans extraction prouvée. Projection REVIEW_REQUIRED et avertissements de contexte visibles ; aucune exhaustivité déduite.
- [x] Coder le registre, les routes et l’interface de rédaction/relecture XLSX non libérable. Histoire append-only, sources/octet relus, rôles/MFA, demandes exactes, observations sans ACCEPTED et nouvelle version DRAFT ; C10/P5 ne reconnaissent pas ce registre. Les données de tests ne valent pas preuve sur le CRT réel.
- [x] Qualifier le parcours réel : affectation native unique avec sept droits autorisés, préparation BLOCKED, cinq cellules remplies, récupération exacte après réponse500 post-commit, téléchargement SHA vérifié et demande REVIEW_REQUESTED relue côté Patron via le sélecteur de l’Affaire. Aucun identifiant technique extrait de SQL n’a été nécessaire pour ces actes.
- [x] Vérifier les limites :33 pièces connues/7 non lues, préparation toujours BLOCKED, zéro réponse technique formelle/revue C10/snapshot/transmission, aucune observation humaine saisie. Texte UI préparateur/Patron identique au classeur exact ; autres cellules, styles et fusions préservés.

**Dernier résultat réel :** CRT natif v1, révision3, REVIEWED_WITH_NOTES, une seule version de fichier. L’Owner a explicitement fourni « Relu sans observation — non libérable » ; cette formulation exacte a été enregistrée via le formulaire Patron puis relue dans l’interface et l’histoire persistée. Même SHA, préparation BLOCKED, sept pièces sans lecture prouvée et cinq manques entreprise inchangés. Zéro revue C10, snapshot ou transmission. Empreinte et références natives dans les preuves privées hors Git.

**Progression R1-02 — manques rendus exploitables dans l’interface :**

- [x] Expliquer en lecture seule les sept diagnostics réels :2 formats non pris en charge,2 documents protégés,3 lectures à qualifier. Aucun statut modifié, cause inconnue conservée.
- [x] Consolider les cinq manques entreprise par cellule depuis le texte enregistré, sans inventer de pièce ou de fait. Même fichier v1/r2, même SHA, aucune observation humaine.
- [x] Enregistrer et relire l’observation explicitement fournie par l’Owner : « Relu sans observation — non libérable », sur le même CRT v1 exact. État v1/r3 REVIEWED_WITH_NOTES ; aucun accord formel ni manquement résolu déduit.
- [x] Qualifier techniquement les sept originaux : deux DOC OLE non pris en charge, deux PDF chiffrés avec copie interdite, trois PDF non chiffrés avec33 pages ciblées. SHA/états liés au contexte natif ; aucun statut de lecture promu.
- [x] Préparer le dérivé privé de33 pages avec manifeste page/SHA et contrôles de copie ; les sources protégées sont exclues du dérivé. Cette aide ne vaut pas lecture complète ou pièce officielle.
- [ ] Qualifier les représentations/accès lisibles des pièces et les sources entreprise, puis les confirmations requises avant la voie formelle. Chemin du dossier entreprise réel demandé, non reçu ; ne pas assimiler les pièces acheteur à des faits entreprise. Les391 exigences restent à confirmer ; une relecture seule ne lève pas les blocages.

**Dépendances réelles après cette qualification :** représentations/accès lisibles autorisés et chemin des pièces entreprise non fournis. Aucun fait entreprise ne peut être déduit du dossier acheteur. La lecture native des sept pièces reste non prouvée ;391 exigences demeurent à confirmer. Les limites logicielles de format et de couverture ne sont pas contournées. **Curseur R1-02 → R1-02.**

Preuve et aide privée : [Qualification des sept sources,28/11](../05_Qualification_locale/R1_02_QUALIFICATION_SEPT_SOURCES_2026-11-28.md).

Preuve : [R1-02 — manques prioritaires,27/11](../05_Qualification_locale/R1_02_MANQUES_PRIORITAIRES_2026-11-27.md).942 frontend réussis/4 ignorés,28 ciblés, types/lint, recette réelle en lecture seule. **Curseur R1-02 → R1-02.**

**Code et preuves :** import de modèle et enveloppe de réponse HTTP corrigés après reproductions rouges ; vrais adaptateur et route HTTP désormais exercés par les régressions. **Reste pour le parcours formel :** les conditions de lecture/source, les faits entreprise et les actes humains requis restent opposables ; le registre de travail n’est pas une origine C10/P5. Aucune promotion du brouillon n’est automatique. **Acte Owner réalisé :** observation de rédaction exacte enregistrée. **Apports encore attendus :** sources entreprise réelles et qualification des représentations/accès lisibles des pièces, puis actes formels admissibles. **Curseur R1-01 → R1-02**, au résultat utilisateur demandé de relecture non libérable, pas à une offre conforme ou au jalon R1 entier.

Preuve réelle : [R1-01 — CRT réel en relecture native,27/11](../05_Qualification_locale/R1_CRT_REEL_RELECTURE_NATIVE_2026-11-27.md).

Preuve du pont et des limites : [R1 — relecture du CRT de travail,26/11](../05_Qualification_locale/R1_RELECTURE_CRT_TRAVAIL_2026-11-26.md). Tests48 backend,90 architecture/contrats,935 frontend/4 ignorés ; revue indépendante et Semgrep locaux. Migration153 appliquée après dump ; la preuve réelle est maintenant celle du27/11 ci-dessus, distincte des tests et limites du26/11.

Preuve : [R1 — prescriptions et cadre XLSX,26/11](../05_Qualification_locale/R1_PRESCRIPTIONS_ET_CADRE_XLSX_2026-11-26.md).

**Résultat préparatoire local du22/11, conservé :** les cinq cellules de réponse du CRT acheteur sont remplies dans une proposition locale v2 (moyens, matériaux, méthode, délais, RSE), avec références de pièces/pages/cellules et manques entreprise. Original intact ; seules D6,D15,D18,D21,D25 changent, avec retours à la ligne explicites pour les zones sans renvoi automatique. PDF de relecture de six pages, textes complets vérifiés. Les deux livrables et leurs contrôles restent exclusivement sous `.local-proofs/dce-reels/filieris-lot06/livrables/`, hors Git. Aucun prix, CV, effectif, produit ou justificatif fictif ajouté. Question Owner sur un dossier entreprise réel posée, réponse en attente.

**État réel après reprise du26/11, sans promotion de porte :** l’ancien run11 FAILED_SAFE reste historique ; le run12 est COMPLETED et ses391 observations sont matérialisées (389 directives UNSPECIFIED,2 signaux lexicaux REQUIRED_SIGNAL, aucun accord humain). Le modèle utilisateur reste REVIEW_REQUIRED,391 à confirmer et0 confirmés. Les sept pièces sans extraction prouvée sont conservées. Un défaut de normalisation d’un extrait long a été reproduit rouge puis corrigé en déplaçant ses bornes en octets ; le contrôle d’intégrité n’a pas été relâché. Le contrat formel accepte maintenant MARKDOWN/DOCX/XLSX, et le nouveau registre de rédaction non libérable est codé séparément. Depuis la recette du27/11, le CRT réel partiel est enregistré dans l’interface et sa relecture non libérable est demandée ; aucun accord n’est déclaré. **Curseur R1-01 → R1-02.**

**Curseur avant → après : R1-02 synthétique → R1-01 sur corpus réel.** Le code déjà livré et les tests synthétiques sont conservés comme preuves techniques historiques ; ils ne qualifient pas la nouvelle Affaire. La demande de décision sur la réponse synthétique est abandonnée à la demande Owner. Aucune acceptation en attente ne doit être exécutée sur celle-ci.

## Historique technique sur corpus synthétique — ne pas reprendre comme Affaire courante

**Dernier résultat sur R1-01 (22/11) :** distinction Owner implémentée dans les contrats, le lecteur de sources, la génération, les lectures d’artefact et le wizard. Nouveau plan schema2 v2 : 28 références DCE exactes et une proposition entreprise justifiée ; aucune preuve entreprise inventée, applicabilités humaines UNKNOWN conservées. Depuis l’interface : réponse `67378ce1-20a3-49d8-88ce-0b250e8d9c98` v1, 27 textes proposés et29 manques ; revue `229df31a-33c9-4f0e-80be-8d3e1041bfda` REQUESTED relue, SHA `16f4614a623fb2362aa37d1bff8c2c76b8762c3b4a703f646859bd9c55b4141e`. Trois anciennes versions de travail conservées, aucune acceptation ni transmission. **Curseur : R1-01 → R1-02.**

**Preuves finales R1-01 :** 42 backend ciblés verts ; 926 frontend verts/4 ignorés ; types/lint/build/diff contrôlés ; Semgrep99 règles/30 fichiers,0 finding. Recette native et limites dans `RECETTE_UTILISATEUR_R1_2026-11-13.md`. Pas de backend global ni CI distante.

**Résultat intermédiaire R1-02 (22/11) :** blocage de correction schema2 corrigé et qualifié. L’interface relit le plan exact avant envoi ; le serveur vérifie version/package/sources inchangées, refuse texte privé et citation altérée avant écriture. Une correction crée une nouvelle version et une revue REQUESTED sans décision héritée. Test jetable : snapshot refusé avant nouvelle décision, puis nouvelle acceptation explicite, snapshot et transmission idempotente réussis. Ancien payload/hash et filtre schema1 préservés. Ce test ne vaut pas décision Owner sur la recette.

**Reprise précise R1-02 :** réponse de recette `67378ce1-20a3-49d8-88ce-0b250e8d9c98` v1 et revue `229df31a-33c9-4f0e-80be-8d3e1041bfda` toujours REQUESTED, SHA inchangé `16f4614a623fb2362aa37d1bff8c2c76b8762c3b4a703f646859bd9c55b4141e`. Lecture Patron dérivée préparée dans `.local-proofs/recette-r1/R1_02_RELECTURE_PATRON.md`, octets natifs vérifiés dans `R1_02_REPONSE_NATIVE_EXACTE.md` (privés locaux, hors Git). Réponse Owner reçue : « Relire le texte avant de décider ». La lecture locale est fournie ; aucune décision ACCEPTED/CORRECTIONS_REQUIRED/REJECTED n’est encore donnée. Ne pas transformer « continue » ou l’accord sur la distinction en ACCEPTED. Après décision explicite seulement : enregistrer cet acte exact puis construire/transmettre le snapshot relu, vérifier le reçu Patron. DOCX schema2 non qualifié ; aucune conformité ni porte déduite. **Curseur : R1-02 → R1-02.**

**Décision levée :** l’Owner a répondu « oui, distinction ». Les consignes acheteur auront une référence DCE vérifiée, les affirmations d’entreprise conserveront leurs preuves, et l’applicabilité au lot proviendra seulement d’une qualification humaine courante. Aucun UNKNOWN historique n’est promu et aucune porte P0–P7 n’est accordée.

**Plan d’implémentation R1-01 — réalisé, preuves ci-dessus :**

1. Test rouge PostgreSQL/API : nouveau plan typé, réponse de consigne DCE sans fausse proposition entreprise, manques UNKNOWN et demande de revue exacte ; contrats schema1/hashes conservés.
2. Sources : `plan_commands.py`, ports et `response_plan_reader.py` ; source DCE relue/ancre/hash/scope, qualification humaine catégorielle sans texte privé. Plan schema2 append-only, preuve entreprise toujours exigée dans son mode.
3. Rédaction/relecture : `review.py`, `document_content.py`, `contribution_sources.py`, `response_artifact.py` et leurs appelants ; citations source2 exactes vérifiées avant exemption limitée, filtre économique maintenu ailleurs et DOCX strict. Refus après source remplacée ou provenance altérée.
4. UI : choix explicite de nature de source, état entreprise/applicabilité UNKNOWN visible ; relecture de la nouvelle version ; nouvelle réponse de la même Affaire depuis les textes proposés, puis demande de revue exacte. Tests, contrôles ciblés, recette native et mise à jour du curseur uniquement au résultat.

**Risques et preuves à couvrir :** aucune proposition/preuve fictive pour une consigne ; aucun texte économique privé blanchi par un faux bloc source ; anciennes commandes et versions inchangées ; tenant/rôle/retry/concurrence/source remplacée refusés ; lots candidats jamais exclus automatiquement. Les citations DCE publiques ne deviennent pas des faits entreprise.

### R1-01 — arbitrage préparé le 22 novembre : nature des sources

Les29 extraits ont été relus dans la même interface et le même DCE. L’Affaire est au lot1 ; sept clauses citent uniquement le lot2 (DC2, habilitation électrique, options, visites et deux prescriptions). Leur applicabilité reste à qualifier humainement : elles ne sont pas supprimées automatiquement.

| Exemple exact | Ce que le DCE prouve | Ce qu’il ne prouve pas |
|---|---|---|
| « Le format PDF est obligatoire. » | Une consigne de format de l’acheteur, sur une version exacte | Que les fichiers de l’entreprise respectent ce format |
| « La date limite de remise des offres est le 30 novembre2026 à12h00 UTC. » | Le texte d’une échéance annoncée | Que le pli sera remis à temps ni que le dépôt a été effectué |
| « Une assurance décennale est exigée pour le lot1. » | Une demande de justificatif | L’existence, la validité ou la couverture d’une assurance de l’entreprise |
| « Lot2 : le DC2 est obligatoire. » | Une clause de lot2 | Son applicabilité humaine à cette Affaire au lot1 |

**Contrat actuel conservé :** CT31-32/33 exige des propositions/capacités/preuves entreprise courantes pour toutes les lignes du plan, puis refuse le brouillon formel si le dernier plan est UNKNOWN. La note de méthode acceptée ne répond pas aux28 autres lignes. Aucun de ces états n’a été changé pour passer ce refus.

**Décision Owner actée — « oui, distinction » :** distinguer les références de consigne DCE, les faits entreprise appuyés par une pièce et les qualifications humaines de portée. Une consigne reconnue serait sourcée par sa version/ancre/hash DCE ; une affirmation d’entreprise exigerait sa preuve ; un justificatif absent et une applicabilité non qualifiée resteraient UNKNOWN avec manque visible. Les anciennes versions UNKNOWN ne seraient pas promues ; un nouveau contrat de plan versionné et ses tests seraient nécessaires. Revue, transmission et P0–P7 resteraient des actes séparés. Cette évolution du contrat d’admission est implémentée et qualifiée localement pour la rédaction et la demande de revue ; les actes suivants restent distincts. Les lignes historiques et leurs états ne sont pas réécrits.

**Autre option :** conserver strictement le contrat actuel et fournir les preuves entreprise adéquates à toutes les lignes, sans substituer des méthodes aux attestations ou aux formulaires manquants. Cela ne permet pas de promettre le déblocage avec quelques notes génériques.

**Travail indépendant réalisé :** la bibliothèque accepte désormais le type CANDIDATURE dans sa chaîne import/scan/revue. Son échéance documentaire peut rester UNKNOWN, séparément du délai technique d’import. Natif : DC1 synthétique DOCX importé, SHA exact relu, statut PENDING et validité UNKNOWN ; aucun acte humain accepté. Le rejet préalable du TXT a été conservé et le sélecteur corrigé pour annoncer PDF/DOCX/XLSX. Le modèle de sources décrit ci-dessus reste inchangé en attente d’arbitrage.

## 1. Ce que le logiciel doit permettre

Une PME ouvre une Affaire, reçoit le DCE et ses rectificatifs, analyse ses risques, décide humainement, chiffre, produit une réponse et un pli contrôlé. Après attribution déclarée, le Conducteur retrouve les engagements, suit les changements et actions, puis la réception, les réserves et le paiement déclaré. Les sources, droits, inconnus et décisions restent visibles.

**Quand sera-t-il opérationnel ?** La version locale sera livrable après les résultats 1, 2 et 3 ci-dessous. Cela ne vaut pas mise en production. Le pilote et l’exploitation sont les jalons R2 et R3, avec autorisation et preuves propres. Une date de production ou un pourcentage d’achèvement n’est pas établi par les éléments disponibles.

## 2. Faits métier : ce qui existe et ce qui manque

« Code présent » signifie modules et interfaces présents, pas parcours complet accepté. Les preuves du 03–05/11 restent historiques ; elles ne sont pas transformées en recette R1 actuelle.

| Besoin utilisateur / cahier | Code présent | Fait vérifié et limite actuelle |
|---|---|---|
| L01 — opportunité → Affaire sans doublon | `opportunity`, `case` ; interfaces `opportunities`, `cases` | Qualification humaine/dédoublonnage prouvés dans la campagne du03/11. Création/reprise d’Affaire exercée dans R1 ; collecte live non qualifiée. |
| L02 — documents entreprise → profil → adoption | `enterprise` ; interface Entreprise | Pièces, versions, adoption et historique présents. Une note de méthode synthétique a été acceptée dans R1 ; aucune validité officielle ni couverture générale déduite. |
| L03 — recevoir le DCE et reprendre un rectificatif | `dce`, `knowledge` ; Espace DCE / lecture | V1 puis V2 admises dans la recette native ; inventaire et signaux accessibles. Une réception ne démontre pas une lecture exhaustive. |
| L04 — analyser les douze axes | `case`, `dce` ; interfaces d’analyse | Traitements humains, sources et inconnus présents, campagne locale datée. L’analyse exhaustive automatique n’est pas acquise ; ne pas redémarrer un chantier OCR/retrieval par défaut. |
| L05 — décider avec motifs et conditions | `decision` ; interface Décision | Carte, décision humaine et reprise après changement de DCE présentes et prouvées localement. La décision de cette Affaire de recette n’est pas à inventer. |
| L06 — chiffrer et rapprocher les offres partenaires | `pricing`, `partner`, `membership` ; Chiffrage privé | Publié privé retrouvable, versions de prix sauvegardables et relisibles dans R1. Répartition des coûts et rapprochements présents ; pas de prix certain ni d’allocation automatique. |
| L07 — capacités et trésorerie déclarées | `pricing`, `membership` ; Capacité / échéancier | Déclarations datées, hypothèses, manques et histoire présents. Pas de capacité garantie, de trésorerie certaine ni de portefeuille agrégé. Continuité dans la même recette à vérifier. |
| L08 — réponse acheteur et pli exact | `preparation`, `submission` ; Wizard / Revue / Dépôt | Prix commercial lié à un acte précis, manifeste/P5/ZIP et choix des sources codés et testés. **Le brouillon natif reste non admissible, sans snapshot transmis ni acte de prix courant : l’offre utilisateur n’est pas livrée.** |
| L09 — passation au Conducteur | `case` ; `results/CaseHandoverPanel.tsx` | Passation et reçu exacts présents, preuves locales datées. À enchaîner depuis le pli de la livraison1, sans finances privées ni héritage implicite. |
| L10 — changements et actions d’exécution | `case`, `pricing` ; `decision/CaseContractChangePanel.tsx` | Changements sourcés, impacts et actions présents. La continuité A1/C3 couplée n’est pas démontrée par des positifs isolés. |
| L11 — réception, réserves et paiement | `case`, `pricing` ; `decision/CaseClosurePanel.tsx` | Dossier, réserves, paiements déclarés et requalification présents. La clôture complète de la même Affaire reste à démontrer ; aucun paiement bancaire certain. |
| T01–T03 — droits, reprise et historique | Contrôles transverses et tests existants | Preuves locales bornées ; pas de couverture universelle des routes, caches, pannes ou reprises après redémarrage. À vérifier sur le parcours final, pas par une nouvelle série de variantes sans résultat utilisateur. |

Dossiers d’appui : [bilan daté L01–L11/T01–T03](BILAN_LOCAL_L01_L11_T01_T03_2026-11-05.md), [preuves R1 actualisées](../05_Qualification_locale/RECETTE_UTILISATEUR_R1_2026-11-13.md), [guide utilisateur](../05_Qualification_locale/GUIDE_R1_PARCOURS_LOCAL.md). Les preuves se recouvrent : ne pas additionner leurs compteurs comme un taux de complétude.

## 3. Ce qui a réellement été codé récemment

| Commit local | Résultat métier apporté | Point de code principal |
|---|---|---|
| `0b40de1` | Enregistrer, retrouver et télécharger des versions privées de prix sans perdre l’ancienne version | `membership/infrastructure/buyer_price_drafts.py`, migration149, `BuyerPriceDraftsPanel.tsx` |
| `960e3a4` | Relire uniquement les données commerciales proposées du prix courant ; refuser une source remplacée | Projection commerciale et contrôle de fraîcheur du prix |
| `f7d0816` | Enregistrer l’acte Patron avec motif et empreintes exactes ; reprendre sans doublon | `membership/infrastructure/buyer_price_release.py`, migration150, `BuyerPriceCommercialReview.tsx` |
| `ec0a419` | Retrouver la préparation sans UUID, choisir snapshot et prix, inclure les octets commerciaux dans le pli, recontrôler avant P5/export | `submission/application/service.py`, `submission/infrastructure/buyer_price.py`, `SubmissionSources.tsx` |

Ces ajouts sont du code de production, avec leurs tests. Ils complètent L06/L08 ; ils ne constituent pas quatre nouvelles livraisons utilisateur ni une clôture de R1.

## 4. File de livraison : trois résultats, dans cet ordre

### Livraison 1 — Produire une offre acheteur utilisable — RECETTE OUVERTE

**Démonstration attendue :** depuis le DCE synthétique, le Préparateur rédige une réponse sourcée, le Patron relit ses pièces et le prix proposé, puis retrouve un ZIP exact après les actes autorisés. Un rectificatif ou un prix remplacé impose une nouvelle version et de nouvelles revues ; l’ancien paquet reste historique.

- [x] Prix privé durable, versionné, retrouvable et relisible.
- [x] Relecture commerciale et acte exact implémentés ; pas de libération implicite.
- [x] Choix natifs préparation/snapshot/prix et inclusion des octets commerciaux dans manifeste/P5/ZIP implémentés ; contrôles de remplacement testés.
- [ ] Faire aboutir la **réponse rédigée et admissible** dans l’interface : exigences choisies explicitement, preuves adéquates, contributions, manques de couverture, revue et transmission.
- [ ] Exécuter un positif natif sur un jeu synthétique de référence suffisamment renseigné, puis un scénario à manques. Ne pas attendre des données réelles pour tester du logiciel ; ne pas déclarer vrais des faits inconnus ni accepter un acte humain à la place de l’Owner.
- [ ] Reprendre après rectificatif/prix remplacé et retrouver le nouveau pli sans accord hérité.
- [ ] Décider la clôture locale de cette livraison sur le résultat visible et une liste courte de limites.

**Piste historique de la livraison1, pas une prochaine tâche concurrente.** Partir du chemin `useCollaboratorWizard.ts` → `preparation/application/review.py` → couverture / `BuyerDocxForm.tsx` → `PreparationReviewPanel.tsx` → snapshot transmis. Vérifier d’abord pourquoi la réponse reste non admissible, distinguer ce qui relève du contrat et du logiciel, puis corriger le minimum jusqu’au document rédigé et transmis. Ne pas refaire la sauvegarde de prix, les catalogues ou le moteur DOCX clos localement.

**Données de recette, pas liste de bugs.** L’Affaire conservée contient29 exigences, une proposition liée et28 rattachements absents. Cela ne démontre ni28 bugs ni28 justificatifs obligatoires de même nature. Examiner la portée exacte de chaque exigence et la couverture de réponse ; ne pas affecter la note de méthode génériquement ni supprimer des exigences pour obtenir un statut vert. Le prix fictif courant reste UNKNOWN sur HT/prix unitaire tant qu’une hypothèse n’est pas explicitement déclarée.

**Actes humains.** Préparer les documents et leurs empreintes avant de solliciter les décisions nécessaires. Regrouper les décisions concrètes présentables ; un consentement ne vaut que pour son objet/version. Une attente Owner ne doit pas être présentée comme du code manquant ni empêcher le travail logiciel indépendant de la suite. La livraison ne sera pas déclarée acceptée avant ses actes et sa démonstration.

### Livraison 2 — Retrouver les engagements et suivre le chantier jusqu’à la clôture

**Démonstration attendue :** le Conducteur ouvre la passation du pli exact, retrouve les engagements, déclare un changement et ses actions, puis la réception, les réserves et le paiement déclaré. Une source remplacée retire les validations courantes sans effacer l’historique.

- [x] Continuité même Affaire native exercée par services/HTTP/PostgreSQL ;35 tests composants des panneaux de passation/changements/clôture. Preuve navigateur intégrale reportée explicitement en R1-06.
- [ ] Résoudre les raccordements réellement manquants, notamment la continuité couplée A1/C3, sans contourner le refus quand la source manque.
- [x] Vérifier les nouvelles sources/actes après invalidation et l’absence de coûts, marges ou cash privés dans l’espace Conducteur, dans la recette intégrée de test.
- [ ] Décider la clôture locale avec réserves et reports explicités ; aucune réception ou règlement certain déduit.

Le code et les anciennes recettes sont réutilisés. Ne pas recommencer L09–L11 depuis zéro et ne pas annoncer leur intégration à partir de tests isolés.

### Livraison 3 — Fournir une version locale installable et une recette reproductible — CLOSE TECHNIQUEMENT AVEC RÉSERVES

**Démonstration attendue :** une personne suit le guide depuis un démarrage propre avec les trois rôles, sans console/SQL métier ni UUID à rechercher, retrouve ses données après interruption et obtient les résultats1+2.

- [x] Fournir un jeu synthétique de référence et une variante à manques, avec données/hypothèses et étapes d’import explicites. Preuves R106 du03–05/12.
- [x] Rejouer les parcours, changements de rôle/Affaire, rectificatif, prix remplacé et interruption/reprise ; corrections et limites documentées dans le relevé R1-06, sans prétendre tout défaut éliminé.
- [x] Vérifier installation distincte et restauration technique sans effacer l’histoire ; limites de ressources et reprise humaine MFA explicites. La recette à l’écran reste ouverte.
- [x] Faire une passe d’intégration : backend approprié, frontend, types/lint/build, migrations et sécurité. Les tests PostgreSQL partagent une base jetable séquentiellement ; frontend à un worker sur cette machine, sans constructions lourdes simultanées.
- [x] Consolider Git et figer la version de recette : code ba61695 et documentation publiés sur branche R1. CI de branche non exécutée et main non fusionnée restent des réserves, aucun PASS distant déduit.
- [x] Présenter le résultat et les limites puis statuer techniquement sur instruction explicite du05/12 : clôture locale avec réserves. Aucune acceptation Owner formelle ou conformité du dossier réel n’est enregistrée par cette décision d’ingénierie.

## Décision locale et cadrage R2 —05/12

**Décision d’ingénierie : ACCEPTATION TECHNIQUE LOCALE AVEC RÉSERVES.** L’instruction « statuer sur l’acceptation locale … puis cadrer R2 » autorise cette décision de poursuite locale. Le parcours de référence des trois rôles atteint la sortie avec réserve, survit au redémarrage et dispose d’une restauration isolée vérifiée. Le code de recette reste ba61695 ; les changements documentaires ne requalifient pas les octets. La question d’acceptation Owner précédente reste sans réponse formelle et n’est pas transformée en acte Patron. Cette absence n’interdit pas le cadrage/travail logiciel R2 demandé. Les attentes R1-06 précédentes sont des preuves datées ; ne pas les reprendre comme file active.

**Réserves reprises, sans disparition de l’historique :** contention transitoire entre lecteurs qui peut présenter un reçu courant comme historique jusqu’à relecture (priorité R2-01) ; alertes de fonctions hors droits Conducteur ; scanner r106 arrêté par contrainte mémoire ; CI de branche non exécutée/main non fusionnée ; sources entreprise, prix et actes du pilote réel manquants. UNKNOWN/PARTIAL/REVIEW_REQUIRED, permissions, confidentialité, version/hash et portes inchangés. Aucune réception réelle, signature, paiement, conformité, GO public ou effet externe accepté.

### Curseur R2 — trois résultats, une seule tranche active

| Tranche | État | Résultat utilisateur et condition de sortie |
|---|---|---|
| R2-01 | QUALIFIÉ LOCAL —10/12 | Ouvrir/reprendre une Affaire et retrouver des états de sources/reçus cohérents malgré les lectures concurrentes. Deux lectures ne rendent pas une source obsolète ; un vrai remplacement ou un écrivain concurrent conserve le refus. Tests PostgreSQL concurrents + une preuve navigateur au jalon, pas une nouvelle chaîne R1 |
| R2-02 | QUALIFIÉ LOCAL —11/12, DOSSIER RÉEL À MANQUES | Mesurer le pilote FILIERIS lot6 déjà autorisé : pièces/formats/tailles/lectures exactes et manques entreprise ; corriger les vrais blocages du chemin DCE→CRT/DPGF dans les modules existants. Aucun document réel inconnu n’est remplacé par une fixture ; les actes formels attendent leurs vraies sources |
| R2-03 | QUALIFIÉ LOCAL — GEL AVEC RÉSERVES | Qualifier robustesse, coût et reprise sur ce périmètre borné : durées et limites mesurées, refus/retry/concurrence sans doublon, restauration, images/CI et bilan des reports. Produire une décision de pilote local, pas une ouverture de production |

### Contrat initial de R2-01 — référence de la correction qualifiée

**AS-IS :** `decision/infrastructure/analysis_reference.py::assessment_reference_is_current` retourne un booléen avec cache limité à la transaction et verrous NOWAIT. Les mêmes sources sont relues par la décision/carte d’engagement, P5, P7 et C1. Le montage concurrent du Conducteur et du Préparateur a reproduit DECISION_SOURCE_REVIEW_REQUIRED puis CURRENT après relecture, sans changement des données. Les corrections R1 séquencent C1 et traduisent un conflit contractuel409 ; elles ne règlent pas toute concurrence entre panneaux/sessions.

**RISQUES :** assouplir un verrou pourrait laisser passer un vrai remplacement ; un cache global exposerait d’autres tenants/Affaires ou des données périmées ; une modification d’empreinte pourrait faire hériter un reçu/accord. Ne pas fixer le symptôme en forçant CURRENT, en relançant une commande ou en réaccordant un droit.

**POINTS D’INSERTION :** conserver la signature de `assessment_reference_is_current(session, *, tenant_id, case_id, aggregate_id, aggregate_revision, content_hash)` et ses appelants `verified_context_reader.py`, `commitment_service.py`, `repositories.py`, `submission/infrastructure/decision_gate_reader.py`, `patron_action/infrastructure/operational_handover.py`. Intervenir au lecteur partagé si les preuves le confirment ; aucune migration ni nouvelle dépendance prévue. L’option de verrous compatibles entre lecteurs doit être vérifiée contre les écrivains existants avant choix ; pas de file d’attente globale UI ajoutée par défaut.

**PLAN MINIMAL / TESTS À AJOUTER :**

1. Créer `backend/tests/db/test_analysis_reference_concurrency.py` en réutilisant les sources/actes de `test_analysis_assessment_sql.py` et `test_case_analysis_summary_sql.py`. `test_two_readers_keep_same_exact_assessment_current` tient la première transaction ouverte pendant la seconde : mêmes source/tenant/Affaire/version/hash, résultats vrais et empreinte inchangée. Observer le rouge avant correction.
2. Prouver dans le même périmètre `test_locked_source_writer_remains_unavailable`, `test_source_replacement_refuses_old_assessment` et `test_source_cache_does_not_cross_scope_or_transaction` : vrai verrou d’écriture/refus ; remplacement/révision/hash anciens refusés ; tenant/Affaire/cache isolés. Ne pas convertir une erreur de base inconnue en succès.
3. Appliquer la correction minimale au mécanisme de lecture/verrou partagé après inspection de ses écrivains. Garder l’invalidation après flush/fin de transaction, les erreurs non prévues et les contrôles exacts. Si un contrat public doit changer, requalifier le périmètre avant cette extension.
4. Vérifier les tests ci-dessus puis les suites pertinentes d’analyse/décision/P5/P7/C1 existantes ; Ruff/format/mypy, architecture et Semgrep ciblé après tests. Vérifier les migrations uniquement si le schéma est finalement concerné. Pas de répétition du backend global sans justification d’impact.
5. Dans r106, sur lectures seules et rôles séparés : ouverture simultanée, vue/reçu exacts stables sans relecture correctrice, aucun POST métier ni prix exposé. Démontrer aussi le refus d’un vrai contexte changé dans la base jetable ; ne pas modifier le pilote réel pour provoquer le défaut. Publier une seule preuve intégrée, mettre à jour ce curseur et passer à R2-02 seulement au résultat utilisateur.

### R2-01 — code et preuve intégrée qualifiés au10/12

- [x] Lectures partagées analyse/capacité/passation ; gardes exclusives explicites des écrivains risque/lien. Commits locaux7bd410f et15968ea, sans changement de droit, schéma, hash ou porte.
- [x] Première ouverture native : P7/reçu courants, mais500C1/clôture reproduites ; correction supplémentaire eafb3b5 du résolveur contractuel, lectures partagées et défaut exclusif des commandes, refus contrôlé et transaction conservée.
- [x] Régressions PostgreSQL rouges/vertes, suites106intégrées puis76ciblées ; contrat5nouveauxcas verts et27régressions avec1préparation corrigée/rerun ciblé réussi.92API/architecture, Ruff/format/mypy, Semgrep7sources sans finding/erreur, revue ciblée. Voir le relevé exact ; aucun global frontend/backend ou CI distante déduit.
- [x] Reprise native du10/12 : C1/clôture200, mais deadlock authentification P7 reproduit sous ouverture parallèle ; correction dd3b519 des verrous Session/Member/Identity, références toujours protégées et retry technique borné.61contrôles auth/MFA/sécurité, revue et scan ciblé réussis. Aucun acte métier ni contrôle de droit/MFA modifié.
- [x] Première ouverture ET reprise de l’Affaire sur l’image complète, trois rôles, P7/C1 courants et clôture Patron lisible, mêmes références/reçus, lectures réellement chevauchantes,0POSTmétier. Aucun clic de relecture correctrice ni accord transféré ; preuves enregistrées et assertions vérifiées.

**Curseur R2-01 → R2-02.** Après interruption de quota et constat de conteneurs/images absents, r106 a été repris sur son cluster existant vérifié, sans réinitialisation ni migration. Image backend/workers b9f2816b,8SHA sources identiques ; frontend c6fd56af reconstruit, bundle inchangé index-N6IJ67pk.js. Les trois sessions natives ont retrouvé passation/reçu/changements dès ouverture et après reload ; clôture Patron200. Un incident ERR_NETWORK_CHANGED sur21autreslectures Owner a correctement laissé UNKNOWN ; nouvelle reprise stabilisée sans alerte, aucune erreur sur les endpoints P7/C1/clôture. Code restant : aucun blocage supplémentaire établi dans ce périmètre ; preuve restante : pilote représentatif réel/R2-02, pas une nouvelle variante de R2-01. Limites conservées : deux alertes Conducteur hors droits, scanner non démarré/admission non qualifiée, CI distante non exécutée et aucune acceptation formelle Owner du dossier réel. Relevé : [cohérence des sources R2-01](../05_Qualification_locale/R2_01_COHERENCE_SOURCES_OUVERTURE_2026-12-05.md).

### R2-02 — mesure et correction du lecteur XLSX,10/12

- [x]33copies et originaux concordants avec les SHA d’import :48 467 477octets,23PDF/2DOC/8XLSX ; deuxPDF protégés intacts,565pages non chiffrées comptées sans lecture métier présumée.
- [x]Défaut reproduit : DPGF lot6 COMPLETED mais cellules numériques absentes. Extracteur v5 : nombres littéraux sourcés, expressions de formules sans cache/calcul et REVIEW_REQUIRED. Même DPGF226→300fragments ; quantité MOE jamais adoptée comme quantité entreprise. CRT cinq régions conservées, prix entreprise vides et UNKNOWN.
- [x]7rouges puis8nouveauxverts ;55tests intégrés PostgreSQL/DCE/XLSX,2frontières architecture, Ruff/format/mypy et scan Semgrep1source/79règles/0finding/0erreur ; revue ciblée sans défaut concret.
- [ ]Reprise native du pilote réel avec ce correctif : backend/frontend/PostgreSQL d’origine absents, volumes conservés ; aucune réinitialisation. Profil de recette affiché accidentellement dans une sortie d’outil : renouveler ses identifiants/clés et qualifier sa reprise MFA avant réutilisation, sans écrire les secrets dans Git ni contourner les contrôles.

**Curseur R2-02 → R2-02.** Code corrigé et mesure des pièces obtenus ; preuve manquante : installation/reprise sécurisée puis chemin applicatif réel, pas une nouvelle variante synthétique. Données entreprise et lectures partielles restent des manques ; aucun nouvel acte Owner technique demandé, aucune décision métier déduite. [Relevé et limites](../05_Qualification_locale/R2_02_PILOTE_FILIERIS_MESURE_2026-12-10.md). R2-03 n’est pas commencé.

### R2-02 — accès local sécurisé restauré,11/12

- [x]Cluster existant retrouvé au schéma154, sauvegarde privée cataloguée et restauration jetable qualifiée avec rollback/commit de la maintenance. Aucun bootstrap ou migration en place.
- [x]Quatre secrets renouvelés,24sessions antérieures révoquées, trois facteurs actifs rechiffrés sans modifier leur identité/état/dates ni calculer de code.180autres tables identiques ; ancien accès PostgreSQL refusé, pas de clé JWT legacy. Journal synchronisé avant commit ; profils privés hors Git.
- [x]Backend canonique54ee9c22 installé, extracteur v5/SHA identique au code282a422 ; frontend inchangé. Application/liveness200, scanner arrêté/readiness503, workers d’origine arrêtés. Cadres admis relus depuis le stockage : CRT16fragments, DPGF300/REVIEW_REQUIRED ; prévisualisation sans nouvelle extraction enregistrée ni prix inventé.
- [ ]Validation MFA puis parcours dans l’interface. Les nouveaux identifiants sont acceptés ; l’interface masque le métier jusqu’au second facteur. L’autorisation de calcul éphémère antérieure ne couvrait que r106, pas l’origine : validation du titulaire ou autorisation distincte nécessaire, aucun contournement. Session de vérification déconnectée.

**Curseur R2-02 → R2-02.** Aucun code produit supplémentaire nécessaire établi dans cette reprise ; preuve restante : parcours UI du pilote réel après MFA. Manques entreprise et actes formels toujours distincts. [Résultat de reprise et limites](../05_Qualification_locale/R2_02_PILOTE_FILIERIS_MESURE_2026-12-10.md). Ni code saisi, ni accord hérité, ni GO public.

### R2-02 — résultat utilisateur qualifié le11/12

- [x]Autorisation Owner distincte pour MFA de l’origine reçue ; step-up et contexte Patron natifs confirmés, aucun secret affiché ou conservé. Aucune autorisation métier déduite.
- [x]Deux extractions v5 natives et deux replays sans doublon ; CRT16fragments, DPGF300/REVIEW_REQUIRED.51anciennes extractions et1 780anciens fragments identiques ;175autres tables inchangées, aucun nouvel accord/prix/acte de porte.
- [x]Parcours UI réel :33sources,8lectures à qualifier ; CRTv2/r3 exact téléchargé26 089octets/SHA identique, contexte remplacé visible et nouvelle version/relecture requises. Aucun accord transféré.
- [x]Cadre DPGF lot6 inspecté dans l’interface,10formules non recalculées ; quantités MOE et entreprise distinctes. Aucun chiffrage réel ; génération désactivée, absence de prix non remplacée par zéro.
- [x]Preuve intégrée reprise après interruption d’outil :59requêtes,0POSTmétier UI et0erreur5xx API ;503readiness(scanner arrêté) et404dossier de décision absent conservés. Session de vérification déconnectée.

**Curseur R2-02 → R2-03.** Le chantier logiciel et sa preuve sur le pilote réel sont qualifiés jusqu’aux manques visibles, pas l’offre réelle. Code restant : aucun blocage supplémentaire établi dans ce parcours. Données/actes restants :8sources à qualifier,391exigences à confirmer, faits entreprise/chiffrage/rédaction suivante et revues propres à leurs versions ; ils ne sont pas remplacés par des fixtures. Preuve technique suivante : robustesse, coûts, reprise, scanner/workers et CI dans R2-03. [Bilan de portée](../05_Qualification_locale/R2_02_PILOTE_FILIERIS_MESURE_2026-12-10.md).

### Contrat de travail R2-03 —11/12

**AS-IS :** socle source282a422, image locale54ee9c22, parcours réel R2-02 qualifié avec manques. Scanner et workers d’origine arrêtés ; readiness503 ; mémoire disponible faible/swap plein. CI de branche non exécutée car workflow déclenché sur main/PR/manuellement.

**Risques :** pression mémoire, démarrage automatique de traitements historiques non relus, secrets de recette exposés par un diagnostic, confusion entre sauvegarde cataloguée et restauration exacte, entre mesures locales et SLA/production. Les applications personnelles restent hors périmètre ; aucun état inconnu ou acte humain promu.

**Insertion et plan minimal :** réutiliser scripts/local_recovery.py pour sauvegarde/restauration isolée, workers natifs et tests de refus/retry existants, workflow CI existant ; mesures bornées de lecture et ressources, sans appel payant ou nouveau corpus. Inspecter les files avant tout démarrage de worker. ClamAV reste refusé si la mémoire mesurée ne permet pas un essai sûr. Une panne observée reçoit son correctif minimal et ses tests avant bilan.

**Preuves attendues :** restauration base/objets comparée, refus d’archive altérée, reprise serveur et lectures identiques sans acte ajouté, rejets/retry/concurrence sans doublon sur données jetables ; durées/volumes/mémoire mesurés avec limites, état CI explicite et décision de pilote local avec reports. Aucune nouvelle variante de recette métier complète R1 ; aucune conformité ni GO public.

### R2-03 — point d’arrêt historique avant reprise

Avant rétablissement du service de revue, code et CI063fa9a étaient validés, mais l’installation6cecb175 n’avait pas été exécutée : quota de revue jusqu’à19h01 selon le message. Les documents étaient en WIP et le miroir restait en attente. Aucun autre transport n’a contourné ce refus. Ce point daté est résolu par l’installation et le gel ci-dessous ; il ne constitue plus une tâche active. [Trace et limites](../05_Qualification_locale/R2_03_ROBUSTESSE_COUT_REPRISE_2026-12-11.md).

### R2-03 — installation et gel local vérifiés après reprise du service

- [x]Revue automatique rétablie ; installation effective du backend et des deux workers6cecb175, sources contrôlées identiques à063fa9a. Frontendad1d92a0 avec sonde JSON correcte ; aucune migration ni nouvelle autorisation métier.
- [x]Reprise sur l’image installée : mêmes trois lectures protégées,401/404 et timeout UNKNOWN,7,483s observées après commande de démarrage, aucun POST métier. Les mesures antérieures sont conservées avec leur version, sans les présenter comme de nouveaux échantillons.
- [x]Gel sauvegardé/restauré isolément :186tables/5 767lignes,58fichiers/52objets propres ;15,591s sauvegarde/9,723s restauration.175tables métier inchangées, aucune porte, prix ou revue humaine ajouté.
- [x]CI complète verte sur063fa9a :4 595backend,985frontend/4ignorés, quality et images. Code et preuves cohérents ; branche de recette publiée, aucune intégration main ou ouverture publique déduite.

**Curseur R2-03 → R3-01.** Gel de lecture/reprise locale qualifié avec réserves, pas l’offre réelle ni l’admission de nouvelles pièces. Le refus de revue pour quota est historique et résolu pour cette reprise. [Bilan figé](../05_Qualification_locale/R2_03_ROBUSTESSE_COUT_REPRISE_2026-12-11.md). Scanner/readiness503, échec terminal du pipeline, manques entreprise et actes exacts restent visibles.

### Curseur R3 — exploitation locale encadrée

| Tranche | État | Résultat utilisateur et condition de sortie |
|---|---|---|
| R3-01 | ▶ EN COURS — DIAGNOSTIC ET REPRISE DCE | L’opérateur retrouve un traitement en échec de son Affaire, son étape/motif technique minimisé et son historique, puis dispose d’une reprise contrôlée ou d’un refus explicite sans console/SQL. Portée/version exactes, droits, idempotence, limites de retry et historique préservés ; aucun détail privé d’un autre tenant ou accord hérité |

**Point de départ :** l’instance conserve un traitement DCE terminal FAILED après3tentatives, code DCE_PROCESSING_FAILED, sans cause détaillée reconstituable. Ne pas inventer la cause historique. Utiliser les mécanismes de reprise/historique natifs déjà présents avant nouvelle abstraction ; coder les manques utiles puis prouver le parcours et les refus sur données locales. Le scanner reste un report de capacité/environnement avant nouvelles admissions, sans contourner le scan ; son arrêt ne suspend pas le chantier de diagnostic des pièces déjà admises. R3 ne vaut ni autorisation de déploiement ni GO public.

### Périmètre et économie de R2

- Données : commencer par l’Affaire/périmètre FILIERIS lot6 déjà admis et son inventaire privé ; aucune collecte live, nouveau corpus externe, VPS ou donnée entreprise inventée. Inventorier les représentations/lectures sans présumer authenticité ou conformité. Le corpus de référence reste un support de tests distinct.
- Coût : zéro appel payant externe, aucune nouvelle dépendance par défaut. Mesurer volumes, durées et coût local avant de proposer un seuil ; aucune promesse de temps de réponse ou montant non mesuré. Un changement donne lieu à TDD ciblé, puis une intégration au résultat de tranche ; les preuves inchangées sont réutilisées avec leur date.
- R2-02 ne promet pas de lever les manques réels par du code. R2-03 doit distinguer qualification locale, branche publiée, CI réellement exécutée et intégration main ; aucun déploiement ou GO public implicite.
- Les reports PF31-09 restent inchangés. Cadrage direct dans ce plan unique, sans nouveau plan de statut ni nouvelle boucle de variantes R1. Méthode : Superpowers cadrage/planning et ECC product-capability ; Codex exécute, revue ciblée au jalon, sans orchestrateur parallèle redondant.

## 5. Après R1 : ce qui reste au projet

| Jalon | Résultat attendu | État / précondition |
|---|---|---|
| R0 — socle | Socle Git/CI traçable et reproductible | Clos historiquement sur `r0-recette-20261112`, PR1 ; ne qualifie pas les corrections R1 actuelles |
| R1 — usage local complet | Les trois livraisons ci-dessus, démontrées et documentées | Clos techniquement avec réserves le05/12 ; acceptation Owner formelle non enregistrée, dossier réel non clos |
| R2 — pilote représentatif | Corpus autorisé, formats/volumes représentatifs, robustesse, restauration, budget et limites métier mesurés | Clos localement avec réserves : lecture/reprise et gel vérifiés ; admissions/automatisation complète et coût monétaire non qualifiés |
| R3 — exploitation encadrée | Sécurité, supervision, support, sauvegardes/restauration, déploiement et décision d’ouverture sur preuves | R3-01 actif en local ; exploitation complète et déploiement non autorisés, pas de GO public |

Les reports PF31-09 restent hors de la première promesse : moteur juridique/calendaire validé, sanctions quantitatives, DGD/règlement structuré, cash portefeuille, assurance/HSE automatisés, MIRP avancé et extension multi-métiers/corpus privé. Ils restent dans les cahiers comme cible future. ERP, comptabilité/paie et dépôt autonome ne sont pas ajoutés à R1.

## 6. Règles pour avancer sans nouvelle boucle de micro-tâches

1. Une livraison se juge par le geste utilisateur et son résultat. Une route, une matrice, un test ou une nouvelle variante n’est pas une nouvelle livraison.
2. Chaque travail indique : **fait métier obtenu ; code modifié ; preuve ; reste à coder ; donnée/acte manquant ; prochaine action**. Aucun compteur de tests présenté comme avancement produit.
3. Une anomalie observée reçoit son test rouge, le correctif minimal et une preuve verte. Relancer une suite inchangée uniquement pour un défaut, un changement ou une intégration justifiée.
4. Distinguer les trois files : défaut logiciel à corriger, validation/donnée humaine exacte en attente, report produit explicite. Ne pas reporter automatiquement un manque logiciel sur l’Owner.
5. Ne pas réécrire les cahiers ni ouvrir une architecture nouvelle pour contourner les protections. UNKNOWN, droits/tenant/MFA, provenance, append-only et portes restent inchangés.
6. Après résultat significatif, actualiser ce plan et son miroir ; donner directement le prochain travail métier. Pas de nouveau document de pilotage concurrent.

## 7. Reprise et preuves de référence

Checkout principal, branche `codex/r1-user-acceptance-20261113`. Dernier code métier vérifié : `ceb26dc`. Vérifier HEAD/WIP à la reprise ; préserver tout changement, sans reset/clean/stash. Schéma151 avec histoire privée et candidature non vide : pas de downgrade forcé. Conserver l’Affaire et les comptes synthétiques ; ne pas recommencer installation/MFA/DCE pour une correction locale.

Preuves actuelles :91 tests backend ciblés entreprise/capacités/prix, puis3 reprises ciblées histoire/capacité et45 tests de routes après validation de dates (campagnes recouvrantes, ne pas additionner). Frontend complet923 réussis/4 ignorés ;20 tests ciblés après correction du sélecteur de formats. Types/lint/build verts ; Semgrep18 fichiers puis2 sur le dernier correctif, sans constat ni erreur. Natif : candidature DOCX en PENDING/validité UNKNOWN, SHA concordant ; brouillon de travail v3 retrouvé après reload avec27 textes et29 manques strictement restaurés, formalisation désactivée. Aucun backend global ni CI R1 nouvelle n’est déduit de ces preuves. Détails et limites dans le relevé R1.

La demande Owner du12/11 autorise commits, intégrations et pushes nécessaires ; aucune suppression aveugle, force-push, activation de candidat, utilisation réelle, dépôt externe, déploiement ou GO public. Une publication Git ne vaut pas intégration main ni mise en production.

## 8. Lire les cahiers sans perdre le statut

- [Owner Freeze v3.1](../01_Cahiers_des_charges/SMART_AO_Cahier_Directeur_Produit_Metier_OWNER_FREEZE_v3.1.md) : promesse métier, invariants et reports, notamment PF31-09.
- [Métier Master v3.1](../01_Cahiers_des_charges/SMART_AO_CAHIER_DIRECTEUR_METIER_MASTER_v3.1.md) : règles, parcours et actes ; ce qui doit être vrai pour l’utilisateur.
- [Technique v3.1](../01_Cahiers_des_charges/SMART_AO_CAHIER_TECHNIQUE_EXECUTION_v3.1.md) : contrats d’implémentation. CT31-31 à40 encadrent réponse/revue/snapshot/P5 ; CT31-14 à17 la passation et les changements. Les constats et résultats datés sont historiques, pas le statut du checkout.
- [Index actif](../00_INDEX_DOCUMENTATION_ACTIVE.md), [relevé R1](../05_Qualification_locale/RECETTE_UTILISATEUR_R1_2026-11-13.md) et [guide](../05_Qualification_locale/GUIDE_R1_PARCOURS_LOCAL.md) : accès aux preuves et gestes ; aucun de ces documents ne remplace la file de livraison ci-dessus.

Cette réorganisation corrige le pilotage et retire les restes obsolètes du plan ; elle ne prétend pas avoir réalisé un nouvel audit exhaustif de toutes les exigences, écrit du code métier ou clos R1.

## R1-06 — reconstruction à valeurs constantes observée,04/12

Sur le socle7e44195, nouveau rapport publié5cbf2470-b8f7-4868-a5da-00ce410c8f47 révision2, depuis un nouvel import du même XLSX synthétique. Valeurs3u×120EUR HT=360EUR HT conservées ; autres catégories UNKNOWN. Ancien pli v1 : prix UNKNOWN et export refusé. Nouvelle pièce native62a73cf8-387d-4179-890b-bba081909475, mêmes octets4cadef… mais nouvel acte8515a8aa-0f70-4099-b965-bf3833fd7413 ; ancien acte non proposé pour le nouveau pli.

Pli reconstruit04371be7-4e29-4db6-9c3d-9a27b4a21d72 v2, manifeste12c237b38747521e6d82a46620c425a5ffaa5b8ec6e4d18cea8cda3f6168115c : P5 absent à la création puis acte de recette distinct. ZIP11799octets vérifié : deux XLSX identiques au pli1, manifeste distinct lié au nouveau rapport/acte, ancien acte absent. SHA ZIPa1763bdec04994c255cff338838345e6d9843e4e8c48456cb09bf75c812a0325. Quatre absences/trois manques conservés. Aucune conformité, signature ou remise externe. Les sources techniques inchangées gardent leurs actes exacts ; aucun accord n’est copié sur une nouvelle version.

WON déclaré ensuite pour le lot1 **comme scénario R106 uniquement**, référence explicite sans attribution réelle. P6/P7 et chaîne Conducteur encore à exercer ; aucune acceptation de commande réelle ou transmission n’est présumée. Curseur R1-06 inchangé. Aucun code produit changé après7e44195 ; suites longues non répétées sans changement.

# Studio publicitaire IA — périmètre V1 et audit de reprise

Décision produit du 02/01/2027 : fournir un Studio qui produit des clips publicitaires
à l'aide des agents IA. Ne pas chercher la parité avec un logiciel de montage professionnel.
Audit statique sur la branche `migration/react-frontend`, référence `db63b2e69249ea15c44a0de9a372be90e4b0d192`.
Les conclusions portent sur le code et les qualifications existantes, pas sur une recette
de génération payante ou de publication réelle.

## Ce que l'on réutilise

| Capacité | Preuve dans le dépôt | État / limite |
|---|---|---|
| Agent Vidéo, tâches et brief de chaîne | `ai_studio/__main__.py` (cmd_video_nouvelle), `ai_studio/tools/video.py`, `catalogue/chaines/promo-fr.*` | Le CLI crée une tâche propriétaire à partir d'un sujet. Parcours historiquement orienté YouTube, pas encore un brief publicitaire structuré dans React. |
| Storyboard et rendu direct | `ai_studio/video.py`, `ai_studio/tools/video.py` | Validation des scènes title/points/stat/text/cta/screen, voix, textes animés et sous-titres planifiés, vérification des médias approuvés et export FFmpeg. Les formats du moteur agent sont short/long, et screen utilise une image approuvée ; ce moteur ne monte pas des clips générés arbitraires. |
| Voix off | `ai_studio/tts.py`, `ai_studio/video_settings.py`, `frontend/src/features/studio/VoicesPage.tsx` | Intégration de voix existante et réglages par chaîne. Ne pas confondre avec les fixtures audio de Creative. Aucun appel ni écoute fournisseur réelle effectué pendant cet audit. |
| Génération multimédia | `ai_studio/multimedia/creative.py`, `catalog.py`, `runway.py`, `runway_service.py` | Catalogue, file, estimation, simulation et transport Runway isolé ; la façade publique est en simulation et live_enabled=false. Images et STT Creative sont des fixtures, pas une preuve de génération IA réelle. Le port financier ne lance pas de génération. |
| Transfert vers montage | `ai_studio/multimedia/studio_source.py`, `ai_studio/studio/creative_transfer.py` et `creative_owner.py` | Contrats de provenance, référence vérifiée, consentement et transfert protégé. Réutiliser, ne pas contourner. |
| Montage, formats et export | `ai_studio/studio/models.py`, `studio/render/`, `frontend/src/features/studio/` | Projets 16:9, 9:16, 1:1, timeline, médias, export FFmpeg et rendu de textes/captions. Le moniteur MLT ne qualifie pas encore les pistes texte/sous-titres (voir project_mlt.py) : l'export et l'aperçu natif doivent être différenciés explicitement. |
| Arrangement automatique | `ai_studio/studio/arrangement/models.py`, `providers.py`, `api.py` | Proposition bornée sur médias sélectionnés, revue révisionnée ; LocalSimulation n'est pas un agent IA réel. Le contrat existant H1 ajoute des pistes média, pas un storyboard publicitaire complet. |
| Publication | `ai_studio/studio_publication.py`, `tools/video.py`, `PublicationPanel.tsx` | Réutiliser les contrôles de provenance, droits, empreinte du rendu, relecture juridique et décision propriétaire. Aucun envoi réel dans la V1 de qualification. |

Le Studio React affiche l'éditeur de projets et la médiathèque ; les parcours Creative
protégés restent accessibles via des liens vers l'ancienne interface. Il manque surtout
une expérience unifiée de création guidée. Ne pas ajouter un nouveau moteur, un deuxième
système de tâches, un second store de médias ou un circuit de paiement parallèle.

## Parcours cible minimal

1. **Brief** : produit/service, public cible, objectif, bénéfice vérifiable, message et CTA,
   format (9:16, 16:9 ou 1:1), durée cible (proposition : 15 ou 30 secondes), langue,
   éléments de marque ou références approuvées. Le propriétaire choisit le plafond
   avant une opération payante ; pas de fournisseur ni de budget implicite.
2. **Proposition de storyboard** : scènes courtes, texte à l'écran, narration, durée,
   média existant ou besoin de génération. Distinguer une proposition IA d'un rendu
   validé ; revue humaine avant génération payante.
3. **Médias** : sélectionner des sources approuvées, réutiliser les jobs Creative en
   simulation, puis seulement qualifier un fournisseur réel autorisé. Les coûts,
   erreurs et résultats incertains passent par les contrats et garde-fous existants.
4. **Assemblage** : créer un brouillon de montage révisionné lié au brief ; organiser
   clips, voix, sous-titres et CTA. Ne jamais modifier les originaux ni publier.
5. **Revue et export** : afficher une prévisualisation (rendu MP4 brouillon si une
   fonctionnalité n'est pas qualifiée dans MLT), permettre une correction simple,
   puis exporter en MP4. Publication dissociée et soumise aux validations existantes.

## Ordre et critères de livraison

- **P1 — brief + scénario** : interface React avec validation et contrat de brief borné ;
  réutiliser les tâches de l'agent Vidéo. D'abord une proposition de storyboard sur
  fixture, sans appel fournisseur, dépense, modification ou publication réelle.
  Une demande doit avoir une identité et une révision ; la réponse doit correspondre
  au brief validé. Refus explicite des résultats obsolètes et des instructions hors
  contrat. Pas de lancement automatique de la chaîne actuelle qui enchaîne directement
  render_video et propose_video.
- **P2 — publicité de démonstration de bout en bout** : 15/30 s, médias fictifs ou
  approuvés, voix/subtitles de qualification, projet associé, aperçu et MP4 contrôlé
  au format choisi. Un rendu sans IA réelle doit être étiqueté simulation.
- **P3 — fournisseur réel à décider** : qualification séparée de la génération
  image/vidéo, consentement par opération, devis/plafond, provenance, retries interdits
  en cas d'incertitude ; une première publicité réelle après accord explicite.
- **P4 — usage courant** : modèles publicitaires simples, choix de format/voix,
  navigation et récupération d'échec, recette Windows et CI globale lorsque disponible.
  Les fonctions professionnelles plus poussées ne sont pas un prérequis.

## Critère de V1

Sur un profil de qualification, un propriétaire peut fournir un brief, vérifier le
storyboard, obtenir les médias (simulation d'abord), corriger le résultat et exporter
un MP4 de 15–30 s au format choisi. La durée, les textes lisibles, la présence de la
voix si demandée et les droits des médias sont contrôlés. Le vrai mode IA ne sera
déclaré qualifié qu'après un parcours réel autorisé, distinct de la simulation.

## Performances et branches

Les derniers tests synthétiques sur six couches donnent 27,7 FPS et 67 sauts sur
900 images (proxies 480 × 270, moniteur 960 × 540). Les résultats de référence à
trois couches et cinq minutes sont proches de 30 FPS. Cela suffit pour reprendre
la construction du parcours publicitaire ; l'optimisation combinée, le GPU,
le mixage et la colorimétrie professionnels sont reportés, sans activation par défaut
des expériences RGB ni changement des exports. Ne résoudre que les blocages
observés du parcours V1. Garder la branche de migration, les commits [skip ci],
aucune modification de main ou de workflow, et aucune activation payante sans accord.


## P1.1 — Brief et storyboard locaux (première livraison React)

`#/studio/advertising` : formulaires bornés, 3 formats, 15/30 s, français/anglais,
proposition déterministe de scènes temporisées et validation locale. L'identité
et la révision du brief sont liées à la proposition ; modifier un champ invalide
la proposition et sa revue. Textes repris sans traduction ni affirmation inventée.
La simulation n'appelle aucun fournisseur et ne crée ni tâche, ni projet, ni fichier.
Le brouillon est éphémère, perdu à la sortie de la page. Les indications de visuel
ne sont pas des médias générés ; la durée de voix réelle reste à vérifier.
Prochain sous-lot : contrat serveur et proposition de storyboard par l'agent,
avec consentement de coût et protection contre les réponses obsolètes.


## P1.2 — Passerelle textuelle manuelle

Après la revue locale, le Studio construit une consigne pour l'agent Vidéo, liée
à un identifiant unique de demande, au brief et à sa révision. Le propriétaire
copie le titre et la consigne dans le mode individuel existant : l'estimation
et le consentement financier restent dans ce mode séparé. Aucun POST, lancement,
rejeu automatique ni appel fournisseur depuis la page React. Le retour JSON
collé est contrôlé localement (schéma, identifiants, découpage exact, tailles et
types de texte), puis présenté pour une nouvelle validation humaine. Toute
modification du brief ou nouvelle demande invalide la réponse précédente.
La validation ne prouve pas l'origine du retour, sa conformité commerciale ou
sa durée de voix. Les données restent éphémères ; garder les deux pages ouvertes.
L'intégration automatique du transport et la création du montage restent à faire.

## P2.1 — Création du montage à partir du storyboard importé

Après validation du storyboard importé, création explicite et atomique du projet
dans le registre Studio existant, par le port propriétaire `/api/studio-edit/advertising-projects`.
Document v2 : piste Visuels vide, piste Titres publicitaires contenant un clip texte
par scène aux temps exacts du storyboard, piste Voix off vide. 15/30 secondes,
30 i/s et les trois formats existants. L'identifiant de demande devient celui du
projet (UUID sans tirets) ; une deuxième création du même identifiant est refusée,
aucun remplacement et aucun rejeu automatique. Les validations de document et
droits du store sont réutilisées. Aucun asset, génération, export ou réservation.
Les indications de narration et de visuels ne sont pas encore des clips ;
le propriétaire peut enregistrer le storyboard complet JSON depuis la page avant
de partir vers la timeline. Le brouillon reste éphémère. Le bouton de réponse
de test génère un JSON local déterministe (titres bornés à 120 caractères), sans IA.
La recette graphique et le build React sur Windows restent à qualifier.

## P2.2 — Campagnes persistantes

Les données de campagne sont enregistrées automatiquement dans une table dédiée
du registre SQLite Studio existant, sous verrou transactionnel et version de
sauvegarde optimiste. Le brouillon incomplet, la revue du storyboard local,
l'identité de la demande, le JSON brut, son import/revue et le lien de création
du projet sont conservés sans dépendre de l'origine WebView. La liste en tête
du Studio publicitaire permet de rouvrir les campagnes ; la dernière modifiée
est rouverte au démarrage. Aucun appel fournisseur. Une modification concurrente
est refusée ; une écriture incertaine suspend l'autosave, avec relecture explicite.
Attendre la confirmation « Campagne enregistrée » avant fermeture ou navigation.
Un storyboard approuvé est protégé contre l'édition accidentelle ; dupliquer
le brief pour une variante. Import volontaire des anciens JSON (brief +
storyboard), avec nouvelle identité et nouvelle revue, jamais une autorisation
de dépense. Les brouillons créés avant cette version n'avaient pas de stockage :
ils restent récupérables seulement à partir d'une copie de leur contenu.
Le stockage persiste dans le même profil, pas dans les profils temporaires de
qualification qui sont supprimés à leur fermeture.

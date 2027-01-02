# Qualification Studio — montage complexe (lot 9, après phase 6D)

Le montage de référence de 11,5 s demeure inchangé. Le nouveau profil
`--stress` génère un montage de 30 s à 30 i/s (900 images, proxy
960 × 540), dans un profil temporaire distinct sans fournisseurs ni
médias utilisateur. Les cinq sources synthétiques de 4 s sont
réutilisées : trois vidéos 720p, deux WAV stéréo.

- 7 pistes, 24 clips dont 22 actifs pour E1.
- 16 clips vidéo visibles sur trois pistes, jusqu'à trois couches
  simultanées ; 6 clips audio actifs (plus les flux intégrés des
  vidéos rouges), une piste audio muette et une vidéo masquée.
- Entrées source non nulles, automations persistées via SQLite :
  6 clips vidéo (x et échelle Bézier, opacité linéaire), 6 clips
  audio (volume linéaire, gain Bézier). 90 points au total.
- PCM attendu : 1 440 000 échantillons par canal à 48 kHz.
- Pas de texte, cadence fractionnaire, rotation animée ni vidéo
  externe : tester ces contrats séparément. Pas de nouveau seuil
  matériel ni de réduction automatique de la qualité.

## Validation

Une copie ciblée des modules a été exécutée sous Linux avec FFmpeg,
FFprobe et SQLite réels : la génération des deux fixtures, les
contrats de montage/automations et le plan E1 draft du stress test
ont réussi. Pas de MLT ou WebView2 réel dans cet environnement,
pas de rendu E1 réel ni d'exécution de la suite intégrale.
Le workflow GitHub Actions reste inchangé pendant l'indisponibilité du
compte propriétaire ; le nouveau test est donc à lancer manuellement.
Le test intégré opt-in se lance sans appel fournisseur :

```bash
PYTHONPATH=tests HQ_FIXTURE_CHECK=1 python -m unittest discover -s tests/integration -p test_studio_project_local_transport.py -k test_native_qualification_stress_fixture -v
```

## Recette sur le poste Windows

Fermer le Desktop normal et toute ancienne session de qualification.
Depuis la racine du dépôt en UCRT64, après mise à jour :

```bash
python -I outils/parcours/studio_desktop_qualification.py --stress --port 18766
```

Ouvrir Studio > Qualification MLT stress 30 secondes. Attendre la
première image et le PCM ; relever le temps de préparation observé.
Relever CPU/mémoire dans le Gestionnaire des tâches au repos puis en
lecture (processus Python/MLT/FFmpeg, Desktop, WebView2), puis après
fermeture. Revenir à la première image, lire jusqu'au bout et copier
le rapport JSON complet, puis cliquer Mesurer 10 scrubs en pause et
recopier le rapport. Noter les anomalies visuelles et sonores, y
compris dans les superpositions vers 2–3 s et 22–23 s. Ne pas
réinitialiser les mesures entre lecture et scrub.

Contrôler la présence de 900 images, 1 440 000 échantillons PCM,
10/10 cibles du scrub et les erreurs/sauts observés. Les mesures
canvas et horloge Web Audio ne sont pas des mesures d'affichage
ou de synchronisation physique. Comparer les chiffres au montage
simple sans conclure qu'une différence provient d'une seule
optimisation. Le rendu E1 réel et sa parité avec le moniteur
seront qualifiés séparément avant de clore cette phase.

Fermer normalement la session : le profil de test est supprimé,
ne rien y conserver. Aucun changement de production, de dépendance,
de permissions ou de la branche main.


## Première mesure réelle Windows — 31/12/2026

Rapport WebView2 fourni par le propriétaire, révision 2, 960 × 540,
900 images, 30 i/s, 1 440 000 échantillons PCM par canal.
Lecture complète (reason=end), de l'image 0 à 899 en 30069 ms.

| Indicateur | Montage simple (phase 6D) | Stress 30 s |
|---|---:|---:|
| Appels canvas/s | 29,7 | 27,9 |
| Images sautées | 0 | 61 |
| HTTP médiane / P95 / max (ms) | 21,2 / 24,5 / 38 | 32,4 / 43,1 / 71,5 |
| Canvas médiane / P95 / max (ms) | 1,3 / 1,4 / 2,1 | 1,3 / 1,7 / 2,6 |
| Requête + canvas médiane / P95 / max (ms) | 22,5 / 25,8 / 39,4 | 33,8 / 44,5 / 73 |
| Retard vidéo max (images, horloge Web Audio) | 1 | 2 |
| Scrubs terminés | 10/10 | 10/10 |
| Scrub médiane / P95 / max (ms) | 51,35 / 67,5 / 67,5 | 67,45 / 114 / 114 |
| Durée du scrub scripté (ms) | 2525 | 2682 |
| Images intermédiaires du scrub | 26 | 10 |

838 nouvelles peintures lors de la lecture ; environ 6,8 % des
900 images sautées. Le P95 de scrubbing dépasse l'objectif de
100 ms. Lecture et 10 cibles terminées, mais la qualification de
fluidité est insuffisante sur ce montage. La latence de la requête
HTTP augmente davantage que celle du canvas ; la mesure agrégée
ne permet pas d'attribuer la cause au décodage MLT, à l'IPC, au
serveur, au transport HTTP ou à la charge de la machine. Mesures
CPU/RAM, temps de préparation, observations visuelles/sonores et
sortie physique non fournis. Rendu E1 réel non exécuté.

Priorité suivante : instrumentation agrégée séparant décodage MLT,
IPC, serveur, HTTP et peinture, idéalement par nombre de couches
visibles ; répéter les recettes et mesurer les ressources avant
de choisir une optimisation. Conserver les deux fixtures et ne
pas abaisser la qualité ou supprimer des automations pour rendre
le test artificiellement plus favorable.

## Instrumentation de la fluidité (suite du lot 9)

Le rapport WebView2 conserve les champs historiques et ajoute
`playback.native`, `playback.by_visual_layers` et
`scripted_scrub_frame_timings` pour les images effectivement peintes
pendant la recette scriptée (y compris les images intermédiaires).
Les mesures utilisent les trois en-têtes natifs déjà contrôlés, sans
ajout de requête ni modification du transport, de MLT ou du PCM.
Les latences médiane/P95/max sont calculées par échantillon :
- mlt_decode : durée de décodage rapportée par le worker ;
- ipc : intervalle IPC rapporté par le transport ;
- server_inclusive : durée serveur totale jusqu'à l'envoi RGB,
  incluant décodage et IPC ;
- server_minus_decode_ipc : résidu serveur (pas un profil CPU) ;
- http_minus_server : écart signé requête client complète moins
  durée serveur, incluant la réponse RGB, le client et les différences
  de mesure. Ce n'est pas une mesure réseau pure.

Ne pas additionner des P95 séparés. Les en-têtes absents ne sont pas
remplacés par des zéros ; timed_frames et missing_frames indiquent la
couverture des échantillons. Les groupes active_visual_clips représentent
les clips des pistes vidéo/image/overlay non masquées dont la position
locale est comprise dans [début, fin), indépendamment de leur opacité.
Ils ne mesurent pas le nombre de couches effectivement décodées par MLT.
Limite globale de 20 000 images par rapport, pas de détail par image
ni de chemin/ID média. Les compteurs de saut restent globaux.
Le script scrubbing garde ses métriques de stabilisation habituelles ;
les nouveaux chronométrages excluent les requêtes initiées avant le
script ou peintes après son annulation.

Sept tests ciblés JavaScript ont été exécutés localement avec Node 24
et réussis ; build complet React et recette réelle à confirmer sur
le poste Windows, sans lancement de CI. Refaire le même stress test
`--stress` après rebuild React et transmettre le rapport complet.


## Mesure instrumentée Windows (après 89c56a8)

Rapport propriétaire : révision 2, 960 × 540, 900 images à 30 i/s,
PCM 1 440 000 échantillons par canal. Lecture complète de 0 à 899
en 30055 ms, 858 peintures, 41 sauts, 28,5 appels canvas/s,
retard vidéo max 2 images. Les 858 images mesurées ont fourni les
trois en-têtes natifs (aucun manquant).

| Temps (ms) | Médiane | P95 | Maximum |
|---|---:|---:|---:|
| Décodage MLT | 9,974 | 19,58 | 38,349 |
| IPC | 0,455 | 0,636 | 6,434 |
| Serveur inclusif | 16,32 | 26,042 | 53,732 |
| Résidu serveur hors décodage/IPC | 5,381 | 6,591 | 43,952 |
| Écart HTTP client - serveur | 13,117 | 16,238 | 22,045 |
| HTTP complet | 30 | 39,9 | 67,8 |
| Canvas | 1,3 | 1,5 | 2,6 |
| Requête + canvas | 31,4 | 41,3 | 69,1 |

| Clips visuels actifs | Images | MLT médiane/P95 | HTTP moins serveur médiane | Total médiane/P95 |
|---:|---:|---:|---:|---:|
| 1 | 567 | 9,426/12,273 | 13,127 | 30,2/35,5 |
| 2 | 218 | 14,55/18,325 | 13,091 | 35,5/41,5 |
| 3 | 73 | 19,163/23,704 | 13,126 | 40,5/45,5 |

Le coût MLT croît avec le nombre de clips actifs, tandis que le
résidu HTTP-client/serveur demeure proche de 13 ms. Cette différence
inclut livraison RGB et client ; elle ne permet pas de désigner
isolément le réseau ou une copie mémoire. Ne pas additionner des
statistiques marginales. Avec un budget de 33,33 ms, même une couche
dépasse le budget au P95. Le second essai a moins de sauts que le
premier (41 contre 61), sans optimisation du chemin de rendu :
variabilité de mesure, pas de gain causal démontré.

Scrub scripté interrompu (status=cancelled, 5/10 cibles) : médiane
59,4 ms, P95/max 79,5 ms sur 5 cibles seulement, 9 images
instrumentées ; ne pas assimiler à une recette complète réussie.
Relancer sans interaction, garder le rapport complet.
Temps de préparation et consommation CPU/RAM non fournis.

Priorité proposée : mesurer/diminuer le résidu du transport RGB HTTP
et du client à travers des changements bornés et comparés, puis
optimiser la composition MLT si nécessaire. Conserver les
autorisations, contrôles de révision et intégrité des images ; aucun
changement de résolution ni de qualité. Qualification E1 réelle
toujours ouverte.

## Optimisation RGB 1 — réutilisation du tampon client

La pompe NativePlayback conserve un tampon RGB de taille exacte
(width × height × 3), distinct du tampon RGBA déjà réutilisé.
Chaque requête normale est attendue, puis la frame confirmée est
peinte synchroniquement avant la suivante. L'aperçu des gestes
conserve ses propres allocations. Le tampon emprunté ne peut pas
être partagé entre requêtes simultanées : la capacité complète est
verrouillée jusqu'à la fin de la lecture ou son échec, et les vues
partielles sont refusées. Une réponse invalide ne produit aucune
frame ; le tampon peut avoir été partiellement écrit si le flux
est tronqué et n'est jamais peint dans ce cas. Le flux valide
suivant doit intégralement le remplir. L'intégrité des en-têtes
de session, serial, projet, révision, position, dimensions, type,
taille et chronométrage natif reste vérifiée ; les en-têtes
invalides sont rejetés avant copie. Le lecteur est annulé en cas
d'échec avant EOF, libéré sans annulation redondante après EOF.

À 960 × 540, 1 555 200 octets (1,48 Mio) d'allocation de tampon
RGB par image ne sont plus renouvelés dans cette pompe, soit
environ 1,39 Go d'allocations évitées sur 900 requêtes théoriques.
Ce chiffre ne constitue pas un gain net équivalent de RAM ni
une mesure de latence. Les chunks du flux sont toujours copiés
dans le tampon et la conversion RGB/RGBA est inchangée.

Nouveaux champs client, agrégés aussi par couche et dans les
images du scrub : fetch_to_headers (appel fetch jusqu'aux en-têtes),
body_read_and_copy (lecture du corps et copie) et
headers_minus_server (écart signé, en-têtes moins temps serveur
inclusif). Ce dernier ne mesure pas un temps réseau isolé.
Les compteurs de couverture et les statistiques historiques
demeurent. Pas de modification HTTP/1.0, de la sécurité,
de l'IPC, du renderer ou de la résolution.

Tests Node ciblés : studio.test.js et playback-measurement.test.js,
19/19 réussis (copie multi-chunk, refus de taille, refus simultané
sur même ArrayBuffer, métadonnées incorrectes, flux tronqué/long,
réutilisation après échec, statistiques). Build React complet
et mesure WebView2 réelle non exécutés ici. Refaire le stress
test identique et comparer au benchmark instrumenté df55c0d,
notamment la séparation en-têtes/corps. Ne pas déclencher de CI.


## Mesure RGB 1 Windows (après 699aa0a)

Rapport complet propriétaire, révision 2, 960 × 540, 900 images à
30 i/s, PCM 1 440 000 échantillons par canal. Lecture complète
0–899 en 30052 ms, 867 nouvelles peintures, 32 sauts, 28,8 appels
canvas/s, retard vidéo max 2 images. 867/867 timings natifs/client.

| Indicateur | Référence instrumentée | RGB 1 |
|---|---:|---:|
| Images sautées | 41 | 32 |
| HTTP médiane / P95 / max (ms) | 30 / 39,9 / 67,8 | 28,8 / 38,9 / 56,7 |
| Canvas médiane / P95 (ms) | 1,3 / 1,5 | 1,3 / 1,6 |
| Requête + canvas médiane / P95 / max (ms) | 31,4 / 41,3 / 69,1 | 30,2 / 40,3 / 58 |
| MLT médiane / P95 (ms) | 9,974 / 19,58 | 9,941 / 19,4 |
| IPC médiane / P95 (ms) | 0,455 / 0,636 | 0,457 / 0,599 |
| Serveur inclusif médiane / P95 (ms) | 16,32 / 26,042 | 16,09 / 26,008 |
| Résidu HTTP-serveur médiane / P95 (ms) | 13,117 / 16,238 | 12,321 / 15,416 |

Nouveaux chronométrages client : fetch aux en-têtes 27,6/37,6 ms
(médiane/P95), lecture/copier corps 1,1/1,8 ms, résidu en-têtes
moins intervalle serveur 11,133/13,795 ms. Le résidu médian se
situe surtout avant la réception des en-têtes ; la copie du corps
n'est pas le premier facteur dans cette mesure. Ne pas attribuer
ce résidu à la seule ouverture TCP : il comprend également
l'ordonnancement client et les traitements précédant le début du
chronométrage serveur. Évaluer une modification de transport
bornée (par exemple réutilisation de connexion sur route RGB
uniquement), avec vérifications d'isolation/framing et mesure
comparative, avant toute généralisation.

Par nombre de clips actifs (1/2/3) : 569/223/75 peintures ;
médiane totale 29,1/34,8/39,3 ms, P95 33,2/42,4/45,1 ms ;
résidu en-têtes-serveur médian 11,053/11,297/11,134 ms. Gain
observé limité et non causal sur une seule répétition, surtout
sur une couche ; budget 33,33 ms dépassé sur les superpositions.

Scrub scripté complet 10/10 (status=ok), 16 intermédiaires,
2539 ms, médiane 55,15 ms, P95/max 90,9 ms, sous le seuil 100 ms.
Comparaison au premier stress complet (67,45/114 ms), pas au
scrub interrompu du benchmark instrumenté. 25 images de scrub
chronométrées ; corps médiane/P95 1,2/1,6 ms. La recette de
scrubbing satisfait le seuil sur cet essai, la fluidité de
lecture reste à consolider. Pas de mesure CPU/RAM ni temps de
préparation, pas de sortie physique ni export E1 réel.


## RGB 2 — expérience de connexion HTTP persistante

Uniquement dans le lanceur de qualification sur profil éphémère, option
`--keepalive-rgb` (désactivée par défaut) :

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --stress --keepalive-rgb --port 18766
```

Aucun changement global de protocole : seule une réponse 200 de la route
canonique POST native-monitor/<session>/sample, après lecture complète
du JSON et contrôles propriétaire/révision/intégrité, peut annoncer
HTTP/1.1 + Connection: keep-alive. Pas de persistance sur preview, PCM,
frame historique, erreurs ni autres routes. Refus de la persistance si
framing ambigu, Connection: close, Expect, Upgrade ou Transfer-Encoding.
Le socket n'est réutilisable qu'après écriture réussie ; fermeture sur
erreur, inactivité de 3 secondes ou au plus tard à la 128e image.
Le prochain appel repasse par les contrôles HTTP existants, et restaure
le délai normal une fois ses en-têtes lus. Pas de modification de qualité,
de résolution, du frontend ni du protocole MLT/IPC.

À la fermeture de l'application, le lanceur affiche deux compteurs
`persistent_responses` et `reused_responses` (réponses persistantes
envoyées, dont celles sur une connexion ayant déjà servi un sample
persistant). Ce ne sont ni des mesures du réseau ni des garanties de
réutilisation par WebView2. La réponse finale qui ferme une connexion
n'est pas comptée. Vérifier que le second compteur est significatif
avant d'interpréter la comparaison.

Tests isolés Python : 6/6, dont une vraie connexion HTTP locale réutilisée
et fermée sur une autre route. Test d'intégration propriétaire ajouté
au scénario simulateur de moniteur (à exécuter sur checkout complet).
Syntaxe Python vérifiée ; recette Desktop/MLT/WebView2 non exécutée ici.
Comparer le même stress de 900 images à la référence RGB 1, notamment
images sautées, P95 de requête + canvas et résidu en-têtes-serveur ;
refaire aussi les 10 scrubs. Aucun gain anticipé n'est validé sans
mesure Windows. Ne pas déclencher de CI.


## Mesure RGB 2 Windows (505eb40)

Rapport 960 × 540, 900 images à 30 i/s : lecture complète en 30049 ms,
856 peintures, 43 sauts, 28,5 canvas/s, retard audio/vidéo max 2 images.
HTTP médiane/P95 28,9/39,8 ms ; requête + canvas 30,65/41,5 ms ;
résidu en-têtes-serveur médiane/P95 11,027/13,875 ms.
Scrub 10/10, médiane/P95 49/69,2 ms. Compteurs de fin du profil :
900 réponses persistantes dont 885 réutilisées (98,33 %). Réutilisation
constatée, mais aucun gain de lecture établi par rapport à RGB 1
(32 sauts, 28,8 canvas/s). Le scrub est plus rapide sur cet essai
unique, sans preuve causale. Conserver opt-in.

## RGB 3 — anticipation d'une seule image (expérimental)

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --stress --prefetch-rgb --port 18766
```

Sans `--keepalive-rgb` pour isoler la modification par rapport à RGB 1.
Le client signale la lecture active sur POST sample par `prefetch:true`.
Le serveur ne l'utilise que sur profil de qualification explicitement
activé et transport mémoire MLT. L'anticipation de la position +1 est
placée dans le slot de demande existant après validation complète de
l'image courante. Elle peut se dérouler en parallèle du transfert RGB.
La réponse spéculative (au plus une image supplémentaire, 1 555 200
octets à 960×540 hors overhead) reste privée au mailbox ; aucune peinture
ou modification de cible sans demande exacte de l'horloge.

Si la demande suivante correspond exactement à la génération et à la
position spéculatives, elle promeut le résultat déjà prêt (ready) ou le
décodage en cours/attente (pending). Sinon (miss), la génération change et
le travail obsolète est ignoré ; un décodage déjà engagé peut néanmoins
devoir finir avant le suivant. Le scrub, les demandes non anticipées,
le seek, les aperçus et les actualisations de révision invalident le slot ;
une pause sans nouvelle demande peut laisser une seule image en réserve,
sans chaîne autonome de décodage. Aucun deuxième moteur MLT ni changement
d'horloge audio, de résolution ou de contrôles propriétaire.

En-tête X-Studio-Prefetch optionnel (ready/pending/miss) et compteurs
par réponse dans les rapports native.prefetch ; le terminal affiche
également les compteurs globaux à la fermeture. Pour ready/pending, le
décodage et l'IPC peuvent commencer avant la requête ; les durées réelles
sont conservées mais ne sont pas soustraites de server_inclusive. Le
résidu server_minus_decode_ipc ne couvre donc que les demandes non
anticipées ou miss. Aucun gain n'est considéré établi avant mesure.

Tests locaux ciblés : 9/9 Python (mailbox, protocole simulé, préchargement,
invalidation), 21/21 Node (contrat RGB et mesures). Test d'intégration HTTP propriétaire enrichi (non exécuté ici). Build complet React
et MLT réel Windows/WebView2 non exécutés ici. Ne pas déclencher de CI.


## Qualification RGB 3 Windows — deux répétitions et combinaison

| Indicateur | RGB 3 essai 1 | RGB 3 essai 2 | RGB 2 + 3 |
|---|---:|---:|---:|
| Peintures nouvelles / sauts | 899 / 0 | 899 / 0 | 899 / 0 |
| Canvas/s | 29,9 | 29,9 | 29,9 |
| HTTP médiane / P95 (ms) | 18,1 / 21,1 | 17,1 / 19,3 | 16,4 / 19,4 |
| HTTP + canvas médiane / P95 (ms) | 19,6 / 22,8 | 18,4 / 20,6 | 17,8 / 21 |
| HTTP + canvas max (ms) | 51,4 | 46,1 | 34,6 |
| Scrub P95 (ms), 10/10 | 88 | 79,5 | 68,8 |
| Prête / en attente / miss | 885 / 13 / 1 | 887 / 11 / 1 | 893 / 5 / 1 |
| Retard vidéo max (images) | 1 | 1 | 1 |

Le dernier terminal a compté 996 réponses persistantes dont 972
réutilisées, sur toute la session. Trois lectures complètes sans
saut sur cette fixture ; la première image était déjà peinte. Gain
important associé à RGB 3, contribution supplémentaire de RGB 2
modeste et non isolée par une seule répétition combinée. Garder les
deux options expérimentales pendant la qualification étendue.

## Qualification étendue — scénarios opt-in

Ne change ni le moteur, ni les quotas existants, ni la fixture
`--stress` de 30 secondes. Source synthétique 720p de 31 s à 30 i/s
avec son, réutilisée par blocs de 30 s ; overlays animés par motif
vidéo mais effets statiques pour pouvoir tester les mises à jour
de transformation. Trois périodes de superposition de 3 s, au
début, milieu et à la fin, pas une superposition continue.

| Option | Durée | Images | Clips visuels | Couches simultanées max |
|---|---:|---:|---:|---:|
| `--scenario long120` | 120 s | 3600 | 10 | 3 |
| `--scenario long300` | 300 s | 9000 | 16 | 3 |
| `--scenario layers6` | 30 s | 900 | 16 | 6 |

Tous restent sous les plafonds de 300 s et 24 clips visuels, et
10 clips audio au maximum. L'essai de 5 minutes atteint exactement
le plafond PCM de 14 400 000 échantillons par canal. Le lanceur garde
un profil jetable et n'importe aucun média personnel. Le mode 30 s
historique n'est pas modifié ; `--stress` et `--scenario` sont exclusifs.

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --scenario long120 --prefetch-rgb --measure-resources --port 18766
```

Refaire ensuite avec long300 puis layers6, séparément, en fermant
le Desktop entre chaque session. Pour chaque lancement :
1. Ouvrir le montage nommé par le terminal, préparer le moniteur,
   noter les erreurs éventuelles et le temps de préparation observé.
2. Lire sans interruption du début à la fin. Copier immédiatement
   le rapport JSON complet, puis effectuer le scrub 10/10 et copier
   le rapport avant les autres manipulations.
3. Vérifier pause/reprise et seeks rapides (début, milieu, fin).
   Sur un clip d'overlay, changer une transformation pendant
   lecture puis vérifier reprise/position et absence d'image
   ancienne. Un changement incompatible peut imposer une nouvelle
   préparation ; ne pas le considérer automatiquement comme un bug.
4. Fermer puis rouvrir le moniteur ; fermeture finale du Desktop.
   Copier RGB 3 et Ressources qualification. Les rapports de lecture
   successifs peuvent remplacer le précédent dans l'interface.

`--measure-resources` : échantillonnage Windows natif toutes les
2 s, arbre descendant du Python de qualification (inclut les
processus MLT et Desktop/WebView2 s'ils sont descendants visibles).
CPU en pourcentage de la capacité totale des CPU logiques, sur
deltas des processus observés aux deux points ; les processus courts
ou non accessibles peuvent manquer. RAM : somme des working sets
et octets privés, le working set peut compter plusieurs fois les
pages partagées. Pas une mesure GPU, pas la charge du PC entier.
La session commence au lancement du serveur, pas à la génération
des sources ; active_prefetch approxime les intervalles ayant au
moins dix samples anticipés, sans frontière exacte de lecture.
Sans RGB 3, cette catégorie reste vide. Compteurs d'erreurs et
processus illisibles, nombre d'échantillons et état d'arrêt signalés.
Les statistiques sont en mémoire bornée, affichées à la fermeture.
L'échantillonnage peut perturber légèrement les performances.

Validation locale : tests du plan via project_mlt.plan et audio_plan
pour les trois scénarios (total d'images, couches, quotas PCM), test
de l'agrégation et du PID réutilisé : 2 tests réussis. Génération
FFmpeg du nouveau fichier testée sous Linux : 930 images, 31 s,
1280×720, piste audio présente, environ 2,87 Mo. CLI et syntaxe
vérifiées. Appels Win32, préparation complète, mesures réelles et
cas ergonomiques restent à exécuter sous Windows ; aucune CI.


## Qualification étendue Windows — RGB 3

| Scénario | Long120 | Long300 | Layers6 RGB 3 | Layers6 sans RGB 3 |
|---|---:|---:|---:|---:|
| Peintures / sauts | 3597 / 2 | 8997 / 2 | 756 / 143 | 797 / 102 |
| Canvas/s | 30 | 30 | 25,2 | 26,5 |
| HTTP médiane / P95 (ms) | 17,2 / 20,3 | 17 / 20,9 | 17,1 / 70,4 | 27,2 / 51 |
| HTTP + canvas P95 (ms) | 21,7 | 22,4 | 71,8 | 52,4 |
| Retard vidéo max (images) | 2 | 2 | 4 | 3 |
| Scrub P95 (ms) | 80,9 (8/10 annulé) | 79,6 (10/10) | 87,7 (10/10) | 133,1 (10/10) |
| Prête / en attente / miss | 3574 / 20 / 3 | 8945 / 49 / 3 | 622 / 9 / 125 | — |
| CPU moyen actif (%) | 9,67 | 9,8 | 10,83 | non mesuré |
| WS moyen/max actif (Mio) | 1099/1340 | 1357/1728 | 1149/1476 | non mesuré |

Les deux lectures longues atteignent le bout. À six couches, la
médiane HTTP+canvas passe de 51,2 ms sans RGB 3 à 69,2 ms avec ;
sur une couche, elle diminue de 28,3 à 18,3 ms. À six couches, zéro
ready, 7 pending, 121 miss sur 128 peintures avec RGB 3. MLT médian
31,782 ms avec et 31,494 ms sans, mais le résidu serveur-décode-IPC
global sur les miss avec RGB 3 est 21,195 ms contre 4,974 ms sans.
Compatible avec un décodage spéculatif abandonné qui occupe encore
le worker unique. La causalité et la répétabilité restent à confirmer.
Le CPU machine total bas ne prouve pas l'absence de saturation locale.
Pas de comparaison CPU actif sans RGB 3, car la catégorie est vide.

## RGB 4 — préchargement adaptatif opt-in

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --scenario layers6 --adaptive-rgb --measure-resources --port 18766
```

RGB 3 et RGB 4 sont des options exclusives. RGB 2 reste désactivé
pour cette comparaison. En production, aucune activation par défaut.
Le même mailbox, une seule requête en vol et au plus une image
anticipée ; aucun changement de rendu, de cadence, d'horloge audio ou
des contrôles propriétaire. Après validation de chaque image, mesurer
le coût réel MLT+IPC. Suspendre les nouvelles anticipations s'il atteint
70 % de la période d'image (23,33 ms à 30 i/s), si la mesure manque ou
si la position demandée diffère de la précédente anticipation. Reprendre
après trois mesures consécutives <=55 % de la période (18,33 ms à 30 i/s).
Ces seuils sont des choix expérimentaux, pas des garanties de délai.
Une anticipation déjà engagée ne peut pas être interrompue ; le prochain
seek change toujours la génération et le résultat obsolète est ignoré.
Réinitialiser la politique lors d'un sample hors lecture, seek explicite,
preview ou mise à jour dynamique de révision.

Les réponses en lecture suspendue utilisent `X-Studio-Prefetch: bypass`
lorsqu'elles sont décodées normalement. Ce mode maintient la validation
decode+IPC <= server_inclusive et est compté séparément, également par
nombre de couches dans le JSON. La console RGB 4 rapporte miss, ready,
pending, bypass ; les décisions scheduled, suppressed, obsolete, resumed
sont des compteurs globaux. suppressed compte les décisions de ne pas
anticiper, pas les images sautées. Les mesures CPU active_prefetch
utilisent la somme des quatre modes de lecture. Rebuild React nécessaire
pour accepter le nouvel en-tête et les statistiques.

Validation locale : 4 tests Python (seuils, hystérésis, cadence, slot
unique et absence de nouvelle spéculation en surcharge), 23 tests Node
contrat et agrégation. Un test du vrai chemin HTTP avec worker simulé a
été enrichi mais n'a pas été exécuté ici. Syntaxe Python et CLI vérifiées ;
build React complet, MLT et WebView2 Windows restent à qualifier. Aucun
gain de performance encore mesuré pour RGB 4. Comparer d'abord layers6,
puis refaire le stress historique et les lectures longues si concluant.


## Mesure RGB 4 Windows (7dbdaa7) et ajustement RGB 4.1

| Indicateur | Layers6 RGB 4 | Stress historique RGB 4 |
|---|---:|---:|
| Peintures / sauts | 795 / 104 | 882 / 17 |
| Canvas/s | 26,5 | 29,3 |
| HTTP médiane / P95 (ms) | 17,9 / 53,2 | 17,8 / 38,3 |
| HTTP+canvas P95 (ms) | 54,6 | 39,7 |
| Scrub P95 (ms), 10/10 | 141 | 76,2 |
| Retard vidéo max (images) | 3 | 2 |
| Miss / ready / pending / bypass | 1 / 619 / 3 / 172 | 1 / 755 / 11 / 115 |
| Scheduled / suppressed / obsolete / resumed | 622 / 172 / 0 / 3 | 766 / 115 / 0 / 12 |
| CPU moyen actif (%) | 9,61 | 10,22 |

Layers6 : médiane HTTP+canvas 19 ms à une couche et 53 ms à six
couches, contre 18,3/69,2 ms RGB 3 et 28,3/51,2 ms sans RGB 3.
La garde semble supprimer la pénalité de spéculation obsolète, mais
n'améliore pas le débit en charge maximale ; le scrub ne satisfait pas
la cible sur cet essai. Stress historique : les 73 bypass sur 75
peintures à trois couches concordent avec un seuil de reprise trop
prudent (MLT médiane 19,471 ms avant IPC, >18,33 ms). Corrélation
compatible avec la régression depuis RGB 3, pas preuve causale.

RGB 4.1 conserve la garde, le mailbox, le protocole et les compteurs
sans modifier le frontend. Profil opt-in distinct, sélectionné une
fois à l'ouverture du moniteur ; pas de changement de comportement des
options précédentes. Reprise après trois coûts MLT+IPC consécutifs
inférieurs ou égaux à 75 % de la période d'image, suspension à partir
de 85 %, soit 25 et 28,33 ms à 30 i/s. La suspension immédiate si
anticipation obsolète ou mesure absente est maintenue. Les resets
conservent le profil sélectionné. Les seuils restent des hypothèses
à vérifier, pour éviter de supprimer les anticipations utiles à trois
couches tout en les suspendant à six couches. Priorité au test
historique d'abord, puis layers6 si concluant.

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --stress --adaptive-rgb-41 --measure-resources --port 18766
```

Pas de rebuild React (contrat RGB 4 inchangé). Les trois sélecteurs
d'anticipation sont exclusifs. Tests locaux : 15/15 Python, dont 9
régressions lecteur/mailbox et 6 tests de politique (anciens
tests inchangés, deux nouveaux tests de seuils, reset, cadence et
obsolescence), compilation Python et refus des options contradictoires
vérifiés. Pas de test MLT/WebView2 réel ici, aucune CI. Qualification
des performances et décision d'activation par défaut ouvertes.


### Profil MLT interne (opt-in)

RGB 4.1 reste expérimental. Sur les mesures Windows précédentes : stress 30 s,
899 images dessinées sans saut signalé ; six couches, 798 images dessinées et
101 sauts signalés. La médiane MLT sur six couches actives atteignait 31,458 ms
(budget image : 33,33 ms à 30 fps). Avant d'optimiser, isoler les appels MLT.

Dans MSYS2 UCRT64, depuis la racine du dépôt :

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --scenario layers6 --adaptive-rgb-41 --measure-resources --measure-mlt --port 18766
```

Le rapport `MLT profil :` est émis à la fermeture de l'application. Il regroupe
les résultats IPC décodés par nombre de clips visuels actifs et distingue sample
et preview. Il inclut éventuellement des images anticipées puis abandonnées,
ainsi que les scrubs : ce n'est pas le nombre d'images affichées. Les mesures
incluent préparation des transformations, seek, get_frame, get_image, copie
RGB Python, reste et total MLT. `get_image` peut déclencher le décodage, la
composition et la conversion paresseux : ne pas les attribuer séparément sans
instrumentation native supplémentaire. Tampon optionnel borné à 20 000 mesures ;
les mesures excédentaires sont comptées dans dropped. Aucun changement de
seuil RGB 4.1 ni du format de mesure WebView2.


### Résolution d’aperçu MLT réduite (expérience suivante)

Le profil Windows sur six couches (834 résultats IPC, 0 échantillon perdu)
indique une médiane de 28,407 ms dans `get_image` contre 5,835 ms avec une
couche. Total MLT : 33,224 ms contre 10,563 ms. Lecture WebView2 : 793 images
dessinées, 106 sauts, 26,4 images/s. Le P95 du scrub est de 106,9 ms.
`get_image` peut englober plusieurs étages natifs : ne pas attribuer le coût
au seul décodeur ni au seul compositeur.

Expérience indépendante, sans modifier les seuils RGB 4.1 ni les médias source
ou proxies. La résolution du graphe MLT, du fond noir, du tampon RGB et du Canvas
est réduite ; le plan audio, cadrage relatif et cadence restent identiques. Le
projet et le pipeline d’export ne sont pas modifiés. Les options sont réservées
au graphe dynamique 960 × 540 de qualification ; les autres graphes refusent
explicitement le réglage. Le comportement par défaut reste inchangé.

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --scenario layers6 --adaptive-rgb-41 --measure-resources --measure-mlt --preview-resolution 640x360 --port 18766
```

Contrôler la résolution effective dans le JSON du Canvas, lire jusqu'au bout,
mesurer les 10 scrubs, vérifier visuellement cadrage et transformations,
puis fermer et conserver le rapport MLT et ressources. Comparer à 960 × 540,
puis tester éventuellement `480x270`. Pixels RGB : 44,4 % et 25 % de la
référence respectivement. Le gain réel et la qualité visuelle restent à mesurer.


### Proxies vidéo réduits, moniteur 960 × 540

Comparaison de sortie seule (proxies standard) : 960 × 540 = 26,4 images/s,
106 sauts ; 640 × 360 = 26,8 images/s, 93 sauts ; 480 × 270 = 27,4 images/s,
76 sauts. À six couches, la médiane de get_image passe de 28,407 à 24,509 ms,
le total MLT de 33,224 à 28,748 ms et le P95 scrub de 106,9 à 112,3 ms.
Le gain de sortie est modeste vis-à-vis de la réduction de pixels.

Pour isoler le poids des sources, conserver la résolution du graphe/Canvas
à 960 × 540, réduire uniquement les proxies vidéo H.264 (ratio conservé,
seuils de 640 × 360 ou 480 × 270). Images fixes, audio, réglages d’encodage
hors résolution, cadence, durée et exports restent inchangés. Les proxies
vidéo réduits sont validés à leur propre limite et séparés dans le cache ;
les entrées standard, audio et image conservent leurs clés historiques.
Mode réservé au graphe dynamique 960 × 540, exclusif de la réduction de sortie.
Avec le profilage MLT, `video_proxy_sizes` indique les dimensions effectives
uniques des proxies vidéo préparés, sans identifiant ni chemin.

```bash
cd "/c/Users/xavie/OneDrive/Bureau/Claude AI Entreprise v-gpt/Command-HQ-V2"
python -I outils/parcours/studio_desktop_qualification.py --scenario layers6 --adaptive-rgb-41 --measure-resources --measure-mlt --proxy-resolution 480x270 --port 18766
```

Vérifier le cadrage, le JSON WebView2 (960 × 540, 900 images, 30 fps), faire
la lecture complète et les dix scrubs. Les performances Windows restent à qualifier.

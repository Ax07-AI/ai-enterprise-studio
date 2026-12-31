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

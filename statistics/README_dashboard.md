# Tableau de bord MemoMove

Lance l'interface depuis le dossier `statistics` :

```bash
python3 memomove_dashboard.py
```

Ouvre ensuite <http://127.0.0.1:8765> dans le navigateur. Pour consulter l'interface depuis un autre ordinateur du réseau, démarre le serveur avec `--host 0.0.0.0`, puis ouvre l'adresse IP de la Raspberry Pi sur le port `8765`.

Le tableau de bord liste les sessions de `memomove_logs`, lance `memomove_processor.py` sur la session choisie et affiche les résultats. Il permet de sélectionner une manche ou une tentative, filtrer par mouvement et par type de segment, consulter les statistiques et ouvrir les squelettes ainsi que la frise générée. La case « Générer les GIF » active la génération des animations lors de l'analyse.

Le serveur utilise la bibliothèque standard Python. Le processeur conserve ses dépendances habituelles (`numpy` et `matplotlib`).

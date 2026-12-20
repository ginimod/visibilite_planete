# Visibilite Planete

Samedi 19 Décembre 2026, je tombe sur un [post](https://social.sciences.re/@david_alberto/117814440813003947) de David Alberto sur le projet Christophe Yamahata https://observablehq.com/@christophe-yamahata/planets-and-moon-visibility-chart à partir de son script orignal https://www.astrolabe-science.fr/diagramme-visibilite-planetes .

Ca m'a tellement chauffé que je me suis lancé dans un _hack_ pour les couvrir mes besoins

- passage en cli
- Fichier Theming
- Fichier Astres 
- Fichier Zone d'observation

![](visibilite_planetes_cayenne_2026-12-20.svg)

```
usage: visibilite.py [-h] [-z ZONE] [-a ASTRES] [-t THEME] [-d DATE]
                     [-f {png,svg,pdf,all}] [-o OUTPUT_DIR] [-e EPHEMERIDE]

Trace la carte polaire de visibilité du Soleil, de la Lune et des planètes.

options:
  -h, --help            show this help message and exit
  -z, --zone ZONE
  -a, --astres ASTRES
  -t, --theme THEME
  -d, --date DATE
  -f, --format {png,svg,pdf,all}
  -o, --output-dir OUTPUT_DIR
  -e, --ephemeride EPHEMERIDE

```

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Créé Mai 2026
@auteur: David ALBERTO (www.astrolabe-science.fr)
Ce script trace un graphique donnant les heures de lever et de coucher
du Soleil, de la Lune et des planètes, pour une date donnée.
Heure locale selon le temps légal.

# Hack  du theming
Gini Décembre 2026
"""
import argparse
import datetime as dt
import json
import locale
from pathlib import Path
import re

import matplotlib.pyplot as plt
import numpy as np
from pytz import timezone
from skyfield import almanac
from skyfield.api import load, wgs84
import yaml

# =============================================================================
# Paramètres géométriques et généraux
# =============================================================================
R = 2.4             # rayon du graphique
RAYON_DEPART = 1.2  # rayon du premier astre affiché
PAS_RAYON = 0.2     # écart entre chaque orbite/arc

pi = np.pi
psd = pi / 2

AUTHOR = {"Author": "D. Alberto (www.astrolabe-science.fr)"}
LOCALE = "fr_FR.UTF-8"


def parse_args():
    dossier = Path(__file__).parent
    parser = argparse.ArgumentParser( description="Trace la carte polaire de visibilité du Soleil, de la Lune et des planètes." )
    parser.add_argument("-z", "--zone", type=Path, default=dossier / "zone.yml")
    parser.add_argument("-a", "--astres", type=Path, default=dossier / "astres.yml")
    parser.add_argument("-t", "--theme", type=Path, default=dossier / "theme.yml")
    parser.add_argument("-d", "--date", type=str, default="20/12/2026")
    parser.add_argument("-f", "--format",type=str.lower,choices=["png", "svg", "pdf", "all"],default="all",)
    parser.add_argument("-o", "--output-dir", type=Path, default=dossier)
    parser.add_argument("-e", "--ephemeride", type=Path, default=dossier / "de421.bsp")
    return parser.parse_args()


def slugify_filename(value):
    cleaned = re.sub(r"[^\w.-]+", "_", value.strip().lower(), flags=re.UNICODE)
    return cleaned.strip("._") or "zone"

def parse_date_fr(date_str):
    try:
        parsed = dt.datetime.strptime(date_str, "%d/%m/%Y")
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Date invalide '{date_str}'. Format attendu : JJ/MM/AAAA (ex: 01/02/2026)."
        ) from exc
    return parsed.day, parsed.month, parsed.year

args = parse_args()
jour, mois, annee = parse_date_fr(args.date)

# =============================================================================
# Chargement des configurations externes
# =============================================================================
with open(args.astres, "r", encoding="utf-8") as f:
    ASTRES = ASTRES = yaml.safe_load(f)

with open(args.zone, "r", encoding="utf-8") as f:
    config_zone = yaml.safe_load(f)

with open(args.theme, "r", encoding="utf-8") as f:
    THEME = yaml.safe_load(f)

nom_zone = str(config_zone.get("name") or args.zone.stem)
latitude = float(config_zone["latitude"])
longitude = float(config_zone["longitude"])
altitude = float(config_zone["altitude"])
LIEU_OBSERVATION = wgs84.latlon(latitude, longitude, elevation_m=altitude)
FUSEAU = timezone(config_zone["fuseau"])

plt.rcParams["font.family"] = THEME["police"]["famille"]
plt.rcParams["font.sans-serif"] = THEME["police"]["liste"]
plt.rcParams["lines.solid_capstyle"] = THEME["police"]["capstyle"]

try:
    locale.setlocale(locale.LC_ALL, LOCALE)
except locale.Error:
    pass

astres_affiches = [nom for nom, cfg in ASTRES.items() if cfg.get("afficher", True)]
RAYONS_ASTRES = { nom: round(RAYON_DEPART + i * PAS_RAYON, 2)  for i, nom in enumerate(astres_affiches)}
Rmin = RAYON_DEPART - 0.1

tailles_cfg = THEME.get("tailles", {})
couleurs_cfg = THEME.get("couleurs", {})

prop_pointsolaire = dict(
    s=tailles_cfg.get("point_soleil", 20),
    c=couleurs_cfg["soleil"]["point"],
    ec=couleurs_cfg["soleil"]["bord"],
    lw=THEME["epaisseurs"]["point_soleil_bord"],
    clip_on=False,
    zorder=8,
)

# =============================================================================
# Éphémérides et calculs
# =============================================================================
EPHEMERIDE = load(str(args.ephemeride))
SUN = EPHEMERIDE["sun"]
EARTH = EPHEMERIDE["earth"]
OBSERVATEUR = EARTH + LIEU_OBSERVATION

date = FUSEAU.localize(dt.datetime(annee, mois, jour))
ts = load.timescale()
t = ts.from_datetime(date)
nextmidnight = ts.from_datetime(date + dt.timedelta(days=1))

# =============================================================================
# FONCTIONS
# =============================================================================

def LeverCoucherSoleil():
    f = almanac.risings_and_settings(EPHEMERIDE, SUN, LIEU_OBSERVATION)
    h, _ = almanac.find_discrete(t, nextmidnight, f)
    Hlever, Hcoucher = h
    Hlever = Hlever.astimezone(FUSEAU)
    Hcoucher = Hcoucher.astimezone(FUSEAU)
    duree = Hcoucher - Hlever
    dureeheures = duree.seconds // 3600
    dureemin = (duree.seconds // 60) % 60
    dureemin_str = f"0{dureemin}" if dureemin < 10 else str(dureemin)
    ax.text(
        0, 0,
        f"durée du jour : {dureeheures}h{dureemin_str}",
        c=couleurs_cfg["soleil"]["texte"],
        fontsize=tailles_cfg.get("police_duree", 9.0),
        ha="left", va="top", fontweight="bold",
        transform=ax.transAxes,
        zorder=9,
    )
    return Hlever, Hcoucher


def LeverCoucherAstre(astre):
    body = EPHEMERIDE[ASTRES[astre]["nom_skyfield"]]
    instant1, _ = almanac.find_risings(OBSERVATEUR, body, t, nextmidnight)
    instant2, _ = almanac.find_settings(OBSERVATEUR, body, t, nextmidnight)
    return instant1.astimezone(FUSEAU), instant2.astimezone(FUSEAU)


def anglehoraire(date):
    heures = float(date.strftime("%H"))
    minutes = float(date.strftime("%M"))
    return (heures + minutes / 60 - 12.0) * np.radians(15)


def fond_nuit():
    """Disque de nuit sur le layer le plus bas (rayon R)."""
    coul_nuit = couleurs_cfg.get("nuit")
    if not coul_nuit or str(coul_nuit).lower() == "none":
        return
    theta = np.linspace(0, 2 * pi, 360)
    ax.fill_between(theta, 0, R, color=coul_nuit, zorder=0)


def arcastre(astre):
    l, c = LeverCoucherAstre(astre)
    angleL = np.nan if len(l) == 0 else anglehoraire(l[0]) + pi
    angleC = np.nan if len(c) == 0 else anglehoraire(c[0]) + pi

    couleur = ASTRES[astre]["couleur"]
    rayon = RAYONS_ASTRES[astre]
    lw = THEME["epaisseurs"]["arc_astre"]

    if angleL < angleC:
        angle = np.arange(angleL, angleC, 0.01)
        ax.plot(angle, np.ones_like(angle) * rayon, c=couleur, lw=lw, zorder=5)
    else:
        if not np.isnan(angleC):
            angle = np.arange(0, angleC, 0.01)
            ax.plot(angle, np.ones_like(angle) * rayon, c=couleur, lw=lw, zorder=5)
        if not np.isnan(angleL):
            angle = np.arange(angleL, 2 * pi, 0.01)
            ax.plot(angle, np.ones_like(angle) * rayon, c=couleur, lw=lw, zorder=5)


def tracejour():
    L, C = LeverCoucherSoleil()
    HL = anglehoraire(L)
    HC = anglehoraire(C)
    couleur_jour = couleurs_cfg["jour"]
    couleur_texte = couleurs_cfg["soleil"]["texte"]
    decalage = tailles_cfg.get("decalage_texte_soleil", 0.25)
    fs_hc = tailles_cfg.get("police_lever_coucher", 8.5)
    lw = THEME["epaisseurs"]["secteur_fond"]

    for i in np.arange(pi + HL, pi + HC, 0.01):
        ax.plot([i, i], [0, R], c=couleur_jour, zorder=2, lw=lw)
    ax.scatter(pi + HL, R, **prop_pointsolaire)
    ax.scatter(pi + HC, R, **prop_pointsolaire)
    ax.text(
        pi + HL, R + decalage, L.strftime("%H:%M"),
        c=couleur_texte, fontsize=fs_hc, ha="center", va="center", zorder=9,
    )
    ax.text(
        pi + HC, R + decalage, C.strftime("%H:%M"),
        c=couleur_texte, fontsize=fs_hc, ha="center", va="center", zorder=9,
    )


def crepuscule(h=-18, couleurcrep=None):
    if couleurcrep is None:
        couleurcrep = couleurs_cfg["crepuscule"]["astronomique"]
    hrad = np.radians(h)
    _, dec, _ = EARTH.at(t).observe(SUN).apparent().radec()
    dec = dec.radians
    cosH = (
        np.sin(hrad) - np.sin(dec) * np.sin(np.radians(latitude))
    ) / (np.cos(dec) * np.cos(np.radians(latitude)))
    Hcrep = pi if abs(cosH) > 1 else np.arccos(cosH)
    f = almanac.meridian_transits(EPHEMERIDE, SUN, LIEU_OBSERVATION)
    time, _ = almanac.find_discrete(t, nextmidnight, f)
    DH = anglehoraire(time[1].astimezone(FUSEAU))
    angleaube = pi - Hcrep + DH
    anglecrep = pi + Hcrep + DH
    lw = THEME["epaisseurs"]["secteur_fond"]
    for i in np.arange(angleaube, anglecrep, 0.01):
        ax.plot([i, i], [Rmin, R], c=couleurcrep, zorder=1, lw=lw)


def cercle():
    """Rond central coloré au-dessus des secteurs et de la grille."""
    fond = couleurs_cfg["cercle_central"]["fond"]
    contour = couleurs_cfg["cercle_central"]["contour"]
    lw = THEME["epaisseurs"]["cercle_central"]
    theta = np.linspace(0, 2 * pi, 360)
    ax.fill_between(theta, 0, Rmin, color=fond, zorder=6)
    ax.plot(theta, np.full_like(theta, Rmin), color=contour, lw=lw, zorder=7)


def culmination():
    f = almanac.meridian_transits(EPHEMERIDE, SUN, LIEU_OBSERVATION)
    time, _ = almanac.find_discrete(t, nextmidnight, f)
    AH = anglehoraire(time[1].astimezone(FUSEAU)) + pi
    ax.scatter(AH, R, **prop_pointsolaire)


def culminationplanete(astre):
    cfg = ASTRES[astre]
    body = EPHEMERIDE[cfg["nom_skyfield"]]
    f = almanac.meridian_transits(EPHEMERIDE, body, LIEU_OBSERVATION)
    time, y = almanac.find_discrete(t, nextmidnight, f)
    for i, flag in enumerate(y):
        if flag:
            AH = anglehoraire(time[i].astimezone(FUSEAU)) + pi
            ax.scatter(
                AH,
                RAYONS_ASTRES[astre],
                s=tailles_cfg.get("point_astre", 20),
                c=cfg["couleur"],
                ec=couleurs_cfg["cercle_central"]["contour"],
                lw=THEME["epaisseurs"]["point_astre_bord"],
                zorder=7,
            )


def legende():
    leg = THEME["legende"]
    fs_leg = tailles_cfg.get("police_legende", 9.0)
    for n, planete in enumerate(astres_affiches):
        ax.text(
            leg["x"],
            leg["y_depart"] - n * leg["pas_y"],
            planete,
            c=ASTRES[planete]["couleur"],
            fontsize=fs_leg,
            ha="left", va="center", fontweight="bold",
            transform=ax.transAxes,
            zorder=9,
        )


# =============================================================================
# FIGURE ET GRAPHIQUE
# =============================================================================
fig = plt.figure(figsize=tuple(tailles_cfg["figure"]), constrained_layout=True)
fig.patch.set_alpha(0.0)
fig.patch.set_facecolor("none")

ax = plt.subplot(111, projection="polar", facecolor="none")
ax.set_theta_offset(-np.pi / 2)
ax.set_theta_direction(-1)
ax.set_rlim(0, R)
xticklabels = [f"{i}h" for i in np.arange(0, 24, 1)]
ax.set_xticks(np.radians(range(0, 360, 15)), xticklabels)
ax.set_xticks(np.radians(np.arange(0, 360, 7.5)), minor=True)
ax.set_yticks([])

couleur_heures = couleurs_cfg.get("heures", couleurs_cfg["grille"])
ax.tick_params(
    axis="x",
    which="major",
    pad=tailles_cfg.get("pad_heures", -2),
    labelsize=tailles_cfg.get("police_heures", 8.5),
    colors=couleur_heures,
)

ax.set_axisbelow(False)
ax.grid(lw=THEME["epaisseurs"]["grille"], c=couleurs_cfg["grille"], zorder=4)

# =============================================================================
# TRACÉ (ordre des layers)
# =============================================================================
fond_nuit()

crep = couleurs_cfg["crepuscule"]
crepuscule(-18, couleurcrep=crep["astronomique"])
crepuscule(-12, couleurcrep=crep["nautique"])
crepuscule(-6, couleurcrep=crep["civil"])

tracejour()
cercle()

for line in ax.xaxis.get_gridlines() + ax.yaxis.get_gridlines():
    line.set_zorder(4)

ax.scatter(0, 0, marker="+", c=couleurs_cfg["croix_centre"], zorder=8)

for planete in astres_affiches:
    arcastre(planete)
    culminationplanete(planete)

culmination()

# =============================================================================
# INDICATIONS
# =============================================================================
lat_str = f"{abs(latitude):.2f}°{'N' if latitude >= 0 else 'S'}".replace(".", ",")
lon_str = f"{abs(longitude):.2f}°{'E' if longitude >= 0 else 'O'}".replace(".", ",")

ax.text(
    THEME["infos"]["x"],
    THEME["infos"]["y"],
    f"{date.strftime('%d %B %Y')}\n\n{nom_zone}\nlat. {lat_str} - lon. {lon_str}",
    c=couleurs_cfg["texte_infos"],
    fontsize=tailles_cfg.get("police_infos", 8.0),
    fontweight="bold", ha="center", va="center",
    transform=ax.transAxes,
    zorder=9,
)

legende()

# =============================================================================
# CRÉATION IMAGES
# =============================================================================
args.output_dir.mkdir(parents=True, exist_ok=True)
date_slug = f"{annee:04d}-{mois:02d}-{jour:02d}"
zone_slug = slugify_filename(nom_zone)
base_out = args.output_dir / f"visibilite_planetes_{zone_slug}_{date_slug}"

export_cfg = THEME.get("export", {})
dpi = export_cfg.get("dpi", 300)
transparent = bool(export_cfg.get("transparent", False))

match args.format:
    case "png":
        fig.savefig(f"{base_out}.png", dpi=dpi, transparent=transparent)
    case "svg":
        fig.savefig(f"{base_out}.svg", dpi=dpi, transparent=transparent)
    case "pdf":
        fig.savefig(f"{base_out}.pdf", metadata=AUTHOR, transparent=transparent)
    case "all":
        fig.savefig(f"{base_out}.png", dpi=dpi, transparent=transparent)
        fig.savefig(f"{base_out}.svg", dpi=dpi, transparent=transparent)
        fig.savefig(f"{base_out}.pdf", metadata=AUTHOR, transparent=transparent)

# Version web (pygbag). La version de test pygame est dans jeu_interface.py.
import asyncio
import math
import os
import random
import json
import platform
import sys
import pygame
from structure_marelle import Marelle


# ---------------------------------------------------------------------------
# Palette jungle
# ---------------------------------------------------------------------------
NUIT = (12, 30, 18)
FORET = (28, 62, 34)
FEUILLE = (58, 118, 48)
FEUILLE_CLAIRE = (112, 168, 62)
BOIS_FONCE = (66, 40, 20)
BOIS = (122, 78, 38)
BOIS_CLAIR = (164, 112, 58)
PARCHEMIN = (236, 218, 172)
ENCRE = (62, 40, 18)
CREME = (252, 240, 205)
OR = (255, 200, 70)
ROUGE = (222, 72, 48)
VERT_VIF = (150, 235, 90)


# ---------------------------------------------------------------------------
# Logique du jeu
# ---------------------------------------------------------------------------
def dessiner_pion(screen, image, index_point):
    x, y = points[index_point]
    rect = image.get_rect(center=(x, y))
    screen.blit(image, rect)

def joueur_du_tour():
    return 1 if marelle.tour % 2 == 0 else 2

def joueur_oppose(joueur):
    other_player = {1: 2, 2: 1}
    return other_player[joueur]

def placer_pion(case_arr, case_dep=None):
    joueur = joueur_du_tour()
    coup_joue = None
    if marelle.tour < 18:
        if marelle.check_possible_init(case_arr):
            marelle.pions[case_arr] = joueur
            marelle.tour += 1
            coup_joue = case_arr
    else:
        if marelle.check_possible(case_dep, case_arr, joueur):
            marelle.pions[case_dep] = 0
            marelle.pions[case_arr] = joueur
            marelle.tour += 1
            coup_joue = case_arr
    return coup_joue


# ---------------------------------------------------------------------------
# IA : tirage au hasard parmi les coups valides uniquement
# ---------------------------------------------------------------------------
def est_tour_ia():
    return mode == MODE_IA and not win and joueur_actif() == JOUEUR_IA

def placer_pion_ia():
    cases_libres = [c for c in range(24) if marelle.check_possible_init(c)]
    return placer_pion(random.choice(cases_libres))

def jouer_ia():
    joueur = joueur_du_tour()
    coups = [(dep, arr)
             for dep in marelle.nombre_liste_pions(joueur)[1]
             for arr in range(24)
             if marelle.check_possible(dep, arr, joueur)]
    if not coups:
        marelle.tour += 1      # aucun coup possible : on passe son tour
        return None
    case_dep, case_arr = random.choice(coups)
    return placer_pion(case_arr, case_dep)

def retirer_pion_ia():
    cibles = marelle.nombre_liste_pions(joueur_oppose(joueur_qui_alligne))[1]
    if cibles:
        marelle.pions[random.choice(cibles)] = 0

def tour_ia():
    """Une action de l'IA : retrait, pose ou déplacement."""
    global alligne, last_move, joueur_qui_alligne, dernier_coup_ia
    if alligne:
        retirer_pion_ia()
        alligne = False
        return
    temp = placer_pion_ia() if marelle.tour < 18 else jouer_ia()
    if temp is not None:
        last_move = dernier_coup_ia = temp
        if marelle.check_alligne(last_move)[0]:
            alligne = True
            joueur_qui_alligne = marelle.check_alligne(last_move)[1]


# ---------------------------------------------------------------------------
# Textes
# ---------------------------------------------------------------------------
# SysFont ne marche pas sur le web : police par défaut de pygame, créée une seule fois par taille (et non à chaque appel).
_polices = {}

def get_police(taille, gras):
    cle = (taille, gras)
    if cle not in _polices:
        f = pygame.font.Font(None, taille)
        f.set_bold(gras)
        _polices[cle] = f
    return _polices[cle]


def afficher_texte_style(screen, texte, x, y, taille=36,
                         couleur=CREME,
                         ombre=BOIS_FONCE,
                         gras=False,
                         centre=False,
                         largeur_max=500,
                         espacement=6):

    font = get_police(taille, gras)

    # Découpage du texte en mots
    mots = texte.split(" ")
    lignes = []
    ligne_actuelle = ""

    for mot in mots:
        test = ligne_actuelle + " " + mot if ligne_actuelle else mot
        # Vérifie si la ligne dépasse la largeur maximale
        if font.size(test)[0] <= largeur_max:
            ligne_actuelle = test
        else:
            if ligne_actuelle:
                lignes.append(ligne_actuelle)
            ligne_actuelle = mot

    if ligne_actuelle:
        lignes.append(ligne_actuelle)

    # Affichage de chaque ligne
    hauteur_ligne = font.get_height() + espacement

    for i, ligne in enumerate(lignes):
        texte_surface = font.render(ligne, True, couleur)

        rect = texte_surface.get_rect()
        if centre:
            rect.center = (x, y + i * hauteur_ligne)
        else:
            rect.topleft = (x, y + i * hauteur_ligne)

        if ombre is not None:
            screen.blit(font.render(ligne, True, ombre), (rect.x + 2, rect.y + 3))
        screen.blit(texte_surface, rect)

    return len(lignes) * hauteur_ligne


# ---------------------------------------------------------------------------
# Décor
# ---------------------------------------------------------------------------
def dessiner_feuille(surface, x, y, longueur, angle, couleur):
    """Feuille pointue partant de (x, y) dans la direction 'angle' (degrés)."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    haut, bas = [], []
    for i in range(11):
        t = i / 10
        largeur = math.sin(math.pi * t) * longueur * 0.24
        px, py = x + ux * longueur * t, y + uy * longueur * t
        haut.append((px + vx * largeur, py + vy * largeur))
        bas.append((px - vx * largeur, py - vy * largeur))
    pygame.draw.polygon(surface, couleur, haut + bas[::-1])
    nervure = tuple(min(255, c + 35) for c in couleur)
    pygame.draw.line(surface, nervure, (x, y),
                     (x + ux * longueur * 0.85, y + uy * longueur * 0.85), 2)


def dessiner_planche(surface, rect, alea):
    """Planche de bois avec veinures et clous."""
    pygame.draw.rect(surface, (6, 16, 9), rect.move(5, 7), border_radius=18)  # ombre
    pygame.draw.rect(surface, BOIS_FONCE, rect, border_radius=18)
    interieur = rect.inflate(-10, -10)
    pygame.draw.rect(surface, BOIS, interieur, border_radius=14)
    for _ in range(rect.height // 5):
        y = alea.randint(interieur.top + 6, interieur.bottom - 6)
        x = alea.randint(interieur.left + 10, interieur.right - 80)
        couleur = alea.choice([BOIS_CLAIR, (104, 64, 30)])
        pygame.draw.line(surface, couleur, (x, y), (x + alea.randint(25, 70), y), 2)
    for cx in (rect.left + 18, rect.right - 18):
        for cy in (rect.top + 18, rect.bottom - 18):
            pygame.draw.circle(surface, BOIS_FONCE, (cx, cy), 6)
            pygame.draw.circle(surface, (190, 160, 110), (cx - 1, cy - 1), 3)


def creer_decor_panneau():
    """Fond du panneau latéral, dessiné une seule fois au démarrage."""
    alea = random.Random(7)  # décor identique à chaque lancement
    decor = pygame.Surface((PANNEAU_L, HEIGHT))

    # Dégradé vert
    for y in range(HEIGHT):
        t = y / HEIGHT
        couleur = tuple(int(FORET[i] * (1 - t) + NUIT[i] * t) for i in range(3))
        pygame.draw.line(decor, couleur, (0, y), (PANNEAU_L, y))

    # Feuillage en arrière-plan
    for _ in range(90):
        x = alea.choice([alea.randint(-20, 60), alea.randint(540, 620)])
        y = alea.randint(-20, HEIGHT)
        couleur = alea.choice([(30, 76, 36), (40, 92, 40), (22, 58, 30)])
        dessiner_feuille(decor, x, y, alea.randint(45, 95), alea.randint(0, 360), couleur)

    # Liane de séparation avec le plateau
    precedent = (8, 0)
    for y in range(0, HEIGHT + 20, 20):
        point = (8 + math.sin(y / 55) * 6, y)
        pygame.draw.line(decor, BOIS_FONCE, precedent, point, 9)
        pygame.draw.line(decor, FEUILLE, precedent, point, 4)
        if y % 60 == 0:
            dessiner_feuille(decor, point[0], y, 30,
                             alea.choice([-30, 35]), FEUILLE_CLAIRE)
        precedent = point

    # Panneau titre
    titre = pygame.Rect(90, 24, 420, 124)
    dessiner_planche(decor, titre, alea)
    afficher_texte_style(decor, "MARELLE", titre.centerx, 72, taille=92,
                         couleur=OR, gras=True, centre=True)
    afficher_texte_style(decor, "de la jungle", titre.centerx, 122, taille=34,
                         centre=True)
    for angle in (150, 185, 220):
        dessiner_feuille(decor, titre.left + 8, titre.top + 14, 62, angle, FEUILLE)
        dessiner_feuille(decor, titre.right - 8, titre.top + 14, 62, 180 - angle, FEUILLE)

    return decor


def creer_halo(rayon, couleur):
    """Cercle lumineux dégradé (transparent sur les bords)."""
    halo = pygame.Surface((rayon * 2, rayon * 2), pygame.SRCALPHA)
    for r in range(rayon, 0, -2):
        alpha = int(200 * (1 - r / rayon)) + 20
        pygame.draw.circle(halo, (*couleur, alpha), (rayon, rayon), r)
    return halo


# ---------------------------------------------------------------------------
# Affichage dynamique
# ---------------------------------------------------------------------------
def joueur_actif():
    # Après un moulin, marelle.tour a déjà avancé : c'est pourtant
    # le joueur qui a aligné qui doit retirer un pion.
    return joueur_qui_alligne if alligne else joueur_du_tour()


def infos_message():
    """Renvoie (phase, titre, consigne, couleur d'accent)."""
    if win and mode == MODE_IA and winner == JOUEUR_IA:
        return ("DÉFAITE", "L'IA gagne !", "La jungle t'attend pour la revanche.", OR)
    if est_tour_ia():
        consigne = "Elle retire un de vos pions..." if alligne else "L'IA réfléchit..."
        return ("MOULIN !" if alligne else "TOUR DE L'IA", "L'IA joue",
                consigne, ROUGE if alligne else FEUILLE)
    if win:
        return ("VICTOIRE", f"Joueur {winner} gagne !",
                "Félicitations, tu règnes sur la jungle.", OR)
    titre = f"Au tour du joueur {joueur_actif()}"
    if alligne:
        return ("MOULIN !", titre,
                "Supprimez un pion de votre adversaire.", ROUGE)
    if marelle.tour < 18:
        return ("POSE DES PIONS", titre,
                "Placez un pion sur une case libre de la grille.", FEUILLE)
    if pion_selected:
        return ("DÉPLACEMENT", titre,
                "Choisissez l'endroit de dépose.", FEUILLE)
    return ("DÉPLACEMENT", titre,
            "Sélectionnez un pion à bouger.", FEUILLE)


def dessiner_message(screen):
    phase, titre, consigne, accent = infos_message()
    rect = pygame.Rect(CENTRE_X - 260, 176, 520, 220)

    pygame.draw.rect(screen, (6, 16, 9), rect.move(5, 7), border_radius=16)
    pygame.draw.rect(screen, PARCHEMIN, rect, border_radius=16)
    pygame.draw.rect(screen, BOIS_CLAIR, rect, 5, border_radius=16)

    badge = pygame.Rect(0, 0, 270, 42)
    badge.center = (CENTRE_X, rect.top)
    pygame.draw.rect(screen, accent, badge, border_radius=21)
    pygame.draw.rect(screen, BOIS_FONCE, badge, 3, border_radius=21)
    afficher_texte_style(screen, phase, badge.centerx, badge.centery + 1, taille=32,
                         couleur=BOIS_FONCE if accent == OR else CREME,
                         ombre=None, gras=True, centre=True)

    afficher_texte_style(screen, titre, CENTRE_X, rect.top + 70, taille=54,
                         couleur=ENCRE, ombre=None, gras=True, centre=True)
    pygame.draw.line(screen, BOIS_CLAIR, (CENTRE_X - 110, rect.top + 105),
                     (CENTRE_X + 110, rect.top + 105), 3)
    afficher_texte_style(screen, consigne, CENTRE_X, rect.top + 140, taille=36,
                         couleur=ENCRE, ombre=None, centre=True, largeur_max=460)

    if win:
        dessiner_bouton(screen, BTN_NOUVELLE, "Nouvelle partie", 34)


def dessiner_carte_joueur(screen, joueur, y):
    rect = pygame.Rect(CENTRE_X - 260, y, 520, 150)
    actif = not win and joueur == joueur_actif()
    gagnant = win and joueur == winner

    screen.blit(cartes[joueur], rect.topleft)
    if actif or gagnant:
        pulsation = (math.sin(pygame.time.get_ticks() / 250) + 1) / 2
        pygame.draw.rect(screen, OR, rect.inflate(8, 8), 3 + int(pulsation * 3),
                         border_radius=22)

    image = icones[joueur]
    screen.blit(image, image.get_rect(center=(rect.left + 75, rect.centery)))

    nom = "Joueur 1 · Blancs" if joueur == 1 else "Joueur 2 · Noirs"
    if mode == MODE_IA and joueur == JOUEUR_IA:
        nom = "IA · Noirs"
    afficher_texte_style(screen, nom, rect.left + 140, y + 20, taille=42,
                         couleur=OR if actif or gagnant else CREME, gras=True)

    poses = (min(marelle.tour, 18) + (1 if joueur == 1 else 0)) // 2
    sur_plateau = marelle.nombre_liste_pions(joueur)[0]
    reserve = 9 - poses
    perdus = poses - sur_plateau

    # Réserve : un jeton par pion restant à poser
    afficher_texte_style(screen, "À poser", rect.left + 140, y + 67, taille=30)
    for i in range(9):
        centre = (rect.left + 255 + i * 27, y + 77)
        pygame.draw.circle(screen, BOIS_FONCE, centre, 11)
        if i < reserve:
            couleur = (240, 236, 220) if joueur == 1 else (25, 22, 20)
            pygame.draw.circle(screen, couleur, centre, 8)
            pygame.draw.circle(screen, CREME, centre, 9, 1)

    afficher_texte_style(screen, f"Sur le plateau : {sur_plateau}",
                         rect.left + 140, y + 108, taille=30)
    afficher_texte_style(screen, f"Perdus : {perdus}",
                         rect.left + 380, y + 108, taille=30)


def dessiner_reperes(screen):
    """Aides visuelles sur le plateau (dessinées par-dessus les pions)."""
    if win:
        return
    temps = pygame.time.get_ticks()
    pulsation = int((math.sin(temps / 200) + 1) * 2)
    if dernier_coup_ia is not None and marelle.pions[dernier_coup_ia] == JOUEUR_IA:
        pygame.draw.circle(screen, VERT_VIF, points[dernier_coup_ia], 32, 3)

    if alligne:
        cible = joueur_oppose(joueur_qui_alligne)
        for i in marelle.nombre_liste_pions(cible)[1]:
            pygame.draw.circle(screen, ROUGE, points[i], 36 + pulsation, 4)
    elif pion_selected:
        joueur = joueur_du_tour()
        pygame.draw.circle(screen, OR, points[pion_selected_val], 36 + pulsation, 5)
        for i in range(24):
            if marelle.check_possible(pion_selected_val, i, joueur):
                pygame.draw.circle(screen, BOIS_FONCE, points[i], 13 + pulsation)
                pygame.draw.circle(screen, VERT_VIF, points[i], 9 + pulsation)

    if est_tour_ia():
        return

    # Survol de la souris
    x, y = pygame.mouse.get_pos()
    for px, py in points:
        if abs(px - x) <= tolerance and abs(py - y) <= tolerance:
            pygame.draw.circle(screen, CREME, (px, py), 30, 2)


def dessiner_lucioles(screen):
    t = pygame.time.get_ticks() / 1000
    for i, (x, y) in enumerate(lucioles):
        dx = math.sin(t * 0.7 + i) * 18
        dy = math.cos(t * 0.5 + i * 2) * 14
        screen.blit(halo_luciole, (x + dx - 8, y + dy - 8))


# ---------------------------------------------------------------------------
# Sauvegarde / chargement
# ---------------------------------------------------------------------------
# Sur le web, les fichiers disparaissent au rechargement de la page : les parties
# sont gardées dans le localStorage du navigateur du joueur.
SUR_LE_WEB = sys.platform == "emscripten"
CLE_STOCKAGE = "marelle_sauvegardes"
DOSSIER_SAUVEGARDES = "sauvegardes"   # utilisé seulement hors navigateur
NB_LIGNES_VISIBLES = 7


def chemin_sauvegarde(nom):
    return os.path.join(DOSSIER_SAUVEGARDES, f"{nom}.json")


def lire_stockage_web():
    """Dictionnaire {nom: données}, de la plus ancienne à la plus récente."""
    try:
        brut = platform.window.localStorage.getItem(CLE_STOCKAGE)
        data = json.loads(str(brut)) if brut else {}
    except Exception as erreur:        # stockage bloqué ou contenu abîmé
        raise OSError("Stockage du navigateur indisponible") from erreur
    return data if isinstance(data, dict) else {}


def ecrire_sauvegarde(nom, data):
    if SUR_LE_WEB:
        toutes = lire_stockage_web()
        toutes.pop(nom, None)          # replacée en dernier = la plus récente
        toutes[nom] = data
        try:
            platform.window.localStorage.setItem(CLE_STOCKAGE, json.dumps(toutes))
        except Exception as erreur:
            raise OSError("Enregistrement refusé par le navigateur") from erreur
    else:
        os.makedirs(DOSSIER_SAUVEGARDES, exist_ok=True)
        with open(chemin_sauvegarde(nom), "w", encoding="utf-8") as file:
            json.dump(data, file)


def lire_sauvegarde(nom):
    if SUR_LE_WEB:
        return lire_stockage_web()[nom]
    with open(chemin_sauvegarde(nom), "r", encoding="utf-8") as file:
        return json.load(file)


def enregistrer(file_name):
    ecrire_sauvegarde(file_name, {
        "mode": mode,
        "tour": marelle.tour,
        "pions": marelle.pions,
        # Si on enregistre en plein moulin, on le conserve
        "alligne": alligne,
        "joueur_qui_alligne": joueur_qui_alligne,
    })


def charger(file_name):
    global pion_selected, pion_selected_val, last_move, joueur_qui_alligne
    global alligne, win, winner, mode, dernier_coup_ia, debut_attente_ia

    data = lire_sauvegarde(file_name)

    if len(data["pions"]) != len(marelle.pions):
        raise ValueError("Sauvegarde incompatible")

    # Anciennes sauvegardes sans mode : on garde le mode en cours
    mode = data.get("mode", mode)
    dernier_coup_ia = debut_attente_ia = None
    marelle.tour = data["tour"]
    marelle.pions = data["pions"]
    alligne = data.get("alligne", False)
    joueur_qui_alligne = data.get("joueur_qui_alligne")

    # Remise à zéro de l'état temporaire de la partie en cours
    pion_selected = False
    pion_selected_val = None
    last_move = None
    win = False
    winner = None

def recommencer():
    global pion_selected, pion_selected_val, last_move, joueur_qui_alligne, marelle
    global alligne, win, winner, dernier_coup_ia, debut_attente_ia

    dernier_coup_ia = debut_attente_ia = None
    marelle = Marelle()
    alligne = False
    joueur_qui_alligne = None
    pion_selected = False
    pion_selected_val = None
    last_move = None
    win = False
    winner = None


def lister_sauvegardes():
    """Noms des parties enregistrées, les plus récentes d'abord."""
    if SUR_LE_WEB:
        try:
            return list(lire_stockage_web())[::-1]
        except OSError:
            return []
    if not os.path.isdir(DOSSIER_SAUVEGARDES):
        return []
    noms = [f[:-5] for f in os.listdir(DOSSIER_SAUVEGARDES) if f.endswith(".json")]
    noms.sort(key=lambda n: os.path.getmtime(chemin_sauvegarde(n)), reverse=True)
    return noms


# ---------------------------------------------------------------------------
# Interface : boutons et fenêtres de dialogue
# ---------------------------------------------------------------------------
def notifier(texte):
    global info_texte, info_fin
    info_texte = texte
    info_fin = pygame.time.get_ticks() + 2500


def ouvrir_dialogue(mode):
    global dialogue, saisie, scroll_liste, erreur_dialogue, liste_sauvegardes
    dialogue = mode
    erreur_dialogue = ""
    scroll_liste = 0
    if mode == "save":
        saisie = "partie"
        pygame.key.start_text_input()
    else:
        liste_sauvegardes = lister_sauvegardes()


def fermer_dialogue():
    global dialogue
    dialogue = None
    pygame.key.stop_text_input()


def valider_enregistrement():
    global erreur_dialogue
    nom = saisie.strip()
    if not nom:
        erreur_dialogue = "Entrez un nom pour la sauvegarde."
        return
    try:
        enregistrer(nom)
    except OSError:
        erreur_dialogue = "Impossible d'enregistrer la partie."
        return
    fermer_dialogue()
    notifier(f"Partie « {nom} » enregistrée")


def valider_chargement(nom):
    global erreur_dialogue
    try:
        charger(nom)
    except (OSError, ValueError, KeyError):
        erreur_dialogue = "Sauvegarde illisible."
        return
    fermer_dialogue()
    notifier(f"Partie « {nom} » chargée")


def rect_ligne(i):
    return pygame.Rect(DIALOGUE.left + 40, DIALOGUE.top + 90 + i * 38, 440, 34)


def gerer_evenement_dialogue(event):
    """Gère clavier et souris quand une fenêtre de dialogue est ouverte."""
    global saisie, scroll_liste

    if event.type == pygame.KEYDOWN:
        if event.key == pygame.K_ESCAPE:
            fermer_dialogue()
        elif dialogue == "save":
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                valider_enregistrement()
            elif event.key == pygame.K_BACKSPACE:
                saisie = saisie[:-1]

    elif event.type == pygame.TEXTINPUT and dialogue == "save":
        # On ne garde que des caractères sûrs pour un nom de fichier
        texte = "".join(c for c in event.text if c.isalnum() or c in " -_")
        saisie = (saisie + texte)[:30]

    elif event.type == pygame.MOUSEWHEEL and dialogue == "load":
        maxi = max(0, len(liste_sauvegardes) - NB_LIGNES_VISIBLES)
        scroll_liste = max(0, min(maxi, scroll_liste - event.y))

    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if BTN_ANNULER.collidepoint(event.pos):
            fermer_dialogue()
        elif dialogue == "save":
            if BTN_OK.collidepoint(event.pos):
                valider_enregistrement()
        else:
            for i in range(NB_LIGNES_VISIBLES):
                idx = scroll_liste + i
                if idx < len(liste_sauvegardes) and rect_ligne(i).collidepoint(event.pos):
                    valider_chargement(liste_sauvegardes[idx])
                    break


def dessiner_bouton(screen, rect, texte, taille=26):
    survol = rect.collidepoint(pygame.mouse.get_pos())
    pygame.draw.rect(screen, (6, 16, 9), rect.move(3, 4), border_radius=10)
    pygame.draw.rect(screen, BOIS_CLAIR if survol else BOIS, rect, border_radius=10)
    pygame.draw.rect(screen, BOIS_FONCE, rect, 3, border_radius=10)
    afficher_texte_style(screen, texte, rect.centerx, rect.centery, taille=taille,
                         gras=True, centre=True, largeur_max=rect.width)


def dessiner_boutons_principaux(screen):
    dessiner_bouton(screen, BTN_ENREGISTRER, "Enregistrer")
    dessiner_bouton(screen, BTN_CHARGER, "Charger")
    dessiner_bouton(screen, BTN_RECOMMENCER, "Recommencer")
    dessiner_bouton(screen, BTN_MENU, "Menu")


def retour_menu():
    global mode
    recommencer()
    mode = None


def choisir_mode(nouveau_mode):
    global mode
    recommencer()
    mode = nouveau_mode


def dessiner_menu(screen):
    """Écran de choix de l'adversaire."""
    screen.blit(fond, (0, 0))
    screen.blit(decor_panneau, (PANNEAU_X, 0))
    voile = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    voile.fill((5, 15, 8, 170))
    screen.blit(voile, (0, 0))
    screen.blit(planche_menu, (370, 130))
    afficher_texte_style(screen, "MARELLE DE LA JUNGLE", 700, 200, taille=62,
                         couleur=OR, gras=True, centre=True, largeur_max=620)
    afficher_texte_style(screen, "Choisissez votre adversaire", 700, 265, taille=40,
                         centre=True)
    dessiner_bouton(screen, BTN_IA, "Contre l'IA", 50)
    dessiner_bouton(screen, BTN_2J, "Contre un joueur", 50)
    dessiner_bouton(screen, BTN_MENU_CHARGER, "Charger une partie", 38)


def dessiner_notification(screen):
    if not info_texte or pygame.time.get_ticks() > info_fin:
        return
    rect = pygame.Rect(0, 0, 440, 44)
    rect.center = (C, 765)
    pygame.draw.rect(screen, PARCHEMIN, rect, border_radius=12)
    pygame.draw.rect(screen, BOIS_CLAIR, rect, 3, border_radius=12)
    afficher_texte_style(screen, info_texte, rect.centerx, rect.centery, taille=30,
                         couleur=ENCRE, ombre=None, centre=True, largeur_max=420)


def dessiner_dialogue(screen):
    if dialogue is None:
        return

    # Voile sombre sur toute la fenêtre
    voile = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    voile.fill((0, 0, 0, 150))
    screen.blit(voile, (0, 0))

    rect = DIALOGUE
    pygame.draw.rect(screen, (6, 16, 9), rect.move(5, 7), border_radius=16)
    pygame.draw.rect(screen, PARCHEMIN, rect, border_radius=16)
    pygame.draw.rect(screen, BOIS_CLAIR, rect, 5, border_radius=16)

    badge = pygame.Rect(0, 0, 300, 42)
    badge.center = (rect.centerx, rect.top)
    pygame.draw.rect(screen, OR, badge, border_radius=21)
    pygame.draw.rect(screen, BOIS_FONCE, badge, 3, border_radius=21)
    afficher_texte_style(screen, "ENREGISTRER" if dialogue == "save" else "CHARGER",
                         badge.centerx, badge.centery + 1, taille=32,
                         couleur=BOIS_FONCE, ombre=None, gras=True, centre=True)

    if dialogue == "save":
        afficher_texte_style(screen, "Nom de la sauvegarde :", rect.left + 40,
                             rect.top + 100, taille=34, couleur=ENCRE, ombre=None)
        champ = pygame.Rect(rect.left + 40, rect.top + 150, 440, 56)
        pygame.draw.rect(screen, CREME, champ, border_radius=10)
        pygame.draw.rect(screen, BOIS_CLAIR, champ, 3, border_radius=10)
        curseur = "|" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""
        afficher_texte_style(screen, saisie + curseur, champ.left + 14, champ.top + 14,
                             taille=40, couleur=ENCRE, ombre=None, largeur_max=champ.width - 28)
        afficher_texte_style(screen, "Entrée pour valider · Échap pour annuler",
                             rect.centerx, rect.top + 250, taille=26, couleur=ENCRE,
                             ombre=None, centre=True, largeur_max=460)
        dessiner_bouton(screen, BTN_OK, "Enregistrer")
    else:
        if not liste_sauvegardes:
            afficher_texte_style(screen, "Aucune sauvegarde.", rect.centerx, rect.top + 160,
                                 taille=36, couleur=ENCRE, ombre=None, centre=True)
        souris = pygame.mouse.get_pos()
        for i in range(NB_LIGNES_VISIBLES):
            idx = scroll_liste + i
            if idx >= len(liste_sauvegardes):
                break
            ligne = rect_ligne(i)
            survol = ligne.collidepoint(souris)
            pygame.draw.rect(screen, BOIS_CLAIR if survol else CREME, ligne, border_radius=8)
            pygame.draw.rect(screen, BOIS_FONCE, ligne, 2, border_radius=8)
            afficher_texte_style(screen, liste_sauvegardes[idx], ligne.left + 12,
                                 ligne.top + 7, taille=32, couleur=ENCRE, ombre=None,
                                 largeur_max=10000)
        if len(liste_sauvegardes) > NB_LIGNES_VISIBLES:
            afficher_texte_style(screen, "Molette pour faire défiler", rect.centerx,
                                 rect.top + 90 + NB_LIGNES_VISIBLES * 38 + 8, taille=24,
                                 couleur=ENCRE, ombre=None, centre=True)

    if erreur_dialogue:
        afficher_texte_style(screen, erreur_dialogue, rect.centerx, rect.bottom - 90,
                             taille=28, couleur=ROUGE, ombre=None, centre=True)
    dessiner_bouton(screen, BTN_ANNULER, "Annuler")


# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------
pygame.init()
WIDTH, HEIGHT = 1400, 800
PANNEAU_X = 800
PANNEAU_L = WIDTH - PANNEAU_X
CENTRE_X = PANNEAU_X + PANNEAU_L // 2

screen = pygame.display.set_mode((WIDTH, HEIGHT))
# Chemins relatifs : les images doivent être dans le même dossier que main.py (jeu/)
fond = pygame.image.load("marelle_jungle.png").convert()
pion_j1 = pygame.image.load("pion_blanc.png").convert_alpha()
pion_j2 = pygame.image.load("pion_noir.png").convert_alpha()

pygame.display.set_caption("Marelle de la jungle")
clock = pygame.time.Clock()

# Éléments graphiques préparés une seule fois
decor_panneau = creer_decor_panneau()

icones = {1: pygame.transform.smoothscale(pion_j1, (84, 84)),
          2: pygame.transform.smoothscale(pion_j2, (84, 84))}

cartes = {}
for j in (1, 2):
    carte = pygame.Surface((520, 150), pygame.SRCALPHA)
    dessiner_planche(carte, pygame.Rect(0, 0, 512, 142), random.Random(20 + j))
    cartes[j] = carte

halo_luciole = creer_halo(8, (230, 255, 120))
_alea = random.Random(3)
lucioles = [(_alea.choice([_alea.randint(825, 880), _alea.randint(1320, 1380)]),
             _alea.randint(40, 770)) for _ in range(16)]

C = 400
tolerance = 20

points = []
for r in (330, 220, 110):  # carré extérieur, milieu, intérieur
    for dx, dy in [(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)]:
        points.append((C + dx*r, C + dy*r))

# Boutons en haut à gauche du plateau (modifiez ces rectangles pour les déplacer)
BTN_ENREGISTRER = pygame.Rect(12, 6, 130, 26)
BTN_CHARGER = pygame.Rect(150, 6, 110, 26)
BTN_RECOMMENCER = pygame.Rect(268, 6, 140, 26)
BTN_MENU = pygame.Rect(416, 6, 90, 26)

# Menu de choix et fin de partie (même convention de mode que jeu_console.py)
MODE_IA, MODE_2_JOUEURS = 0, 1
JOUEUR_IA = 2          # l'humain commence, l'IA joue les noirs
DELAI_IA = 800         # millisecondes avant chaque action de l'IA
BTN_IA = pygame.Rect(450, 310, 500, 100)
BTN_2J = pygame.Rect(450, 435, 500, 100)
BTN_MENU_CHARGER = pygame.Rect(550, 565, 300, 60)
BTN_NOUVELLE = pygame.Rect(CENTRE_X - 130, 342, 260, 44)
planche_menu = pygame.Surface((670, 560), pygame.SRCALPHA)
dessiner_planche(planche_menu, pygame.Rect(0, 0, 660, 550), random.Random(11))

# Fenêtre de dialogue (centrée sur le plateau) et ses boutons
DIALOGUE = pygame.Rect(0, 0, 520, 460)
DIALOGUE.center = (C, 400)
BTN_OK = pygame.Rect(DIALOGUE.left + 40, DIALOGUE.bottom - 70, 200, 44)
BTN_ANNULER = pygame.Rect(DIALOGUE.right - 240, DIALOGUE.bottom - 70, 200, 44)

dialogue = None            # None, "save" ou "load"
saisie = ""
scroll_liste = 0
liste_sauvegardes = []
erreur_dialogue = ""
info_texte = ""
info_fin = 0

marelle = Marelle()
if not hasattr(marelle, "tour"):   # au cas où structure_marelle.py n'a pas cet attribut
    marelle.tour = 0

pion_selected = False
pion_selected_val = None
last_move = None
joueur_qui_alligne = None
alligne = False
win = False
winner = None
mode = None            # None = menu de choix
dernier_coup_ia = None
debut_attente_ia = None


async def main():
    # Nécessaire : ces variables sont modifiées à l'intérieur de la fonction
    global pion_selected, pion_selected_val, last_move, joueur_qui_alligne
    global alligne, win, winner, debut_attente_ia

    running = True
    while running:

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                continue

            # Une fenêtre de dialogue ouverte capte tous les événements
            if dialogue is not None:
                gerer_evenement_dialogue(event)
                continue

            if event.type == pygame.MOUSEBUTTONDOWN:
                if mode is None:                       # menu
                    if event.button == 1:
                        if BTN_IA.collidepoint(event.pos):
                            choisir_mode(MODE_IA)
                        elif BTN_2J.collidepoint(event.pos):
                            choisir_mode(MODE_2_JOUEURS)
                        elif BTN_MENU_CHARGER.collidepoint(event.pos):
                            ouvrir_dialogue("load")
                    continue
                if event.button == 1 and (BTN_MENU.collidepoint(event.pos)
                                          or (win and BTN_NOUVELLE.collidepoint(event.pos))):
                    retour_menu()
                    continue
                if event.button == 1 and BTN_ENREGISTRER.collidepoint(event.pos):
                    ouvrir_dialogue("save")
                    continue
                if event.button == 1 and BTN_CHARGER.collidepoint(event.pos):
                    ouvrir_dialogue("load")
                    continue
                if event.button == 1 and BTN_RECOMMENCER.collidepoint(event.pos):
                    recommencer()
                    notifier("Nouvelle partie")
                    continue

                if est_tour_ia():      # clics sur le plateau ignorés
                    continue

                x, y = event.pos

                for i, (px, py) in enumerate(points):
                    if px - tolerance <= x <= px + tolerance and py - tolerance <= y <= py + tolerance and not win:
                        temp = None
                        if alligne:
                            if marelle.pions[i] == joueur_oppose(joueur_qui_alligne):
                                marelle.pions[i] = 0
                                alligne = False

                        elif marelle.tour < 18:
                            temp = placer_pion(i)
                            if temp is not None:
                                last_move = temp
                        else:
                            if pion_selected:
                                temp = placer_pion(i, pion_selected_val)
                                if temp is not None:
                                    last_move = temp
                                pion_selected = False
                            else:
                                if marelle.pions[i] == joueur_du_tour():
                                    pion_selected = True
                                    pion_selected_val = i

                        if temp is not None:
                            if marelle.check_alligne(last_move)[0]:
                                alligne = True
                                joueur_qui_alligne = marelle.check_alligne(last_move)[1]

        # Victoire : seulement après la phase de pose et hors retrait en cours
        # (sinon, au début, les joueurs ont moins de 3 pions et la partie serait "gagnée")
        if mode is not None and marelle.tour >= 18 and not alligne and not win:
            win, winner = marelle.check_win()

        # Tour de l'IA après un petit délai (en pause si une fenêtre est ouverte)
        if dialogue is None and est_tour_ia():
            maintenant = pygame.time.get_ticks()
            if debut_attente_ia is None:
                debut_attente_ia = maintenant
            elif maintenant - debut_attente_ia >= DELAI_IA:
                tour_ia()
                debut_attente_ia = None
        else:
            debut_attente_ia = None

        if mode is None:
            dessiner_menu(screen)
        else:
            # Plateau
            screen.blit(fond, (0, 0))
            for i in marelle.nombre_liste_pions(1)[1]:
                dessiner_pion(screen, pion_j1, i)
            for i in marelle.nombre_liste_pions(2)[1]:
                dessiner_pion(screen, pion_j2, i)
            if dialogue is None:
                dessiner_reperes(screen)
            dessiner_boutons_principaux(screen)

            # Panneau latéral
            screen.blit(decor_panneau, (PANNEAU_X, 0))
            dessiner_lucioles(screen)
            dessiner_message(screen)
            dessiner_carte_joueur(screen, 1, 436)
            dessiner_carte_joueur(screen, 2, 610)

        dessiner_notification(screen)
        dessiner_dialogue(screen)

        pygame.display.flip()
        clock.tick(30)
        await asyncio.sleep(0)  # obligatoire pour pygbag

    pygame.quit()


asyncio.run(main())
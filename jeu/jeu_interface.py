# Version pygame classique (développement). La version web est dans main.py.
import math
import os
import random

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
# Textes
# ---------------------------------------------------------------------------
# Police par défaut de pygame (comme sur le web), créée une seule fois par taille (et non à chaque appel).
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
# Initialisation
# ---------------------------------------------------------------------------
pygame.init()
WIDTH, HEIGHT = 1400, 800
PANNEAU_X = 800
PANNEAU_L = WIDTH - PANNEAU_X
CENTRE_X = PANNEAU_X + PANNEAU_L // 2

screen = pygame.display.set_mode((WIDTH, HEIGHT))
# Les images sont dans le même dossier que ce fichier (jeu/), quel que soit
# le dossier depuis lequel on lance le script
os.chdir(os.path.dirname(os.path.abspath(__file__)))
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


def main():
    # Nécessaire : ces variables sont modifiées à l'intérieur de la fonction
    global pion_selected, pion_selected_val, last_move, joueur_qui_alligne
    global alligne, win, winner

    running = True
    while running:

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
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
        if marelle.tour >= 18 and not alligne and not win:
            win, winner = marelle.check_win()

        # Plateau
        screen.blit(fond, (0, 0))
        for i in marelle.nombre_liste_pions(1)[1]:
            dessiner_pion(screen, pion_j1, i)
        for i in marelle.nombre_liste_pions(2)[1]:
            dessiner_pion(screen, pion_j2, i)
        dessiner_reperes(screen)

        # Panneau latéral
        screen.blit(decor_panneau, (PANNEAU_X, 0))
        dessiner_lucioles(screen)
        dessiner_message(screen)
        dessiner_carte_joueur(screen, 1, 436)
        dessiner_carte_joueur(screen, 2, 610)

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
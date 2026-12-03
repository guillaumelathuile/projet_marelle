import asyncio
import pygame
from structure_marelle import Marelle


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


# SysFont ne marche pas sur le web : police par défaut de pygame,
# créée une seule fois par taille (et non à chaque appel).
_polices = {}

def get_police(taille, gras):
    cle = (taille, gras)
    if cle not in _polices:
        f = pygame.font.Font(None, taille)
        f.set_bold(gras)
        _polices[cle] = f
    return _polices[cle]


def afficher_texte_style(screen, texte, x, y, taille=36,
                         couleur=(245, 245, 245),
                         ombre=(0, 0, 0),
                         police=None,   # ignoré : gardé pour ne pas casser les appels existants
                         gras=True,
                         centre=False,
                         largeur_max=500,
                         espacement=8):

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
        texte_ombre = font.render(ligne, True, ombre)
        texte_surface = font.render(ligne, True, couleur)

        rect = texte_surface.get_rect()
        if centre:
            rect.center = (x, y + i * hauteur_ligne)
        else:
            rect.topleft = (x, y + i * hauteur_ligne)

        screen.blit(texte_ombre, (rect.x + 2, rect.y + 3))  # ombre portée
        screen.blit(texte_surface, rect)                    # texte principal

    return len(lignes) * hauteur_ligne


pygame.init()
WIDTH, HEIGHT = 1400, 800

BG = (0, 0, 0)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
# Chemins relatifs : les images doivent être dans le même dossier que main.py (jeu/)
fond = pygame.image.load("marelle_jungle.png").convert()
pion_j1 = pygame.image.load("pion_blanc.png").convert_alpha()
pion_j2 = pygame.image.load("pion_noir.png").convert_alpha()

pygame.display.set_caption("Marelle")
clock = pygame.time.Clock()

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
texte = f"Début de partie, placez tous vos pions sur la grille, tour du joueur {joueur_du_tour()}"


async def main():
    # Nécessaire : ces variables sont modifiées à l'intérieur de la fonction
    global pion_selected, pion_selected_val, last_move, joueur_qui_alligne
    global alligne, win, winner, texte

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

        if win:
            texte = f"Félicitations, le joueur {winner} a gagné"
        elif alligne:
            texte = f"Supprimez un pion de votre adversaire, tour du joueur {joueur_du_tour()}"
        elif marelle.tour < 18:
            texte = f"Début de partie, placez tous vos pions sur la grille, tour du joueur {joueur_du_tour()}"
        elif pion_selected:
            texte = f"Choisissez l'endroit de dépose, tour du joueur {joueur_du_tour()}"
        else:
            texte = f"Sélectionnez un pion à bouger, tour du joueur {joueur_du_tour()}"

        screen.fill(BG)
        screen.blit(fond, (0, 0))
        afficher_texte_style(screen, texte, 820, 390)
        for i in marelle.nombre_liste_pions(1)[1]:
            dessiner_pion(screen, pion_j1, i)
        for i in marelle.nombre_liste_pions(2)[1]:
            dessiner_pion(screen, pion_j2, i)

        pygame.display.flip()
        clock.tick(30)
        await asyncio.sleep(0)  # obligatoire pour pygbag

    pygame.quit()


asyncio.run(main())


#https://guillaumelathuile.github.io/projet_marelle/

#include "config.h"
#include "stm32g4_sys.h"
#include "stm32g4_systick.h"
#include "stm32g4_gpio.h"
#include "stm32g4_uart.h"
#include "stm32g4_utils.h"
#include "hcsr04.h"

#include <stdio.h>

int main(void)
{
	HAL_Init();

	BSP_GPIO_enable();
	BSP_UART_init(UART2_ID, 115200);
	BSP_SYS_set_std_usart(UART2_ID, UART2_ID, UART2_ID);

	hcsr04_init();

	while (1)
	{
		printf("Distance : %lu mm\r\n", hcsr04_get_distance());
		HAL_Delay(200);
	}
}






#include "hcsr04.h"
#include "config.h"
#include "stm32g4_systick.h"
#include "stm32g4_gpio.h"
#include "stm32g4_timer.h"
#include "stm32g4_extit.h"

#define SOUND_SPEED 340

static volatile uint32_t pulse_start_timestamp;
static volatile uint32_t pulse_end_timestamp;
static volatile uint32_t distance;

static void US_echo_rising_edge(uint8_t pin_number);
static void US_echo_falling_edge(uint8_t pin_number);

void hcsr04_init(void)
{
	/* PWM TRIG : période 150 ms, impulsion réduite à ~10 µs via CCR1 */
	BSP_TIMER_run_us(TIMER1_ID, 150000, false);
	BSP_TIMER_enable_PWM(TIMER1_ID, TIM_CHANNEL_1, 1, false, false);
	uint32_t* p_tim1_ccr1 = (uint32_t*) 0x40012c34;
	*p_tim1_ccr1 = 0x4;

	/* ECHO : interruption sur front montant */
	BSP_GPIO_pin_config(GPIOB, GPIO_PIN_4, GPIO_MODE_IT_RISING, GPIO_PULLDOWN, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);
	BSP_EXTIT_set_callback(&US_echo_rising_edge, BSP_EXTIT_gpiopin_to_pin_number(GPIO_PIN_4), true);
}

uint32_t hcsr04_get_distance(void)
{
	return distance;
}

static void US_echo_rising_edge(uint8_t pin_number)
{
	pulse_start_timestamp = BSP_systick_get_time_us();
	BSP_GPIO_pin_config(GPIOB, GPIO_PIN_4, GPIO_MODE_IT_FALLING, GPIO_PULLDOWN, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);
	BSP_EXTIT_set_callback(&US_echo_falling_edge, BSP_EXTIT_gpiopin_to_pin_number(GPIO_PIN_4), true);
}

static void US_echo_falling_edge(uint8_t pin_number)
{
	pulse_end_timestamp = BSP_systick_get_time_us();
	distance = (pulse_end_timestamp - pulse_start_timestamp) * SOUND_SPEED / 2000;
	BSP_GPIO_pin_config(GPIOB, GPIO_PIN_4, GPIO_MODE_IT_RISING, GPIO_PULLDOWN, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);
	BSP_EXTIT_set_callback(&US_echo_rising_edge, BSP_EXTIT_gpiopin_to_pin_number(GPIO_PIN_4), true);
}








#ifndef HCSR04_H_
#define HCSR04_H_

#include <stdint.h>

/**
 * @brief Initialise le télémètre : PWM sur TRIG (PA8) et interruptions sur ECHO (PB4)
 */
void hcsr04_init(void);

/**
 * @brief Retourne la dernière distance mesurée
 * @return distance en mm
 */
uint32_t hcsr04_get_distance(void);

#endif /* HCSR04_H_ */



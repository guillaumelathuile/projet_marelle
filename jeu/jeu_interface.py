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


/**
 *******************************************************************************
 * @file 	main.c
 * @author 	jjo
 * @date 	Mar 29, 2024
 * @brief	Fichier principal de votre projet sur carte Nucléo STM32G431KB
 *******************************************************************************
 */

#include "config.h"
#include "stm32g4_sys.h"

#include "stm32g4_systick.h"
#include "stm32g4_gpio.h"
#include "stm32g4_uart.h"
#include "stm32g4_utils.h"
#include "stm32g4_timer.h"
#include "stm32g4_rtc.h"

#include "display.h"

#include <stdio.h>
#include <stdbool.h>

void useless_function(void);

/**
  * @brief  Point d'entrée de votre application
  */
int main(void)
{
	/* Cette ligne doit rester la première de votre main ! */
	HAL_Init();

	/* Initialisation des périphériques utilisés dans votre programme */
	BSP_GPIO_enable();
	BSP_UART_init(UART2_ID, 115200);
	BSP_RTC_init();

	/* Indique que les printf sont dirigés vers l'UART2 */
	BSP_SYS_set_std_usart(UART2_ID, UART2_ID, UART2_ID);

	/* Initialisation de la broche de la led verte (carte Nucleo) */
	BSP_GPIO_pin_config(LED_GREEN_GPIO, LED_GREEN_PIN, GPIO_MODE_OUTPUT_PP, GPIO_NOPULL, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);

	/* Initialisation des broches des switchs */
	BSP_GPIO_pin_config(GPIOA, GPIO_PIN_11, GPIO_MODE_INPUT, GPIO_PULLUP, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);
	BSP_GPIO_pin_config(GPIOB, GPIO_PIN_5, GPIO_MODE_INPUT, GPIO_PULLUP, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);
	BSP_GPIO_pin_config(GPIOB, GPIO_PIN_4, GPIO_MODE_INPUT, GPIO_PULLUP, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);

	/* Initialisation de l'afficheur 7 segments */
	display_init();

	bool sw0;
	bool sw1;
	bool sw2;

	uint8_t value;
	uint8_t previous_value = 0xFF;	// valeur impossible : force la mise à l'heure au démarrage

	RTC_TimeTypeDef time = {0};
	RTC_DateTypeDef date = {0};

	BSP_TIMER_run_us(TIMER2_ID, 1000, false);
	BSP_TIMER_enable_PWM(TIMER2_ID, TIM_CHANNEL_2, 100, true, false);

	/* Tâche de fond, boucle infinie */
	while (1)
	{
		sw2 = !HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_11);
		sw1 = !HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_5);
		sw0 = !HAL_GPIO_ReadPin(GPIOB, GPIO_PIN_4);

		value = sw0 | (sw1 << 1) | (sw2 << 2);

		/* À chaque modification des switchs : on fixe les secondes de la RTC */
		if (value != previous_value)
		{
			previous_value = value;
			time.Hours = 0;
			time.Minutes = 0;
			time.Seconds = value;
			BSP_RTC_set_time(&time);
		}

		/* Lecture en boucle de l'heure et affichage des secondes (unités) */
		BSP_RTC_get_time_and_date(&time, &date);
		display_digit(time.Seconds % 10);
	}
}	// Fin du main


volatile uint32_t e;	//variable accessible depuis l'onglet expressions

//cette fonction ne sert à rien d'autre qu'à montrer le rôle des opérateurs en C et s'entrainer à utiliser le débogueur
void useless_function(void)
{
	volatile uint8_t a = 0xCA;
	volatile bool b;
	volatile uint32_t d;
	volatile uint8_t c;

	b = 0b10101010 || 0b11110000;
	b = 0b10101010 && 0b11110000;
	b = !42;
	b = !0;

	c = 0b10101010 & 0b11110000;
	c = 0b10101010 ^ 0b11110000;
	c = 0b10101010 | 0b11110000;
	c = ~0b00001111;
	c ^= c;

	d = (0xFE << 16);
	d |= ((uint32_t)(a))<<24;
	d |= a;
	d += 0xDE << 8;

	e = 2976579765;
}











/**
 *******************************************************************************
 * @file	display.c
 * @author	jjousse
 * @date	Oct 20, 2026
 * @brief	Pilotage de l'afficheur 7 segments
 *******************************************************************************
 */

/* Includes ------------------------------------------------------------------*/
#include "display.h"
#include "config.h"
#include "stm32g4_gpio.h"
#include "stm32g4_timer.h"
#include <stdbool.h>

/* Private defines -----------------------------------------------------------*/
#define NB_SEGMENTS 8
#define ANODE_COMMUNE 1		// 1 = anode commune (segment allumé à 0), 0 = cathode commune

/* Private types -------------------------------------------------------------*/
typedef struct
{
	GPIO_TypeDef * gpio;
	uint16_t pin;
} segment_t;

/* Private constants ---------------------------------------------------------*/
// Mapping segment -> broche : index = bit du motif (0 = a, 1 = b, ..., 6 = g, 7 = dp)
static const segment_t segments[NB_SEGMENTS] = {
	{GPIOA, GPIO_PIN_0},	// a
	{GPIOA, GPIO_PIN_1},	// b
	{GPIOA, GPIO_PIN_2},	// c
	{GPIOA, GPIO_PIN_4},	// d
	{GPIOA, GPIO_PIN_5},	// e
	{GPIOA, GPIO_PIN_6},	// f
	{GPIOA, GPIO_PIN_7},	// g
	{GPIOB, GPIO_PIN_0}		// dp
};

// Mapping chiffre -> motif : index = chiffre, valeur = segments à allumer (bit 7 = dp)
static const uint8_t digit_patterns[10] = {
	0b00111111,	// 0
	0b00000110,	// 1
	0b01011011,	// 2
	0b01001111,	// 3
	0b01100110,	// 4
	0b01101101,	// 5
	0b01111101,	// 6
	0b00000111,	// 7
	0b01111111,	// 8
	0b01101111	// 9
};

/* Private functions declarations --------------------------------------------*/
static void display_pattern(uint8_t pattern);
static uint8_t count_set_bits(uint8_t pattern);
static void set_PWM(uint8_t pattern);

/* Private functions definitions ---------------------------------------------*/

static void display_pattern(uint8_t pattern)
{
	for (uint8_t i = 0; i < NB_SEGMENTS; i++)
	{
		bool on = (pattern >> i) & 1;
#if ANODE_COMMUNE
		HAL_GPIO_WritePin(segments[i].gpio, segments[i].pin, on ? GPIO_PIN_RESET : GPIO_PIN_SET);
#else
		HAL_GPIO_WritePin(segments[i].gpio, segments[i].pin, on ? GPIO_PIN_SET : GPIO_PIN_RESET);
#endif
	}
}

// Compte le nombre de bits à 1 dans pattern
static uint8_t count_set_bits(uint8_t pattern)
{
	uint8_t count = 0;
	for (uint8_t i = 0; i < 8; i++)
	{
		if ((pattern >> i) & 1)
		{
			count++;
		}
	}
	return count;
}

// Ajuste le rapport cyclique : N segments allumés -> N/8 de PWM
static void set_PWM(uint8_t pattern)
{
	uint8_t nb = count_set_bits(pattern);
	uint16_t duty = (nb * 100) / NB_SEGMENTS;	// en %, à adapter si duty n'est pas en %
	BSP_TIMER_set_duty(TIMER2_ID, TIM_CHANNEL_2, duty);
}

/* Public functions definitions ----------------------------------------------*/

void display_init(void)
{
	for (uint8_t i = 0; i < NB_SEGMENTS; i++)
	{
		BSP_GPIO_pin_config(segments[i].gpio, segments[i].pin, GPIO_MODE_OUTPUT_PP,
							GPIO_NOPULL, GPIO_SPEED_FREQ_HIGH, GPIO_NO_AF);
	}
}

void display_digit(uint8_t value)
{
	uint8_t pattern = 0;	// valeur invalide : afficheur éteint
	if (value < 10)
	{
		pattern = digit_patterns[value];
	}

	volatile uint8_t nb_set_bits = count_set_bits(pattern);	// à observer dans le débogueur
	(void)nb_set_bits;

	set_PWM(pattern);
	display_pattern(pattern);
}

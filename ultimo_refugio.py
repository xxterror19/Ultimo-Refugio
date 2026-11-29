"""ÚLTIMO REFUGIO - survival horror 2D con pygame.

Todos los gráficos se dibujan por código con la paleta cerrada del documento
maestro (16 colores + 3 de apoyo). Para cambiarlos por sprites reales basta con
sustituir las funciones make_* / icon / draw_tile.
"""
import json
import math
import os
import random
import sys
from math import atan2, cos, hypot, pi, sin
from pathlib import Path

import pygame

W, H, TS, MW, MH, FPS = 480, 270, 16, 80, 60, 60
DAYLEN = 360.0
SAVE = Path.home() / ".ultimo_refugio_save.json"


class P:  # paleta cerrada
    ink = (20, 20, 28); deep = (35, 39, 51); asphalt = (59, 64, 72); smoke = (92, 98, 110)
    bone = (201, 194, 168); white = (232, 227, 208); rust = (138, 75, 42); dried = (110, 31, 31)
    red = (176, 42, 42); inf = (94, 140, 58); tox = (155, 194, 74); yellow = (217, 194, 75)
    water = (62, 127, 166); sky = (127, 179, 201); skin = (201, 142, 99); skin2 = (154, 100, 68)
    orange = (194, 91, 46); olive = (90, 107, 58); leather = (110, 75, 42)


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def lerpc(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def wchoice(table):
    tot = sum(t[3] for t in table)
    r = random.random() * tot
    for t in table:
        r -= t[3]
        if r <= 0:
            return t
    return table[-1]


def wrap(font, s, w):
    out, line = [], ""
    for word in s.split():
        t = (line + " " + word).strip()
        if font.size(t)[0] <= w:
            line = t
        else:
            out.append(line)
            line = word
    out.append(line)
    return out


# --------------------------------------------------------------------------- items
BMP = {
    'blade': ("......aa", ".....aab", "....aab.", "...aab..", ".c.ab...", "..cb....", ".cc.....", "cc......"),
    'blunt': (".....aaa", "....aaab", "....aab.", "...cab..", "..cc....", ".cc.....", "cc......", "c......."),
    'axe': ("..aaa...", ".aaaab..", ".aaab...", "..cb....", "..c.....", "..c.....", "..c.....", ".c......"),
    'pistol': ("........", ".aaaaaa.", ".abbbbb.", ".aaaaaa.", "..cc....", "..cc....", "..c.....", "........"),
    'long': ("........", "........", "cc.aaaaa", "ccaabbbb", ".ca.....", "..c.....", "........", "........"),
    'ammo': ("........", "...b....", "..bab...", "..aab...", "..aab...", "..ccc...", "..ccc...", "........"),
    'bandage': ("........", ".aaaaa..", "aabbbaa.", "abcccba.", "abcccba.", "aabbbaa.", ".aaaaa..", "........"),
    'kit': ("..aaaa..", "aaaaaaaa", "abbccbba", "abccccba", "abccccba", "abbccbba", "aaaaaaaa", "........"),
    'bottle': ("...cc...", "...cc...", "..aaaa..", "..abba..", "..abba..", "..abba..", "..aaaa..", "........"),
    'vial': ("...cc...", "...bb...", "..aaaa..", "..abba..", "..abba..", "...aa...", "........", "........"),
    'box': ("........", ".aaaaaa.", ".abbbba.", ".aaaaaa.", ".abccba.", ".abbbba.", ".aaaaaa.", "........"),
    'can': ("..aaaa..", "..bbbb..", "..abca..", "..abca..", "..abca..", "..bbbb..", "..aaaa..", "........"),
    'bomb': (".....c..", "....c...", "..aaaa..", ".abbbba.", ".abbbba.", ".abbbba.", "..aaaa..", "........"),
}
for _k, _v in BMP.items():
    assert len(_v) == 8 and all(len(r) == 8 for r in _v), _k

ITEMS = {}


def add(id, n, k, ic, cols, r=0, val=1, d="", **kw):
    ITEMS[id] = dict(id=id, n=n, k=k, ic=ic, cols=cols, r=r, val=val, d=d, **kw)


STEEL = (P.bone, P.smoke, P.leather)
GUN = (P.smoke, P.deep, P.asphalt)
add('machete', 'Machete', 'melee', 'blade', STEEL, 0, 20, "Hoja de 14 pulgadas, manchada de óxido.", dmg=18, reach=24, cd=.45, dur=60, snd=60)
add('crowbar', 'Palanca', 'melee', 'blunt', (P.red, P.dried, P.smoke), 0, 15, "Roja, con el gancho torcido.", dmg=15, reach=22, cd=.5, dur=80, snd=60)
add('batnails', 'Bate con clavos', 'melee', 'blunt', (P.rust, P.leather, P.smoke), 1, 25, "Madera con alambre de púas y clavos.", dmg=22, reach=23, cd=.6, dur=50, snd=70)
add('axe', 'Hacha de bombero', 'melee', 'axe', (P.smoke, P.red, P.leather), 1, 35, "Pesada. Corta hueso y madera.", dmg=30, reach=24, cd=.8, dur=60, snd=70)
add('katana', 'Katana', 'melee', 'blade', (P.white, P.smoke, P.ink), 2, 60, "Filo limpio. Un único rastro de sangre seca.", dmg=28, reach=28, cd=.4, dur=70, snd=50)
add('knife', 'Cuchillo de combate', 'melee', 'blade', (P.smoke, P.deep, P.ink), 0, 10, "Corto, rápido y silencioso.", dmg=10, reach=17, cd=.25, dur=90, snd=30)
add('sledge', 'Mazo', 'melee', 'blunt', (P.asphalt, P.deep, P.leather), 1, 40, "Lento pero devastador.", dmg=40, reach=25, cd=1.0, dur=50, snd=80)
add('chainsaw', 'Motosierra', 'melee', 'axe', (P.orange, P.rust, P.smoke), 2, 90, "Rara. Ruidosa. Letal.", dmg=14, reach=22, cd=.14, dur=120, sta=2, snd=240)
add('pistol', 'Pistola 9mm', 'gun', 'pistol', GUN, 0, 60, "Semiautomática desgastada.", dmg=14, mag=12, ammo='ammo_9mm', cd=.3, spread=3, pel=1, rng=190, snd=200)
add('revolver', 'Revólver .357', 'gun', 'pistol', (P.leather, P.smoke, P.deep), 1, 90, "Seis tiros, mucho pegada.", dmg=34, mag=6, ammo='ammo_357', cd=.6, spread=2, pel=1, rng=210, snd=230)
add('shotgun', 'Escopeta', 'gun', 'long', (P.leather, P.smoke, P.deep), 1, 140, "Recortada. A corta distancia no perdona.", dmg=11, mag=6, ammo='ammo_12ga', cd=.85, spread=13, pel=7, rng=110, snd=260)
add('rifle', 'Rifle de caza', 'gun', 'long', (P.leather, P.smoke, P.deep), 1, 130, "Cerrojo y mira. Un tiro, un zombi.", dmg=70, mag=5, ammo='ammo_762', cd=1.1, spread=.6, pel=1, rng=300, snd=300)
add('smg', 'Subfusil SMG', 'gun', 'long', (P.asphalt, P.deep, P.smoke), 1, 120, "Cargador curvo, cadencia alta.", dmg=9, mag=30, ammo='ammo_9mm', cd=.07, spread=7, pel=1, rng=150, snd=220)
add('assault', 'Rifle de asalto', 'gun', 'long', (P.olive, P.deep, P.smoke), 2, 220, "Grado militar. Mira de punto rojo.", dmg=18, mag=30, ammo='ammo_556', cd=.11, spread=4, pel=1, rng=240, snd=280)
add('crossbow', 'Ballesta', 'gun', 'long', (P.asphalt, P.smoke, P.deep), 1, 100, "Silenciosa. Una flecha cada vez.", dmg=55, mag=1, ammo='bolt', cd=1.2, spread=1, pel=1, rng=260, snd=40)
AM = (P.yellow, P.rust, P.bone)
for _i, _n, _v in (('ammo_9mm', '9mm', 1), ('ammo_357', '.357', 2), ('ammo_12ga', 'Cartucho 12', 2), ('ammo_556', '5.56', 2), ('ammo_762', '7.62', 3)):
    add(_i, 'Munición ' + _n, 'ammo', 'ammo', AM, 0, _v, "Munición.")
add('bolt', 'Flecha de ballesta', 'ammo', 'ammo', (P.smoke, P.deep, P.asphalt), 0, 3, "Asta de carbono, punta de acero.")
add('bandage', 'Vendas', 'med', 'bandage', (P.white, P.bone, P.red), 0, 6, "+10 vida. Detiene el sangrado.", heal=10, bleed=1)
add('medkit', 'Botiquín', 'med', 'kit', (P.red, P.dried, P.white), 1, 30, "+60 vida. Detiene el sangrado.", heal=60, bleed=1)
add('painkillers', 'Analgésicos', 'med', 'bottle', (P.white, P.bone, P.smoke), 0, 10, "+20 vida.", heal=20)
add('antibiotics', 'Antibióticos', 'med', 'bottle', (P.orange, P.rust, P.white), 1, 40, "-25% infección.", inf=-25)
add('adrenaline', 'Adrenalina', 'med', 'vial', (P.red, P.dried, P.white), 1, 45, "Energía al máximo y velocidad 12 s.", stam=1)
add('herbal', 'Remedio herbal', 'med', 'bottle', (P.inf, P.olive, P.leather), 0, 12, "+15 vida, -10% infección.", heal=15, inf=-10)
add('water_dirty', 'Agua sucia', 'drink', 'bottle', (P.leather, P.olive, P.smoke), 0, 2, "+30 sed. Puede infectarte.", thirst=30, risk=.5)
add('water_clean', 'Agua purificada', 'drink', 'bottle', (P.water, P.sky, P.water), 0, 6, "+40 sed.", thirst=40)
add('canteen', 'Cantimplora militar', 'drink', 'can', (P.olive, P.deep, P.smoke), 1, 18, "+60 sed.", thirst=60)
add('tablets', 'Pastillas purificadoras', 'mat', 'box', (P.white, P.sky, P.smoke), 0, 4, "Sirven para purificar agua sucia.")
add('canned', 'Comida enlatada', 'food', 'can', (P.rust, P.bone, P.yellow), 0, 8, "+35 hambre.", food=35)
add('antidote', 'Antídoto', 'med', 'vial', (P.tox, P.inf, P.red), 1, 120, "-60% infección.", inf=-60)
add('antiserum', 'Antisuero', 'med', 'vial', (P.sky, P.water, P.white), 2, 200, "Cura toda la infección e inmuniza 90 s.", inf=-100, immune=1)
add('cx01', 'CX-01', 'key', 'vial', (P.yellow, P.orange, P.bone), 2, 0, "La cura experimental. Llévasela a Vasquez.")
add('uvlamp', 'Lámpara UV', 'passive', 'box', (P.sky, P.deep, P.smoke), 2, 80, "En la mochila, frena la infección un 65%.")
for _i, _n, _ic, _c, _v in (('scrap', 'Chatarra', 'box', (P.smoke, P.asphalt, P.rust), 1), ('cloth', 'Tela', 'bandage', (P.bone, P.smoke, P.bone), 1),
                            ('wood', 'Madera', 'blunt', (P.leather, P.rust, P.leather), 1), ('fuel', 'Combustible', 'can', (P.red, P.dried, P.yellow), 3),
                            ('tape', 'Cinta americana', 'box', (P.smoke, P.deep, P.bone), 2), ('bottle', 'Botella vacía', 'bottle', (P.sky, P.water, P.bone), 1)):
    add(_i, _n, 'mat', _ic, _c, 0, _v, "Material de crafteo." if _i != 'scrap' else "Moneda y material.")
add('molotov', 'Molotov', 'throw', 'bottle', (P.orange, P.red, P.yellow), 1, 15, "G para lanzar. Fuego 5 s.")
add('pipebomb', 'Bomba casera', 'throw', 'bomb', (P.smoke, P.deep, P.red), 1, 30, "G para lanzar. Explota.")
add('repairkit', 'Kit de reparación', 'tool', 'box', (P.bone, P.smoke, P.orange), 0, 10, "Repara 40 de durabilidad del arma cuerpo a cuerpo.")

RARE = {0: ("COMÚN", P.bone), 1: ("RARO", P.sky), 2: ("LEGENDARIO", P.yellow)}

RECIPES = [
    dict(r='bandage', q=2, needs={'cloth': 2}),
    dict(r='molotov', q=1, needs={'bottle': 1, 'fuel': 1, 'cloth': 1}),
    dict(r='pipebomb', q=1, needs={'scrap': 3, 'fuel': 1, 'tape': 1}),
    dict(r='bolt', q=2, needs={'wood': 1, 'scrap': 1, 'tape': 1}),
    dict(r='repairkit', q=1, needs={'tape': 2, 'scrap': 2}),
    dict(r='water_clean', q=1, needs={'water_dirty': 1, 'tablets': 1}),
]
STOCK = [('canned', 1, 8), ('water_clean', 1, 6), ('bandage', 1, 6), ('painkillers', 1, 10), ('medkit', 1, 32),
         ('antibiotics', 1, 40), ('antidote', 1, 120), ('tablets', 3, 10), ('ammo_9mm', 12, 14), ('ammo_12ga', 6, 16),
         ('ammo_357', 6, 18), ('ammo_556', 15, 30), ('ammo_762', 5, 25), ('bolt', 5, 12), ('fuel', 1, 8), ('tape', 1, 6),
         ('pistol', 1, 60), ('shotgun', 1, 140)]
LOOT = {
    'house': [('scrap', 1, 4, 25), ('cloth', 1, 3, 20), ('canned', 1, 1, 12), ('water_dirty', 1, 1, 10), ('water_clean', 1, 1, 8),
              ('bandage', 1, 1, 10), ('painkillers', 1, 1, 6), ('ammo_9mm', 4, 10, 12), ('wood', 1, 2, 10), ('tape', 1, 1, 8),
              ('bottle', 1, 1, 6), ('crowbar', 1, 1, 3), ('knife', 1, 1, 3), ('batnails', 1, 1, 2), ('fuel', 1, 1, 4), ('herbal', 1, 1, 3)],
    'pharmacy': [('bandage', 1, 3, 25), ('painkillers', 1, 1, 20), ('antibiotics', 1, 1, 14), ('medkit', 1, 1, 8), ('adrenaline', 1, 1, 6),
                 ('herbal', 1, 1, 10), ('tablets', 1, 3, 10), ('cloth', 1, 2, 8), ('antidote', 1, 1, 2)],
    'gas': [('fuel', 1, 2, 25), ('scrap', 2, 6, 25), ('tape', 1, 2, 18), ('bottle', 1, 2, 10), ('wood', 1, 1, 8), ('canned', 1, 1, 10),
            ('sledge', 1, 1, 3), ('axe', 1, 1, 3), ('pipebomb', 1, 1, 2)],
    'military': [('ammo_9mm', 6, 15, 18), ('ammo_556', 8, 20, 14), ('ammo_762', 3, 8, 10), ('ammo_12ga', 4, 8, 10), ('ammo_357', 4, 8, 8),
                 ('bolt', 3, 6, 6), ('medkit', 1, 1, 8), ('smg', 1, 1, 4), ('assault', 1, 1, 3), ('rifle', 1, 1, 3), ('shotgun', 1, 1, 4),
                 ('revolver', 1, 1, 4), ('katana', 1, 1, 2), ('canteen', 1, 1, 5), ('crossbow', 1, 1, 3)],
    'hospital': [('medkit', 1, 1, 18), ('bandage', 2, 4, 20), ('antibiotics', 1, 1, 16), ('adrenaline', 1, 1, 10), ('antidote', 1, 1, 6),
                 ('antiserum', 1, 1, 2), ('painkillers', 1, 2, 14), ('herbal', 1, 1, 6), ('uvlamp', 1, 1, 2), ('tablets', 1, 2, 8)],
}
ZLOOT = [('scrap', 1, 3, 40), ('cloth', 1, 2, 25), ('canned', 1, 1, 10), ('ammo_9mm', 1, 3, 15), ('water_dirty', 1, 1, 10)]

ZT = {
    'walker': dict(n='Walker', hp=30, sp=26, dmg=8, r=5, sight=100, cloth=P.asphalt, skin=P.inf, infc=.25, inf=6),
    'police': dict(n='Policía', hp=36, sp=26, dmg=9, r=5, sight=100, cloth=P.water, skin=P.inf, infc=.25, inf=6),
    'medic': dict(n='Médico', hp=30, sp=26, dmg=7, r=5, sight=100, cloth=P.white, skin=P.inf, infc=.3, inf=6),
    'kid': dict(n='Niño', hp=16, sp=44, dmg=5, r=4, sight=110, cloth=P.red, skin=P.inf, infc=.3, inf=5),
    'military': dict(n='Militar', hp=60, sp=28, dmg=11, r=5, sight=110, cloth=P.olive, skin=P.inf, infc=.25, inf=6),
    'runner': dict(n='Runner', hp=20, sp=72, dmg=6, r=5, sight=150, cloth=P.skin2, skin=P.bone, infc=.3, inf=6),
    'bloater': dict(n='Bloater', hp=75, sp=18, dmg=10, r=8, sight=90, cloth=P.yellow, skin=P.tox, infc=.5, inf=10),
    'crawler': dict(n='Crawler', hp=26, sp=32, dmg=7, r=4, sight=80, cloth=P.olive, skin=P.inf, infc=.2, inf=5),
    'spitter': dict(n='Spitter', hp=30, sp=24, dmg=5, r=5, sight=120, cloth=P.white, skin=P.tox, infc=.2, inf=5),
    'brute': dict(n='Brute', hp=280, sp=42, dmg=26, r=11, sight=130, cloth=P.orange, skin=P.inf, infc=.25, inf=8),
    'boss': dict(n='Paciente Cero', hp=750, sp=30, dmg=30, r=14, sight=200, cloth=P.white, skin=P.bone, infc=.6, inf=12),
}
SPAWN_DAY = [('walker', 40), ('police', 6), ('medic', 6), ('kid', 4), ('military', 4), ('runner', 14), ('bloater', 6), ('crawler', 10), ('spitter', 6)]
SPAWN_NIGHT = [('walker', 34), ('police', 5), ('medic', 5), ('kid', 4), ('military', 4), ('runner', 24), ('bloater', 7), ('crawler', 14), ('spitter', 8)]


def mkslot(id, qty=1):
    it = ITEMS[id]
    s = dict(id=id, qty=qty)
    if it['k'] == 'gun':
        s['mag'] = random.randint(0, it['mag'] // 2)
    elif it['k'] == 'melee':
        s['dur'] = it['dur']
    return s


# --------------------------------------------------------------------------- sprites
def outline(s):
    out = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    sil = pygame.mask.from_surface(s).to_surface(setcolor=P.ink + (255,), unsetcolor=(0, 0, 0, 0))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.blit(sil, (dx, dy))
    out.blit(s, (0, 0))
    return out


_icons = {}


def icon(id):
    if id in _icons:
        return _icons[id]
    it = ITEMS[id]
    s = pygame.Surface((10, 10), pygame.SRCALPHA)
    cm = dict(zip('abc', it['cols']))
    for y, row in enumerate(BMP[it['ic']]):
        for x, ch in enumerate(row):
            if ch in cm:
                s.set_at((x + 1, y + 1), cm[ch])
    _icons[id] = pygame.transform.scale(outline(s), (20, 20))
    return _icons[id]


def make_player():
    s = pygame.Surface((26, 26), pygame.SRCALPHA)
    c = 13
    pygame.draw.rect(s, P.olive, (c - 9, c - 5, 6, 10))
    pygame.draw.rect(s, P.rust, (c - 10, c - 4, 2, 8))
    pygame.draw.circle(s, P.orange, (c - 1, c), 6)
    pygame.draw.line(s, P.skin, (c + 3, c - 5), (c + 9, c - 3), 2)
    pygame.draw.line(s, P.skin, (c + 3, c + 5), (c + 9, c + 3), 2)
    pygame.draw.circle(s, P.leather, (c + 1, c), 4)
    pygame.draw.rect(s, P.skin, (c + 4, c - 2, 2, 4))
    pygame.draw.rect(s, P.skin2, (c + 3, c + 1, 1, 2))
    return outline(s)


def make_vasquez():
    s = pygame.Surface((26, 26), pygame.SRCALPHA)
    c = 13
    pygame.draw.circle(s, P.olive, (c - 1, c), 7)
    pygame.draw.line(s, P.leather, (c - 5, c - 5), (c + 3, c + 5), 2)
    pygame.draw.line(s, P.skin, (c + 3, c - 5), (c + 8, c - 3), 2)
    pygame.draw.line(s, P.skin, (c + 3, c + 5), (c + 8, c + 3), 2)
    pygame.draw.circle(s, P.smoke, (c + 1, c), 4)
    pygame.draw.rect(s, P.skin2, (c + 3, c - 2, 2, 4))
    s.set_at((c + 7, c + 1), P.orange)
    return outline(s)


def make_zombie(kind):
    z = ZT[kind]
    r = z['r']
    n = 2 * r + 14
    s = pygame.Surface((n, n), pygame.SRCALPHA)
    c = n // 2
    for sy in (-1, 1):
        pygame.draw.line(s, z['skin'], (c + 1, c + sy * (r - 2)), (c + r + 5, c + sy * max(2, r // 2)), 2)
        if kind == 'brute':
            pygame.draw.circle(s, z['skin'], (c + r + 5, c + sy * (r // 2)), 3)
    pygame.draw.circle(s, z['cloth'], (c, c), r)
    pygame.draw.circle(s, z['skin'], (c + max(1, r // 3), c), max(3, int(r * .55)))
    hx = c + max(1, r // 3) + max(3, int(r * .55)) - 2
    s.set_at((hx, c - 1), P.white)
    s.set_at((hx, c + 1), P.white)
    if kind == 'bloater':
        for dx, dy in ((-3, -3), (-1, 3), (2, -4), (-4, 1)):
            pygame.draw.circle(s, P.tox, (c + dx, c + dy), 2)
    elif kind == 'spitter':
        pygame.draw.circle(s, P.tox, (c + 4, c), 2)
    elif kind == 'brute':
        pygame.draw.circle(s, P.yellow, (c + 3, c), 4)
        pygame.draw.rect(s, P.rust, (c - 7, c - 6, 4, 4))
    elif kind == 'boss':
        pygame.draw.line(s, P.sky, (c - r, c - 6), (c - r - 4, c + 6), 1)
        pygame.draw.line(s, P.sky, (c - r + 2, c - 3), (c - r - 3, c + 2), 1)
        pygame.draw.circle(s, P.yellow, (c + 5, c), 4)
        pygame.draw.circle(s, P.orange, (c + 5, c), 2)
        for dy in (-8, -3, 3, 8):
            pygame.draw.line(s, P.smoke, (c + r + 3, c + dy // 2), (c + r + 8, c + dy), 1)
    elif kind == 'crawler':
        pygame.draw.line(s, P.dried, (c - r, c), (c - r - 4, c), 2)
    elif kind == 'police':
        pygame.draw.rect(s, P.yellow, (c - 2, c - 2, 2, 2))
    elif kind == 'medic':
        pygame.draw.rect(s, P.red, (c - 3, c - 1, 4, 2))
        pygame.draw.rect(s, P.red, (c - 2, c - 2, 2, 4))
    return outline(s)


_rot = {}


def rot(key, surf, ang):
    q = int(round(math.degrees(ang) / 15)) % 24
    k = (key, q)
    if k not in _rot:
        _rot[k] = pygame.transform.rotate(surf, -q * 15)
    return _rot[k]


# --------------------------------------------------------------------------- mundo
SOLID = {3, 6, 7, 8, 9, 10}
WALK = (0, 1, 2, 4, 5)
CARCOLS = (P.rust, P.dried, P.smoke, P.olive, P.water, P.asphalt)


class World:
    def __init__(self, seed=1337):
        rnd = self.rnd = random.Random(seed)
        g = self.g = [[2] * MW for _ in range(MH)]
        for y in range(MH):
            for x in range(MW):
                if y in (13, 14, 15, 43, 44, 45) or x in (19, 20, 21, 57, 58, 59):
                    g[y][x] = 0
        for _ in range(40):
            x, y, w, h = rnd.randint(4, 70), rnd.randint(4, 52), rnd.randint(3, 6), rnd.randint(3, 5)
            for yy in range(y, min(y + h, MH)):
                for xx in range(x, min(x + w, MW)):
                    if g[yy][xx] == 2:
                        g[yy][xx] = 1
        for y in range(MH):
            for x in range(MW):
                if x < 3 or y < 3 or x >= MW - 3 or y >= MH - 3:
                    g[y][x] = 6
        self.occ, self.pois, self.crates, self.lights = [], [], [], []
        self.b('safehouse', 30, 22, 12, 9, 's', 4)
        self.b('hospital', 62, 20, 13, 12, 'w', 5)
        self.b('pharmacy', 6, 18, 9, 7, 'e', 5)
        self.b('gas', 8, 48, 10, 6, 'n', 5)
        self.b('military', 62, 48, 12, 7, 'n', 5)
        n = 0
        for _ in range(600):
            if n >= 24:
                break
            w, h = rnd.randint(6, 9), rnd.randint(5, 7)
            x, y = rnd.randint(3, MW - w - 3), rnd.randint(3, MH - h - 3)
            if self.free(x, y, w, h):
                self.b('house', x, y, w, h, rnd.choice('nsew'), rnd.choice((4, 5)))
                n += 1
        sx, sy = 30, 22
        for x in range(sx + 4, sx + 8):
            g[sy + 3][x] = 8
        g[sy + 1][sx + 1] = g[sy + 1][sx + 2] = 9
        g[sy + 1][sx + 9] = g[sy + 1][sx + 10] = 10
        self.safe = pygame.Rect(sx * TS - 10, sy * TS - 10, 12 * TS + 20, 9 * TS + 20)
        self.vasq = ((sx + 5.5) * TS, (sy + 2.2) * TS)
        self.lights.append((self.vasq[0] + 10, self.vasq[1] + 20, 95, 0))
        self.carcol = {}
        for y in range(MH):
            for x in range(MW):
                if g[y][x] == 0 and rnd.random() < .03 and 6 < x < MW - 6 and 6 < y < MH - 6:
                    g[y][x] = 7
                    self.carcol[(x, y)] = rnd.choice(CARCOLS)
        for cx in (20, 58):
            for cy in (14, 44):
                for dx, dy in ((-3, -3), (3, 3)):
                    tx, ty = cx + dx, cy + dy
                    if g[ty][tx] in (1, 2):
                        self.lights.append(((tx + .5) * TS, (ty + .5) * TS, 70, 1 if rnd.random() < .3 else 0))
        self.surf = pygame.Surface((MW * TS, MH * TS))
        for y in range(MH):
            for x in range(MW):
                self.draw_tile(x, y)
        for lx, ly, _r, _f in self.lights:
            if g[int(ly // TS)][int(lx // TS)] in (1, 2):
                pygame.draw.rect(self.surf, P.ink, (int(lx) - 1, int(ly) - 1, 3, 3))
                pygame.draw.rect(self.surf, P.yellow, (int(lx), int(ly) - 1, 1, 1))
        self.mcol = [[self.mini_col(x, y) for x in range(MW)] for y in range(MH)]

    def free(self, x, y, w, h):
        if x < 3 or y < 3 or x + w > MW - 3 or y + h > MH - 3:
            return False
        for ox, oy, ow, oh in self.occ:
            if x < ox + ow and ox < x + w and y < oy + oh and oy < y + h:
                return False
        return all(self.g[yy][xx] in (1, 2) for yy in range(y, y + h) for xx in range(x, x + w))

    def b(self, kind, x, y, w, h, door, floor):
        g = self.g
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                g[yy][xx] = 3 if (yy in (y, y + h - 1) or xx in (x, x + w - 1)) else floor
        if door in 'ns':
            dy = y if door == 'n' else y + h - 1
            for i in (0, 1):
                g[dy][x + w // 2 - 1 + i] = floor
        else:
            dx = x if door == 'w' else x + w - 1
            for i in (0, 1):
                g[y + h // 2 - 1 + i][dx] = floor
        self.occ.append((x - 2, y - 2, w + 4, h + 4))
        self.pois.append(dict(kind=kind, x=x, y=y, w=w, h=h))
        cnt = dict(hospital=7, pharmacy=4, gas=4, military=6, safehouse=0).get(kind, self.rnd.randint(1, 2))
        used = set()
        for _ in range(cnt):
            for _try in range(20):
                cx, cy = self.rnd.randint(x + 1, x + w - 2), self.rnd.randint(y + 1, y + h - 2)
                if (cx, cy) not in used:
                    used.add((cx, cy))
                    self.crates.append(dict(x=(cx + .5) * TS, y=(cy + .5) * TS, kind=kind))
                    break

    def draw_tile(self, x, y):
        k = self.g[y][x]
        s = self.surf
        ox, oy = x * TS, y * TS
        rnd = random.Random(x * 1000 + y)
        R = pygame.draw.rect
        if k in (0, 7):
            R(s, P.asphalt, (ox, oy, TS, TS))
            for _ in range(3):
                s.set_at((ox + rnd.randint(0, 15), oy + rnd.randint(0, 15)), P.deep)
            if rnd.random() < .12:
                pygame.draw.line(s, P.deep, (ox + rnd.randint(0, 8), oy + rnd.randint(0, 8)), (ox + rnd.randint(8, 15), oy + rnd.randint(8, 15)))
            if y in (14, 44) and x % 4 < 2:
                R(s, P.yellow, (ox, oy + 7, 8, 2))
            if x in (20, 58) and y % 4 < 2:
                R(s, P.yellow, (ox + 7, oy, 2, 8))
            if k == 7:
                col = self.carcol.get((x, y), P.rust) if hasattr(self, 'carcol') else P.rust
                R(s, P.ink, (ox + 1, oy + 2, 14, 12))
                R(s, col, (ox + 2, oy + 3, 12, 10))
                R(s, P.deep, (ox + 5, oy + 4, 6, 8))
                R(s, P.sky, (ox + 11, oy + 4, 2, 8))
                R(s, P.ink, (ox + 3, oy + 2, 3, 2))
                R(s, P.ink, (ox + 3, oy + 12, 3, 2))
        elif k == 2:
            R(s, P.smoke, (ox, oy, TS, TS))
            R(s, P.asphalt, (ox, oy + 15, TS, 1))
            R(s, P.asphalt, (ox + 15, oy, 1, TS))
            for _ in range(2):
                s.set_at((ox + rnd.randint(0, 14), oy + rnd.randint(0, 14)), P.asphalt)
        elif k in (1, 6):
            R(s, P.inf, (ox, oy, TS, TS))
            for _ in range(5):
                s.set_at((ox + rnd.randint(0, 15), oy + rnd.randint(0, 15)), P.tox)
            for _ in range(3):
                s.set_at((ox + rnd.randint(0, 15), oy + rnd.randint(0, 15)), P.olive)
            if k == 6:
                R(s, P.leather, (ox + 7, oy + 10, 2, 6))
                pygame.draw.circle(s, P.ink, (ox + 8, oy + 7), 8)
                pygame.draw.circle(s, P.olive, (ox + 8, oy + 7), 7)
                pygame.draw.circle(s, P.inf, (ox + 6, oy + 5), 4)
                s.set_at((ox + 5, oy + 3), P.tox)
        elif k == 3:
            R(s, P.deep, (ox, oy, TS, TS))
            R(s, P.asphalt, (ox, oy, TS, 12))
            R(s, P.smoke, (ox, oy, TS, 1))
            R(s, P.ink, (ox, oy + 12, TS, 1))
            for bx in (3, 11):
                R(s, P.deep, (ox + bx, oy + 3, 1, 8))
            R(s, P.deep, (ox, oy + 6, TS, 1))
        elif k in (4, 8, 9, 10, 5):
            if k == 5:
                for qx in range(2):
                    for qy in range(2):
                        R(s, P.smoke if (qx + qy) % 2 else P.asphalt, (ox + qx * 8, oy + qy * 8, 8, 8))
                if (x + y) % 5 == 0:
                    s.set_at((ox + 3, oy + 3), P.bone)
            else:
                R(s, P.leather, (ox, oy, TS, TS))
                for py in range(0, TS, 4):
                    R(s, P.rust, (ox, oy + py + 3, TS, 1))
                if (x + y) % 3 == 0:
                    R(s, P.rust, (ox + 7, oy, 1, 4))
            if y > 0 and self.g[y - 1][x] == 3:
                R(s, P.ink, (ox, oy, TS, 2))
            if k == 8:
                R(s, P.ink, (ox, oy + 3, TS, 11))
                R(s, P.rust, (ox, oy + 4, TS, 8))
                R(s, P.bone, (ox, oy + 4, TS, 1))
                R(s, P.yellow, (ox + 3, oy + 5, 3, 3))
                R(s, P.olive, (ox + 9, oy + 5, 4, 3))
            elif k == 9:
                R(s, P.ink, (ox + 1, oy + 1, 14, 14))
                R(s, P.olive, (ox + 2, oy + 2, 12, 12))
                R(s, P.white, (ox + 2, oy + 2, 4, 5))
            elif k == 10:
                R(s, P.ink, (ox, oy + 2, TS, 12))
                R(s, P.rust, (ox + 1, oy + 3, 14, 10))
                R(s, P.smoke, (ox + 1, oy + 3, 14, 3))
                R(s, P.deep, (ox + 3, oy + 8, 3, 4))

    def mini_col(self, x, y):
        k = self.g[y][x]
        return {0: P.asphalt, 1: P.inf, 2: P.smoke, 3: P.ink, 4: P.rust, 5: P.deep, 6: P.olive, 7: P.rust, 8: P.rust, 9: P.rust, 10: P.rust}[k]


class Player:
    r = 5

    def __init__(s, x, y):
        s.x, s.y = x, y
        s.hp = 100.; s.stam = 100.; s.thirst = 100.; s.hunger = 100.; s.inf = 0.
        s.bleed = False
        s.inv = []
        s.eq = None
        s.ang = 0.; s.cd = 0.; s.swing = 0.; s.reload = 0.; s.roll = 0.; s.iframes = 0.
        s.flash = 0.; s.adren = 0.; s.immune = 0.; s.wet = 0.; s.mflash = 0.
        s.rvx = s.rvy = 0.
        s.moving = False
        s.reloading = None


class Zombie:
    def __init__(s, kind, x, y):
        d = ZT[kind]
        s.kind, s.x, s.y, s.r = kind, x, y, d['r']
        s.hp = s.max = d['hp']
        s.ang = random.random() * 2 * pi
        s.cd = 0.; s.wander = 0.; s.dir = None; s.chase = False; s.alert = 0.
        s.tx = s.ty = 0.; s.flash = 0.; s.spit = random.random() * 2; s.stuck = 0.; s.slide = 0.; s.side = 1
        s.kb = (0., 0.); s.summon = 8.


# --------------------------------------------------------------------------- juego
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Último Refugio")
        self.screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        pygame.mouse.set_visible(False)
        self.clock = pygame.time.Clock()
        self.fs = pygame.font.Font(None, 14)
        self.f = pygame.font.Font(None, 17)
        self.fb = pygame.font.Font(None, 24)
        self.ft = pygame.font.Font(None, 48)
        self.world = World()
        self.lm = pygame.Surface((W, H))
        self.dimsurf = pygame.Surface((W, H), pygame.SRCALPHA)
        self.dimsurf.fill((10, 10, 16, 175))
        self.spr_p = make_player()
        self.spr_v = make_vasquez()
        self.spr_z = {k: make_zombie(k) for k in ZT}
        self.shadow = pygame.Surface((20, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (10, 10, 16, 90), (0, 0, 20, 10))
        R = 30
        self.mmask = pygame.Surface((2 * R, 2 * R), pygame.SRCALPHA)
        self.mmask.fill((255, 0, 255, 255))
        pygame.draw.circle(self.mmask, (0, 0, 0, 0), (R, R), R)
        self.rain = [[random.random() * W, random.random() * H, 150 + random.random() * 100] for _ in range(130)]
        self.state = 'menu'
        self.sel = 0
        self.t = 0.
        self.p = None
        self.cx = self.cy = 0
        self.msgs = []
        self.intro_i = 0
        self.intro_t = 0.
        self.isel = 0
        self.csel = 0
        self.dsel = 0
        self.dtext = ""
        self.shop_side = 0
        self.ssel = [0, 0]
        self.psel = 0
        self.over_why = ""
        self.prev = 'menu'

    # ---------------------------------------------------------------- ui helpers
    def tx(self, s, x, y, col=P.white, font=None, center=False, right=False, shadow=True):
        font = font or self.f
        img = font.render(s, False, col)
        if center:
            x -= img.get_width() // 2
        elif right:
            x -= img.get_width()
        if shadow:
            self.screen.blit(font.render(s, False, P.ink), (x + 1, y + 1))
        self.screen.blit(img, (x, y))

    def panel(self, r, title=None):
        x, y, w, h = r
        s = self.screen
        pygame.draw.rect(s, P.ink, (x - 1, y - 1, w + 2, h + 2))
        pygame.draw.rect(s, P.deep, r)
        pygame.draw.rect(s, P.smoke, r, 1)
        for rx, ry in ((x + 3, y + 3), (x + w - 5, y + 3), (x + 3, y + h - 5), (x + w - 5, y + h - 5)):
            pygame.draw.rect(s, P.rust, (rx, ry, 2, 2))
        if title:
            self.tx(title, x + w // 2, y + 5, P.bone, self.fb, center=True)

    def bar(self, x, y, w, h, v, m, col):
        pygame.draw.rect(self.screen, P.ink, (x - 1, y - 1, w + 2, h + 2))
        pygame.draw.rect(self.screen, P.deep, (x, y, w, h))
        pygame.draw.rect(self.screen, col, (x, y, int(w * clamp(v / m, 0, 1)), h))

    def dim(self):
        self.screen.blit(self.dimsurf, (0, 0))

    def msg(self, text, col=P.white):
        self.msgs.append([text, 4.0, col])
        self.msgs = self.msgs[-4:]

    def button(self, r, label, sel, mouse=None):
        pygame.draw.rect(self.screen, P.ink, (r[0] - 1, r[1] - 1, r[2] + 2, r[3] + 2))
        pygame.draw.rect(self.screen, P.deep, r)
        pygame.draw.rect(self.screen, P.orange if sel else P.smoke, r, 1)
        self.tx(label, r[0] + r[2] // 2, r[1] + r[3] // 2 - 6, P.orange if sel else P.white, self.f, center=True)

    # ---------------------------------------------------------------- inventario
    def give(self, id, qty=1):
        it, inv = ITEMS[id], self.p.inv
        if it['k'] == 'key' and len(inv) >= 24 and not any(s['id'] == id for s in inv):
            v = min((s for s in inv if s is not self.p.eq), key=lambda s: ITEMS[s['id']]['val'] * s['qty'])
            self.drop_slot(v)
            self.msg("Soltaste %s para llevar el CX-01" % ITEMS[v['id']]['n'], P.yellow)
        if it['k'] in ('melee', 'gun'):
            if len(inv) >= 24:
                return 1
            s = mkslot(id)
            inv.append(s)
            if self.p.eq is None:
                self.p.eq = s
            return 0
        for s in inv:
            if s['id'] == id and s['qty'] < 99:
                a = min(qty, 99 - s['qty'])
                s['qty'] += a
                qty -= a
                if qty <= 0:
                    return 0
        while qty > 0:
            if len(inv) >= 24:
                return qty
            n = min(qty, 99)
            inv.append(dict(id=id, qty=n))
            qty -= n
        return 0

    def count(self, id):
        return sum(s['qty'] for s in self.p.inv if s['id'] == id)

    def take(self, id, n):
        for s in list(self.p.inv):
            if s['id'] == id and n > 0:
                a = min(n, s['qty'])
                s['qty'] -= a
                n -= a
                if s['qty'] <= 0:
                    self.remove_slot(s)

    def remove_slot(self, s):
        if s in self.p.inv:
            self.p.inv.remove(s)
        if self.p.eq is s:
            self.p.eq = None

    def use_slot(self, s):
        p, it = self.p, ITEMS[s['id']]
        k = it['k']
        if k in ('melee', 'gun'):
            p.eq = None if p.eq is s else s
            self.msg(("Equipado: " + it['n']) if p.eq else "Manos libres")
            return
        used = True
        if k == 'med':
            p.hp = min(100, p.hp + it.get('heal', 0))
            p.inf = max(0, p.inf + it.get('inf', 0))
            if it.get('bleed'):
                p.bleed = False
            if it.get('stam'):
                p.adren = 12
                p.stam = 100
            if it.get('immune'):
                p.immune = 90
        elif k == 'drink':
            p.thirst = min(100, p.thirst + it['thirst'])
            if it.get('risk') and random.random() < it['risk'] and p.immune <= 0:
                p.inf += 15
                self.msg("Agua contaminada: +15% infección", P.tox)
        elif k == 'food':
            p.hunger = min(100, p.hunger + it['food'])
        elif k == 'tool':
            if p.eq and ITEMS[p.eq['id']]['k'] == 'melee':
                p.eq['dur'] = min(ITEMS[p.eq['id']]['dur'], p.eq['dur'] + 40)
                self.msg("Arma reparada")
            else:
                self.msg("Equipa un arma cuerpo a cuerpo")
                used = False
        elif k == 'throw':
            self.msg("Pulsa G en el juego para lanzar")
            used = False
        else:
            self.msg("No se puede usar")
            used = False
        if used:
            s['qty'] -= 1
            if s['qty'] <= 0:
                self.remove_slot(s)

    def drop_slot(self, s):
        self.remove_slot(s)
        self.gi.append(dict(x=self.p.x + random.randint(-6, 6), y=self.p.y + random.randint(-6, 6), s=s, cd=1.5))

    def next_weapon(self):
        ws = [s for s in self.p.inv if ITEMS[s['id']]['k'] in ('melee', 'gun')]
        if not ws:
            return
        if self.p.eq in ws:
            self.p.eq = ws[(ws.index(self.p.eq) + 1) % len(ws)]
        else:
            self.p.eq = ws[0]
        self.msg("Equipado: " + ITEMS[self.p.eq['id']]['n'])

    # ---------------------------------------------------------------- mundo
    def solid_px(self, x, y):
        tx, ty = int(x // TS), int(y // TS)
        if tx < 0 or ty < 0 or tx >= MW or ty >= MH:
            return True
        return self.world.g[ty][tx] in SOLID

    def can(self, x, y, r):
        s = self.solid_px
        return not (s(x - r, y - r) or s(x + r, y - r) or s(x - r, y + r) or s(x + r, y + r))

    def move(self, e, dx, dy, zombie=False):
        sf = self.world.safe
        ok = lambda x, y: self.can(x, y, e.r) and not (zombie and sf.collidepoint(x, y))
        ox, oy = e.x, e.y
        if ok(e.x + dx, e.y):
            e.x += dx
        if ok(e.x, e.y + dy):
            e.y += dy
        return hypot(e.x - ox, e.y - oy)

    def rand_walk(self, mind=0, near=None):
        w = self.world
        for _ in range(200):
            tx, ty = random.randint(3, MW - 4), random.randint(3, MH - 4)
            if w.g[ty][tx] not in WALK:
                continue
            x, y = (tx + .5) * TS, (ty + .5) * TS
            if w.safe.inflate(100, 100).collidepoint(x, y):
                continue
            if near and not (mind < hypot(x - near[0], y - near[1]) < mind + 180):
                continue
            return x, y
        return None

    def populate(self):
        w = self.world
        self.zs = []
        for _ in range(70):
            pos = self.rand_walk()
            if pos:
                self.zs.append(Zombie(self.pick(SPAWN_DAY), *pos))
        for poi in w.pois:
            cx, cy = (poi['x'] + poi['w'] / 2) * TS, (poi['y'] + poi['h'] / 2) * TS
            if poi['kind'] == 'hospital':
                for i in range(6):
                    self.zs.append(Zombie('medic', cx + random.randint(-50, 50) - 20, cy + random.randint(-40, 40)))
                if not self.boss_dead:
                    self.zs.append(Zombie('boss', cx + 24, cy))
            elif poi['kind'] == 'military':
                for i in range(5):
                    self.zs.append(Zombie('military', cx + random.randint(-50, 50), cy + random.randint(-12, 12)))
                self.zs.append(Zombie('brute', cx, cy))
            elif poi['kind'] == 'gas':
                self.zs.append(Zombie('brute', cx, cy))

    def pick(self, table):
        tot = sum(t[1] for t in table)
        r = random.random() * tot
        for k, wgt in table:
            r -= wgt
            if r <= 0:
                return k
        return table[0][0]

    # ---------------------------------------------------------------- partida
    def start(self, data=None):
        self.p = Player(36 * TS, 27 * TS)
        self.zs, self.fx, self.prj, self.gi, self.parts = [], [], [], [], []
        self.msgs = []
        self.opened = set()
        self.time = .3 * DAYLEN
        self.wx, self.wx_t = 'sunny', 90.
        self.boss_dead = False
        self.exp = [[0] * MW for _ in range(MH)]
        self.mapimg = pygame.Surface((MW * 2, MH * 2))
        self.mapimg.fill(P.ink)
        self.last_t = None
        self.kills = 0
        self.shake = 0.
        self.lightning = 0.
        self.lt = 8.
        self.spawn_t = 6.
        self.light = 1.
        self.indoor = False
        self.playtime = 0.
        if data:
            self.load_data(data)
        else:
            for it, q in (('machete', 1), ('pistol', 1), ('ammo_9mm', 14), ('bandage', 2), ('water_clean', 1), ('canned', 1), ('scrap', 15)):
                self.give(it, q)
            for s in self.p.inv:
                if s['id'] == 'pistol':
                    s['mag'] = 6
            self.p.eq = self.p.inv[0]
        self.populate()
        self.explore()
        self.state = 'play'
        self.msg("WASD mover · clic atacar · E interactuar · I inventario", P.bone)

    def save_data(self):
        p = self.p
        inv = [dict(s) for s in p.inv]
        return dict(x=p.x, y=p.y, hp=p.hp, stam=p.stam, thirst=p.thirst, hunger=p.hunger, inf=p.inf, bleed=p.bleed,
                    inv=inv, eq=p.inv.index(p.eq) if p.eq in p.inv else -1, time=self.time, wx=self.wx,
                    boss=self.boss_dead, opened=sorted(self.opened), exp=[''.join(map(str, r)) for r in self.exp],
                    kills=self.kills, playtime=self.playtime)

    def load_data(self, d):
        p = self.p
        p.x, p.y, p.hp, p.stam, p.thirst, p.hunger, p.inf, p.bleed = d['x'], d['y'], d['hp'], d['stam'], d['thirst'], d['hunger'], d['inf'], d['bleed']
        p.inv = [s for s in d['inv'] if s['id'] in ITEMS]
        p.eq = p.inv[d['eq']] if 0 <= d['eq'] < len(p.inv) else None
        self.time, self.wx, self.boss_dead = d['time'], d['wx'], d['boss']
        self.opened = set(d['opened'])
        self.kills, self.playtime = d.get('kills', 0), d.get('playtime', 0)
        self.exp = [[int(c) for c in r] for r in d['exp']]
        for y in range(MH):
            for x in range(MW):
                if self.exp[y][x]:
                    pygame.draw.rect(self.mapimg, self.world.mcol[y][x], (x * 2, y * 2, 2, 2))

    def explore(self):
        p = self.p
        tx, ty = int(p.x // TS), int(p.y // TS)
        if (tx, ty) == self.last_t:
            return
        self.last_t = (tx, ty)
        for yy in range(ty - 7, ty + 8):
            for xx in range(tx - 9, tx + 10):
                if 0 <= xx < MW and 0 <= yy < MH and not self.exp[yy][xx] and (xx - tx) ** 2 + (yy - ty) ** 2 <= 60:
                    self.exp[yy][xx] = 1
                    pygame.draw.rect(self.mapimg, self.world.mcol[yy][xx], (xx * 2, yy * 2, 2, 2))

    def die(self, why):
        self.over_why = why
        self.state = 'over'
        try:
            SAVE.unlink()
        except OSError:
            pass

    # ---------------------------------------------------------------- combate
    def noise(self, x, y, r):
        for z in self.zs:
            if hypot(z.x - x, z.y - y) < r and not z.chase:
                z.alert, z.tx, z.ty = 6., x, y

    def blood(self, x, y, n=4, col=P.dried):
        for _ in range(n):
            a = random.random() * 2 * pi
            sp = random.uniform(20, 70)
            self.parts.append([x, y, cos(a) * sp, sin(a) * sp, random.uniform(.3, .7), col])
        self.parts = self.parts[-200:]

    def hurt_p(self, dmg, infc=0., inf=0, bleed=0.):
        p = self.p
        if p.iframes > 0 or self.state != 'play':
            return
        p.hp -= dmg
        p.iframes = .5
        p.flash = .25
        self.shake = 3
        if inf and p.immune <= 0 and random.random() < infc:
            p.inf += inf
        if random.random() < bleed and not p.bleed:
            p.bleed = True
            self.msg("¡Estás sangrando!", P.red)
        self.blood(p.x, p.y, 5, P.red)

    def hurt_z(self, z, dmg, ang=None):
        if z not in self.zs:
            return
        z.hp -= dmg
        z.flash = .1
        z.chase = True
        if ang is not None:
            z.kb = (cos(ang) * 70, sin(ang) * 70)
        self.blood(z.x, z.y, 2, P.inf)
        if z.hp <= 0:
            self.kill_z(z)

    def kill_z(self, z):
        if z in self.zs:
            self.zs.remove(z)
        self.kills += 1
        self.blood(z.x, z.y, 8, P.inf)
        if z.kind == 'bloater':
            self.explode(z.x, z.y, True)
        drops = []
        k = z.kind
        r = random.random()
        if k == 'boss':
            drops = [('cx01', 1), ('antiserum', 1), ('scrap', 30)]
            self.boss_dead = True
            self.msg("¡Paciente Cero ha caído! Recoge el CX-01.", P.yellow)
        elif k == 'brute':
            drops = [('scrap', random.randint(5, 12))] + [('chainsaw' if random.random() < .5 else 'sledge', 1)] + ([('medkit', 1)] if r < .5 else [])
        elif k == 'police' and r < .5:
            drops = [('ammo_9mm', random.randint(1, 4))]
        elif k == 'medic' and r < .5:
            drops = [(random.choice(('bandage', 'painkillers')), 1)]
        elif k == 'military' and r < .6:
            drops = [(random.choice(('ammo_556', 'ammo_9mm')), random.randint(2, 8))]
        elif k == 'bloater' and r < .3:
            drops = [('fuel', 1)]
        elif r < .25:
            t = wchoice(ZLOOT)
            drops = [(t[0], random.randint(t[1], t[2]))]
        for id, q in drops:
            s = mkslot(id, q)
            self.gi.append(dict(x=z.x + random.randint(-5, 5), y=z.y + random.randint(-5, 5), s=s, cd=0))

    def explode(self, x, y, gas=False):
        p = self.p
        r = 40 if gas else 56
        self.fx.append(dict(t='gas' if gas else 'ring', x=x, y=y, life=3.0 if gas else .5, max=3.0 if gas else .5, r=r))
        for z in list(self.zs):
            d = hypot(z.x - x, z.y - y)
            if d < r + z.r:
                self.hurt_z(z, (25 if gas else 130) * (1 - d / (r + z.r) * .6), atan2(z.y - y, z.x - x))
        d = hypot(p.x - x, p.y - y)
        if d < r:
            self.hurt_p(12 if gas else 35 * (1 - d / r * .5), .8 if gas else 0, 12, .3)
        if not gas:
            self.noise(x, y, 320)
            self.shake = 6

    def detonate(self, q):
        if q['t'] == 'molo':
            self.fx.append(dict(t='fire', x=q['x'], y=q['y'], life=5., max=5., r=34))
            self.noise(q['x'], q['y'], 120)
        else:
            self.explode(q['x'], q['y'])

    def attack(self):
        p = self.p
        if p.cd > 0 or p.roll > 0 or p.reload > 0:
            return
        s = p.eq
        it = ITEMS[s['id']] if s else None
        if it and it['k'] == 'gun':
            return self.shoot()
        d = it or dict(dmg=4, reach=15, cd=.4, snd=30)
        cost = d.get('sta', 8)
        if p.stam < cost:
            return
        p.stam -= cost
        p.cd = d['cd']
        p.swing = min(.2, d['cd'])
        for z in list(self.zs):
            dx, dy = z.x - p.x, z.y - p.y
            dd = hypot(dx, dy)
            if dd <= d['reach'] + z.r + 3:
                da = abs((atan2(dy, dx) - p.ang + pi) % (2 * pi) - pi)
                if dd < z.r + 6 or da < 1.0:
                    self.hurt_z(z, d['dmg'] * random.uniform(.85, 1.2), atan2(dy, dx))
        self.noise(p.x, p.y, d.get('snd', 40))
        if s:
            s['dur'] -= 1
            if s['dur'] <= 0:
                self.msg(it['n'] + " se ha roto", P.red)
                self.remove_slot(s)

    def shoot(self):
        p = self.p
        s = p.eq
        it = ITEMS[s['id']]
        if s['mag'] <= 0:
            p.cd = .25
            if self.count(it['ammo']) > 0:
                self.reload()
            else:
                self.msg("Sin munición", P.red)
            return
        s['mag'] -= 1
        p.cd = it['cd']
        p.mflash = .06
        for _ in range(it['pel']):
            self.ray(p.x, p.y, p.ang + math.radians(random.uniform(-it['spread'], it['spread'])), it['rng'], it['dmg'])
        self.noise(p.x, p.y, it['snd'])
        self.shake = max(self.shake, 1.5 if it['dmg'] > 30 else .8)

    def ray(self, x, y, a, rng, dmg):
        dx, dy = cos(a), sin(a)
        d = 8.
        hit = None
        cand = [z for z in self.zs if hypot(z.x - x, z.y - y) < rng + z.r + 4]
        while d < rng:
            px, py = x + dx * d, y + dy * d
            if self.solid_px(px, py):
                break
            for z in cand:
                if (z.x - px) ** 2 + (z.y - py) ** 2 <= (z.r + 1) ** 2:
                    hit = z
                    break
            if hit:
                break
            d += 3
        self.fx.append(dict(t='tracer', x1=x + dx * 8, y1=y + dy * 8, x2=x + dx * d, y2=y + dy * d, life=.07, max=.07))
        if hit:
            self.hurt_z(hit, dmg, a)

    def reload(self):
        p = self.p
        if not p.eq or ITEMS[p.eq['id']]['k'] != 'gun' or p.reload > 0:
            return
        it = ITEMS[p.eq['id']]
        if p.eq['mag'] >= it['mag']:
            return
        if self.count(it['ammo']) <= 0:
            self.msg("Sin munición", P.red)
            return
        p.reload = 1.6 if it['ammo'] == 'bolt' else 1.1
        p.reloading = p.eq

    def throw(self):
        p = self.p
        id = 'molotov' if self.count('molotov') else 'pipebomb' if self.count('pipebomb') else None
        if not id:
            self.msg("No tienes nada que lanzar")
            return
        self.take(id, 1)
        mx, my = pygame.mouse.get_pos()
        tx, ty = mx + self.cx, my + self.cy
        d = clamp(hypot(tx - p.x, ty - p.y), 20, 130)
        self.prj.append(dict(t='molo' if id == 'molotov' else 'bomb', x=p.x, y=p.y, vx=cos(p.ang) * 140, vy=sin(p.ang) * 140, life=d / 140))

    def interact(self):
        p, w = self.p, self.world
        if hypot(p.x - w.vasq[0], p.y - w.vasq[1]) < 46:
            self.dtext = "Todo tiene un precio, chaval. Incluso la esperanza."
            self.dsel = 0
            self.state = 'dialog'
            return
        for i, c in enumerate(w.crates):
            if i not in self.opened and hypot(p.x - c['x'], p.y - c['y']) < 22:
                self.opened.add(i)
                n = random.randint(2, 4) if c['kind'] == 'hospital' else random.randint(1, 3)
                for _ in range(n):
                    t = wchoice(LOOT[c['kind'] if c['kind'] in LOOT else 'house'])
                    q = random.randint(t[1], t[2])
                    left = self.give(t[0], q)
                    self.msg("+%d %s" % (q - left, ITEMS[t[0]]['n']) if left < q else "Inventario lleno", P.bone if left < q else P.red)
                    if left:
                        self.gi.append(dict(x=c['x'], y=c['y'] + 8, s=mkslot(t[0], left), cd=1.5))
                return

    # ---------------------------------------------------------------- update
    def get_input(self):
        k = pygame.key.get_pressed()
        mx = (k[pygame.K_d] or k[pygame.K_RIGHT]) - (k[pygame.K_a] or k[pygame.K_LEFT])
        my = (k[pygame.K_s] or k[pygame.K_DOWN]) - (k[pygame.K_w] or k[pygame.K_UP])
        return mx, my, k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT], pygame.mouse.get_pressed()[0]

    def ambient(self):
        tod = (self.time % DAYLEN) / DAYLEN
        self.light = clamp(.5 + .62 * sin(2 * pi * (tod - .25)), .03, 1.)
        lvl = round(self.light * 7) / 7
        c = lerpc((30, 34, 66), (255, 250, 235), lvl)
        f = {'sunny': 1., 'rain': .88, 'storm': .72, 'fog': .92}[self.wx]
        return tuple(int(v * f) for v in c)

    def up_play(self, dt):
        p, w = self.p, self.world
        mx, my, run, fire = self.get_input()
        self.playtime += dt
        self.time += dt
        mouse = pygame.mouse.get_pos()
        self.cx = int(clamp(p.x - W / 2, 0, MW * TS - W))
        self.cy = int(clamp(p.y - H / 2, 0, MH * TS - H))
        p.ang = atan2(mouse[1] + self.cy - p.y, mouse[0] + self.cx - p.x)
        for a in ('cd', 'swing', 'iframes', 'flash', 'adren', 'immune', 'mflash'):
            setattr(p, a, max(0., getattr(p, a) - dt))
        p.moving = bool(mx or my)
        if p.roll > 0:
            p.roll -= dt
            self.move(p, p.rvx * dt, p.rvy * dt)
        else:
            n = hypot(mx, my) or 1
            sp = 58.
            running = run and p.moving and p.stam > 0 and p.reload <= 0
            if running:
                sp = 92.
                p.stam -= 14 * dt
            if p.adren > 0:
                sp *= 1.3
            if p.thirst < 15 or p.hunger < 10:
                sp *= .85
            if p.reload > 0:
                sp *= .8
            self.move(p, mx / n * sp * dt, my / n * sp * dt)
            if not running and p.swing <= 0:
                p.stam = min(100, p.stam + 16 * dt * (.5 if p.thirst < 20 else 1) * (1 - .2 * p.wet))
        if fire:
            self.attack()
        if p.reload > 0:
            p.reload -= dt
            if p.reload <= 0 and p.reloading in p.inv:
                s = p.reloading
                it = ITEMS[s['id']]
                a = min(it['mag'] - s['mag'], self.count(it['ammo']))
                self.take(it['ammo'], a)
                s['mag'] += a
                p.reloading = None
        # supervivencia
        p.thirst = max(0, p.thirst - .16 * dt)
        p.hunger = max(0, p.hunger - .10 * dt)
        if p.thirst <= 0 or p.hunger <= 0:
            p.hp -= 1.2 * dt
        if p.bleed:
            p.hp -= 1.0 * dt
        if p.inf > 0 and p.immune <= 0:
            p.inf += (.08 if self.count('uvlamp') else .22) * dt
        elif p.immune > 0:
            p.inf = max(0, p.inf - 2 * dt)
        p.inf = max(0, p.inf)
        if p.thirst > 50 and p.hunger > 50 and not p.bleed and p.inf < 30 and p.hp < 100:
            p.hp = min(100, p.hp + .35 * dt)
        if w.safe.collidepoint(p.x, p.y) and p.hp < 100:
            p.hp = min(100, p.hp + .6 * dt)
        tx, ty = int(p.x // TS), int(p.y // TS)
        self.indoor = w.g[ty][tx] in (4, 5, 8, 9, 10)
        wet = self.wx in ('rain', 'storm') and not self.indoor
        p.wet = clamp(p.wet + (dt / 4 if wet else -dt / 10), 0, 1)
        # clima
        self.wx_t -= dt
        if self.wx_t <= 0:
            self.wx = random.choices(('sunny', 'rain', 'storm', 'fog'), (40, 25, 15, 20))[0]
            self.wx_t = random.uniform(70, 140)
            self.msg({'sunny': "El cielo se despeja", 'rain': "Empieza a llover", 'storm': "Tormenta eléctrica", 'fog': "Una niebla espesa cae"}[self.wx], P.sky)
        if self.wx == 'storm':
            self.lt -= dt
            if self.lt <= 0:
                self.lightning = .14
                self.lt = random.uniform(5, 13)
        self.lightning = max(0, self.lightning - dt)
        amb = self.ambient()
        self.vis = (.7 if self.light < .4 else 1.) * (.6 if self.wx == 'fog' else 1.)
        # zombis
        for z in self.zs:
            if abs(z.x - p.x) < 400 and abs(z.y - p.y) < 300:
                self.up_z(z, dt)
        act = [z for z in self.zs if abs(z.x - p.x) < 250 and abs(z.y - p.y) < 200]
        for i in range(len(act)):
            for j in range(i + 1, len(act)):
                a, b = act[i], act[j]
                dx, dy = b.x - a.x, b.y - a.y
                d = hypot(dx, dy)
                m = (a.r + b.r) * .8
                if 0 < d < m:
                    push = (m - d) * .5
                    self.move(a, -dx / d * push, -dy / d * push, True)
                    self.move(b, dx / d * push, dy / d * push, True)
        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn_t = 10 if self.light > .4 else 5
            near = sum(1 for z in self.zs if hypot(z.x - p.x, z.y - p.y) < 520)
            if near < 35:
                pos = self.rand_walk(260, (p.x, p.y))
                if pos:
                    self.zs.append(Zombie(self.pick(SPAWN_DAY if self.light > .4 else SPAWN_NIGHT), *pos))
        # proyectiles / fx / partículas
        for q in list(self.prj):
            q['life'] -= dt
            q['x'] += q['vx'] * dt
            q['y'] += q['vy'] * dt
            if q['t'] == 'acid':
                if hypot(q['x'] - p.x, q['y'] - p.y) < p.r + 3:
                    self.hurt_p(5, 1., 8, 0)
                    self.prj.remove(q)
                    continue
            if q['life'] <= 0 or self.solid_px(q['x'], q['y']):
                self.prj.remove(q)
                if q['t'] != 'acid':
                    self.detonate(q)
        for f in list(self.fx):
            f['life'] -= dt
            if f['t'] == 'fire':
                for z in list(self.zs):
                    if hypot(z.x - f['x'], z.y - f['y']) < f['r'] + z.r:
                        self.hurt_z(z, 14 * dt)
                if hypot(p.x - f['x'], p.y - f['y']) < f['r']:
                    p.hp -= 7 * dt
                    p.flash = .1
            elif f['t'] == 'gas' and hypot(p.x - f['x'], p.y - f['y']) < f['r']:
                p.hp -= 3 * dt
                if p.immune <= 0:
                    p.inf += 2 * dt
            if f['life'] <= 0:
                self.fx.remove(f)
        for q in self.parts:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[4] -= dt
        self.parts = [q for q in self.parts if q[4] > 0]
        for gi in list(self.gi):
            gi['cd'] = max(0, gi['cd'] - dt)
            if gi['cd'] <= 0 and hypot(gi['x'] - p.x, gi['y'] - p.y) < 12:
                s = gi['s']
                it = ITEMS[s['id']]
                if it['k'] in ('melee', 'gun'):
                    if len(p.inv) < 24:
                        p.inv.append(s)
                        if p.eq is None:
                            p.eq = s
                        self.gi.remove(gi)
                        self.msg("+ " + it['n'], P.bone)
                    else:
                        gi['cd'] = 2
                else:
                    left = self.give(s['id'], s['qty'])
                    if left < s['qty']:
                        self.msg("+%d %s" % (s['qty'] - left, it['n']), P.bone)
                    if left:
                        s['qty'] = left
                        gi['cd'] = 2
                        self.msg("Inventario lleno", P.red)
                    else:
                        self.gi.remove(gi)
        for m in self.msgs:
            m[1] -= dt
        self.msgs = [m for m in self.msgs if m[1] > 0]
        self.shake = max(0, self.shake - 20 * dt)
        self.explore()
        if p.hp <= 0:
            self.die("Los muertos te alcanzaron." if not p.bleed else "Te desangraste.")
        elif p.inf >= 100:
            self.die("La infección te consumió.")

    def up_z(self, z, dt):
        p = self.p
        d = hypot(p.x - z.x, p.y - z.y)
        data = ZT[z.kind]
        z.cd = max(0, z.cd - dt)
        z.flash = max(0, z.flash - dt)
        if z.kb[0] or z.kb[1]:
            self.move(z, z.kb[0] * dt, z.kb[1] * dt, True)
            k = max(0, 1 - 8 * dt)
            z.kb = (z.kb[0] * k, z.kb[1] * k)
            if abs(z.kb[0]) + abs(z.kb[1]) < 2:
                z.kb = (0., 0.)
        sight = data['sight'] * self.vis
        if d < sight:
            z.chase = True
        elif z.chase and d > sight * 2:
            z.chase = False
        spd = data['sp']
        tx = ty = None
        if z.chase:
            tx, ty = p.x, p.y
        elif z.alert > 0:
            z.alert -= dt
            tx, ty, spd = z.tx, z.ty, spd * .8
            if hypot(tx - z.x, ty - z.y) < 8:
                z.alert = 0
        else:
            z.wander -= dt
            if z.wander <= 0:
                z.wander = random.uniform(1.5, 4)
                z.dir = random.random() * 2 * pi if random.random() < .6 else None
            if z.dir is not None:
                tx, ty, spd = z.x + cos(z.dir) * 20, z.y + sin(z.dir) * 20, spd * .3
        if z.kind in ('spitter', 'boss') and z.chase:
            z.spit -= dt
            if d < 150 and z.spit <= 0:
                z.spit = 2.5 if z.kind == 'spitter' else 3.
                a0 = atan2(p.y - z.y, p.x - z.x)
                for da in ((0,) if z.kind == 'spitter' else (-.3, 0, .3)):
                    self.prj.append(dict(t='acid', x=z.x, y=z.y, vx=cos(a0 + da) * 95, vy=sin(a0 + da) * 95, life=2.2))
            if z.kind == 'spitter' and d < 90:
                spd = 0 if d > 60 else -spd
        if z.kind == 'boss' and z.chase:
            z.summon -= dt
            if z.summon <= 0:
                z.summon = 14.
                for i in range(2):
                    self.zs.append(Zombie('walker', z.x + random.randint(-20, 20), z.y + random.randint(-20, 20)))
                self.msg("Paciente Cero invoca a los infectados...", P.yellow)
        if tx is not None and spd != 0:
            a = atan2(ty - z.y, tx - z.x)
            if z.slide > 0:
                z.slide -= dt
                a += z.side * 1.2
            z.ang = a
            step = abs(spd) * dt
            moved = self.move(z, cos(a) * step * (1 if spd > 0 else -1), sin(a) * step * (1 if spd > 0 else -1), True)
            if moved < step * .3:
                z.stuck += dt
                if z.stuck > .4:
                    z.slide, z.side, z.stuck = 1., random.choice((-1, 1)), 0
            else:
                z.stuck = max(0, z.stuck - dt)
        elif tx is not None:
            z.ang = atan2(ty - z.y, tx - z.x)
        if d < z.r + p.r + 4 and z.cd <= 0:
            z.cd = .7 if z.kind == 'runner' else 1.0
            self.hurt_p(data['dmg'], data['infc'], data['inf'], .5 if z.kind in ('brute', 'boss') else .15)

    # ---------------------------------------------------------------- dibujo del juego
    def spr(self, img, x, y):
        self.screen.blit(img, (int(x - self.cx - img.get_width() / 2), int(y - self.cy - img.get_height() / 2)))

    def draw_play(self):
        s, p, w = self.screen, self.p, self.world
        sh = (random.randint(-1, 1) * int(self.shake > 1), random.randint(-1, 1) * int(self.shake > 1))
        self.cx = int(clamp(p.x - W / 2, 0, MW * TS - W))
        self.cy = int(clamp(p.y - H / 2, 0, MH * TS - H))
        cx, cy = self.cx, self.cy
        s.blit(w.surf, (0, 0), (cx, cy, W, H))
        view = pygame.Rect(cx - 30, cy - 30, W + 60, H + 60)
        for i, c in enumerate(w.crates):
            if view.collidepoint(c['x'], c['y']):
                x, y = int(c['x'] - cx), int(c['y'] - cy)
                op = i in self.opened
                pygame.draw.rect(s, P.ink, (x - 6, y - 5, 12, 10))
                pygame.draw.rect(s, P.deep if op else P.leather, (x - 5, y - 4, 10, 8))
                pygame.draw.rect(s, P.asphalt if op else P.bone, (x - 5, y - 4, 10, 2))
                if not op and hypot(p.x - c['x'], p.y - c['y']) < 22:
                    self.tx("E", x, y - 16, P.yellow, center=True)
        for g in self.gi:
            if view.collidepoint(g['x'], g['y']):
                im = pygame.transform.scale(icon(g['s']['id']), (14, 14))
                s.blit(im, (int(g['x'] - cx - 7), int(g['y'] - cy - 7)))
        vx, vy = w.vasq
        self.spr(self.shadow, vx, vy + 6)
        self.spr(rot('v', self.spr_v, pi / 2), vx, vy)
        if hypot(p.x - vx, p.y - vy) < 46:
            self.tx("E: Hablar con Vasquez", int(vx - cx), int(vy - cy) - 22, P.yellow, self.fs, center=True)
        for q in self.fx:
            if q['t'] == 'gas':
                for i in range(6):
                    a = i * 1.05 + q['life']
                    pygame.draw.circle(s, P.tox, (int(q['x'] - cx + cos(a) * q['r'] * .5), int(q['y'] - cy + sin(a) * q['r'] * .5)), 9, 1)
            elif q['t'] == 'fire':
                for i in range(14):
                    a, r = random.random() * 2 * pi, random.random() * q['r']
                    pygame.draw.rect(s, random.choice((P.orange, P.yellow, P.red)), (int(q['x'] - cx + cos(a) * r), int(q['y'] - cy + sin(a) * r), 2, 3))
        for z in sorted(self.zs, key=lambda z: z.y):
            if view.collidepoint(z.x, z.y):
                self.spr(self.shadow, z.x, z.y + z.r)
                img = rot(z.kind, self.spr_z[z.kind], z.ang)
                if z.flash > 0:
                    img = img.copy()
                    img.fill((120, 120, 120), special_flags=pygame.BLEND_RGB_ADD)
                self.spr(img, z.x, z.y)
                if z.kind in ('brute', 'boss') or z.hp < z.max:
                    ww = z.r * 2 + 4
                    pygame.draw.rect(s, P.ink, (int(z.x - cx - ww / 2) - 1, int(z.y - cy - z.r - 9), ww + 2, 4))
                    pygame.draw.rect(s, P.red, (int(z.x - cx - ww / 2), int(z.y - cy - z.r - 8), int(ww * z.hp / z.max), 2))
        # jugador
        self.spr(self.shadow, p.x, p.y + 6)
        if not (p.iframes > 0 and p.roll <= 0 and int(p.iframes * 30) % 2):
            ang = p.ang
            if p.roll > 0:
                img = pygame.transform.rotate(self.spr_p, -math.degrees(ang) + p.roll * 1200)
                img = pygame.transform.scale(img, (img.get_width() * 3 // 4, img.get_height() * 3 // 4))
            else:
                img = rot('p', self.spr_p, ang)
            self.spr(img, p.x, p.y + (1 if p.moving and int(self.t * 10) % 2 else 0))
            if p.roll <= 0:
                self.draw_weapon()
        for q in self.prj:
            col = P.tox if q['t'] == 'acid' else P.orange
            pygame.draw.circle(s, col, (int(q['x'] - cx), int(q['y'] - cy)), 3 if q['t'] != 'acid' else 2)
        for f in self.fx:
            if f['t'] == 'tracer':
                pygame.draw.line(s, P.yellow, (f['x1'] - cx, f['y1'] - cy), (f['x2'] - cx, f['y2'] - cy), 1)
            elif f['t'] == 'ring':
                k = 1 - f['life'] / f['max']
                pygame.draw.circle(s, P.yellow if k < .5 else P.orange, (int(f['x'] - cx), int(f['y'] - cy)), int(f['r'] * (.4 + k)), 3 if k < .5 else 1)
        for q in self.parts:
            pygame.draw.rect(s, q[5], (int(q[0] - cx), int(q[1] - cy), 2, 2))
        # clima y luz
        self.draw_weather()
        self.draw_light()
        if self.lightning > 0:
            s.fill((90, 90, 100), special_flags=pygame.BLEND_RGB_ADD)
        if p.flash > 0:
            pygame.draw.rect(s, P.red, (0, 0, W, H), 3)
        if p.inf > 50:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((94, 140, 58, int(20 + 25 * sin(self.t * 3) ** 2 * (p.inf - 50) / 50)))
            s.blit(ov, (0, 0))
        self.draw_hud()

    def draw_weapon(self):
        p, s = self.p, self.screen
        x, y = p.x - self.cx, p.y - self.cy
        it = ITEMS[p.eq['id']] if p.eq else None
        a = p.ang
        if it and it['k'] == 'gun':
            ln = 14 if it['ic'] == 'pistol' else 20
            pygame.draw.line(s, P.ink, (x + cos(a) * 7, y + sin(a) * 7), (x + cos(a) * (7 + ln), y + sin(a) * (7 + ln)), 3)
            pygame.draw.line(s, it['cols'][0], (x + cos(a) * 7, y + sin(a) * 7), (x + cos(a) * (7 + ln), y + sin(a) * (7 + ln)), 1)
            if p.mflash > 0:
                pygame.draw.circle(s, P.yellow, (int(x + cos(a) * (9 + ln)), int(y + sin(a) * (9 + ln))), 3)
        else:
            reach = it['reach'] if it else 12
            if p.swing > 0:
                k = 1 - p.swing / .2
                aa = a - 1.0 + 2.0 * k
                pygame.draw.arc(s, P.white, (x - reach, y - reach, reach * 2, reach * 2), -(a + 1.0), -(a - 1.0), 1)
            else:
                aa = a + .9
            col = it['cols'][0] if it else P.skin
            pygame.draw.line(s, P.ink, (x + cos(aa) * 5, y + sin(aa) * 5), (x + cos(aa) * (reach - 2), y + sin(aa) * (reach - 2)), 3)
            pygame.draw.line(s, col, (x + cos(aa) * 5, y + sin(aa) * 5), (x + cos(aa) * (reach - 2), y + sin(aa) * (reach - 2)), 1)

    def draw_weather(self):
        s = self.screen
        if self.wx in ('rain', 'storm') and not self.indoor:
            n = 80 if self.wx == 'rain' else 130
            col = P.sky if self.wx == 'rain' else P.water
            dt = 1 / 60
            for d in self.rain[:n]:
                d[1] += d[2] * dt * 2
                d[0] -= d[2] * dt * .5
                if d[1] > H:
                    d[0], d[1] = random.random() * W + 40, -6
                pygame.draw.line(s, col, (d[0], d[1]), (d[0] - 2, d[1] + 5))
        elif self.wx == 'fog':
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((150, 156, 166, 60 if self.indoor else 95))
            for i in range(5):
                x = (self.t * 8 + i * 110) % (W + 160) - 160
                pygame.draw.rect(ov, (190, 195, 205, 45), (int(x), 20 + i * 50, 160, 22))
            s.blit(ov, (0, 0))

    def draw_light(self):
        amb = self.ambient()
        lm = self.lm
        lm.fill(amb)
        p = self.p
        dark = self.light < .6
        lights = []
        for lx, ly, r, flick in self.world.lights:
            if abs(lx - p.x) < W and abs(ly - p.y) < H and (dark or self.indoor or lx == self.world.vasq[0] + 10):
                if flick and int(self.t * 6 + lx) % 5 == 0:
                    continue
                lights.append((lx - self.cx, ly - self.cy, r))
        if dark:
            lights.append((p.x - self.cx + cos(p.ang) * 16, p.y - self.cy + sin(p.ang) * 16, 58))
        if p.mflash > 0:
            lights.append((p.x - self.cx, p.y - self.cy, 48))
        for f in self.fx:
            if f['t'] == 'fire':
                lights.append((f['x'] - self.cx, f['y'] - self.cy, 60))
        for lx, ly, r in lights:
            r = int(r)
            t = pygame.Surface((2 * r, 2 * r))
            for i, f in enumerate((1.0, .7, .4)):
                col = tuple(int((255 - amb[j]) * (i + 1) / 3) for j in range(3))
                pygame.draw.circle(t, col, (r, r), int(r * f))
            lm.blit(t, (int(lx - r), int(ly - r)), special_flags=pygame.BLEND_RGB_ADD)
        self.screen.blit(lm, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def draw_hud(self):
        s, p = self.screen, self.p
        rows = (("VIDA", p.hp, P.red), ("ENERG", p.stam, P.yellow), ("SED", p.thirst, P.water), ("HAMBRE", p.hunger, P.orange), ("INFEC", p.inf, P.tox))
        for i, (n, v, c) in enumerate(rows):
            self.tx(n, 4, 3 + i * 10, P.bone, self.fs)
            self.bar(42, 4 + i * 10, 70, 6, v, 100, c)
        chips = []
        if p.bleed:
            chips.append(("SANGRADO", P.red))
        if p.inf > 0:
            chips.append(("INFECTADO", P.tox))
        if p.wet > .5:
            chips.append(("MOJADO", P.sky))
        if p.thirst < 20:
            chips.append(("SED", P.water))
        if p.hunger < 20:
            chips.append(("HAMBRE", P.orange))
        if p.immune > 0:
            chips.append(("INMUNE", P.sky))
        if p.adren > 0:
            chips.append(("ADRENALINA", P.red))
        for i, (n, c) in enumerate(chips):
            self.tx(n, 4, 56 + i * 9, c, self.fs)
        hh = int(self.time % DAYLEN / DAYLEN * 24)
        mm = int(self.time % DAYLEN / DAYLEN * 24 * 60) % 60
        wx = {'sunny': "SOL", 'rain': "LLUVIA", 'storm': "TORMENTA", 'fog': "NIEBLA"}[self.wx]
        self.tx("DÍA %d  %02d:%02d  %s" % (int(self.time // DAYLEN) + 1, hh, mm, wx), W - 4, 3, P.bone, self.fs, right=True)
        obj = "Vuelve al refugio y habla con Vasquez" if self.count('cx01') else "Encuentra el antídoto CX-01 (hospital, al este)"
        self.tx(obj, W - 4, 13, P.yellow, self.fs, right=True)
        y = H - 12
        for m, ttl, col in reversed(self.msgs):
            self.tx(m, W // 2, y - 28, col, self.f, center=True)
            y -= 11
        # arma
        s_ = p.eq
        pygame.draw.rect(s, P.ink, (3, H - 31, 94, 28))
        pygame.draw.rect(s, P.deep, (4, H - 30, 92, 26))
        if s_:
            it = ITEMS[s_['id']]
            s.blit(icon(s_['id']), (6, H - 28))
            self.tx(it['n'], 28, H - 29, P.bone, self.fs)
            if it['k'] == 'gun':
                self.tx("%d / %d" % (s_['mag'], self.count(it['ammo'])), 28, H - 17, P.yellow if s_['mag'] else P.red, self.f)
                if p.reload > 0:
                    self.bar(28, H - 7, 60, 3, 1 - p.reload / 1.1, 1, P.yellow)
            else:
                self.bar(28, H - 14, 60, 4, s_['dur'], it['dur'], P.bone)
        else:
            self.tx("Puños", 28, H - 20, P.bone, self.f)
        self.draw_minimap()
        mx, my = pygame.mouse.get_pos()
        if self.state == 'play':
            c = P.bone
            for dx, dy in ((-5, 0), (3, 0), (0, -5), (0, 3)):
                pygame.draw.rect(s, P.ink, (mx + dx - 1, my + dy - 1, 4 if dx else 2, 2 if dx else 4))
                pygame.draw.rect(s, c, (mx + dx, my + dy, 3 if dx else 1, 1 if dx else 3))

    def draw_minimap(self):
        R = 30
        cx, cy = W - R - 6, H - R - 6
        p = self.p
        m = pygame.Surface((2 * R, 2 * R))
        m.fill(P.ink)
        mx, my = p.x / TS * 2, p.y / TS * 2
        m.blit(self.mapimg, (R - mx, R - my))
        for poi in self.world.pois:
            if poi['kind'] == 'house':
                continue
            px, py = (poi['x'] + poi['w'] / 2) * 2, (poi['y'] + poi['h'] / 2) * 2
            if self.exp[int(poi['y'] + poi['h'] / 2)][int(poi['x'] + poi['w'] / 2)]:
                col = {'safehouse': P.tox, 'hospital': P.red, 'pharmacy': P.white, 'gas': P.yellow, 'military': P.orange}[poi['kind']]
                pygame.draw.rect(m, P.ink, (int(R + px - mx) - 3, int(R + py - my) - 3, 7, 7))
                pygame.draw.rect(m, col, (int(R + px - mx) - 2, int(R + py - my) - 2, 5, 5))
        for z in self.zs:
            zx, zy = R + z.x / TS * 2 - mx, R + z.y / TS * 2 - my
            if hypot(zx - R, zy - R) < R - 2 and hypot(z.x - p.x, z.y - p.y) < 220:
                pygame.draw.rect(m, P.red, (int(zx), int(zy), 2, 2))
        pygame.draw.rect(m, P.orange, (R - 1, R - 1, 3, 3))
        m.blit(self.mmask, (0, 0))
        m.set_colorkey((255, 0, 255))
        pygame.draw.circle(self.screen, P.ink, (cx, cy), R + 2)
        self.screen.blit(m, (cx - R, cy - R))
        pygame.draw.circle(self.screen, P.bone, (cx, cy), R + 1, 1)

    def dr_play(self):
        self.draw_play()

    # ---------------------------------------------------------------- eventos juego
    def ev_play(self, e):
        p = self.p
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                self.state, self.psel = 'pause', 0
            elif k == pygame.K_i:
                self.state = 'inv'
            elif k == pygame.K_c:
                self.state = 'craft'
            elif k == pygame.K_m:
                self.state = 'map'
            elif k == pygame.K_e:
                self.interact()
            elif k == pygame.K_r:
                self.reload()
            elif k == pygame.K_g:
                self.throw()
            elif k == pygame.K_q:
                self.next_weapon()
            elif k == pygame.K_SPACE and p.roll <= 0 and p.stam >= 22:
                mx, my, _r, _f = self.get_input()
                n = hypot(mx, my)
                dx, dy = (mx / n, my / n) if n else (cos(p.ang), sin(p.ang))
                p.rvx, p.rvy = dx * 170, dy * 170
                p.roll = .3
                p.iframes = .35
                p.stam -= 22
        elif e.type == pygame.MOUSEWHEEL and e.y:
            self.next_weapon()

    # ---------------------------------------------------------------- inventario / crafteo / mapa
    def dr_inv(self):
        self.draw_play()
        self.dim()
        s, p = self.screen, self.p
        self.panel((8, 8, W - 16, H - 16), "INVENTARIO")
        self.isel = clamp(self.isel, 0, 23)
        for i in range(24):
            r, c = divmod(i, 6)
            x, y = 16 + c * 29, 34 + r * 29
            pygame.draw.rect(s, P.ink, (x - 1, y - 1, 29, 29))
            pygame.draw.rect(s, P.asphalt, (x, y, 27, 27))
            pygame.draw.rect(s, P.orange if i == self.isel else P.smoke, (x, y, 27, 27), 1)
            if i < len(p.inv):
                sl = p.inv[i]
                s.blit(icon(sl['id']), (x + 3, y + 3))
                if sl['qty'] > 1:
                    self.tx(str(sl['qty']), x + 25, y + 16, P.white, self.fs, right=True)
                if sl is p.eq:
                    self.tx("E", x + 3, y + 1, P.yellow, self.fs)
        self.tx("Chatarra: %d" % self.count('scrap'), 16, 154, P.bone, self.f)
        self.tx("Enter: usar/equipar    X: tirar    Esc / I: cerrar", 16, 198, P.smoke, self.fs)
        self.panel((200, 30, 262, 160))
        if self.isel < len(p.inv):
            sl = p.inv[self.isel]
            it = ITEMS[sl['id']]
            s.blit(pygame.transform.scale(icon(sl['id']), (40, 40)), (208, 38))
            self.tx(it['n'], 256, 40, P.white, self.fb)
            rn, rc = RARE[it['r']]
            self.tx(rn, 256, 58, rc, self.fs)
            for i, ln in enumerate(wrap(self.f, it['d'], 245)):
                self.tx(ln, 208, 86 + i * 11, P.bone, self.f)
            st = []
            if it['k'] == 'melee':
                st = ["Daño %d   Alcance %d" % (it['dmg'], it['reach']), "Durabilidad %d / %d" % (sl['dur'], it['dur'])]
            elif it['k'] == 'gun':
                st = ["Daño %d%s   Cargador %d/%d" % (it['dmg'], "x%d" % it['pel'] if it['pel'] > 1 else "", sl['mag'], it['mag']), "Munición: " + ITEMS[it['ammo']]['n']]
            for i, ln in enumerate(st):
                self.tx(ln, 208, 118 + i * 11, P.yellow, self.f)
            lab = "EQUIPAR" if it['k'] in ('melee', 'gun') else "USAR"
            self.button((208, 164, 70, 18), "DESEQUIPAR" if sl is p.eq else lab, True)
            self.button((284, 164, 60, 18), "TIRAR", False)
        for i, (n, v, c) in enumerate((("VIDA", p.hp, P.red), ("ENERG", p.stam, P.yellow), ("SED", p.thirst, P.water), ("HAMBRE", p.hunger, P.orange), ("INFEC", p.inf, P.tox))):
            x = 16 + i * 90
            self.tx(n, x, H - 40, P.bone, self.fs)
            self.bar(x, H - 28, 80, 7, v, 100, c)

    def ev_inv(self, e):
        p = self.p
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k in (pygame.K_ESCAPE, pygame.K_i):
                self.state = 'play'
            elif k in (pygame.K_RIGHT, pygame.K_d):
                self.isel = min(23, self.isel + 1)
            elif k in (pygame.K_LEFT, pygame.K_a):
                self.isel = max(0, self.isel - 1)
            elif k in (pygame.K_DOWN, pygame.K_s):
                self.isel = min(23, self.isel + 6)
            elif k in (pygame.K_UP, pygame.K_w):
                self.isel = max(0, self.isel - 6)
            elif k in (pygame.K_RETURN, pygame.K_e) and self.isel < len(p.inv):
                self.use_slot(p.inv[self.isel])
            elif k == pygame.K_x and self.isel < len(p.inv):
                self.drop_slot(p.inv[self.isel])
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            mx, my = e.pos
            for i in range(24):
                r, c = divmod(i, 6)
                if pygame.Rect(16 + c * 29, 34 + r * 29, 27, 27).collidepoint(mx, my):
                    self.isel = i
            if self.isel < len(p.inv):
                if pygame.Rect(208, 164, 70, 18).collidepoint(mx, my):
                    self.use_slot(p.inv[self.isel])
                elif pygame.Rect(284, 164, 60, 18).collidepoint(mx, my):
                    self.drop_slot(p.inv[self.isel])

    def craft(self):
        rc = RECIPES[self.csel]
        if all(self.count(i) >= n for i, n in rc['needs'].items()):
            for i, n in rc['needs'].items():
                self.take(i, n)
            left = self.give(rc['r'], rc['q'])
            self.msg("Crafteado: %s x%d" % (ITEMS[rc['r']]['n'], rc['q']), P.yellow)
            if left:
                self.gi.append(dict(x=self.p.x, y=self.p.y, s=mkslot(rc['r'], left), cd=1.5))
        else:
            self.msg("Faltan ingredientes", P.red)

    def dr_craft(self):
        self.draw_play()
        self.dim()
        s = self.screen
        self.panel((8, 8, W - 16, H - 16), "CRAFTEO")
        for i, rc in enumerate(RECIPES):
            y = 34 + i * 26
            ok = all(self.count(k) >= n for k, n in rc['needs'].items())
            pygame.draw.rect(s, P.ink, (15, y - 1, 152, 25))
            pygame.draw.rect(s, P.asphalt, (16, y, 150, 23))
            pygame.draw.rect(s, P.orange if i == self.csel else P.smoke, (16, y, 150, 23), 1)
            s.blit(icon(rc['r']), (20, y + 2))
            self.tx(ITEMS[rc['r']]['n'], 46, y + 6, P.white if ok else P.smoke)
        rc = RECIPES[self.csel]
        it = ITEMS[rc['r']]
        self.panel((176, 30, 288, 190))
        s.blit(pygame.transform.scale(icon(rc['r']), (60, 60)), (190, 42))
        self.tx("%s x%d" % (it['n'], rc['q']), 262, 48, P.white, self.fb)
        self.tx(it['d'], 262, 68, P.bone, self.fs)
        self.tx("INGREDIENTES", 190, 116, P.bone, self.f)
        for i, (k, n) in enumerate(rc['needs'].items()):
            have = self.count(k)
            ok = have >= n
            s.blit(pygame.transform.scale(icon(k), (16, 16)), (190, 132 + i * 18))
            self.tx("%s   %d / %d   %s" % (ITEMS[k]['n'], have, n, "OK" if ok else "FALTA"), 212, 135 + i * 18, P.tox if ok else P.red)
        self.button((190, 196, 130, 18), "CRAFTEAR (Enter)", True)
        self.tx("Arriba/Abajo: elegir   Esc/C: cerrar", 16, H - 24, P.smoke, self.fs)

    def ev_craft(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE, pygame.K_c):
                self.state = 'play'
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.csel = (self.csel + 1) % len(RECIPES)
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.csel = (self.csel - 1) % len(RECIPES)
            elif e.key in (pygame.K_RETURN, pygame.K_e):
                self.craft()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(len(RECIPES)):
                if pygame.Rect(16, 34 + i * 26, 150, 23).collidepoint(e.pos):
                    self.csel = i
            if pygame.Rect(190, 196, 130, 18).collidepoint(e.pos):
                self.craft()

    def dr_map(self):
        s = self.screen
        s.fill(P.ink)
        self.panel((60, 2, W - 120, H - 4), "MAPA")
        img = pygame.transform.scale(self.mapimg, (MW * 3, MH * 3))
        ox, oy = (W - MW * 3) // 2, 26
        s.blit(img, (ox, oy))
        names = {'safehouse': ("Refugio", P.tox), 'hospital': ("Hospital", P.red), 'pharmacy': ("Farmacia", P.white), 'gas': ("Gasolinera", P.yellow), 'military': ("Militar", P.orange)}
        for poi in self.world.pois:
            if poi['kind'] in names and self.exp[poi['y'] + poi['h'] // 2][poi['x'] + poi['w'] // 2]:
                n, c = names[poi['kind']]
                x, y = ox + (poi['x'] + poi['w'] / 2) * 3, oy + (poi['y'] + poi['h'] / 2) * 3
                pygame.draw.rect(s, P.ink, (x - 3, y - 3, 7, 7))
                pygame.draw.rect(s, c, (x - 2, y - 2, 5, 5))
                self.tx(n, x, y + 5, c, self.fs, center=True)
        px, py = ox + self.p.x / TS * 3, oy + self.p.y / TS * 3
        pygame.draw.circle(s, P.ink, (int(px), int(py)), 4)
        pygame.draw.circle(s, P.orange, (int(px), int(py)), 3)
        self.tx("Esc / M: cerrar", W // 2, H - 14, P.smoke, self.fs, center=True)

    def ev_map(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_m):
            self.state = 'play'

    # ---------------------------------------------------------------- Vasquez / tienda
    def dlg_choices(self):
        c = ["Ver mercancía", "Preguntar por el antídoto"]
        if self.count('cx01'):
            c.append("Entregar el CX-01")
        c.append("Adiós")
        return c

    def portrait(self, who, x, y):
        s = pygame.Surface((32, 32), pygame.SRCALPHA)
        if who == 'v':
            pygame.draw.rect(s, P.olive, (3, 22, 26, 10))
            pygame.draw.line(s, P.leather, (6, 22), (24, 32), 2)
            pygame.draw.circle(s, P.skin2, (16, 14), 9)
            pygame.draw.rect(s, P.smoke, (8, 16, 17, 7))
            pygame.draw.rect(s, P.smoke, (8, 6, 17, 3))
            s.set_at((12, 12), P.ink)
            pygame.draw.rect(s, P.white, (19, 11, 3, 3))
            s.set_at((20, 22), P.orange)
            s.set_at((21, 22), P.orange)
        else:
            pygame.draw.rect(s, P.orange, (3, 22, 26, 10))
            pygame.draw.circle(s, P.skin, (16, 14), 9)
            pygame.draw.rect(s, P.leather, (7, 4, 19, 6))
            s.set_at((12, 13), P.ink)
            s.set_at((20, 13), P.ink)
            pygame.draw.line(s, P.dried, (11, 16), (13, 19))
        self.screen.blit(pygame.transform.scale(outline(s), (96, 96)), (x, y))

    def dr_dialog(self):
        self.draw_play()
        self.dim()
        s = self.screen
        self.panel((12, 20, 100, 100))
        self.portrait('c', 14, 22)
        self.panel((W - 112, 20, 100, 100))
        self.portrait('v', W - 110, 22)
        self.panel((12, 130, W - 24, 128))
        pygame.draw.rect(s, P.olive, (20, 124, 62, 14))
        self.tx("VASQUEZ", 51, 126, P.white, self.f, center=True)
        for i, ln in enumerate(wrap(self.f, self.dtext, W - 60)):
            self.tx(ln, 24, 146 + i * 12, P.white)
        ch = self.dlg_choices()
        for i, c in enumerate(ch):
            self.button((W - 190, 168 + i * 20, 170, 17), c, i == self.dsel)

    def dlg_pick(self, i):
        c = self.dlg_choices()[i]
        if c == "Ver mercancía":
            self.state, self.shop_side, self.ssel = 'shop', 0, [0, 0]
        elif c.startswith("Preguntar"):
            self.dtext = "El CX-01 existe, chaval. Lo lleva Paciente Cero, en el hospital, al este. Tráemelo y te saco de aquí. Vivo, si tienes suerte."
        elif c.startswith("Entregar"):
            self.state = 'win'
        else:
            self.state = 'play'

    def ev_dialog(self, e):
        n = len(self.dlg_choices())
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.state = 'play'
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.dsel = (self.dsel + 1) % n
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.dsel = (self.dsel - 1) % n
            elif e.key in (pygame.K_RETURN, pygame.K_e, pygame.K_SPACE):
                self.dlg_pick(self.dsel)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(n):
                if pygame.Rect(W - 190, 168 + i * 20, 170, 17).collidepoint(e.pos):
                    self.dlg_pick(i)

    def sell_list(self):
        return [s for s in self.p.inv if s['id'] not in ('scrap', 'cx01')]

    def dr_shop(self):
        self.draw_play()
        self.dim()
        s = self.screen
        self.panel((8, 8, W - 16, H - 16), "TRUEQUE CON VASQUEZ")
        self.tx("CHATARRA: %d" % self.count('scrap'), W // 2, 28, P.yellow, self.fb, center=True)
        sl = self.sell_list()
        cols = ((16, "TU MOCHILA (vender)", [(ITEMS[x['id']], x['qty'], max(1, ITEMS[x['id']]['val'] // 2)) for x in sl]),
                (246, "STOCK (comprar)", [(ITEMS[i], q, pr) for i, q, pr in STOCK]))
        for ci, (x, title, rows) in enumerate(cols):
            self.panel((x, 46, 218, 184))
            self.tx(title, x + 109, 50, P.bone, self.f, center=True)
            sel = clamp(self.ssel[ci], 0, max(0, len(rows) - 1))
            self.ssel[ci] = sel
            top = max(0, min(sel - 6, len(rows) - 13))
            for j, (it, q, pr) in enumerate(rows[top:top + 13]):
                y = 64 + j * 12
                on = (top + j == sel)
                if on:
                    pygame.draw.rect(s, P.asphalt, (x + 4, y - 1, 210, 12))
                    pygame.draw.rect(s, P.orange if self.shop_side == ci else P.smoke, (x + 4, y - 1, 210, 12), 1)
                s.blit(pygame.transform.scale(icon(it['id']), (10, 10)), (x + 6, y))
                self.tx("%s%s" % (it['n'], " x%d" % q if q > 1 else ""), x + 20, y, P.white, self.fs)
                self.tx("%d" % pr, x + 208, y, P.yellow, self.fs, right=True)
            if not rows:
                self.tx("(vacío)", x + 109, 100, P.smoke, center=True)
        self.tx("Izq/Der: cambiar lista   Enter: comprar/vender   Esc: salir", W // 2, H - 24, P.smoke, self.fs, center=True)

    def ev_shop(self, e):
        if e.type != pygame.KEYDOWN:
            return
        k = e.key
        sl = self.sell_list()
        n = len(sl) if self.shop_side == 0 else len(STOCK)
        if k == pygame.K_ESCAPE:
            self.state = 'dialog'
        elif k in (pygame.K_LEFT, pygame.K_a):
            self.shop_side = 0
        elif k in (pygame.K_RIGHT, pygame.K_d):
            self.shop_side = 1
        elif k in (pygame.K_DOWN, pygame.K_s) and n:
            self.ssel[self.shop_side] = (self.ssel[self.shop_side] + 1) % n
        elif k in (pygame.K_UP, pygame.K_w) and n:
            self.ssel[self.shop_side] = (self.ssel[self.shop_side] - 1) % n
        elif k in (pygame.K_RETURN, pygame.K_e) and n:
            i = clamp(self.ssel[self.shop_side], 0, n - 1)
            if self.shop_side == 1:
                id, q, pr = STOCK[i]
                if self.count('scrap') < pr:
                    self.msg("No tienes suficiente chatarra", P.red)
                elif self.give(id, q) == 0:
                    self.take('scrap', pr)
                    self.msg("Comprado: " + ITEMS[id]['n'], P.yellow)
                else:
                    self.msg("Inventario lleno", P.red)
            else:
                sl_ = sl[i]
                v = max(1, ITEMS[sl_['id']]['val'] // 2)
                if ITEMS[sl_['id']]['k'] in ('melee', 'gun'):
                    self.remove_slot(sl_)
                else:
                    sl_['qty'] -= 1
                    if sl_['qty'] <= 0:
                        self.remove_slot(sl_)
                self.give('scrap', v)
                self.msg("Vendido por %d chatarra" % v, P.yellow)

    # ---------------------------------------------------------------- pausa / guardado
    def dr_pause(self):
        self.draw_play()
        self.dim()
        s = self.screen
        self.panel((150, 30, 180, 210), "PAUSA")
        for i, n in enumerate(("REANUDAR", "INVENTARIO", "GUARDAR", "OPCIONES", "MENÚ PRINCIPAL")):
            self.button((165, 62 + i * 26, 150, 20), n, i == self.psel)
        self.tx("Objetivo: " + ("Vuelve a Vasquez" if self.count('cx01') else "Encuentra el CX-01"), 240, 198, P.yellow, self.fs, center=True)
        t = int(self.playtime)
        self.tx("v0.1   tiempo %02d:%02d:%02d   bajas %d" % (t // 3600, t // 60 % 60, t % 60, self.kills), 240, 216, P.smoke, self.fs, center=True)

    def pause_pick(self, i):
        if i == 0:
            self.state = 'play'
        elif i == 1:
            self.state = 'inv'
        elif i == 2:
            try:
                SAVE.write_text(json.dumps(self.save_data()))
                self.msg("Partida guardada", P.tox)
            except OSError:
                self.msg("No se pudo guardar", P.red)
            self.state = 'play'
        elif i == 3:
            self.prev = 'pause'
            self.state = 'options'
        else:
            self.state = 'menu'

    def ev_pause(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.state = 'play'
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.psel = (self.psel + 1) % 5
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.psel = (self.psel - 1) % 5
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.pause_pick(self.psel)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(5):
                if pygame.Rect(165, 62 + i * 26, 150, 20).collidepoint(e.pos):
                    self.pause_pick(i)

    # ---------------------------------------------------------------- menú / opciones / cinemáticas
    def bg_menu(self):
        s = self.screen
        bands = (P.deep, P.dried, P.dried, P.rust, P.orange, P.orange, P.yellow)
        for i, c in enumerate(bands):
            pygame.draw.rect(s, c, (0, i * 20, W, 20))
        rnd = random.Random(7)
        x = 0
        while x < W:
            bw, bh = rnd.randint(18, 40), rnd.randint(30, 95)
            pygame.draw.rect(s, P.ink, (x, 150 - bh, bw, bh))
            pygame.draw.rect(s, P.deep, (x, 150 - bh, bw, 2))
            for _ in range(bh // 14):
                wx, wy = x + rnd.randint(3, bw - 5), 150 - bh + rnd.randint(6, bh - 6)
                if rnd.random() < .4 and int(self.t * 2 + wx) % 7:
                    pygame.draw.rect(s, P.yellow, (wx, wy, 2, 3))
            x += bw + rnd.randint(0, 4)
        pygame.draw.rect(s, P.asphalt, (0, 150, W, H - 150))
        pygame.draw.rect(s, P.ink, (0, 150, W, 2))
        for i in range(0, W, 40):
            pygame.draw.rect(s, P.yellow, (i + int(self.t * 0) % 40, 214, 20, 2))
        for cx_, cy_, col in ((70, 176, P.rust), (360, 186, P.dried)):
            pygame.draw.rect(s, P.ink, (cx_ - 1, cy_ - 1, 44, 17))
            pygame.draw.rect(s, col, (cx_, cy_, 42, 15))
            pygame.draw.rect(s, P.deep, (cx_ + 10, cy_ - 6, 22, 8))
            pygame.draw.circle(s, P.ink, (cx_ + 8, cy_ + 15), 4)
            pygame.draw.circle(s, P.ink, (cx_ + 34, cy_ + 15), 4)
        for i, zx in enumerate((150, 210, 300, 420)):
            zx += sin(self.t * .6 + i) * 6
            pygame.draw.rect(s, P.ink, (int(zx), 168, 6, 16))
            pygame.draw.circle(s, P.ink, (int(zx) + 3, 165), 4)
            pygame.draw.line(s, P.ink, (zx + 6, 172), (zx + 13, 171), 2)
        lamp_on = int(self.t * 7) % 9 != 0
        pygame.draw.rect(s, P.ink, (255, 130, 3, 60))
        if lamp_on:
            ov = pygame.Surface((90, 90), pygame.SRCALPHA)
            pygame.draw.circle(ov, (217, 194, 75, 45), (45, 45), 45)
            pygame.draw.circle(ov, (217, 194, 75, 60), (45, 45), 22)
            s.blit(ov, (212, 90))
            pygame.draw.rect(s, P.yellow, (253, 128, 7, 3))
        fog = pygame.Surface((W, H), pygame.SRCALPHA)
        for i in range(6):
            x = (self.t * 6 * (1 + i % 3) + i * 90) % (W + 200) - 200
            pygame.draw.rect(fog, (180, 185, 195, 40), (int(x), 120 + i * 18, 200, 14))
        s.blit(fog, (0, 0))

    def dr_menu(self):
        self.bg_menu()
        s = self.screen
        self.tx("ÚLTIMO REFUGIO", W // 2 + 2, 22, P.ink, self.ft, center=True, shadow=False)
        self.tx("ÚLTIMO REFUGIO", W // 2, 20, P.bone, self.ft, center=True, shadow=False)
        for dx in (150, 205, 262, 318):
            pygame.draw.rect(s, P.red, (dx, 52, 2, 3 + int(abs(sin(self.t + dx)) * 6)))
        has = SAVE.exists()
        for i, n in enumerate(("NUEVA PARTIDA", "CONTINUAR", "OPCIONES", "SALIR")):
            r = (W // 2 - 80, 112 + i * 26, 160, 20)
            if i == 1 and not has:
                pygame.draw.rect(s, P.ink, (r[0] - 1, r[1] - 1, 162, 22))
                pygame.draw.rect(s, P.deep, r)
                self.tx(n, W // 2, r[1] + 4, P.smoke, center=True)
            else:
                self.button(r, n, i == self.sel)
        self.tx("v0.1 · F11 pantalla completa", 4, H - 12, P.bone, self.fs)

    def menu_pick(self, i):
        if i == 0:
            self.intro_i, self.intro_t = 0, 0.
            self.state = 'intro'
        elif i == 1 and SAVE.exists():
            try:
                self.start(json.loads(SAVE.read_text()))
            except (OSError, ValueError, KeyError):
                self.msg("Guardado dañado")
        elif i == 2:
            self.prev = 'menu'
            self.state = 'options'
        elif i == 3:
            pygame.quit()
            sys.exit()

    def ev_menu(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % 4
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % 4
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.menu_pick(self.sel)
        elif e.type == pygame.MOUSEMOTION:
            for i in range(4):
                if pygame.Rect(W // 2 - 80, 112 + i * 26, 160, 20).collidepoint(e.pos):
                    self.sel = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i in range(4):
                if pygame.Rect(W // 2 - 80, 112 + i * 26, 160, 20).collidepoint(e.pos):
                    self.menu_pick(i)

    def dr_options(self):
        if self.prev == 'pause':
            self.draw_play()
            self.dim()
        else:
            self.bg_menu()
            self.dim()
        self.panel((60, 20, W - 120, H - 40), "CONTROLES")
        lines = ("WASD / flechas ... moverse", "Shift ............. correr", "Espacio ............ rodar (esquiva)",
                 "Ratón ............. apuntar", "Clic izq. ......... atacar / disparar", "R .................. recargar",
                 "E .................. interactuar / abrir cajas", "G .................. lanzar molotov / bomba",
                 "Q / rueda ......... cambiar arma", "I / C / M ......... inventario / crafteo / mapa",
                 "Esc ............... pausa", "F11 ............... pantalla completa")
        for i, ln in enumerate(lines):
            self.tx(ln, 80, 46 + i * 15, P.bone)
        self.tx("Esc: volver", W // 2, H - 36, P.smoke, self.fs, center=True)

    def ev_options(self, e):
        if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            if e.type == pygame.MOUSEBUTTONDOWN or e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                self.state = self.prev

    INTRO = ("El brote se extendió en nueve días. La ciudad cayó antes de que nadie entendiera qué era.",
             "Ciro, 19 años, lleva semanas sobreviviendo con un machete y una mochila militar. Vasquez, un viejo comerciante, le habla de una cura: CX-01.",
             "Dicen que Paciente Cero la lleva en el hospital, al este de la ciudad. Es la única salida.")

    def dr_intro(self):
        s = self.screen
        s.fill(P.ink)
        txt = self.INTRO[self.intro_i]
        shown = txt[:int(self.intro_t * 40)]
        for i, ln in enumerate(wrap(self.f, shown, W - 80)):
            self.tx(ln, 40, 100 + i * 16, P.bone)
        self.tx("Clic / Enter para continuar", W // 2, H - 20, P.smoke, self.fs, center=True)

    def up_intro(self, dt):
        self.intro_t += dt

    def ev_intro(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.start()
        elif e.type == pygame.MOUSEBUTTONDOWN or (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE)):
            if self.intro_t * 40 < len(self.INTRO[self.intro_i]):
                self.intro_t = 99
            else:
                self.intro_i += 1
                self.intro_t = 0
                if self.intro_i >= len(self.INTRO):
                    self.start()

    def dr_over(self):
        s = self.screen
        self.draw_play()
        s.blit(self.dimsurf, (0, 0))
        self.tx("HAS MUERTO", W // 2, 90, P.red, self.ft, center=True)
        self.tx(self.over_why, W // 2, 135, P.bone, center=True)
        self.tx("Sobreviviste %d días · bajas: %d" % (int(self.time // DAYLEN) + 1, self.kills), W // 2, 155, P.smoke, center=True)
        self.tx("Enter: menú principal", W // 2, 190, P.white, center=True)

    def ev_over(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            self.state = 'menu'

    def dr_win(self):
        s = self.screen
        s.fill(P.ink)
        for i, c in enumerate((P.deep, P.dried, P.rust, P.orange, P.yellow)):
            pygame.draw.rect(s, c, (0, 60 + i * 16, W, 16))
        self.tx("ESCAPE", W // 2, 20, P.yellow, self.ft, center=True)
        for i, ln in enumerate(wrap(self.f, "Vasquez prueba el CX-01 en silencio. Al amanecer, un camión cruza las calles muertas con Ciro en la caja. La ciudad queda atrás. Quizá, pensó Ciro, aún quede un refugio.", W - 100)):
            self.tx(ln, 50, 160 + i * 14, P.bone)
        self.tx("Enter: menú principal", W // 2, H - 20, P.smoke, self.fs, center=True)

    def ev_win(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            try:
                SAVE.unlink()
            except OSError:
                pass
            self.state = 'menu'

    # ---------------------------------------------------------------- bucle
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000, 1 / 20)
            self.t += dt
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                getattr(self, 'ev_' + self.state)(e)
            up = getattr(self, 'up_' + self.state, None)
            if up:
                up(dt)
            getattr(self, 'dr_' + self.state)()
            if self.state != 'play':
                mx, my = pygame.mouse.get_pos()
                pygame.draw.polygon(self.screen, P.ink, ((mx - 1, my - 1), (mx + 8, my + 4), (mx + 4, my + 5), (mx + 3, my + 10)))
                pygame.draw.polygon(self.screen, P.white, ((mx, my), (mx + 6, my + 4), (mx + 3, my + 4), (mx + 2, my + 8)))
            pygame.display.flip()


def main():
    Game().run()


if __name__ == "__main__":
    main()

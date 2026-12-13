"""D&D-flavoured minigame combat: initiative, rounds, attack rolls vs AC, fleeing."""
from __future__ import annotations

import random
from dataclasses import dataclass

from .world import Creature

D20 = 20


@dataclass
class Fighter:
    name: str
    hp: int
    max_hp: int
    ac: int
    attack_bonus: int
    damage: tuple[int, int]  # (dice count, die size) e.g. (1, 8) -> 1d8
    initiative: int = 0
    is_player: bool = False
    ally_of_player: bool = False
    weapon: str = ""  # name of the weapon/item wielded, for narration


def roll(count: int, sides: int) -> int:
    return sum(random.randint(1, sides) for _ in range(count))


def make_player_fighter(hp: int, ac: int, weapon_bonus: int, weapon_damage: int,
                        weapon: str = "bare fists") -> Fighter:
    return Fighter("You", hp, hp, ac, 1 + weapon_bonus, (1, max(2, weapon_damage)),
                   is_player=True, weapon=weapon)


def make_creature_fighter(c: Creature) -> Fighter:
    return Fighter(c.name, c.hp, c.hp, c.ac, c.attack, (1, c.damage))


def make_ally_fighter(name: str) -> Fighter:
    return Fighter(name, hp=12, max_hp=12, ac=13, attack_bonus=3, damage=(1, 6), ally_of_player=True)


def roll_initiative(f: Fighter) -> int:
    f.initiative = roll(1, D20) + (2 if f.is_player else 0)  # player gets a small edge
    return f.initiative


def attack_roll(attacker: Fighter, defender: Fighter) -> tuple[str, int]:
    """Resolve one attack. Returns (description, damage dealt)."""
    d = roll(1, D20)
    total = d + attacker.attack_bonus
    if attacker.weapon:
        verb = "swing" if attacker.is_player else "swings"
        swing = f"{attacker.name} {verb} the {attacker.weapon}"
    else:
        swing = f"{attacker.name} attacks"
    if d == 20:
        dmg = roll(*attacker.damage) * 2
        return f"CRITICAL HIT! {swing} and rolls nat 20 for {dmg} damage!", dmg
    if d == 1:
        return f"{swing} but rolls a nat 1 and stumbles. No damage.", 0
    if total >= defender.ac:
        dmg = roll(*attacker.damage)
        return f"{swing}: d20({d})+{attacker.attack_bonus}={total} vs AC {defender.ac} — hit for {dmg} damage!", dmg
    return f"{swing}: d20({d})+{attacker.attack_bonus}={total} vs AC {defender.ac} — miss!", 0


def initiative_order(fighters: list[Fighter]) -> list[Fighter]:
    for f in fighters:
        roll_initiative(f)
    return sorted(fighters, key=lambda f: f.initiative, reverse=True)


def flee_chance(player: Fighter, enemies: list[Fighter]) -> bool:
    """Fleeing: opposed d20 + current HP/3, vs fastest enemy."""
    foe = max(enemies, key=lambda f: f.initiative)
    return roll(1, D20) + player.hp // 3 >= roll(1, D20) + foe.initiative // 2

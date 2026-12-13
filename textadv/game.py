"""Game engine: state, commands, quest logic, and the combat minigame loop."""
from __future__ import annotations

import shlex

from . import combat
from .world import NPC, Creature, Item, World

HELP = """\
Commands:
  help              - list all commands
  look              - describe the current room
  go <n|north|s|south|e|east|w|west>  - move one square
  map               - show a 10x10 sketch of the world (you are @)
  take <item>       - pick up an item
  inventory / i     - list what you carry
  talk <npc>        - talk to someone
  give <item> <npc> - give an item to someone (completes favours)
  fight             - attack the creatures in this room (starts combat mode)
  flee              - only inside combat: try to escape the fight
  attack            - only inside combat: strike the current enemy
  drink <item>      - drink a healing salve
  status            - show your HP, AC and allies
  quit              - leave the game

Quest: Elara, your love, was sent as a sacrifice to the dragon Vorthax at
[9,9]. You cannot beat the dragon alone — win allies by doing favours
(fish, bread, a torch, a sword...), arm yourself, and free her."""


class Game:
    def __init__(self, world: World | None = None, seed: int | None = None) -> None:
        if seed is not None:
            import random
            random.seed(seed)
        self.world = world or World()
        self.x, self.y = 0, 0
        self.hp = 20
        self.max_hp = 20
        self.ac = 11
        self.inventory: list[Item] = []
        self.allies: list[str] = []
        self.won = False
        self.dead = False
        self.quit = False
        self.visited = True
        self.combat = None  # active combat state
        self.log: list[str] = []

    # ---------- helpers ----------

    def room(self):
        return self.world.room(self.x, self.y)

    def say(self, msg: str) -> None:
        self.log.append(msg)

    def best_weapon(self) -> Item | None:
        weapons = [i for i in self.inventory if i.weapon]
        return max(weapons, key=lambda i: i.damage, default=None)

    # ---------- command dispatch ----------

    def command(self, line: str) -> None:
        parts = shlex.split(line)
        if not parts:
            return
        verb, args = parts[0].lower(), parts[1:]
        if self.combat is not None:
            self.combat_command(verb, args)
            return
        getattr(self, "cmd_" + verb, self.cmd_unknown)(*args)

    def cmd_unknown(self, *args) -> None:
        self.say("You can't do that. Type 'help' for the list of commands.")

    # ---------- basic commands ----------

    def cmd_help(self) -> None:
        self.say(HELP)

    def cmd_quit(self) -> None:
        self.quit = True
        self.say("Farewell. The valley fades...")

    def cmd_look(self) -> None:
        self.say(self.room().describe())

    def cmd_map(self) -> None:
        rows = []
        for y in range(10):
            row = []
            for x in range(10):
                r = self.world.room(x, y)
                if (x, y) == (self.x, self.y):
                    row.append("@")
                elif r.creatures:
                    row.append("!")
                elif r.npcs:
                    row.append("n")
                elif r.items:
                    row.append("*")
                elif r.landmark:
                    row.append(".")
                else:
                    row.append(" ")
            rows.append(" ".join(row))
        self.say("10x10 world (@=you, !=danger, n=npc, *=item, .=landmark)\n" + "\n".join(rows))

    def cmd_status(self) -> None:
        w = self.best_weapon()
        self.say(f"HP {self.hp}/{self.max_hp}, AC {self.ac}, weapon: {w.name if w else 'bare fists'}, "
                 f"allies: {', '.join(self.allies) or 'none'}")

    def cmd_inventory(self) -> None:
        self.cmd_i()

    def cmd_i(self) -> None:
        self.say("You carry: " + (", ".join(i.name for i in self.inventory) or "nothing"))

    def cmd_go(self, *args) -> None:
        if not args:
            self.say("Go where? Try: go north / south / east / west (or n/s/e/w).")
            return
        d = args[0].lower()
        deltas = {"north": (0, 1), "n": (0, 1), "south": (0, -1), "s": (0, -1),
                  "east": (1, 0), "e": (1, 0), "west": (-1, 0), "w": (-1, 0)}
        if d not in deltas:
            self.say("Unknown direction. Use north/south/east/west.")
            return
        dx, dy = deltas[d]
        room = self.world.room(self.x + dx, self.y + dy)
        if room is None:
            self.say("A cliff and the endless sea stop you. You cannot leave the world.")
            return
        self.x, self.y = self.x + dx, self.y + dy
        self.say(self.room().describe())

    def _room_options(self) -> str:
        """Describe what is actually here, for when a command fails."""
        room = self.room()
        bits = []
        if room.npcs:
            bits.append("people here: " + ", ".join(n.name for n in room.npcs))
        if room.items:
            bits.append("things to take: " + ", ".join(i.name for i in room.items))
        if room.creatures:
            bits.append("creatures to fight: " + ", ".join(c.name for c in room.creatures))
        return "; ".join(bits) or "nothing of interest"

    def cmd_take(self, *args) -> None:
        if not args:
            self.say(f"Take what? ({self._room_options()})")
            return
        name = " ".join(args).lower()
        room = self.room()
        for item in room.items:
            if name in item.name.lower():
                room.items.remove(item)
                self.inventory.append(item)
                self.say(f"You take the {item.name}.")
                return
        self.say(f"There is no {name} here. ({self._room_options()})")

    def cmd_talk(self, *args) -> None:
        if not args:
            self.say(f"Talk to whom? ({self._room_options()})")
            return
        if args and args[0].lower() == "to":
            args = args[1:]
        if not args:
            self.say(f"Talk to whom? ({self._room_options()})")
            return
        name = " ".join(args).lower()
        for npc in self.room().npcs:
            if name in npc.name.lower():
                self.say(f"{npc.name} says: \"{npc.talk}\"")
                return
        self.say(f"There is no {name} here to talk to. ({self._room_options()})")

    def cmd_give(self, *args) -> None:
        if len(args) < 2:
            self.say("Usage: give <item> <npc>")
            return
        npc_name = args[-1].lower()
        item_name = " ".join(args[:-1]).lower()
        room = self.room()
        npc = next((n for n in room.npcs if npc_name in n.name.lower()), None)
        if npc is None:
            self.say(f"There is no {npc_name} here. ({self._room_options()})")
            return
        item = next((i for i in self.inventory if item_name in i.name.lower()), None)
        if item is None:
            self.say(f"You aren't carrying a {item_name}.")
            return
        wanted = npc.wants.lower() if npc.wants else ""
        if wanted and (wanted in item.name.lower() or item.name.lower() in wanted):
            self.inventory.remove(item)
            npc.favour_done = True
            self._reward(npc)
        else:
            self.say(f"{npc.name} doesn't want the {item.name}.")

    def _reward(self, npc: NPC) -> None:
        if npc.gives is not None:
            self.inventory.append(npc.gives)
            self.say(f"{npc.name} thanks you and hands you the {npc.gives.name}.")
        if npc.joins_as_ally:
            self.allies.append(npc.ally_name)
            self.say(f"{npc.name} says: \"I will fight beside you against the dragon!\" "
                     f"{npc.ally_name} joins your party.")
        if not npc.gives and not npc.joins_as_ally:
            self.say(f"{npc.name} thanks you warmly.")

    def cmd_drink(self, *args) -> None:
        if not args:
            self.say("Drink what?")
            return
        name = " ".join(args).lower()
        item = next((i for i in self.inventory if name in i.name.lower() and i.bonus), None)
        if item is None:
            self.say(f"You have no drinkable {name}.")
            return
        self.inventory.remove(item)
        self.hp = min(self.max_hp, self.hp + item.bonus)
        self.say(f"You drink the {item.name} and feel restored. HP {self.hp}/{self.max_hp}.")

    # ---------- combat ----------

    def cmd_fight(self) -> None:
        room = self.room()
        if not room.creatures:
            self.say(f"There is nothing here to fight. ({self._room_options()})")
            return
        enemies = [combat.make_creature_fighter(c) for c in room.creatures]
        weapon = self.best_weapon()
        fighters = [combat.make_player_fighter(self.hp, self.ac,
                                               weapon.bonus if weapon else 0,
                                               weapon.damage if weapon else 3,
                                               weapon.name if weapon else "bare fists")]
        fighters += [combat.make_ally_fighter(a) for a in self.allies]
        fighters += enemies
        order = combat.initiative_order(fighters)
        self.combat = {
            "order": order,
            "enemies": [e for e in order if not e.is_player and not e.ally_of_player],
            "room": room,
        }
        self.say("--- COMBAT BEGINS (D&D minigame mode) ---")
        self.say("Initiative: " + ", ".join(f"{f.name} ({f.initiative})" for f in order))
        w = self.best_weapon()
        self.say(f"You fight with: {w.name} ({w.damage} dmg, +{w.bonus})." if w
                 else "You fight with bare fists (3 dmg).")
        self.say("Round 1! Your turn: 'attack', 'flee', 'status', or 'help'.")
        self._combat_turn("start")

    def combat_command(self, verb: str, args) -> None:
        if verb == "help":
            self.say("Combat commands: attack, flee, status, wield <item>, help.")
            return
        if verb == "status":
            self.cmd_status()
            return
        if verb == "attack":
            self._combat_turn("attack")
            return
        if verb == "wield":
            self.cmd_wield(*args)
            return
        if verb == "flee":
            self._combat_turn("flee")
            return
        self.say("You are in combat! Commands here: attack, flee, status, wield <item>, help.")

    def cmd_wield(self, *args) -> None:
        if not args:
            w = self.best_weapon()
            self.say(f"You wield: {w.name} ({w.damage} dmg, +{w.bonus})." if w
                     else "You wield nothing — bare fists (3 dmg).")
            return
        name = " ".join(args).lower()
        item = next((i for i in self.inventory if name in i.name.lower()), None)
        if item is None:
            self.say(f"You aren't carrying a {name}.")
            return
        if not item.weapon:
            self.say(f"The {item.name} is not a weapon.")
            return
        state = self.combat
        if state is None:
            self.say("You are not in a fight.")
            return
        player = next(f for f in state["order"] if f.is_player)
        player.attack_bonus = 1 + item.bonus
        player.damage = (1, max(2, item.damage))
        player.weapon = item.name
        self.say(f"You ready the {item.name} ({item.damage} dmg, +{item.bonus}). "
                 f"Your next attacks use it.")

    def _combat_turn(self, action: str) -> None:
        state = self.combat
        order, enemies = state["order"], state["enemies"]
        player = next(f for f in order if f.is_player)

        if action == "flee":
            if combat.flee_chance(player, enemies):
                self.say("You break away and run! You escape the fight, back to safety.")
                self.hp = player.hp
                self.combat = None
                return
            self.say("You try to flee but the enemy cuts you off! Your turn is spent.")

        elif action == "attack":
            if not enemies:
                self.say("There is nothing left to attack.")
            else:
                target = enemies[0]
                msg, dmg = combat.attack_roll(player, target)
                self.say(msg)
                target.hp -= dmg
                if target.hp <= 0:
                    self.say(f"{target.name} falls defeated!")
                    enemies.remove(target)

        # allies act
        for ally in [f for f in order if f.ally_of_player and f.hp > 0]:
            if enemies:
                target = enemies[0]
                msg, dmg = combat.attack_roll(ally, target)
                self.say(msg)
                target.hp -= dmg
                if target.hp <= 0:
                    self.say(f"{target.name} is slain by {ally.name}!")
                    enemies.remove(target)

        # enemies act
        for foe in list(enemies):
            if player.hp > 0:
                msg, dmg = combat.attack_roll(foe, player)
                self.say(msg)
                player.hp -= dmg

        self.hp = player.hp
        if self.hp <= 0:
            self.dead = True
            self.say("You have fallen. The dragon keeps Elara... GAME OVER.")
            self.combat = None
            return
        if not enemies:
            self.combat = None
            room = state["room"]
            room.creatures = []
            self.say("--- VICTORY! Combat ends. ---")
            if room.name == "Dragon's Peak":
                self.won = True
                self.say("Vorthax crashes down from the crag. You break Elara's chains and "
                         "carry her home as the sun rises. YOU WIN! Type 'quit' to leave.")
            return
        state["round"] = state.get("round", 1) + 1
        self.say(f"Round {state['round']}. Your turn: 'attack', 'flee', or 'help'.")

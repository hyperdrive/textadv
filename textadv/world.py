"""The 10x10 fantasy world: map, rooms, NPCs, quests and items."""
from __future__ import annotations

from dataclasses import dataclass, field

SIZE = 10


@dataclass
class Item:
    name: str
    description: str = ""
    weapon: bool = False
    damage: int = 1
    bonus: int = 0  # attack bonus


@dataclass
class NPC:
    name: str
    description: str = ""
    wants: str | None = None  # item name they want for their favour
    gives: Item | None = None  # item they hand over when the favour is done
    joins_as_ally: bool = False
    ally_name: str = ""
    favour_done: bool = False
    talk: str = ""


@dataclass
class Creature:
    name: str
    hp: int
    ac: int
    attack: int  # attack bonus
    damage: int
    description: str = ""
    xp: int = 0


@dataclass
class Room:
    x: int
    y: int
    name: str
    description: str = ""
    items: list[Item] = field(default_factory=list)
    npcs: list[NPC] = field(default_factory=list)
    creatures: list[Creature] = field(default_factory=list)
    terrain: str = "plain"

    def describe(self) -> str:
        lines = [f"[{self.x},{self.y}] {self.name}", self.description]
        if self.items:
            lines.append("You see here: " + ", ".join(i.name for i in self.items) + ".")
        if self.npcs:
            lines.append("Standing nearby: " + ", ".join(n.name for n in self.npcs) + ".")
        if self.creatures:
            lines.append("Danger! A " + ", a ".join(c.name for c in self.creatures) + " blocks your path!")
        return "\n".join(lines)


class World:
    """A 10x10 grid of rooms, indexed world.rooms[x][y]."""

    def __init__(self) -> None:
        self.rooms: list[list[Room]] = [[Room(x, y, "Empty Plain", "Rolling grass to the horizon.") for y in range(SIZE)] for x in range(SIZE)]
        self._build()

    def _set(self, x: int, y: int, **kw) -> Room:
        room = Room(x, y, **kw)
        self.rooms[x][y] = room
        return room

    def room(self, x: int, y: int) -> Room | None:
        if 0 <= x < SIZE and 0 <= y < SIZE:
            return self.rooms[x][y]
        return None

    def _build(self) -> None:
        self._set(0, 0, name="Your Village", description="Your home. The pyre for the sacrifice is cold; Elara was taken east at dawn.")
        self._set(1, 0, name="Old Road", description="A cobbled road heading east. Drag marks in the dust.")
        self._set(2, 1, name="Wheat Fields", description="Golden wheat, whispering.", items=[Item("Bread Loaf", "Fresh-baked bread.")])
        self._set(3, 1, name="Crossroads Shrine", description="A mossy shrine of the Wanderer.")
        self._set(4, 2, name="Dark Forest Edge", description="Pines crowd close here.",
                  creatures=[Creature("Wolf", hp=8, ac=12, attack=3, damage=4, description="A lean grey wolf.", xp=5)])
        self._set(5, 2, name="Hermit's Hut", description="A crooked hut smelling of herbs.",
                  npcs=[NPC("Mira the Healer", "A grey-cloaked herbalist.", wants="Bread Loaf",
                            gives=Item("Healing Salve", "Restores 6 HP when drunk.", bonus=6),
                            talk="Bring me a warm loaf and I'll teach you the ways of wounds.")])
        self._set(5, 0, name="River Ford", description="A shallow ford; fish glint below.",
                  items=[Item("Silver Fish", "A fat, glittering fish.")])
        self._set(6, 1, name="Fisherman's Dock", description="Rotting planks over the river.",
                  npcs=[NPC("Old Bram", "A wiry old fisherman.", wants="Silver Fish",
                            gives=Item("Iron Shortsword", "A sturdy blade.", weapon=True, damage=6, bonus=2),
                            talk="Catch me a silver fish from the ford and I'll give you my old sword.")])
        self._set(7, 3, name="Bandit Camp", description="Tents around a fire.",
                  creatures=[Creature("Bandit Chief", hp=14, ac=13, attack=4, damage=5, description="Scarred and grinning.", xp=10)],
                  items=[Item("Torch", "A pitch-soaked torch.")])
        self._set(8, 3, name="Blacksmith's Forge", description="A cold forge in a ruined hamlet.",
                  npcs=[NPC("Gunnar the Smith", "Brawny arms, sad eyes.", wants="Torch",
                            gives=Item("Steel Longsword", "Gunnar's finest work.", weapon=True, damage=8, bonus=4),
                            talk="My forge is dark. Bring fire — a torch — and I'll forge you a blade worth swinging.")])
        self._set(9, 5, name="Dwarven Watchtower", description="A squat stone tower.",
                  npcs=[NPC("Captain Dorn", "A dwarf in dented armour.", wants="Steel Longsword",
                            gives=None, joins_as_ally=True, ally_name="Dorn",
                            talk="Give me a blade worthy of my ancestors and I'll stand beside you against the dragon.")])
        self._set(8, 6, name="Elven Glade", description="Silver birches and quiet light.",
                  npcs=[NPC("Lyriel the Archer", "An elf with a longbow.", wants="Healing Salve",
                            gives=None, joins_as_ally=True, ally_name="Lyriel",
                            talk="My sister is sick. A healing salve would save her — then my bow is yours.")])
        self._set(6, 7, name="Goblin Warrens", description="Bones and broken shields.",
                  creatures=[Creature("Goblin Boss", hp=12, ac=12, attack=3, damage=4, description="A big goblin with a rusty axe.", xp=8)],
                  items=[Item("Dragon Ward", "A charm that turns dragonfire.", bonus=2)])
        self._set(9, 9, name="Dragon's Peak", description="A smoking crag. The dragon Vorthax lairs here with Elara, your love, chained to the pyre.",
                  creatures=[Creature("Vorthax the Dragon", hp=40, ac=15, attack=6, damage=9, description="Ancient red scales, patient malice.", xp=50)])
        self._set(9, 8, name="Ashen Path", description="The climb to the peak. Heat shimmers.")
        self._set(4, 8, name="Swamp", description="Fetid pools and mist.")
        self._set(2, 6, name="Hills", description="Low stony hills.")

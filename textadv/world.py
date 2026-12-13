"""The 10x10 fantasy world: map, rooms, NPCs, quests and items."""
from __future__ import annotations

from dataclasses import dataclass, field

from .dialogue import BRAM, DORN, GUNNAR, LYRIEL, MIRA, DialogueTree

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
    dialogue: DialogueTree | None = None  # multiround, stateful conversation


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
    landmark: bool = False  # named/interesting place (vs. open country)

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
        self.rooms: list[list[Room]] = [[Room(x, y, "The Open Country", "Rolling grass to the horizon, wind-combed and empty, with the far mountains a blue rumour in the east.") for y in range(SIZE)] for x in range(SIZE)]
        self._build()

    def _set(self, x: int, y: int, **kw) -> Room:
        room = Room(x, y, landmark=True, **kw)
        self.rooms[x][y] = room
        return room

    def room(self, x: int, y: int) -> Room | None:
        if 0 <= x < SIZE and 0 <= y < SIZE:
            return self.rooms[x][y]
        return None

    def _build(self) -> None:
        # --- The Shire-like beginning: home, loss, and the open road ---
        self._set(0, 0, name="Greenhollow, Your Village",
                  description=("Greenhollow sleeps under a grief it does not yet understand. "
                               "Elm smoke rises from round, turf-roofed doors dug into the hillside, "
                               "and the lanes smell of bread and late apples. In the square stands the "
                               "sacrifice-pyre, its wood stacked with terrible care, now cold and "
                               "unlit — the village elders gave Elara to the dragon at first light, "
                               "while you were away in the far fields. Her ribbon still flutters from "
                               "the post. To the east runs the Old Road, and upon it, the wheel-ruts "
                               "of the wain that carried her."))
        self._set(1, 0, name="The Old Road",
                  description=("A cobbled road of drowned kings runs east, its stones worn hollow "
                               "by centuries of cartwheels. Deep drag-marks score the dust where the "
                               "sacrificial wain passed at dawn. To either side the hedgerows whisper "
                               "with sparrows, and far off, like a bad memory, a thread of smoke "
                               "climbs the eastern sky from the Dragon's Peak."))
        self._set(2, 1, name="The Wheatfields of Greenhollow",
                  description=("Golden wheat stretches to the hedgerows, heavy-headed and murmuring "
                               "in the wind like a crowd keeping a secret. This is your field; you "
                               "have sweated in it since you were tall enough to hold a sickle. "
                               "Beside the stile someone has left a loaf out on a cloth — an old "
                               "custom: food set by for wanderers, and for those on errands of mercy."),
                  items=[Item("Bread Loaf", "A warm loaf of village bread, wrapped in linen. "
                            "The crust is dark and sweet, the way Elara always baked it.")])
        self._set(3, 1, name="Crossroads Shrine of the Wanderer",
                  description=("Four roads meet at a mossy wayside shrine: a crude stone Wanderer "
                               "with a hooded face, one hand raised in blessing, the other resting on "
                               "a sword. Pilgrims have left river-pebbles at his feet, hundreds of "
                               "them, each one a journey survived. An old rhyme is cut into the "
                               "plinth: 'Feed the healer, feed the fisher; bring fire to the forge, "
                               "and the mountain folk shall follow.'"))
        self._set(4, 2, name="Eaves of the Mirkwood",
                  description=("The pines crowd close and grey-green here, their branches bearded "
                               "with moss, shutting out the sun the way a lid shuts out a candle. "
                               "No birds sing. Between the trunks lie old bones picked clean, and "
                               "the path narrows to a thread. Somewhere ahead, something low and "
                               "hungry is breathing."),
                  creatures=[Creature("Grey Wolf", hp=8, ac=12, attack=3, damage=4,
                              description="A lean grey wolf of the deep wood, ribs showing, eyes like coals.", xp=5)])
        self._set(5, 2, name="Mira's Herb-Hut",
                  description=("A crooked hut leans against a hollowed oak, its chimney crooking a "
                               "thin blue thread of smoke. Bunches of dried athelas and feverfew hang "
                               "from the eaves, and the air is thick with green smells. Inside, "
                               "mortars, bandages, and a healer's patience sharpened by long years "
                               "of mending what dragons and wars have broken."),
                  npcs=[NPC("Mira the Healer", "A grey-cloaked herbalist with knowing hands and "
                           "tired, kind eyes.", wants="Bread Loaf",
                           gives=Item("Healing Salve", "A clay pot of Mira's salve, smelling of "
                                      "athelas and honey. Restores 6 HP when drunk.", bonus=6),
                           talk=("I know why you walk east — the whole vale knows, and grieves with you. "
                                 "I cannot leave my patients, but I will not send you empty-handed. "
                                 "Bring me a warm loaf of village bread; my hands are too busy "
                                 "grinding herbs to bake, and I miss the taste of home. In return "
                                 "I will give you my healing salve — and a word: the elf Lyriel of "
                                 "the Glade has a sister near death of fever. Salve buys her bow."),
                           dialogue=MIRA)])
        self._set(5, 0, name="The Silver Ford",
                  description=("The river runs shallow and bright over grey stones here, cold from "
                               "the mountains. Silver fish flicker in the shallows like coins "
                               "spilled from a drowned king's purse. On the far bank, willows trail "
                               "their sleeves in the water, and a heron watches you with one "
                               "ancient, unimpressed eye."),
                  items=[Item("Silver Fish", "A fat river-fish, glittering like mail. Old Bram "
                            "prizes these above gold.")])
        self._set(6, 1, name="Bram's Fishing Dock",
                  description=("Rotting planks reach out over the river on black pilings. Nets hang "
                               "mended and mended again, and a lantern swings from a post, unlit. "
                               "Old Bram has fished this bend for sixty years; they say he pulled "
                               "his own father from the water here, and the water has never quite "
                               "forgiven him."),
                  npcs=[NPC("Old Bram", "A wiry old fisherman, brown as a smoked eel, with net-scarred "
                           "hands.", wants="Silver Fish",
                           gives=Item("Iron Shortsword", "Bram's old blade from his soldiering "
                                      "days: short, nicked, and honest. A sturdy blade (+2).",
                                      weapon=True, damage=6, bonus=2),
                           talk=("Dragon took a daughter from every village on this river, one year or "
                                 "another. Mine went before you were born. Catch me a silver fish "
                                 "from the ford — my eyes are too dim to spot them now — and I'll "
                                 "give you the sword I carried when I was young and foolish enough "
                                 "to fight. And listen: Gunnar the smith's forge has gone cold since "
                                 "the bandits took the high road. He'll pay well for fire."),
                           dialogue=BRAM)])
        self._set(7, 3, name="The Bandit Camp",
                  description=("Tents of stolen canvas ring a fire that has burned so long the "
                               "stones have split. Spits, dice, and a gallows-humor flag. These are "
                               "the Broken Men — deserters and outcasts who waylay travellers on "
                               "the high road. Their chief has taken more than one tribute-cart "
                               "himself, and laughs about it."),
                  creatures=[Creature("Bandit Chief", hp=14, ac=13, attack=4, damage=5,
                              description="Scarred and grinning, a long knife in each fist.", xp=10)],
                  items=[Item("Pitch Torch", "A pitch-soaked torch, dry and eager to burn. "
                            "Gunnar's forge is waiting for exactly this.")])
        self._set(8, 3, name="The Cold Forge of Gunnar",
                  description=("A ruined hamlet at the mountain's foot: roofless houses, a well with "
                               "a rusted windlass, and a smithy whose forge has gone grey and cold. "
                               "Tools hang in their places, oiled and waiting, like soldiers at "
                               "attention. Gunnar sits on his anvil whittling, and does not look up "
                               "until your shadow crosses his work."),
                  npcs=[NPC("Gunnar the Smith", "Brawny arms, sad eyes; a man whose craft has been "
                           "robbed of its fire.", wants="Torch",
                           gives=Item("Steel Longsword", "Gunnar's finest work: a longsword with a "
                                      "silver-wire grip and a rune of luck on the tang (+4).",
                                      weapon=True, damage=8, bonus=4),
                           talk=("Bandits took the high road, so no charcoal carts come and my forge "
                                 "has been dark a season. Bring me fire — a pitch torch will do — "
                                 "and I will hammer you a blade worth carrying into a dragon's "
                                 "shadow. And a counsel besides: Captain Dorn of the Watchtower "
                                 "has steel and courage, but no blade fit for a dwarf. Perhaps "
                                 "your blade will find a better home in his hand, and his axe in "
                                 "your cause."),
                           dialogue=GUNNAR)])
        self._set(9, 5, name="The Dwarven Watchtower",
                  description=("A squat stone tower of black granite stands against the mountain's "
                               "knee, its walls fitted without mortar, each block carved with the "
                               "patient anger of dwarves. Smoke rises from within. The gate is "
                               "shut, but a horn hangs by it for those who come in peace, and the "
                               "deep boom of a hammer rings up from the rock beneath your feet."),
                  npcs=[NPC("Captain Dorn", "A dwarf in dented armour, beard braided with memorial "
                           "rings — one for each of his kin the dragon has taken.", wants="Steel Longsword",
                           gives=None, joins_as_ally=True, ally_name="Dorn",
                           talk=("Aye, I know the errand. Vorthax has eaten our ore-carts and our "
                                 "cousins for a hundred years, and now he eats the daughters of "
                                 "farmers. My kin's rings say I should have marched long ago. Give "
                                 "me a blade worthy of my ancestors' steel and my axe is yours to "
                                 "the last breath. No hero slays a dragon alone — remember that, "
                                 "lad, if you remember nothing else."),
                           dialogue=DORN)])
        self._set(8, 6, name="The Elven Glade",
                  description=("Silver birches stand in a hush of pale light, and the grass is "
                               "studded with small white flowers that open even in shadow. Time "
                               "moves differently here — slower, kinder, like honey off a spoon. "
                               "A low flet is built in the branches, and from it comes the sound "
                               "of quiet weeping and a fevered child's breathing."),
                  npcs=[NPC("Lyriel the Archer", "An elf of the wood, longbow taller than she is, "
                           "her face worn hollow by worry.", wants="Healing Salve",
                           gives=None, joins_as_ally=True, ally_name="Lyriel",
                           talk=("My sister burns with a fever no song of mine can cool. If you carry "
                                 "a true healer's salve, give it to me and I will owe you a debt no "
                                 "gold measures. My bow has feathered a hundred orcs at the pass of "
                                 "the Wood; against the dragon it will not miss. When she is well, "
                                 "I walk east with you."),
                           dialogue=LYRIEL)])
        self._set(6, 7, name="The Goblin Warrens",
                  description=("A sunken dell littered with bones, broken shields, and shields not "
                               "yet broken. Smoke seeps from holes in the hillside like breath from "
                               "a nostril. The goblins of the warrens have long served the dragon as "
                               "carrion-birds, picking over what he leaves. Among their hoarded "
                               "rubbish glints something older and worth the stooping."),
                  creatures=[Creature("Goblin Boss", hp=12, ac=12, attack=3, damage=4,
                              description="A big goblin with a rusty axe, wearing a kettle for a helm.", xp=8)],
                  items=[Item("Dragon Ward", "A cracked rune-stone charm of the First Men, warm to "
                            "the touch. It is said to turn dragonfire. (+2 to your defence)", bonus=2)])
        self._set(9, 8, name="The Ashen Path",
                  description=("The mountain's shoulder is bare and grey, the path ankle-deep in "
                               "ash like snow that will not melt. Stunted pines stand charred and "
                               "dead. The air grows hot; the stones are warm as bread. Above, at "
                               "the end of the climbing path, the crag smokes — and you can hear, "
                               "when the wind drops, something enormous breathing in its sleep."))
        self._set(9, 9, name="Dragon's Peak",
                  description=("The summit is a bowl of scorched rock, and in it coils Vorthax the "
                               "Red, ancient as the mountain and twice as patient. Scales like "
                               "overlapping shields, eyes like furnaces banked for the night. At "
                               "the far rim stands the sacrifice-pyre, and chained to it, alive and "
                               "unbroken, is Elara — your Elara, who sees you come and cannot "
                               "speak for hope. The dragon lifts his head, and the ground follows "
                               "it upward. He has been waiting for you."),
                  creatures=[Creature("Vorthax the Dragon", hp=40, ac=15, attack=6, damage=9,
                              description="Ancient red scales, patient malice, breath like a "
                                          "collapsing forge.", xp=50)])
        self._set(4, 8, name="The Dead Marsh",
                  description=("Fetid pools and mist, and beneath the mist, drowned faces — old "
                               "wars lie here unburied. Will-o'-wisps drift between the reeds like "
                               "lanterns of the dead, inviting you to step off the causeway. Keep "
                               "to the stones, and do not look too long at the lights."))
        self._set(2, 6, name="The Barrow Hills",
                  description=("Low stony hills crowned with standing stones older than any "
                               "kingdom. The wind here carries voices, or seems to; sheep crop "
                               "the grass in long silences, and the barrows keep whatever the "
                               "First Men thought worth taking into the dark."))

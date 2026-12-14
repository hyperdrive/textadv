"""Multiround, stateful NPC dialogue.

Each NPC can carry a DialogueTree: a graph of nodes.  A conversation walks
the tree one round at a time; each round the NPC speaks and offers up to
MAX_WIDTH replies.  A tree path is at most MAX_DEPTH rounds long.  Replies
can record outcomes into the game's bag-of-states, and later rounds (in the
same or another NPC's tree) can be gated on those states, so that what you
learned and how you treated people changes what people tell you later.
"""
from __future__ import annotations

from dataclasses import dataclass, field

MAX_DEPTH = 6  # a conversation may run at most six rounds
MAX_WIDTH = 6  # at most six offered replies per round


@dataclass
class Reply:
    """One thing the player may say back, and what it costs / leads to."""
    label: str
    next: str | None = None          # node key, or None to end the talk
    states: tuple[str, ...] = ()     # outcomes recorded in the bag-of-states
    requires: str | None = None     # only offered if this state is present
    excludes: str | None = None      # only offered if this state is absent
    requires_item: str | None = None  # only offered if carrying such an item


@dataclass
class Node:
    key: str
    line: str
    replies: list[Reply] = field(default_factory=list)


@dataclass
class DialogueTree:
    start: str
    nodes: dict[str, Node] = field(default_factory=dict)

    def node(self, key: str) -> Node:
        return self.nodes[key]

    def opening(self) -> Node:
        return self.node(self.start)


def _n(key: str, line: str, *replies: Reply) -> tuple[str, Node]:
    return key, Node(key, line, list(replies[:MAX_WIDTH]))


def _r(label: str, next: str | None = None, *states: str,
       requires: str | None = None, excludes: str | None = None,
       requires_item: str | None = None) -> Reply:
    return Reply(label, next, states, requires, excludes, requires_item)


# --------------------------------------------------------------------------
# The five NPCs.  Each is written as a person: tired, funny, proud, grieving -
# people who reveal different things depending on how you speak to them.
# --------------------------------------------------------------------------

MIRA = DialogueTree("open", dict([
    _n("open",
       "I know why you walk east - the whole vale knows, and grieves with you. "
       "I cannot leave my patients, but I will not send you empty-handed. "
       "Bring me a warm loaf of village bread; my hands are too busy grinding "
       "herbs to bake, and I miss the taste of home. In return I will give you "
       "my healing salve - and a word: the elf Lyriel of the Glade has a "
       "sister near death of fever. Salve buys her bow.",
       _r("Ask her how she bears the grief of the vale.", "grief"),
       _r("Ask what the salve can do.", "salve"),
       _r("Ask about Lyriel's sister.", "lyriel", requires="mira_talked"),
       _r("Ask if she ever thought of leaving Greenhollow.", "leaving"),
       _r("Tell her about Elara - everything.", "elara", "mira_talked"),
       _r("Thank her and go.", None, "mira_farewell")),
    _n("grief",
       "How do I bear it? Badly, some days. I have stitched every man in this "
       "vale back together at least twice, and I could not stitch their "
       "daughters back from the dragon. You do the next thing, and the next. "
       "Grief is a patient; you keep it comfortable and you do not let it "
       "make your decisions.",
       _r("Ask what the salve can do.", "salve"),
       _r("Tell her about Elara.", "elara", "mira_talked"),
       _r("Ask if she ever thought of leaving.", "leaving"),
       _r("Thank her and go.", None, "mira_farewell")),
    _n("salve",
       "athelas, honey, and three days of stirring. It closes wounds the way "
       "sleep closes a bad day. Drink it, don't hoard it - a salve saved for "
       "a rainy day is a wound that never healed. Lyriel's sister needs a "
       "whole pot; bring her mine and I will make do with less.",
       _r("Tell her about Elara.", "elara", "mira_talked"),
       _r("Ask about Lyriel's sister.", "lyriel", requires="mira_talked"),
       _r("Thank her and go.", None, "mira_blessing", "mira_farewell")),
    _n("elara",
       "So they took her while you were in the far fields. Child, listen to "
       "me: what happened is not your fault, and the road east will try to "
       "convince you otherwise at every milestone. Grief walks faster than "
       "men; do not race it. Eat. Sleep. And come back to me if the wounds "
       "are more than salve can close.",
       _r("Ask how she stays so calm.", "grief"),
       _r("Promise her you will bring Elara home.", "promise"),
       _r("Thank her and go.", None, "mira_blessing", "mira_farewell")),
    _n("promise",
       "Then promise me this too: bring yourself home. I have watched this "
       "vale bury its heroes and its dragons' leavings alike, and the "
       "difference was never courage - it was who had someone waiting. "
       "Elara is waiting. So is the bread, when you have it.",
       _r("Thank her and go.", None, "mira_blessing", "mira_farewell")),
    _n("lyriel",
       "The elf of the Glade - yes, I know her. Her sister took a river "
       "fever a week past, and elven pride will not let Lyriel ask for help "
       "from a village herbalist. Bring her my salve and do not say who "
       "sent it; let her keep her pride and you keep her bow.",
       _r("Thank her and go.", None, "mira_blessing", "mira_farewell")),
    _n("leaving",
       "Leave? When the next wain that goes east might carry a child I "
       "delivered? No. Someone stays. That is my whole trick, if you want "
       "it: someone stays, and makes the staying mean something.",
       _r("Tell her about Elara.", "elara", "mira_talked"),
       _r("Thank her and go.", None, "mira_farewell")),
]))
BRAM = DialogueTree("open", dict([
    _n("open",
       "Dragon took a daughter from every village on this river, one year or "
       "another. Mine went before you were born. Catch me a silver fish from "
       "the ford - my eyes are too dim to spot them now - and I'll give you "
       "the sword I carried when I was young and foolish enough to fight. "
       "And listen: Gunnar the smith's forge has gone cold since the bandits "
       "took the high road. He'll pay well for fire.",
       _r("Ask about his daughter.", "daughter"),
       _r("Ask about the sword.", "sword"),
       _r("Ask how a man catches a silver fish.", "fishing"),
       _r("Ask why he still comes to the dock every day.", "why"),
       _r("Ask about the bandits on the high road.", "bandits"),
       _r("Nod and leave the old man to his river.", None, "bram_farewell")),
    _n("daughter",
       "Her name was Wren. Sixty years back the wain came for her and my "
       "father drowned himself in this same river the following spring, and "
       "I have fished here every day since so the water would have to look "
       "me in the eye. You are going where I never dared. Catch me a fish, "
       "boy, and my sword goes with you.",
       _r("Ask about the sword.", "sword"),
       _r("Ask why he still comes to the dock.", "why"),
       _r("Say nothing; squeeze his shoulder and go.", None,
          "bram_respect", "bram_farewell")),
    _n("sword",
       "Iron shortsword, king's pattern, older than the kingdom that issued "
       "it. It has one honest trick: it is short, so you must stand close to "
       "use it. Standing close is the whole of courage, whatever the songs "
       "say. Gunnar can tell you the rest - if his forge ever burns again.",
       _r("Ask about his daughter.", "daughter"),
       _r("Ask about the bandits.", "bandits"),
       _r("Thank him and go.", None, "bram_farewell")),
    _n("fishing",
       "Silver fish take patience, and patience is all I have left in "
       "quantity. Wade to the second stone at the ford, keep your shadow off "
       "the water, and move slower than your own reflection. The fish at "
       "the ford, the loaf in the wheat, the torch in the bandit camp - the "
       "world leaves its gifts where it wants you to look.",
       _r("Ask about the sword.", "sword"),
       _r("Thank him and go.", None, "bram_farewell")),
    _n("why",
       "Because the river keeps a promise better than most men: it comes "
       "back every morning. After Wren, I needed something that came back. "
       "Do not look at me like that. Go east, and come back yourself.",
       _r("Ask about his daughter.", "daughter"),
       _r("Thank him and go.", None, "bram_respect", "bram_farewell")),
    _n("bandits",
       "The Broken Men, they call themselves - deserters who found theft "
       "easier than marching. Their camp is up on the high road, and their "
       "chief took a tribute-cart meant for the dragon and laughed about it. "
       "There is a pitch torch in their camp, and Gunnar's forge is "
       "shivering for want of exactly that.",
       _r("Ask about the sword.", "sword"),
       _r("Thank him and go.", None, "bram_farewell")),
]))

GUNNAR = DialogueTree("open", dict([
    _n("open",
       "Bandits took the high road, so no charcoal carts come and my forge "
       "has been dark a season. Bring me fire - a pitch torch will do - and "
       "I will hammer you a blade worth carrying into a dragon's shadow. "
       "And a counsel besides: Captain Dorn of the Watchtower has steel and "
       "courage, but no blade fit for a dwarf. Perhaps your blade will find "
       "a better home in his hand, and his axe in your cause.",
       _r("Ask what a smith does when the fire goes out.", "cold"),
       _r("Ask about the blade he would forge.", "blade"),
       _r("Ask about Captain Dorn.", "dorn"),
       _r("Ask about the bandits who took the road.", "bandits"),
       _r("Ask how he keeps going after everything.", "heart"),
       _r("Say you will find him fire, and go.", None, "gunnar_farewell")),
    _n("cold",
       "What does a smith do? He oils tools that no one will use. He whittles "
       "on an anvil like an old man on a bench. A forge is not a fire, "
       "friend - it is the reason to get up before dawn. Take a man's work "
       "and you have not taken his bread, you have taken his mornings.",
       _r("Ask about the blade he would forge.", "blade"),
       _r("Ask about Captain Dorn.", "dorn"),
       _r("Say you will find him fire, and go.", None, "gunnar_farewell")),
    _n("blade",
       "Steel longsword, folded nine times, silver-wire grip, a rune of luck "
       "on the tang because even steel needs hope. I have made four in my "
       "life; three are buried with their owners. The fourth is yours for a "
       "torch. That is not a price, that is an excuse - I have wanted to "
       "make it for a season.",
       _r("Ask about Captain Dorn.", "dorn"),
       _r("Ask how he keeps going.", "heart"),
       _r("Say you will find him fire, and go.", None, "gunnar_farewell")),
    _n("dorn",
       "Dorn Ironfoot's watchtower has held the mountain's knee for a "
       "hundred years on dwarven stubbornness alone. He has kin-rings in "
       "his beard for every cousin the dragon ate, and an axe with no "
       "proper sword beside it. Give him a blade worthy of his ancestors "
       "and he will march with you to the peak - he is only waiting for a "
       "reason that is not grief.",
       _r("Ask about the blade he would forge.", "blade"),
       _r("Say you will find him fire, and go.", None, "gunnar_farewell")),
    _n("bandits",
       "I could hate them cleanly if they were monsters. They are not; they "
       "are men who were sent somewhere terrible and never came home, and "
       "then chose not to come home. There is a torch in their camp - take "
       "it, and if you can, take it without killing any of them. My forge "
       "should not be relit over bodies.",
       _r("Ask about Captain Dorn.", "dorn"),
       _r("Say you will find him fire, and go.", None, "gunnar_mercy", "gunnar_farewell")),
    _n("heart",
       "You keep going the way metal keeps its temper: by being beaten and "
       "cooled and beaten again, and never once being allowed to lie down. "
       "My wife is in the churchyard, my trade is on the high road, and "
       "still - when the fire comes back, I will be standing here. That is "
       "the whole of it.",
       _r("Say you will find him fire, and go.", None, "gunnar_farewell")),
]))

DORN = DialogueTree("open", dict([
    _n("open",
       "Aye, I know the errand. Vorthax has eaten our ore-carts and our "
       "cousins for a hundred years, and now he eats the daughters of "
       "farmers. My kin's rings say I should have marched long ago. Give me "
       "a blade worthy of my ancestors' steel and my axe is yours to the "
       "last breath. No hero slays a dragon alone - remember that, lad, if "
       "you remember nothing else.",
       _r("Ask about the rings in his beard.", "rings"),
       _r("Ask why he has not marched before now.", "why"),
       _r("Ask what one dwarf's axe can do against a dragon.", "axe"),
       _r("Ask about the dragon's habits - his strengths.", "dragon"),
       _r("Ask what he would want remembered of him.", "memory"),
       _r("Salute and go.", None, "dorn_farewell")),
    _n("rings",
       "One for each cousin. Eleven rings, and the last is for Balin, who "
       "held the gate so the ore-carts could run, and the gate held, and he "
       "did not. A dwarf does not weep, lad - we braid. Every morning I "
       "braid them in, and every morning I remember exactly what I owe.",
       _r("Ask why he has not marched before now.", "why"),
       _r("Ask what one dwarf's axe can do against a dragon.", "axe"),
       _r("Salute and go.", None, "dorn_respect", "dorn_farewell")),
    _n("why",
       "Because a hundred dwarves with pikes is a war, and one dwarf with "
       "grief is a funeral. I will not spend my watchtower on a grudge. But "
       "if a blade comes to my hand and a reason to my door - a living "
       "reason, a girl on a pyre who can still be carried down - then it is "
       "not a grudge any more. Then it is work.",
       _r("Ask about the rings in his beard.", "rings"),
       _r("Ask what one dwarf's axe can do against a dragon.", "axe"),
       _r("Tell him Elara is alive on the peak right now.", "reason"),
       _r("Salute and go.", None, "dorn_farewell")),
    _n("reason",
       "Alive. Then hear me: the dragon sleeps long and deep, and the "
       "climbing path is on the north face where the smoke thins. Go with "
       "allies or do not go at all - a lone fool on that crag is just "
       "another ring in somebody's beard. Bring me a sword and my axe "
       "walks north with you.",
       _r("Ask about the dragon's habits.", "dragon"),
       _r("Salute and go.", None, "dorn_respect", "dorn_farewell")),
    _n("axe",
       "Against the scales? Nothing, and I will tell you so honestly - that "
       "is what dwarves are for. But under the wing-joint, in the throat "
       "when he rears to breathe, at the soft place behind the jaw - there "
       "a dwarf's axe is exactly the right tool. Courage is knowing where "
       "you are small and standing there anyway.",
       _r("Ask about the dragon's habits.", "dragon"),
       _r("Ask what he would want remembered of him.", "memory"),
       _r("Salute and go.", None, "dorn_farewell")),
    _n("dragon",
       "Old, patient, and clever - the worst combination. He does not rage; "
       "he waits, and lets villages do his gathering for him, tribute by "
       "tribute. He will talk first, mark me - they always talk first, "
       "great worms love an audience. Whatever he offers you, remember the "
       "pyre and count his teeth while he speaks.",
       _r("Ask what he would want remembered of him.", "memory"),
       _r("Salute and go.", None, "dorn_respect", "dorn_farewell")),
    _n("memory",
       "Remembered? That the gate held. It is a small thing to want on a "
       "stone, but the whole world is gates, lad - and somebody has to "
       "hold each one. Go and hold yours.",
       _r("Salute and go.", None, "dorn_respect", "dorn_farewell")),
]))

LYRIEL = DialogueTree("open", dict([
    _n("open",
       "My sister is dying of a river fever and I, who have feathered a "
       "hundred orcs at the pass of the Wood, can do nothing but sit in a "
       "tree and listen to her breathe. Mira's salve would close the "
       "fever, but elven pride is a heavy cloak and I have worn it too "
       "long to set it down. When she is well, I walk east with you - my "
       "bow against the dragon, to the last arrow.",
       _r("Ask about her sister.", "sister"),
       _r("Ask why she will not simply ask Mira for help.", "pride"),
       _r("Ask about the hundred orcs at the pass.", "orcs"),
       _r("Ask what an archer can do against a dragon.", "bow"),
       _r("Offer the healing salve, saying nothing of who sent it.",
          None, "lyriel_sister_healed", requires_item="salve"),
       _r("Leave her to her watch.", None, "lyriel_farewell")),
    _n("sister",
       "Nienor. She is ninety years old - a child, by our counting - and "
       "she wanted to see the river-men and their lanterns, and the river "
       "repaid her curiosity with a fever. I let her go. Do you see how it "
       "is? You let them go, and then you spend the rest of your life "
       "deciding whether that was love or laziness.",
       _r("Ask why she will not ask Mira for help.", "pride"),
       _r("Offer the healing salve, saying nothing of who sent it.",
          None, "lyriel_sister_healed", requires_item="salve"),
       _r("Leave her to her watch.", None, "lyriel_farewell")),
    _n("pride",
       "Because to ask is to owe, and my people pay debts for centuries. "
       "You smile - you are a farmer and you understand nothing of "
       "centuries. But you are walking east to pay a debt no one gave you, "
       "so perhaps you understand more than I said. Bring the salve and I "
       "will owe you gladly.",
       _r("Ask about the hundred orcs at the pass.", "orcs"),
       _r("Offer the healing salve, saying nothing of who sent it.",
          None, "lyriel_sister_healed", requires_item="salve"),
       _r("Leave her to her watch.", None, "lyriel_farewell")),
    _n("orcs",
       "The pass of the Wood, three winters back. They came at night and "
       "we shot until the quivers were empty and then we shot with our "
       "knives, which is a thing you cannot imagine and I cannot forget. "
       "My sister was proud of me for a month. It was the best month of "
       "the century.",
       _r("Ask what an archer can do against a dragon.", "bow"),
       _r("Offer the healing salve, saying nothing of who sent it.",
          None, "lyriel_sister_healed", requires_item="salve"),
       _r("Leave her to her watch.", None, "lyriel_farewell")),
    _n("bow",
       "Against the scales, nothing. Against his eye when he rears to "
       "breathe - everything. A dragon must see to bite, and I have "
       "learned to find the eye in any dark. When your fight comes, stand "
       "where he must rear, and I will be in the trees.",
       _r("Offer the healing salve, saying nothing of who sent it.",
          None, "lyriel_sister_healed", requires_item="salve"),
       _r("Leave her to her watch.", None, "lyriel_farewell")),
]))

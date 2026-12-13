import random

import pytest

from textadv.game import Game
from textadv.world import Item


@pytest.fixture
def game():
    g = Game(seed=42)
    g.log.clear()
    return g


def test_help_lists_commands(game):
    game.command("help")
    text = "\n".join(game.log)
    for cmd in ["help", "look", "go", "map", "take", "inventory", "talk",
                "give", "fight", "flee", "attack", "drink", "status", "quit"]:
        assert cmd in text


def test_world_is_10x10(game):
    assert len(game.world.rooms) == 10
    assert all(len(col) == 10 for col in game.world.rooms)
    assert game.world.room(9, 9).name == "Dragon's Peak"


def test_go_and_bounds(game):
    game.command("go west")
    assert "cannot leave" in game.log[-1]
    game.command("go east")
    assert (game.x, game.y) == (1, 0)
    game.command("go north")
    assert (game.x, game.y) == (1, 1)


def test_take_and_inventory(game):
    game.x, game.y = 2, 1  # wheat fields
    game.command("look")
    game.command("take bread")
    assert any("Bread" in i.name for i in game.inventory)
    game.command("inventory")
    assert "Bread Loaf" in game.log[-1]


def test_talk_with_to(game):
    game.x, game.y = 5, 2  # healer
    game.command("talk to mira")
    assert "Mira the Healer says:" in game.log[-1]


def test_talk_and_give_wrong_item(game):
    game.x, game.y = 5, 2  # healer
    game.command("talk mira")
    assert "loaf" in "\n".join(game.log)
    game.inventory.append(Item("Silver Fish"))
    game.command("give fish mira")
    assert "doesn't want" in game.log[-1]


def test_favour_chain_gives_item_then_ally(game):
    game.x, game.y = 2, 1
    game.command("take bread"); game.log.clear()
    game.x, game.y = 5, 2
    game.command("give bread mira")
    assert any("Salve" in i.name for i in game.inventory)
    game.x, game.y = 8, 6
    game.command("give salve lyriel")
    assert "Lyriel" in game.allies


def test_favour_sword_wins_dwarf_ally(game):
    game.inventory.append(Item("Steel Longsword", weapon=True, damage=8, bonus=4))
    game.x, game.y = 9, 5
    game.command("give steel longsword dorn")
    assert "Dorn" in game.allies


def test_drink_salve_heals(game):
    game.inventory.append(Item("Healing Salve", bonus=6))
    game.hp = 5
    game.command("drink salve")
    assert game.hp == 11


def test_combat_initiative_and_flee(game):
    game.x, game.y = 4, 2  # wolf
    game.command("fight")
    assert game.combat is not None
    assert "Initiative" in game.log[1]
    for _ in range(50):
        if game.combat is None:
            break
        game.command("flee")
    assert game.combat is None
    assert not game.dead


def test_combat_victory_removes_creature(game):
    g = Game(seed=1)
    g.x, g.y = 4, 2
    g.command("fight")
    for _ in range(60):
        if g.combat is None or g.dead:
            break
        g.command("attack")
    assert g.combat is None
    assert not g.dead
    assert g.world.room(4, 2).creatures == []


def test_dragon_win_with_allies(game):
    g = game
    g.inventory.append(Item("Steel Longsword", weapon=True, damage=8, bonus=4))
    g.allies.extend(["Dorn", "Lyriel"])
    g.hp = g.max_hp = 60  # seasoned hero for this scenario test
    g.x, g.y = 9, 9
    g.command("fight")
    for _ in range(200):
        if g.combat is None or g.dead or g.won:
            break
        g.command("attack")
    assert g.won
    assert "Elara" in "\n".join(g.log)


def test_dragon_alone_is_likely_death(game):
    random.seed(3)
    g = Game(seed=3)
    g.x, g.y = 9, 9
    g.command("fight")
    for _ in range(100):
        if g.combat is None or g.dead:
            break
        g.command("attack")
    assert g.dead


def test_story_depth_descriptions_and_dialogue(game):
    # Tolkien-flavoured prose: every named room has a substantial description
    named = [(x, y) for x in range(10) for y in range(10)
             if game.world.room(x, y).name != "The Open Country"]
    assert len(named) >= 15
    for x, y in named:
        assert len(game.world.room(x, y).description) > 150, (x, y)
    # every NPC has real dialogue that hints at the favour chain
    npcs = [n for x in range(10) for y in range(10)
            for n in game.world.room(x, y).npcs]
    assert len(npcs) == 5
    for n in npcs:
        assert len(n.talk) > 100, n.name
        assert n.wants is not None
    # the quest chain is hinted at in dialogue
    all_talk = " ".join(n.talk for n in npcs)
    for hint in ["salve", "fish", "torch", "blade", "dragon"]:
        assert hint in all_talk.lower()


def test_map_distinguishes_landmarks_from_open_country(game):
    game.command("map")
    text = game.log[-1]
    # only the ~15 named rooms render as landmarks, not the ~85 empty squares
    assert text.count(".") <= 20
    assert "@" in text


def test_failed_commands_suggest_room_options(game):
    game.x, game.y = 5, 2  # healer's hut
    game.command("talk bob")
    assert "Mira the Healer" in game.log[-1]
    game.command("take sword")
    assert "Mira the Healer" in game.log[-1]
    game.command("fight")
    assert "nothing here to fight" in game.log[-1]
    game.command("talk")
    assert "Mira the Healer" in game.log[-1]
    game.x, game.y = 4, 2  # wolf room
    game.command("take bread")
    assert "Grey Wolf" in game.log[-1]


def test_give_matches_partial_item_name(game):
    game.x, game.y = 8, 3  # Gunnar wants "Torch", item is "Pitch Torch"
    game.inventory.append(Item("Pitch Torch"))
    game.command("give torch gunnar")
    assert any(i.name == "Steel Longsword" for i in game.inventory)
    assert "Gunnar" in game.log[-1]


def test_combat_narrates_weapon_and_wield(game):
    game.inventory.append(Item("Steel Longsword", weapon=True, damage=8, bonus=4))
    game.inventory.append(Item("Iron Shortsword", weapon=True, damage=6, bonus=2))
    game.x, game.y = 4, 2  # wolf room
    game.command("fight")
    assert "You fight with: Steel Longsword" in "\n".join(game.log)
    game.log.clear()
    game.command("wield iron")
    assert "ready the Iron Shortsword" in game.log[-1]
    game.log.clear()
    game.command("attack")
    assert "You swing the Iron Shortsword" in game.log[0]


# ---------- multiround, stateful dialogues (TEXTADV-8) ----------

def test_talk_starts_multiround_conversation(game):
    game.x, game.y = 5, 2  # Mira
    game.command("talk mira")
    assert game.conversation is not None
    assert "Mira the Healer says:" in game.log[-1]
    assert "[1]" in game.log[-1] and "[2]" in game.log[-1]
    assert "say <1-" in game.log[-1]


def test_conversation_rounds_and_depth(game):
    game.x, game.y = 5, 2  # Mira
    game.command("talk mira")
    # round 2: ask about grief
    game.command("say 1")
    assert "Grief is a patient" in game.log[-1]
    # round 3: ask about the salve
    game.command("say 1")
    assert "athelas" in game.log[-1]
    assert game.conversation is not None


def test_conversation_states_are_recorded(game):
    game.x, game.y = 5, 2  # Mira
    game.command("talk mira")
    game.command("say 4")  # tell her about Elara
    assert "mira_talked" in game.states
    assert "You will remember this" in "\n".join(game.log)


def test_conversation_end_and_bye(game):
    game.x, game.y = 6, 1  # Bram
    game.command("talk bram")
    game.command("say 6")  # nod and leave
    assert game.conversation is None
    assert "bram_farewell" in game.states
    game.command("talk bram")
    game.command("bye")
    assert game.conversation is None
    assert "Walk safely" in game.log[-1]


def test_state_gates_a_later_reply(game):
    game.x, game.y = 5, 2  # Mira
    game.command("talk mira")
    first = game.log[-1]
    # "Ask about Lyriel's sister" is gated on mira_talked: not offered yet
    assert "Lyriel's sister" not in first
    game.command("say 4")  # tell her about Elara -> mira_talked
    assert "mira_talked" in game.states
    game.command("bye")
    game.command("talk mira")
    assert "Lyriel's sister" in game.log[-1]


def test_reply_requires_item(game):
    game.x, game.y = 8, 6  # Lyriel
    game.command("talk lyriel")
    assert "healing salve" not in game.log[-1].lower()
    game.command("bye")
    game.inventory.append(Item("Healing Salve"))
    game.command("talk lyriel")
    assert "healing salve" in game.log[-1].lower()


def test_conversation_depth_is_capped_at_six(game):
    game.x, game.y = 9, 5  # Dorn
    game.command("talk dorn")
    rounds = 0
    for _ in range(20):
        if game.conversation is None:
            break
        game.command("say 1")
        rounds += 1
    assert rounds <= 6
    assert game.conversation is None


def test_all_npcs_have_dialogue_trees(game):
    from textadv.dialogue import MAX_DEPTH, MAX_WIDTH
    assert MAX_DEPTH == 6 and MAX_WIDTH == 6
    npcs = [n for x in range(10) for y in range(10)
            for n in game.world.room(x, y).npcs]
    assert len(npcs) == 5
    for n in npcs:
        assert n.dialogue is not None, n.name
        # every node line is substantial prose, every node <= 6 replies
        for node in n.dialogue.nodes.values():
            assert len(node.line) > 100, (n.name, node.key)
            assert len(node.replies) <= MAX_WIDTH
        # opening node offers up to 6 replies
        assert len(n.dialogue.opening().replies) <= MAX_WIDTH

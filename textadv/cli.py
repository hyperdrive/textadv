"""Entry point: run the game from the terminal (`textadv` or `python -m textadv`)."""
from __future__ import annotations

import sys

from .game import Game


def main(argv: list[str] | None = None) -> int:
    game = Game()
    print("TEXTADV: The Dragon's Tribute")
    print("Your love Elara has been sent as a sacrifice to the dragon Vorthax.")
    print("Type 'help' for all commands.\n")
    print(game.room().describe())
    while not (game.won or game.dead or game.quit):
        try:
            line = input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        game.command(line)
        for msg in game.log:
            print(msg)
        game.log.clear()
    return 0


if __name__ == "__main__":
    sys.exit(main())

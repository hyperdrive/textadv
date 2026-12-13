"""Entry point: run the game from the terminal (`textadv` or `python -m textadv`)."""
from __future__ import annotations

import sys

from .game import Game


def main(argv: list[str] | None = None) -> int:
    game = Game()
    print("TEXTADV: The Dragon's Tribute")
    print("You came home from the far fields at dusk, and Elara was gone.")
    print("The elders of Greenhollow gave her to the dragon Vorthax as tribute,")
    print("as their fathers did before them, and called it peace. You call it otherwise.")
    print("The drag-marks of the sacrifice-wain run east along the Old Road.")
    print("No hero slays a dragon alone: talk, trade favours, gather allies.")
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

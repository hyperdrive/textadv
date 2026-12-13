VERDICT: APPROVED
- Reviewed `git diff origin/main...HEAD`: single commit touching textadv/combat.py, textadv/game.py and tests/test_game.py.
- Request met: entering combat now announces which weapon you fight with (or bare fists); a new `wield <item>` command (usable in and out of combat) switches weapons; attack narration names the wielded item ("You swing the Steel Longsword: ... hit/miss"), including crits and nat-1s.
- Verified the story weapons (Iron Shortsword world.py:155, Steel Longsword world.py:182) are flagged weapon=True and flow through best_weapon() into combat stats.
- Change is minimal and focused; no unrelated rewrites, no debug code or build artifacts.
- Ran `uv run pytest -q`: 18 passed in 0.17s, including new test `test_combat_narrates_weapon_and_wield`.
- Non-blocking nit: `cmd_wield` is reachable outside combat via `wield` but then only prints "You are not in a fight." after already checking the item — harmless, but the bare `wield` status line could also be shown instead.

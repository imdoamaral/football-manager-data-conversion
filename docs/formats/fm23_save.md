# FM23 save (.fm)

Container as [FM21](fm21_save.md) (`fmf.` + zstd).

- **`game_db.dat` holds the FM23 base database, not the changes.** Those are in `person_db_changes.cmt`, not decoded: read them
  from the XML.
- Favourite / disliked clubs: FM24's form, `[01][u8 n]` 33 bytes after the birth date and n rows of 16 bytes ([fm24_save.md](fm24_save.md)). The u32 is the index of
  the save's own club table `[index][id][id]` (Ajax 681, Barcelona 1282); extra 255 = drawn by the game. Being the base database, they are FM23's own, not the port's
  (`retro2003/fm23_clubs.py`).
- **Person record:** the FM21 header (reputations, ability), then everything 4 bytes later: positions 28 → 32, attributes 41 → 45,
  weight / height 119 / 121 → 123 / 125. Voted by 1,255 players present in both an FM19 and an FM23 save.
- **Identity** from the birth date: +5 ethnicity, +8 skin, +9 nation position, +17 to +24 personality, +25 birth city position.
- **Created persons get another id in the save.** Find them by name and birth date.
- **Player history** (`pl_hist_ls.dat`, `pl_hist_dt.cmt`): blocks `[u32 n][n x u32]`; rows of 40 bytes with years, games, goals, fee, team and
  competition ids and dates. Blocks follow the order of the persons, with no pointer.

Readers and evidence: `retro2003/fm23_save_reader.py`, `retro2003/fm23_history.py`.

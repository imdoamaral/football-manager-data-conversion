# Decision log — 2003/04 retro DB (FM23 port + FM19 + FM13 → FM24)

Dated findings and user decisions, oldest first (moved from docs/status.md on 2026-12-15). Current state and open items: [status.md](status.md). Paths in older entries are the ones of their date; `retro2001` files are in the tag `retro2001-final`.

Source = the FM23 port by Ruh Roh / casualdevon ("shmevon" on Steam; 63 leagues); the original FM19 release by
MadScientistFM (8 countries, attributes from CM 03/04) only VALIDATES (wages, values, history the ports lose).
Pilot: all of Italy, checked through Roma. Profile `FM_DB=2003` (default; `db_profile.py`), outputs in
`output/2003/src` and `output/2003/fm24`, references in `reference/2003/`. The 2001/02 work stays reproducible
with `FM_DB=2001` (Spain reconverted byte-identical, random ids aside, 2026-12-06).
Files (`anexos-claude/`, names start with "2003-04 Database"): FM23 XML (1.75 GB, 4,312,398 records, saved
from the editor file by the user; FM23 editor load ~20-30 min), FM19 XML (465 MB, 1,047,201 records), the two
.fmf editor files, FM23 day-one save (all 63 leagues), FM19 save (= the FM19 editor file).
Findings 2026-12-06:
- FM23 XML = the stack of every port layer (record versions 2636-2640 FM19, 2767/2773 FM20, 2959/2961 FM21,
  3029-3035 FM22, 3506-3509 FM23). Several records per (entity, property): the LAST one wins, a null
  new_value = back to the base value (Cdvi: 694/721 clubs = the save's club lists, the 27 others end in null).
  Collapsing the layers would only drop ~324k records (8%).
- FM22+ layers write refs as `<large>` + DBID (FM24 style), older layers `<integer>`: split_fm_xml.py
  normalises large refs for matching (`norm_refs`), records are written unchanged.
- 44,043 ADDR (mod-created persons, full data in the patch) vs 4,292 in 2001/02; 33,075 FM23-base persons
  changed; 593,116 persons deleted.
- FM19 ↔ FM23: the port kept the uids - 27,615 of the 28,099 persons the FM19 file changes have the same uid
  in FM23 → validation can match by uid.
- Person dates: mod offset +19 as before (Totti 27/09/1995 in FM23, which starts in 2022) → +1 year to FM24.
- FM23 day-one save: container OK (fm21_save_reader), game_db.dat 208 MB = the FM23 BASE database (331,224
  person records walked from Ancelotti; none of the 44,043 mod-created; 146,113 of the persons the mod deletes);
  the mod's changes are in person_db_changes.cmt (237 MB, binary change list, not decoded). Totti is not a
  record in game_db. Good source for the unchanged data of the FM23-base persons the mod alters (values before
  game start: no generated personality); 21,396 of the 108,543 changed uids found there - to investigate.
- check_country_ids italy (2003): FM23 save club lists 32/33 = 20 clubs each, Serie C = FM23's 43127172-74
  (3 x 20). Flags to confirm in the FM23 editor: MISSING 1301394, 1400403 (5 clubs' Cdvi), 1301397.
  Confirmed by the user 2026-12-08 (FM23 editor, 2003/04 DB loaded): 1301394 = UEFA Champions League,
  1301397 = UEFA Super Cup (international, not Italy's), 1400403 = Serie D Girone D.
- FM19 save reader (`fm19_save_reader.py` → `output/2003/src/fm19_save_persons.json`, 2026-12-06): zlib v07
  container (fm17_save_reader.load_file now reads v06 and v07), game_db WITH the patch applied (Totti 1991 =
  +15), FM17-style trailers, FM21 record layout except weight/height +116/+118. Validated against the FM19 XML
  (MadScientist's values): CA 5054/5054, height 3254/3255, weight 3206/3208, personality ~99.6%, positions
  97-99%; bravery / leadership 72% / 66% (open). 120,475 records = 27,110 live persons with identity + 89,995
  type-16 deleted stubs + 3,244 type 5; FM19-created persons (3,008, random uid) are not walked (data in the XML).
  Lookup tables (nation, club, person index) not resolved yet.
- FM19 ↔ FM23 match (`fm19_match.py` → `output/2003/src/fm19_fm23_match.json`, 2026-12-06): 17,441 FM23
  persons with an FM19 counterpart (uid 15,751; name + birth date +4 1,647; birth date + surname 43). Persons
  the MadScientist edited: players 4,726 of 4,947 matched, non-players 516 of 633; the ~12,000 unmatched are
  FM19-base persons he never touched (2018 staff with real birth dates). Totti FM19 12230 → FM23
  3965281820113271952 (name rule). Italy file: 1,705 of 3,823 persons matched (the rest are later-port
  creations: FM19 had only Serie A/B). The FM23 save's base records do NOT decode with the FM21 identity layout
  (Ancelotti → garbage): uid matches rely on the uid + the person being in the FM23 base walk.
- FM19 player history (fm19_save_reader, 2026-12-06): pl_hist rows carry real team / competition ids (no
  table); blocks have no pointer from the person and are aligned by anchors (2003/04 club from the FM19 XML in the
  last three rows + plausible age, LIS, equal gaps filled): 4,164 of 5,041 flagged persons get a block (Totti
  Roma 1991-2002 = real career, Maldini, Buffon Parma → Juventus). FM19 contract: FM21 layout - 1 (team index
  +44, wage +48: Totti 70,000 = the XML's Pcwg, marker 01 0b +52).
- Lost-fields report (`fm19_lost_fields.py italy` → `output/2003/fm24/italy_fm19_lost_fields.md`, per person
  `output/2003/src/italy_fm19_compare.json`), 1,705 matched persons: history lost for 252 created persons (Totti
  12 rows → 0) + 538 base; hidden attributes (versatility, consistency, injury proneness, dirtiness, important
  matches) lost for 100-211 created + ~290 base; weight 260 created; contract end 211, squad number 150, wage
  53 lost / 211 differ; personality lost almost only for base persons (= FM24 value by the confirmed order).
  WAITING: user's choice of what the FM24 layer recovers.
- **FM24 layer, first version** (`fm24_layer.py italy` → `output/2003/fm24/italy_layer_fm24.xml`, 2026-12-06,
  user approved the recoveries): 49,318 records - dates +1 (Pdob 3,367, Pcjd 1,235, Pcex 1,211: the port's last
  record copied with year + 1), FM19 recoveries where the port has no value (hidden attributes ~1,700, U21 caps
  ~280, weight 310, contract end 211, squad number 150, wage 53, personality of created persons ~90), career
  history for 788 persons (7,138 rows; 538 FM23-base persons cleared first). FM19 XML records copied as they are
  (FM19 version, dates +5); save-only values on an FM23 template record; history rows = person_builder + FM24
  rules. NOT YET: divisions FM23 → FM24, 2023 history, deletes. NEXT: user's import test (base .fmf opened in
  the FM24 editor, then import the layer, check "Sucesso"; Totti: born 1976+20=1996, weight 78, Roma history).
- Import tests over the DEFAULT FM24 database (user: XMLs are opened without the .fmf; the "Sucesso" column is
  only readable on small files), 2026-12-06: Totti alone OK; Roma (54 persons) → Emerson's port history failed
  (FM19 Plhs olvl lacks trib / join / leaving: every set "Não", rows at 1900) → port Plhs records rewritten
  in the FM24 row form (`port_history_to_fm24`; also Clhs / Pacl year <integer>, Pacl plac <integer>) → Emerson
  OK. Single file `fm24_layer.py italy` → `output/2003/fm24/italy_fm24_final.xml` (246,115 port records,
  30,089 history records converted, + layer = 295,433). Large-scale check planned through a save (start a game,
  save, read it) instead of the Sucesso column.
- Walter Samuel (108414, FM23-base person, keeps his id): achievement deletes failed - the porter shifted every
  date in the XML text, olvl included (Inter titles 22/05/2010 → 2012); records keep their db_random_id
  through the ports → `port_record` puts back the FM19 original's olvl (2,028 Italy records: Pacl, Coin, Cafl,
  Pnph). History deletes of persons the layer clears dropped (6,451). Undated achievement deletes can still fail
  where FM24's row differs (Boca 2nd place) - would need FM24 rows (save). FM20-FM23 records with dated olvl
  not checked (no originals).
- Saves renamed (2026-12-06, user): the saves with the user's manager name are FM24 (game_db version 3569 / "2430") →
  `anexos-claude/FM24 - Ligas Jogáveis.fm`, `FM24 - Roma.fm`, `FM24 - Barcelona.fm`.
- FM24 achievements (Ligas Jogáveis save, 2026-12-06, PARTIAL, scratch only): person_record_history_ls/dt as
  FM17; ls = 'tad.' header, u32 block count at 12 (45,008), blocks [u32 n][n u32 offsets]; dt rows 42 bytes,
  date (day 0-based, year) at dt[8+o], row = dt[8+o-18 : 8+o+24]: team index u32 at -15 (fm24_save_reader
  team table → real ids: Inter 881 → 1135), competition index at -7, opponent at -4, type +4, placing +8.
  NOT solved: person → rows. Blocks mix teams / years of different persons; no [u32 block][05] pointer in the
  person record (statistical search over 9,964 players with a contract: no consistent position).
  **DECISION (user 2026-12-06): option 2, LATER** - for FM23-base persons whose achievements the MadScientist
  edits, the layer clears Pacl and rebuilds their achievements up to 2003/04 from the FM19 save (FM17 layout:
  fm17_save_reader.achievement_rows + reference tables), like the history. FM24-only pre-2003 achievements are
  lost (accepted by choosing option 2).
- **Achievements from the FM19 save (option 2), done 2026-12-07** (`fm19_save_reader.read_achievements` →
  `achievements` in fm19_save_persons.json; fm24_layer.py step 3): FM19 rows = FM17 layout except the kind u16
  at +51; team / competition indexes as FM17 17.3.0 (Roma 954, Serie A 22), competition table needs a wide walk
  (records > 60 KB): 5,128 competitions. 13,214 persons with a block, 4,522 with rows up to 30/06/2003, 23,228
  rows. Placings 1-6 written as they are (3 = third place: Maldini / Milan 1989, 2000, 2003; Italy 1990).
  Checked: Totti 11 rows (debut v Brescia 1993, first goal v Foggia 1994, Coppa runner-up 1993 / 2003, U21
  1995 / 1996, Mediterranean Games 1997, Euro 2000, Serie A 2001 / 2002, Supercoppa 2001), Maldini (European
  Cups 1989 / 1990 / 1994 / 2003, World Cup runner-up 1994), Samuel (River 1997-98, Boca 1998-2000).
  Italy layer: 528 FM23-base persons with port Pacl records → clear + 965 FM19 rows (their 1,517 port Pacl
  records dropped); 97 port-created persons matched to FM19 (Totti) → 318 rows added; 32 without an FM19
  block keep the port's records; base persons with port Pacl but no FM19 match (~400) keep them too.
  NOT written: placing 255 rows (flag 64 relegated, 8 / 32 / 40 promotions; FM19 XML codes 50 / 52 / 54,
  FM24 codes unknown - needs an FM24 editor sample: a relegation and a promotion), 616 rows whose competition
  is not in the table. FM24-only achievements of FM23-base persons the port does NOT edit stay (FM24
  achievement table not decoded).
- **Second nations (PNRs) of the FM21 / FM22 port layers, fixed 2026-12-07** (Roma test): Lassissi (the FM21
  port's re-created person 3776994877757627585 - FM19 401279 is an orphan, absent from FM24 24.3.0) showed an
  empty "Segundos países" row instead of France = NO EU PASSPORT. The FM21 / FM22 layers write the column as
  "info" (blank 0); FM24 calls it "ntin" (blank 80 "Elegível para país"): the add worked, the set failed.
  `fm24_layer.port_pnrs_to_fm24` applies the 2001/02 converter's rule (info → ntin; a set on a blank row gets a
  set ntin 80 → 0 first). Italy: 107 records (FM23-layer records already use ntin: Emerson was OK). Column
  check of every port list property vs the FM23 layer: only PNRs, Plhs (already converted) and chst (FM19-FM22
  forms; competition history - with the divisions step) differ. Second nationality decides the EU passport
  (user): the large-scale save check must compare second nations (expected vs game).
  Seen in the test: Walter Samuel has Spanish second nationality from the FM24 base (no port record) - maybe
  anachronistic for 2003 (Real Madrid 2004/05): to review with the second-nations report (FM19 base values).
- **History of FM23-base persons the port edits with row deletes only, cleared 2026-12-07** (user, option A):
  Musacco 826261 (Roma test): 17 of 20 "Entrada apagada" Não - the deletes are FM19 rows (no join / leaving,
  written as 1900) and FM24's rows have join dates; only rows without a date in FM24 matched. Italy: 792 base
  persons outside the FM19 clear + rebuild had port Plhs deletes, 9,876 of their 9,881 deleted rows are >= 2003
  (the post-2003 career; FM19 layer 404 persons, FM21 layer 381). 185 are deleted by the port; the other 607
  get a clear and lose all port history records (39 sets on rows the clear removes). FM24 save: pl_hist is
  EMPTY (FM24 does not keep the database history there) - no FM24 rows to write exact deletes.
  **Pre-2003 rows written back from the FM19 save, 2026-12-07 (part 1)** (`fm24_layer.fm19_history_block`;
  fm19_save_reader also writes `fm19_history_blocks.json`: every block, flagged-person order, alignment): 135
  of the 607 get their FM19 block minus the rows the port deletes (1,151 rows): 129 by the block already
  aligned to the same id (they were missing from fm19_fm23_match - Musacco: Cosenza 1999-2000, Thiene 2001,
  Frosinone 2002 = FM24), 6 by a port anchor (free block in the order window; two (year, team) rows in common
  with the port deletes, or continuity: last row before 2003 at the club of the first deleted season). Sample
  checked (Scarpi, Frick, Pinilla, Taldo, Goretti...: each block ends where the port's deleted career starts).
  Still without rows: 391 not flagged in the FM19 save (absent or no history), 48 no anchor, 31 no free block,
  1 tie. **Part 2 (later, user decides after part 1):** the FM23 day-one save's pl_hist holds the history WITH
  the port applied (10,108 blocks, most ending 1995-2004; ls: block count at 12, blocks from 16; dt rows 40
  bytes at offset + 8: [u16 year][u16 year][flag][apps][goals][i32 -1][u32 team id x2][u32 comp id x2]..
  [join day u16, year u16][leaving] - team / competition are IDS); no person → block pointer and the FM23
  save's person records do not decode yet → continuity anchor only (weak).
- **Person deletes (DELE) failing in the Italy file, 2026-12-07** ("Criado" Não, user review: Marco Turati
  830819 and others): the record is the editor's form (anexos-claude/fm24_apagar_pessoa.xml, only the version
  differs); the 204 persons the file deletes carried 12,750 changes of earlier port layers. `port_record` now
  applies the 2001/02 converter's rule (deletes worked there): every other change of a deleted person dropped
  (created + deleted person: creation and delete dropped too). Test file `fm24_layer.py italy --uids
  830819,836330,1915386812,11252,15027,7983853` → `output/2003/fm24/italy_uids_test_fm24.xml` (6 deletes,
  FM19-FM23 layers): all 6 "Removido" Sim (user 2026-12-07). Absent from FM24 ("Registo não encontrado", delete
  still Sim): Davide Astori 1915386812, 836330.
- **Person type 5 and suspension clears, 2026-12-07** (Italy file review): "Criado" Não on Tomei 7980298 = his
  Ptyp 2 → 5 (FM19 layer). The 216 persons whose last Ptyp is 5 are type-5 stubs WITHOUT data in the FM19 save
  (the MadScientist's way of removing persons); FM24 refuses type 5 → written as a delete (`dele_record`, FM24
  form), their other changes dropped like the deleted persons' (215; 1 kept: alive with a name in the FM19
  save). "Suspensões / Lista limpa" Não (Comotto 829632, Narciso 3800030, Burzigotti 1408522): the FM19 / FM20
  layers' Pbnl clears, most likely failing on an empty list (no 2023 bans for 2003 persons) → dropped (39; the
  others belonged to deleted persons). Narciso is a type-5 person → now deleted. Test file `--uids
  7980298,829632,3800030,1408522` (100 records).
- **Uids test 2026-12-07 read in the FM24 editor (computer use):** Tomei / Narciso deletes Sim; Comotto,
  Burzigotti: club, contract, weight, birth date, Pslr, Pres/Plhs clears + rows Sim; every player field Não
  (CA/PA, reputations, PD* attributes integer AND string, Prid, Pdfn "Criado", Pcij clear). Cause: in the FM24
  base both are NON-players (editor: Comotto "Não Jogador", squad coach at Piacenza); Burzigotti's Ptyp 2 is the
  file's last change of him (order 71, after the player fields), Comotto has no Ptyp at all. Italy file:
  base persons with player data and no Ptyp 295, Ptyp after player data 4 (+2 created). Fix proposed: Ptyp
  first per person, and Ptyp 2 for base persons with player data and no Ptyp (no-op where FM24 has a player).
  **Implemented 2026-12-07** (`fm24_layer.ptyp_first`, on port records + layer): per person the last Ptyp
  moves right before his first record (after ADDR for created persons); FM23-base persons with player data
  (PCAB / PPAB / PD*) and no Ptyp get a Ptyp 2 (FM23-file Ptyp record as template). Italy: 295 Ptyp 2 added,
  796 persons with the type first. Uids test file 101 records (Comotto: added Ptyp 2; Burzigotti: his Ptyp 2
  first). Roma test file: 82 persons (7989206, a type-5 stub at Roma, is now deleted).
  **Bug fixed 2026-12-07 (late):** that first version skipped a Ptyp record BEFORE checking whether it was the
  person's first record, so persons whose first record was their Ptyp (Accardi 828431, Adami 705457, Alessi
  704635...) lost their type - the 524 found in the full import were 229 lost + 295 never added. Now: 0 base
  persons with player data without Ptyp, 1,322 persons with exactly one Ptyp, always their first record.
- **Editor tip: list the entities with failed changes** (FM24 editor, after loading a file): Base de Dados →
  Pessoas (or any table) → Editar Filtro → Juntar Condição → "Número de Alterações Falhadas" → "Pelo Menos" →
  double-click the value box, type 1, Enter → Aplicar Filtro. Shows the failing persons with their CURRENT
  type / club / job (Comotto: Não Jogador, squad coach). "Número de Alterações" works the same way (all changed
  entities). The table without a filter lists only 500 records; the bottom-left "Filtrar" box filters the
  menu, not the table.
  **Reading the errors of a big file (computer use, 2026-12-07):** with the full Italy file (280,882 changes,
  29,161 items) the "Alterações na Base de Dados" screen is unusable: "Filtrar Por ID/Nome" is disabled, "Ver
  Por" does not open, and typed keys go to the Ficheiro menu (Importar highlighted - risky). Working flow:
  Pessoas + the failed-changes filter (list capped at 500; click the "Tipo de Pessoa" / "Idade" headers to
  sort) → select a person → Editar → "Alterações" in the person's left menu = every change of that person
  with Sucesso, ONE scroll bar (scroll 20 per step). Limit used: a handful of persons per error pattern.
- **Full Italy file import 2026-12-07 (file of 22:40):** the 500+ failing persons are mostly "Não Jogador"
  (squad / assistant coaches in Serie C/D in FM24, ages 20-34): the file has NO Ptyp for 524 base persons with
  player data (Accardi 828431, Adami 705457, Alessi 704635) - it was written before ptyp_first's "Ptyp 2
  added" branch (the current code adds exactly 524 on that file) → regenerate. Players with failures: Seedorf
  11946 1 of 272 (Pfvp "Pessoas Favoritas" row set, favourite = 1915390286, a person created by an earlier
  port, absent from FM24 - known, not recovered); Dida 3301076 1 of 308 (PElg "Linguagens Adicionais" row
  delete: FM24 row differs from the olvl - manual-delete class).
- **Full Italy file import 2026-12-07 (file of 23:28, 281,408 changes): 80 persons with failed changes.**
  Read in the editor (Editar → Alterações) for 4 of them. Ids of created persons are the editor's own
  (renumbered): Cei 2002044091 = uid 3600755924174946334, Caccavale 2002042625 = uid 2748377736726347192.
  - **Davide Cei (editor 2002044091), 107 changes, 56 Não - player fields on a NON-player.** One created uid,
    two persons: the FM21 port (v3035) creates "Aleksandr Samedov" (ADDR dcty 2, then Ptyp 1 = non-player, then
    player data), later in the same block renames the slot "Davide Cei", coach (Brindisi, Treinador Primeira
    Equipa, N* staff CA/PA/reputations, PP* job preferences). The full list of what failed (= player-only
    fields; XML property in brackets):
    - ability / reputation: Capacidade Actual > 102 (PCAB), Capacidade Potencial > -85 (PPAB), Reputação
      Actual > 97 (PCRP), Reputação no seu País > 97 (PHRP), Reputação no Mundo > 20 (PWRP);
    - player traits (PPMs): Corre com a Bola pelo... > Sim (PMrr), Explora os Espaços > Sim (PMmc), Faz Entradas
      de Carrinho > Sim (PMdt);
    - feet: Pé Esquerdo > 20 (PDlf), Pé Direito > 8 (PDri);
    - positions: Médio Ofensivo Direito > 20 (Pamr), Médio Direito > 18 (Pmrs), Médio Ofensivo Esquerdo > 15
      (Paml), Médio Esquerdo > 12 (Pmls), Ponta-de-Lança > 10 (Pace), Médio Ofensivo Centro > 7 (Pamc);
    - technical (PD*): Cantos 8, Cruzamentos 13, Finta 13, Finalização 12, Primeiro Toque 13, Livres 12,
      Cabeceamento 9, Remates de Longe 12, Lançamentos Longos 10, Marcação 7, Passe 13, Marcação de Penáltis 6,
      Desarme 10, Técnica 13;
    - hidden (PD*): Versatilidade 12, Propensão a Lesões 14, Jogo Sujo 5, Jogos Importantes 10;
    - physical (PD*): Aceleração 15, Agilidade 12, Equilíbrio 12, Impulsão 10, Aptidão Física 10, Velocidade 16,
      Resistência 12, Força 7;
    - mental (PD*): Agressividade 14, Antecipação 13, Bravura 13, Compostura 10, Concentração 9, Decisões 11,
      Determinação 8, Imprevisibilidade 15, Liderança 9, Movimentação 14, Posicionamento 7, Trabalho de Equipa
      6, Visão de Jogo 13, Índice de Trabalho 10.
    Accepted on the same non-player (NOT player-only): names, ethnicity, birth date, nationality, birth city,
    club / join date, Altura (Phes), personality (Pada, Pamb, Pcvy, Ploy, Ppre, Ppro, Pspo, Ptem), Treinado no
    clube / país (Phgc / Phgn), N* staff CA / PA / reputations, PCJO job, PP* job preferences.
  - **Pellegrino 705882 (39 changes, 16 Não) and Sannino 3803733 (35 changes, 16 Não):** all 16 = Historial
    Como Não-Jogador / Entrada apagada (non-player history row deletes; the FM24 rows differ from the olvl).
    Everything else Sim (birth date, club, job, CA / PA, staff job preferences).
  - **Caccavale (editor 2002042625, created player), 71 changes, 11 Não:** all 11 = Historial Jogador /
    Entrada editada (Plhs lsop 1), right after "Entrada duplicada" rows (lsop 4) - the sets that follow the
    duplicates do not find their row.
  - **Fixed 2026-12-07 (`fix_person_lists`, fm24_layer.py), awaiting the import test:** (1) player fields of
    persons whose last Ptyp is 1 dropped (PCAB, PPAB, PCRP, PHRP, PWRP, PD*, PM*, the 6 positions; caps Piap /
    Pigl kept): Italy 58, Cei 56 = his 56 Não; (2) Pnph row deletes (FM21 port, 33 persons, 372 deletes)
    → one Pnph clear per person (the port itself clears Pnph for 1,358 persons and never adds rows; cost: the
    pre-2003 coaching rows FM24 has for those 33 go too); (3) created persons with Plhs duplicates (lsop 4):
    operations replayed (list empty in FM24) and the final rows written as the FM19 rows (person_builder), no
    duplicates: 279 persons / 2,063 rows (Caccavale 1995-2002, 8 rows); 11 whose operations name no row kept
    as they are. Test file: `--uids 3600755924174946334,705882,3803733,2748377736726347192,7986937,6100609,835610`
    (237 records).
- **Full Italy file import 2026-12-08 (282,304 changes): 46 persons with failed changes.** Read in the editor
  (Editar → Alterações) for 7 of them; every Não, as the editor shows it (campo / descrição):
  - **Costanzi 703901** (Não Jogador, 27 changes, 4 Não): "Criado" (no description); Emprego "Director do
    Futebol Jovem > Treinador do Plantel Principal"; Data Assinatura Último... "31 de Ago de 2018 >"; Contrato
    Expira "30 de Jun de 2023 >". (Tipo de Pessoa "Jogador / Não Jogador > Não Jogador" Sim; the later Clube
    Atalanta > / > ChievoVerona and the 2020 dates Sim.)
  - **Zahálka 3802675** (Jogador, 35 changes, 3 Não): Salário "0 (€) > 2.916 (€)"; Contrato Expira "> 30 de
    Jun de 2024"; Data Assinatura Último... "1 de Jul de 2020 >". All three come before his only Clube change
    ("> Como 1907", near the end); a later Contrato Expira "> 30 de Jun de 2025" Sim.
  - **Godeas 705375** (Jogador, 155 changes, 2 Não): Com Contrato Provisório "Não > Sim"; Com Contrato
    Provisório "Sim > Não".
  - **Ranocchia 7988517** (Jogador, 41 changes, 2 Não): Treinado no clube "Entrada apagada" (twice).
  - **Baiocco 705928** (Jogador, 164 changes, 2 Não): Feitos "Entrada editada" (twice) - the last two changes
    of the list, after Feitos "Lista limpa" + adds / edits that passed.
  - **Milanese 10277** (Jogador, 183 changes, 2 Não): Contrato Expira "> 30 de Jun de 2024"; Salário "0 (€) >
    3.849 (€)" - the first ones, before Clube "Unione Sportiva Triestina >" / "> Associazione Calcio Ancona";
    the same two values repeated right after the club change Sim.
  - **Marchegiani (editor 2002042489, created player)** (140 changes, 4 Não): Historial Jogador "Entrada
    editada" × 4, inside the history block that has many "Entrada duplicada" rows (the duplicates themselves
    Sim; the 4 failing sets are among ~40 sets that passed).
  Patterns: contract fields (Salário, Contrato Expira, Data Assinatura Último...) set before the person has
  a club in FM24 (Zahálka, Milanese, Costanzi); "Com Contrato Provisório" toggled Sim then Não (Godeas); Treinado no clube row
  deletes (Ranocchia); Feitos row sets (Baiocco); Plhs sets after duplicates (Marchegiani, like Caccavale).
  - **Fixed 2026-12-08 (fix_person_lists / Builder.list_row), awaiting the import test:** (1) repeated person
    scalars collapsed to the last record (Italy 18,897 records less; the earlier ones only failed); (2) booleans
    switched and switched back (final value = the first record's odvl) dropped: 633 (Godeas Pirc); (3) the
    person's last non-null club (Pcti) written first, right after Ptyp: 3,395 persons (Zahálka, Milanese,
    Costanzi); (4) Phgc / Phgn row deletes → one clear, like Pnph (Phgc 5 persons, Phgn 2; Ranocchia);
    (5) achievement rows from the FM19 save write the competition last (`list_row(..., last=("comp",))`): a
    competition FM24 lacks then fails alone (Baiocco: competition 37 and the year after it); (6) the history
    replay of created persons skips operations that name no row, as the editor does, and reads null values:
    290 persons / 2,182 rows, none kept (Marchegiani). Italy file 262,703 records. Test file: `--uids
    703901,3802675,705375,7988517,705928,10277,784962509993573680` (691 records).
    Uids test 2026-12-08: 5 of 7 clean. Left: Costanzi "Criado" (Pdfn) Não - a player field, now dropped on
    final non-players too; Baiocco's second FM19 achievement row (team 2232, absent in FM24: the team set Sim
    with a blank team, the 2 later sets Não) - Pacl rows now write competition then team last. Italy file
    262,702 records; test `--uids 703901,705928` (179 records).
- **Full Italy file import 2026-12-08, second (262,805 changes): 33 persons with failed changes.** Read in the
  editor (Editar → Alterações) for 7 of them; every Não (campo / descrição as the editor shows it):
  - **Baggi 3800847** (Não Jogador, 9 changes, 3 Não): Emprego "Treinador do Plantel Principal > Preparador
    Físico (Primeira Equipa)"; Data Assinatura Último... "1 de Jul de 2020 >"; Contrato Expira "> 30 de Jun de
    2028". Before them: Clube "> Piacenza Calcio" Sim, then Clube ">" (club removed) Sim.
  - **Toma 7990062** (Não Jogador, 8 changes, 2 Não): Emprego "Treinador do Plantel Principal > Fisioterapeuta
    (Equipa Principal)"; Contrato Expira "> 30 de Jun de 2028". Before them: Clube "> Parma" Sim, Clube ">" Sim.
  - **Frara 3804605** (Jogador, 75 changes, 2 Não): Salário "1.399 (€) > 3.149 (€)"; Contrato Expira "> 30 de
    Jun de 2026". Earlier: Clube "> Ternana Calcio" Sim, then Clube ">" Sim.
  - **D'Arrigo (editor 2002043358, created)** (Não Jogador, 49 changes, 2 Não): Emprego "Director do Futebol
    Jovem > Treinador (Primeira Equipa)"; Salário "0 (€) > 0 (€)". His Clube change reads "> * NENHUM REGISTO
    ENCONTRADO PARA 1133" (Sim: club 1133 does not exist in FM24).
  - **Baggio (editor 2002042712, created player)** (140 changes, 2 Não): Pessoas Favoritas "Entrada editada"
    (twice) - after Pessoas Favoritas "Nova entrada adicionada" Sim and a first "Entrada editada" Sim.
  - **Sarri 7981826** (Não Jogador, 12 changes, 1 Não): Linguagens Adicionais "Entrada editada" (XML: PElg
    lsop 1, column prof value 5, olvl lang 8 / prof 10 / proe 2, version 2637). Current language list:
    Idioma por Omissão Italiano; Linguagens Adicionais 1 row: Inglês, proficiência 2, Básico, "Não consegue
    falar língua" unticked.
  - **Gyan 1401127** (Jogador, 36 changes, 1 Não): Linguagens Adicionais "Entrada apagada" - the first of two;
    the second "Entrada apagada" Sim (XML: two PElg lsop 2, olvl lang 25 / prof 3 / proe 4 then lang 4 /
    prof 1 / proe 5, version 2637). Current language list: Idioma por Omissão Inglês; Linguagens Adicionais 2
    rows: Árabe proficiência 1 Nenhum, Francês proficiência 2 Básico, both "Não consegue falar língua" unticked.
  Patterns: contract / job fields after the port's null club (Baggi, Toma, Frara: Clube ">" then contract;
  D'Arrigo: club 1133 missing in FM24); favourite-person row sets (Baggio); language rows whose olvl is not
  in FM24's list (Sarri, Gyan).
  - **Fixed 2026-12-08:** the FM19 layer's Ptaj with team -1 (9 records, 9 persons: Baggi, Toma, Frara,
    D'Antoni 703593, Paresce 7990086, 707953, 11236, 705610, 704774) is the "Clube >" that removes the club
    → dropped. Italy file 262,693 records; test `--uids 3800847,7990062,3804605,703593,7990086` (264 records).
    **Manual (not fixable from the file):** D'Arrigo's club 1133 does not exist in FM24 (job / salary fail
    with it - pick his club in the editor); favourite persons created by an FM19-era layer, absent from FM24
    (Baggio 1915386331, Seedorf 1915390286 - remove the blank row); language rows that differ in FM24 (Sarri:
    English prof 2 → set 5 by hand; Gyan: Arabic row delete; Dida, Stojkov deletes).
- **Record order / fragmentation (checked 2026-12-07, uids test after the Ptyp fix):** the file keeps the FM23
  port file's order record for record (Comotto / Burzigotti: FM19 block v2636, FM20 2640, 2768, 2773, 2961,
  FM21 Ptyp 3032, then the layer 3569). The port file is itself fragmented (4,312,398 records in 1,244,586
  runs of one entity: each yearly port appended its block); the editor shows each run of consecutive records
  of one entity as one item, hence 18 items for 4 persons. Order matters only for dependencies (ADDR / Ptyp
  before the role's fields, clear before adds, last value wins). Editor's own form of a type change (sample
  `anexos-claude/jogador_nao_jogador.xml`): one Ptyp record with odvl = previous type (1 non-player,
  2 player, 3 both), then the new role's fields (ND* staff attributes, NPAT). Our Ptyp: Burzigotti's (FM21
  port) has no odvl, Comotto's added one odvl 0 (FM24 value 1) - accepted anyway. Possible cleanup, not done:
  per entity keep only the last value of each scalar (Burzigotti PPAB 111 → -7 → -6 → -75; Pslr / Prid
  true then false = no-op) and write one block per person - fewer changes, same result.
- **CURRENT STATE / NEXT (2026-12-08):** `python -m retro2003.fm24_layer italy` → `output/2003/fm24/italy_fm24_final.xml`
  (262,693 records; `--club 1100` = Roma test file, 8,049 records, `--uids` = test file of given persons, `--layer-only`). Roma import tests
  2026-12-07: achievements (Totti 11, Samuel 6), history (Panucci, Tommasi, Pelizzoli, Lassissi), Lassissi's
  France second nation (after the PNRs fix), Musacco's history clear (option A) OK. Full Italy import
  2026-12-08: 28 persons with failed changes (from 80), most with one failure - the hunt stopped there (user):
  the rest is manual in the editor (list above: D'Arrigo's club, Baggio / Seedorf favourites, languages,
  then the failed-changes filter). Next:
  1. user: manual fixes of the 28 persons (no rush);
  2. divisions FM23 → FM24 (rosters; first the user confirms in the FM23 editor the flagged ids 1301394,
     1400403, 1301397) and 2023 history;
     DONE 2026-12-08 (divisions; 2023 history still open): `reference/2003/rosters/italy.json` (target
     2003/04 rosters) → `fm24_layer.division_records` (86 Cdvi after the port's records: 51 to a tracked
     division, 35 null = out of Serie D); list for review `output/2003/fm24/italy_divisions.md`. Serie A/B/C
     = FM23 save club lists (the port's Cdvi already match them, except Cremonese 1167, untouched by the port:
     FM23 base Serie A, FM24 Serie B). Serie D: the port's group ids ignore geography (Bisceglie / Monopoli in
     FM24's Lombardy group) → FM24 group kept for its Serie D clubs, the others by region. Surplus (35) = FM24
     Serie D clubs not in the real 2003/04 Serie D (it.wikipedia) and not moved by the port, modern first
     (user). Future improvement (user): real 2003/04 Serie D clubs FM24 has below Serie D instead of modern ones.
     Absent from FM24: Giulianova 1133, Valenzana 6100166 (the port puts them in Serie C/A; the save does
     not list them). B teams (Atalanta U23 2000277208 C/A, Juventus NG 43457016 C/B; FM24 ignores their
     Cdvi). Editor check (user's prints): Atalanta U23 in Girone A (21, the other 20 = the 2003/04 target
     exactly); Juventus NG is NOT in Serie C in FM24 (division "Eccellenza Veneto
     Gr. B": the port's own C2dv record on Juventus 1139, FM19 layer) → Girone B = 20, nothing to do.
     Editor export (anexos-claude/fm24_atalanta_u23_sem_divisao.xml): a B team's division = C2dv
     (1127375990) of the PARENT club (Atalanta 1106) - why a Cdvi on the B team is ignored. The record is now
     generated (rosters json "b_team_division") → no manual removal; all tracked divisions 20 / 18 (262,780
     records). User's import 2026-12-08: import, merge, new game OK (divisions work). Seen in game: Roma
     players without names (FM23-base persons the port edits without name records - 12533 = Montella in
     FM24's base; open) and Serie A winners of FM24 left (Juventus 2004/05, 2011/12, 2014/15, 2015/16,
     Napoli 2022/23).
     Competition history DONE 2026-12-08 (`fm24_layer.comp_history_records`): the port's 117 chst deletes
     (FM19 rows: chsy = chey = year, chtf 0 - FM24 has season start = year - 1, chtf 4) replaced by 96 deletes
     of the FM24 rows read from the FM24 save (the 2001/02 project's `output/fm21/italy_save_comp_history.json`,
     rows after 2002/03; same form as the 2001/02 file). 2022/23 (not in the save; Serie A rebuilt from the
     league history, the other 6 not: Serie B play-off winner plwn, cup final venue / date): the user's editor
     export, kept in `reference/2003/comp_history/italy_2022-23.xml` (other countries: same export).
     Fix 2026-12-10 (user: Serie A showed a 2004 champion after the reimport; Roque Junior / Kaladze /
     Pelizzoli once only - duplicates fix OK): FM24's year = season END (Serie A 2004 = Milan, 2003/04), so the
     cut is the season start chsy >= 2003 (also the Supercoppa 2003 / 2004 rows, played in August after the
     game starts): 101 FM24 rows deleted (was 96).
     Club league history (Clhs) 2003+ still open.
     Survey of the 471 base persons left without pre-2003 history (2026-12-08, list
     `output/2003/src/italy_history_missing.json`): clubs Serie A 55, B 36, C 342, D 29, other 9; 46 with
     CA >= 120 (Helveg, Okan Buruk, Kily González, Antonioli, E. Chiesa, Manninger...). 287 (all "not flagged
     in the FM19 save") have NO name in the port nor in the FM19 save under the same id (Juventus 8074 CA 187,
     Milan 703963 CA 177 among them; their names come from FM24's base person of that id). The 10 nameless
     Roma players are NOT among the 471. Decoding the FM23 save's person records would also give names
     (useful for the nameless problem). Part 2: next round (user).
  3. part 2 of the pre-2003 history recovery - DONE 2026-12-10 (`fm23_history.py`, details in its
     docstring): the FM23 save's blocks follow the person index (trailer index of the game_db records, like
     FM21); FM19-known persons matched to FM23 blocks by (year, team) rows give 2,242 increasing anchors;
     between its anchors each person gets the block with evidence (rows the port deletes - they did not apply
     in FM23 either -, 2003 club, continuity). 260 of the 471 get FM23 rows (2,542 rows; Serie A 21, B 13,
     C 207...; Del Piero 8074 Padova → Juventus, Pirlo 703963 Brescia / Inter / Reggina / Milan). Left without
     rows: 76 not in the FM23 base, 14 no block between the anchors + 108 no block with evidence (most: no
     history in the FM23 save - retired in FM23's base: Helveg, Antonioli, Kily González, Okan Buruk, Tare),
     4 ties, 9 blocks taken by a better match. Person names: NOT decoded (game_db is the FM23 base; the
     port's changes are in person_db_changes.cmt). Run order: fm24_layer → fm23_history → fm24_layer.
     Import test `--uids 8074,703963,704213` (Del Piero, Pirlo, Colucci): OK (user, 2026-12-10);
  4. large-scale check through a save (user starts a game with the file and saves; we read the save) -
     including second nations (EU passport);
     FM19 alignment check (2026-12-10, user: Nesta in game with Chamot's career - FM19 block shifted by one,
     Chamot 8430 / Nesta 8432 both at Milan 2002, Rosario Central at 12): `fm23_history.py` now also aligns
     every flagged FM23 person (anchors without blocks starting before 13, DP between anchors) and checks the
     FM19 blocks the layer writes: Italy 539 checked, 526 agree, 13 disagree; the FM23 block replaces the FM19
     one only when the port facts (2003 club in 2002, continuity, age) support it better: Nesta, Grieco
     704863, Damonte 3804715 (`<country>_fm19_check.json`); 10 kept (Schopp: FM19 right). Port-created persons'
     FM19 history is not checkable this way (no FM23 base record). Test `--uids 8432,704863,3804715`: OK (user,
     2026-12-10).
     Duplicated players in game (user 2026-12-10: Roque Junior and Kaladze at Milan, Pelizzoli at Roma) = the
     "orphans" below: base persons absent from the FM23 base that the FM20 port re-created; their FM19-era
     records applied to nobody in FM23 but revive FM24's base person. Italy: 298 base persons of the file are
     absent from the FM23 base; 184 have a port re-creation with the same name (FM19 save names) → all their
     records dropped (15,022; `<country>_orphans.json`). Left (review): 88 without an FM19 name, 24 without a
     re-creation (Fernando Couto 1108, Branca 7944, Colomba 20187, De Canio 708021...; the 1915386xxx ones -
     Pirlo, Del Piero, Simic - are not in FM24 either), 2 with several matches.
  5. nameless players in game (Roma: 4606, 12533 Montella, 108414, 121098, 826261, 2008259, 3801597,
     3801611, 3801694, 7200103 - FM23-base persons the port edits without name records; Montella exists in
     FM24's base; cause not understood; first step: compare him in the editor, default database vs after
     the import); user 2026-12-10: name shown in the editor after the import AND in the merged database;
     in game without the merge: names OK (but FM24's default players stay - the merge is required, also to
     join the countries in one .fmf, modders' standard); Montella and Longo are NOT in the Empty Database.
     So the name is lost when the game is created from the merged database - cause open. Test 2026-12-10
     (`italy_1100_names_test_fm24.xml`: Roma file + Pfna / Psna (/ Pcna) with odvl = the same name, version
     3569, for 8 of them): all names shown after merge + new game, BUT Samuel, Dellas, Tomic, Chivu shown as
     Italian (no Pnti record in the file; their Phgn heritage nation is right) - the merge / game start loses
     the identity fields of these persons; written explicitly they survive. Musacco 826261 / Pelizzoli 3801694
     were orphan duplicates (dropped). FM24's shipped database (data/database/db/2300/2300_fm/people_db.dat:
     [8-byte header][u32 len][zstd frame]..., 377 MB) holds every person record (uid found for Montella,
     Samuel, Longo); names are not inline (name ids; lang_db.dat does not decompress the same way) - a source
     of FM24's exact identity values if decoded (client_db.dat / lang_db.dat = fmf. containers after 8 bytes:
     name_table_0/1/2, person_names...). Empty Database 24.3.0 (user's XML export, anexos-claude/Empty
     Database 24.3.0.xml, 2026-12-10) = 674,200 person deletes only (DELE true, is_client_field, version 3561);
     the 10 nameless ARE deleted there, but so are Longo, Malafronte, Cufre... (named); Panucci, Tommasi,
     Lassissi are not deleted (kept). Test built: `italy_1100_undelete_test_fm24.xml` = Roma file + DELE
     false for its 21 base persons (no explicit names). RESULT (user, 2026-12-10): nationality still Italian.
     The merged editor shows for Samuel / Montella "Removido" (Empty DB), "Removido" (the undelete), then
     "Criado": a person the Empty Database deletes is CREATED anew by the merge with only the fields the
     country .fmf carries. Samuel in game: birth city wrong; foot, height / weight, positions right (the file
     writes them). So every base person the file changes needs its full identity written: names, nationality
     (+ second), birth city... (2001/02 conclusion again). Source (user, 2026-12-10): FIRST an FM24 save (new game on the default
     database; the "Ligas Jogáveis" save already used for divisions / club history) read with the existing
     save reader - check that it gives names, nationality (+ second), birth city and covers every person the
     file changes; if persons are missing, the user creates an FM24 game with more leagues / full detail (as
     for FM19). Decoding FM24's shipped database (people_db.dat + name tables) only if saves are not enough.
     Postponed by the user ("em outro momento", 2026-12-10). Undelete records: not used.
     STARTED 2026-12-11 (user: item 5): `fm24_identity.py` reads the FM24 save "todas as ligas" (person
     layout = FM21's + one u32: nation index at DOB+9, birth city index at DOB+25; checked on 754 persons
     against the FM21 save: nation 752, city 741, names 733) → `<country>_fm24_identity.json` (Italy: 1,138
     base persons; 720 not in FM24). fm24_layer.identity_records writes Pfna / Psna / Pcna / Pnti / Pcbi with
     odvl = same value when no record of the file sets them (Italy ~1,115 each; file 277,764 records). Not
     yet: second nationalities, ethnicity / hair / skin (FM24 offsets unknown). Test: Roma file
     `italy_1100_test_fm24.xml` (17 persons) - import, merge, new game: OK (user, 2026-12-11: no failed
     change; Samuel, Montella, Dellas, Tomic, Chivu, Lupatelli, D'Agostino right).
     Second nationalities (2026-12-12, user: "siga"): relation list after the birth city ([01][n] at DOB+33,
     16-byte entries, kind 8 / sub 9 = other nation, extra = ntin; checked on Thiago Motta / Eder / Retegui).
     Written (editor-sample form: add, ntin set when not 80, nation set) only for persons the Empty Database
     deletes - all 1,138 Italian ones - and whose PNRs no record of the file touches: Italy 105 rows (file
     277,975 records). Roma test (user, 2026-12-12): no failed change, but Samuel had Spain TWICE - the merge
     keeps FM24's second-nation rows of the persons it re-creates (only identity fields are lost); Emerson OK.
     → rows no longer written (WRITE_PNRS = False); the reader stays (other_nations) for checks.
   - Full Italy import (user, 2026-12-12): 277,867 changes, errors on 5 persons only:
     Seedorf 11946 favourite person = Jurgen Seedorf, created in another country's file → FIXED
     (drop_foreign_refs: lists pointing at a port-created person this file does not create; Italy 4 records,
     also a club icon row of club 1189); Dida 3301076 language deletes and Zanetti 7931 career-plan delete:
     FM23 rows FM24 does not have (FM24 keeps Italian 10 / "wants to be Inter player" - plausible for 2003,
     left); Leonardo 11096 contract expiry (Pcex without odvl, FM24 director with blank contract) and Lippi
     (created person 2000067663, NRCJ recommended-CA role odvl 2 ≠ the created person's default): one field
     each, by hand. Merge / new game checks pending.
     Club errors (same import): Inter etc. - "Outras Receitas" (Coin) and "Afiliações Actuais" (Cafl) deletes
     "Não". The port only deletes those lists' FM23 (2022) rows (2003 lists empty); FM24's rows differ. FIXED
     (clear_emptied_lists): a club list whose port records are all deletes → one clear (Italy: 26 Cafl, 38
     Coin lists; 502 deletes replaced; file 277,322 records). Test: `italy_inter_milan_club_test_fm24.xml`
     (Inter + Milan club records only, 143).
     Follow-up (user, 2026-12-12; the editor's change list cannot be sorted: errors found per division):
     - ~276 persons OUTSIDE Italy with 4 failed changes (Rincón, Berisha...): identity records on persons the
       file DELETES → FIXED (identity skipped when the file has a DELE for the person).
     - Milan's debt (2022) left: the port clears Cdbt only for some clubs → FIXED (clear_finance_lists: Cdbt
       cleared for every roster club, FM24 and 2003/04 sides: 272). Inter's installments (Casadei, Onana) and
       the other finance lists: property ids unknown → editor sample asked.
     - Leonardo 11096 and Giraldi 1403533 (both PCJO 38 = Director, port; FM24 directors): Pcex (contract
       expiry, no odvl) fails for both - the only failures of each. Lippi and Sonzogni (created managers,
       NRCJ 0 odvl 2): fail for both. Editor sample asked to see the FM24 form.
     Editor sample `anexos-claude/italy_fm24_finances_contract_role.xml` (user, 2026-12-12) → FIXED:
     finance lists Coin / Cdbt / Csoc / Camc / Cmti (installments) cleared for every roster club unless the
     port already clears or edits that list (~260-300 each); Pcex without odvl gets odvl 1 Jan 1900 (46;
     Leonardo / Giraldi: an FM24 person without a club contract has no expiry field); NRCJ of created persons
     dropped (the editor's own form, 0 / odvl 2, is the same and still fails for them; editor helper field).
     File 277,616 records. Full re-import pending.
   - Wrong-information findings on Roma (user, 2026-12-12; not failed changes) - analysis:
     - club records (Tcap captain / Tvcp vice, C??n name / C??p player / dates of CH* transfer, CM*, CO*,
       CY*, CW* records): the port only nulls what FM23's base had; it blanks the NAME of 66 record groups
       without touching their player ref (CHR Alisson, 14 clubs...) and nulls Tcap of 20 clubs, Tvcp of 13
       only. Records FM23 = FM24 the port left (Dzeko 39 goals, De Sanctis 2013, Totti fastest goal 2009)
       need FM24's values: decode the club records in server_db, then null a record whose date is from
       2003/04 on or whose player was not at the club by 2003. Test `italy_roma_nulls_test_fm24.xml`: Tvcp and
       CHRp null WITHOUT odvl (does the editor accept them?).
     - retired shirt numbers (Totti 10, De Rossi 16; Aldair 6 is right for 2003/04): rule = delete rows of
       players active in 2003; property / row form unknown → editor sample asked (with Roma's sell-on clause
       list, not one of Coin/Cdbt/Csoc/Camc/Cmti).
     - club favourite persons (post-2003 persons): most are persons the Empty Database deletes → check after
       the merge before any research.
     - "Importância da Juventude" = Youth Importance (club's weight on youth development / playing U21s).
     Done after the Roma sample (`anexos-claude/italy_roma_finances_numbers_records.xml`, Tvcp / CHRp nulls
     without odvl accepted): Cbbl (sell-on) added to the finance clears; Tcap + Tvcp nulled for every roster
     club the port does not set (282 / 289); C??p nulled where the port blanks C??n (67);
     `fm24_club_records.py` decodes server_db table_45 (club records, ~45,000 entries) → person / transfer
     records dated from 1 July 2003 on blanked for roster clubs unless the port writes them (Italy ~700
     records; Roma: Dzeko CMO, De Sanctis CMC, Totti CFG / COP / COS, Alisson CHR, Schick CHF). File 282,184
     records; Roma club test `italy_roma_club_test_fm24.xml`: OK (user, 2026-12-12: records gone, Pruzzo /
     Fasanelli / Volk kept, captains and transfer records empty, Abraham's clause gone, no failed change).
     Streaks mapped from the sample `anexos-claude/italy_club_records_delete.xml` (12 CWR, 13 CLR, 14 CWL,
     15 CWW, 18 CWC, 19 CWS; g = 0, s / e null): 90 more blanked; file 282,454 records.
     Match records mapped from `anexos-claude/italy_fm24_club_records_player_records_games.xml` (7 CHA,
     8 CBW, 9 CBD, 25 CHS, 26 CLA, 29 CAA, 30 CHL; every field null, as the editor writes them; CMC s is an
     integer): ~430 more blanked; file 284,254 records (full re-import pending). Types 3 / 4 (apps / goals in
     every competition, Totti 784 / 307) have no editor field: left.
     Re-import check (user, 2026-12-12): records OK on Roma and Milan. New findings on Roma:
     - legends / icons (Clgl 1131177836 / CIcl 1128883052, row columns stage_name, ratio, rrea, cnst, stid):
       FM24's rows are untouched (the port rebuilds them for few clubs - Italy 1 record). Rows point at FM24
       person ids absent from the retro world ("NENHUM REGISTO": Totti, Cafu, Aldair, Sensi...) or at no
       person (name only: De Rossi, Di Bartolomei) → the game creates a person from the name = a second Totti
       next to the file's. FM24's rows are in server_db table_45 too (entries with ratio / rrea / person /
       name). Proposal: rebuild each roster club's lists (clear + add) from FM24's rows, the person linked to
       the file's person of the same name, and drop rows of persons who were not legends yet in 2003 (De Rossi;
       rule to decide).
     - club favourite / disliked persons (Mourinho, Zaniolo): FM24 rows; proposal: drop rows whose person had
       no link with the club by 2003 (2003 history) or did not exist in 2003.
     - captains of the era: now wanted (user). Options: research Serie A / B 2003/04 captains, blank below.
     - retired numbers: proposals wanted (user).
     Decisions (user 2026-12-12): all four proposals accepted; captains option (a) research Serie A + B.
     Done (fm24_layer.py, fm24_club_records.legend_rows → <country>_fm24_legends.json):
     - legends / icons: table_45 rows [club][person or -1][name][ratio][0x4f legend / 0x00 icon - Zidane /
       Pirlo in the Juve samples][rrea][cnst]. Row named like ONE file person (accents ignored, namesakes: the
       one with a spell at the club, absent orphans out) → stid set to that person (301 legends, 103 icons);
       person joined the club from 2000/01 on (first Plhs year) → row deleted (57 + 28: De Rossi, Trezeguet,
       Materazzi...); same person twice → lower ratio deleted (Candela). Rows of persons not in the file are
       left (name-only ones: the game creates the person).
     - captains: reference/2003/captains_italy.json (it.wikipedia season squads, 13 clubs found; 12 captains + 2
       vices set, Ballotta (Modena) not in the file = FM24-only person, item 7). Others stay null.
     Re-import check (user 2026-12-12): legends / icons linked, De Rossi out, captains OK. Aldair (editor
     2002043867) and Cafu (2002043866) had no history / weight: the port's FM22 re-creation is the player, the
     history sat on the FM19-era base person (2000066648 / 2000066637, absent from FM24, no creation → applies
     to nobody). merge_orphan_duplicates: base persons in the orphans' "absent" list with ONE re-creation of the
     same first name + surname + birth date (else first name + common name + birth year: Cafu "Moraes" 19/6 vs
     "Morais" 7/6) → their records of the properties the re-creation lacks move to it (Plhs, Pwes...), row
     deletes and the rest dropped. Italy: 10 persons. Remaining same-name + birth-date pairs: absent base +
     FM24 base (Pirlo, Del Piero, Kallon - the absent one applies to nobody, harmless) and real ones to check in
     game: two port creations (Garilli, Servi, Bolzan, Proietti, Egbedi, Iori, Masiello) or base + creation
     (Baiocco 705928, Morgia 3803724).
     Club favourite / disliked persons (Cfvp 1130788464 row leve, pers, perm, rrea, rnsp / Cdsp 1130656624 row
     leve, pers, perm + is_client_field; editor sample italy_fm24_favorite_person_deleted.xml, Roma + Milan):
     FM24's rows not located in server_db, no internal 2003 source (FM19 retro XML has none, FM19/FM23 bases
     are recent). relation_clears (both lists cleared for every roster club) REVERTED (user 2026-12-12: neither
     list is emptied). PENDING (future, user): the disliked list (Cdsp) could be cleared; favourites stay as
     FM24 has them. Function kept in fm24_layer.py, not called. Add format known
     (port: lsop 0, then sets on the default row leve 100, pers null, perm false, rrea 1, rnsp false) if a
     2003 source turns up.
     Retired numbers (Cren 1131570542, olvl rsnp record Pers | null, rsnn, rsnr): editor sample
     italy_fm24_retired_numbers.xml → reference/2003/retired_numbers_italy.json (Roma 6 / 10 / 16, Milan 3 /
     9 / 21). retired_number_deletes REVERTED (user 2026-12-12): retired numbers stay as FM24 has them.
     PENDING (future, user): retired numbers of the 2003 world; json and function kept, not called. Other
     clubs: FM24's rows not located; need samples (or by hand).
     Research candidates (unverified): Inter 3 / 4, Fiorentina 13, Cagliari 11 / 13, Brescia 10, Parma 6,
     Livorno 25, Vicenza 25, Chievo 31, Genoa 7, Messina 41, Siena.
     Full import 2026-12-12 (user's prints; commit 7a04815 + fixes, file 283,683 records):
     - Buffon 11133 "<Registo não encontrado>", 3 changes incl. "Criado": base persons absent from FM24 are
       CREATED by the editor on their first change, nameless (and the absent orphans too - so they were
       duplicates). identity_fm19: base persons with no identity in the FM24 save (546: absent from FM24, or
       not loaded in the save - Martins 831776) get names (FM19 save, same id; 219), nationality / birth city
       (FM19 indexes mapped by the persons both saves have; 199 / 103). merge_orphan_duplicates now also
       merges an absent orphan into a BASE person of the same name + birth date (Pirlo 1915386318 → 703963, Del
       Piero, Kallon; 22 merged) and runs after the identity records; only properties the target lacks move.
     - club lists Cafl / Coin / CSrs (reserve teams to create: Sassuolo): the port's records of the list
       before its first add (deletes, sets of old rows - Juventus income 2015-2021) → one clear; 89 lists.
     - Acireale 1101 history kept 2009 / 2010 (two FM24 rows in one season; the port's deletes of such years
       carry orde 1 / 2): deletes in three forms (orde null, 1, 2) for two-row seasons - one form applies, the
       others fail harmlessly. The "2003" the user saw: not explained yet (FM24's 2002/03 row is kept on
       purpose; the 2003/04 row = year 2004 is deleted) - check which season / division it shows.
     - PENDING, LOW PRIORITY (user 2026-12-12, check later): person list deletes FM24's rows differ on (Zé
       Maria 11135 languages PElg, Dida, Zanetti 7931 career plan) - FM24's row stays; no rule yet.
     Re-import 2026-12-12 (user): Juventus income OK. Acireale: two-row seasons gone; of the three delete forms
     orde null = Sim, orde 1 / 2 = Não → only the null form now, also replacing the port's (failed) deletes of
     two-row seasons. History ends with "2003" = the 2002/03 season (FM24 year = season end), kept on purpose.
     Buffon 11133: shown only as a RETIRED person under a new id (2002041518) - the editor's implicit creation.
     create_absent_persons: an ADDR (dcty 2 with player data) right before the first record of every base
     person absent from FM24 (not in the FM24 save, not among the Empty Database deletes): Italy 123. To test.
     Sassuolo CSrs still 2 failed deletes (the port deletes 2 FM23 rows, adds its 2003 reserve teams, then
     deletes again → the delete→clear rule leaves the list). DECISION (user 2026-12-12): back to the port's
     row deletes - clear_emptied_lists no longer called (failures of rows FM24 differs on stay: Sassuolo
     CSrs 2, Juventus Coin 5, Inter Cafl...).
     Re-import 2026-12-12: Acireale OK; Buffon now a Juventus player with his name, but empty otherwise (no
     height, birth city, not declared for Italy): absent_person_fill writes every field the file lacks from
     the FM19 save (ethnicity / hair / skin, personality, height / weight, reputations, positions, caps + PnrI
     83, attributes, heritage nation) for the 123 created persons: 2,891 records. Birth city only where the
     FM19 city index maps (122 indexes known - Buffon's 436 not): open.  User 2026-12-12: list of created persons asked
     (missing persons = urgent) → `output/2003/fm24/italy_created_absent_persons.md`. Of the 123: A 58 in the
     FM23 base (the port's game) - created; B 18 absent orphans with an FM19 name, no port re-creation
     (Fernando Couto 1108, Branca, Colomba, De Canio, Bettega...) - created; C 47 absent orphans with no name
     in any source - 41 have a port creation with the same birth date (Chiumento 837115) → dropped (45),
     Thuram 2000066836 / Redondo 2000066583 merged (3rd merge rule: surname + birth year, one candidate).
     Names of A not in the FM19 save: port's FM23 save (`fm24_identity.py --fm23-names <country>` →
     `<country>_fm23_names.json`, the FM24 person layout reads FM23 identity). File 284,617 records. To test.
     OPEN: 24 created persons without nationality, 54 without birth city, 21 without height / attributes (not
     in the FM19 save; FM23 save: port-created persons are re-keyed there and fm21_save_reader's decode is
     misaligned on the FM23 layout - a FM23 decoder would cover them). NOT CHECKED: persons in the port's
     2003 squads the file never names (the Empty Database deletes them) - needs a squad check (item 4).
     Re-import 2026-12-12 (user): Buffon complete OK (wage 55,000 = the FM19 original record, version 2636;
     relations empty: neither the port nor the FM19 XML writes them → FM17 pass); Fernando Couto OK; Thuram
     once. Redondo shown 3 times: 2002041143 (FM24 retired person) and 67230612 (FM24 namesake, 29) are both
     Empty Database deletes - gone after the merge; the file has one Redondo. Not a fault.
     FM23 SAVE READER (user: "sim", 2026-12-12): `python -m retro2003.fm23_save_reader <country>` (run before
     fm24_layer.py) → `<country>_fm23_persons.json` (base persons of the file, decoded) +
     `<country>_fm23_squad_check.json`. Layout voted on 1,255 players in both saves: header as FM19, fixed
     block +4 (positions 32, attributes 45, weight / height 123 / 125); identity as FM24 (ethnicity p+5, skin
     p+8, nation p+9, personality p+17..24, city p+25); hair colour numbering differs (not read). Contract:
     [end][start] ... [01 00 6c 07] at +38, team index at +47 (669 / 669). Tables read from the save's own
     entity tables (nation 251, city 54,689, team). Port-created persons are re-keyed in the save (matched
     by surname + DOB). Agreement with FM19 on 676 players: height 636, surname 662, positions 572.
     absent_person_fill: FM23 values first, FM19 for the rest. Squad check: 1,623 persons under contract at
     Italian clubs in the port's game; 2 the file never names (Sora: Baldini 705700, Battisti 3803033 -
     Empty Database deletes) → created from the FM23 save (ADDR, identity, contract, attributes). File
     285,697 records. Left: 13 created persons without birth city, 2 without nationality / DOB (orphans of
     group B, not in the FM23 save); 15 non-players without attributes (presidents / directors / managers:
     staff attributes not written). PENDING (relations of created persons): FM17 pass.
     Re-import 2026-12-12 (user): Baldini / Battisti at Sora, but 73 of 94 changes failed (CA on): they
     exist in FM24's default database as NON-players (Empty Database deletes them) - the ADDR does nothing →
     person type Ptyp 2 written first (as the port does for Buffon). Weight / height 0 = not set (FM23: 555 of
     1,062 players without weight, the game generates it) → not written. Filipe da Costa: no weight, not
     declared for a nation (no caps) = his state in the retro database. File 285,686 records. To test.
     STANDARD CHECK (user, 2026-12-12): after the full pipeline of a country, the import's failed changes are
     checked in the editor through the Persons / Clubs tabs filtered by errors - for every country.
     Retired numbers: LATER (user, 2026-12-12). Cren rows: rsnp person (null for Totti), rsnn number, rsnr
     reason, no date → post-2003 rows need a source (research per club); FM24 rows not located in server_db.
  6. club league history (Clhs) from 2003/04 on: delete FM24's rows - DONE 2026-12-10 (`fm24_club_history.py`,
     details in its docstring): FM24 save with every league (user, `anexos-claude/Sem Título - Football
     Manager 24.3 (todas as ligas).fm`); blocks → clubs by the port's own Clhs deletes (116 clubs, content
     match) + alignment between them for the other division clubs (170; check with half the anchors hidden:
     52 / 57 right - a wrong block only makes deletes fail). fm24_layer: 1,856 port deletes kept (FM24 rows),
     31 dropped (rows FM24 lacks), 3,040 deletes added (2022/23 rows, clubs the port never touched). Left (no
     block found, port deletes only): Chievo 1122, Castel di Sangro, Gualdo, Gela, San Marino, Pizzighettone,
     Belluno, Melfi, Meda, Montichiari, Virtus Lanciano, Vigasio, Matelica, Flaminia, Turris, Real Giulianova,
     43460739, RG Ticino. Test file `italy_club_history_test_fm24.xml` (Roma, Reggina, Ancona, Trento, Lecco,
     Monterosi). User's test 2026-12-10: Trento OK; Roma ended in 2002 (the port deletes 5 played 2002/03 rows -
     Roma 8th, real → now dropped); Ancona 2005 / 2006 and Lecco 2006 failed (2004/05-2005/06 rows mostly have
     orde 1, not in the save → those two seasons get both deletes, orde null and 1, one fails); Reggina: every
     delete failed, the port's too (its block was a content match far out of the club order - FM24 successor
     club?) → Reggina and Giulianova 1133 ("out of order") get a clear + the played seasons of that block;
     Monterosi 43269673: all failed = wrong block from the alignment (FM24 rows 2010-2023 stay: by hand).
     Rebuilt file 266,151 records; new test file with the same six clubs: OK (user, 2026-12-10) - Roma, Ancona,
     Lecco, Trento, Reggina right; failures only the expected ones (one of each orde pair: Ancona / Lecco /
     Trento 2 each) and Monterosi's 21 (manual).
     EXACT SOURCE 2026-12-10 (user: automate Monterosi-type errors and the 18 clubs without a block): FM24's
     installed database `data/database/db/2430/2430_fm/server_db.dat` (fmf. container after 8 bytes) holds the
     club league history WITH the team: table_37 (40-byte rows, competition / team index), table_24 teams,
     table_25 competitions (layout in fm24_club_history.py) - no save, no alignment. Roma = team 953 (78 rows =
     the save block), Monterosi 2010-2023, Chievo found; Reggina 1165 has no rows of its own (FM24 keeps them
     under 2000294941, Reggina 1914) → clear + rebuild as before, also Giulianova 1133 (→ Real Giulianova).
     Scope: division clubs + port clubs + every club with a 2003/04+ row in an upper competition (>= 30% of
     its later rows by division clubs: Serie A, B, C1, C2, Serie C, Serie D; Eccellenza and below not:
     `--all` would make 4,475 clubs / 33,940 rows): 838 clubs, 11,429 rows. Layer: 10,365 deletes added,
     1,930 port deletes kept. File 273,288 records; test file adds Chievo 1122 and Castel di Sangro 1118.
     Test 2026-12-11 (user): Monterosi OK; Ancona / Lecco / Trento: 2 failures each = the orde pairs (2005,
     2006), history right; Castel di Sangro: a 2021 Eccellenza row left - blank row (database 255 / 65535 =
     null in the stored row, FM23 XML form `<null id="posi"/>`...) → blank columns now written as null (247
     such rows; Castel di Sangro test OK, user 2026-12-11). User decision: lower leagues (Eccellenza and below) NOT included (no `--all`).
     Same database also holds people (people_db / pl_hist) and names (server_db name tables) - the identity
     item (5) can use it too;
  7. deletes of FM24-only persons (players that appeared after 2003). STARTED 2026-12-12 (user). FM24 save "todas as ligas"
     (389,641 person records) vs the Empty Database's 674,200 deletes: FM24's database ids end at 2002042199
     (the last delete); everything above is made by the game at start (newgens born 2007, generated staff -
     the "Pierluca Donnarumma" 2002093486 is one) and never in a database. Database persons the Empty
     Database keeps: 83 - Chinese / Brazilian officials and staff, 28 players (24 born 2005-2007: Cesaro,
     Moisa, Durakiewicz...; Robinson, Eliel, Haojie Li), 3 women (type 4), 8 empty stubs (type 5). None Italian
     of note; none is post-2003 star. So FM24-only persons are already gone after the merge (Donnarumma,
     Zaniolo, Mourinho deleted). Limit: persons of FM24's database not loaded in that save are not covered
     (people_db.dat not decoded). What remains of item 7 = ROWS that name deleted persons in lists the merge
     keeps (club favourite / disliked persons - the Cdsp pending item; legends already rebuilt on file persons).
     DECISION (user 2026-12-12): option (b) - wait for the mass check through a save after the merge (item 4)
     to see where empty rows remain; no list change now. The 28 surviving players: not deleted.
- FAILED CHANGES after the full import (user's Persons / Clubs tabs sorted by failures, 2026-12-12; Italian
  competitions without failures):
  - Clubs (Lecce 57, Inter 30, Milan 29, Fiorentina 23 ... Como 2): the port's row deletes of other income
    (Coin) and affiliations (Cafl) - FM19 / FM23 rows (Lecce: 57 Coin deletes = 57 failures, 2017-2019 FM19
    rows, version 2636) that FM24 does not have; FM24's modern rows stay. User 2026-12-12: "what does the
    2019 version do? The FM19 original prevails over the port" → analysed: the FM19 original deletes EVERY
    row of its base's Coin / Cafl in 71 Italian lists and adds none (author: empty in 2003); the port copied
    those records unchanged (2636 / 2640), so they failed in the port's own game too. Coin was also already
    cleared for every roster club by clear_finance_lists (the deletes hit an empty list). RULE
    deletes_only_lists_to_clear: a club list (Coin / Cafl / CSrs) the file only deletes from → one clear:
    Coin 38, Cafl 26, CSrs 12 lists (527 row deletes replaced). Mixed lists stay (Sassuolo CSrs: 2 expected
    failures). D'Arrigo: club 1133 = Giulianova, absent from FM24; Real Giulianova 43315321 already holds its
    2003/04 division slot → rosters json "successor" {1133: 43315321}, fm24_layer.successor_refs redirects
    every reference (41 records). File 284,876 records. To test.
  Re-import 2026-12-12 (user): D'Arrigo OK, Milan / Inter affiliations empty OK. Left: Napoli / Juventus 6
  (Coin: 5 FM19 deletes + 1 FM19 EDIT of a base row - the author keeps one income at its 2003 value: Napoli
  8,977,144 → 2,977,144); Reggina / Ancona 2 (the 2004/05-2005/06 club history deletes sent in both orde
  forms: orde 1 Sim, null Não); Como / Torino 1 (CSrs: FM19 adds + a delete of a base row).
  - ORDE DECODED: the u8 before "teams" in FM24's table_37 rows = orde (0 = null): equal on 1,934 port
    deletes (1,745 null, 189 = 1). fm24_club_history writes it, fm24_layer uses it (no double forms).
  - mixed_lists (club Coin / Cafl / CSrs lists with deletes AND adds / edits): one clear first, deletes
    dropped, a Coin edit of a base row → an add of the edited row (FM19-world dates +5: Napoli 2020-2024),
    the mod's adds kept. Reserve-team lists with an edit of a base row the mod KEEPS (1124, 43058693...) are
    left alone (a clear would remove the club's youth team). Coin 2 lists, CSrs 7. File 284,006 records.
  Re-import 2026-12-12 #2 (user): Napoli income OK; 26 clubs still failing (Cisco Roma 5, Union Brescia 4...).
  - FM19-era rows copied by the port keep <integer> entity refs inside olvl: every reserve-team edit with them
    failed, every one with <large> passed → olvl_large_refs (all records: 404 Cclu, 99 Nnat, 96 lang, 50
    competition, 48 stad, 5 Pers).
  - Port Clhs deletes kept only when the team count matches FM24's row too (Paternò 2010, Pizzighettone 2014).
  - Cisco Roma: the port clears its Clhs list → our 5 deletes skipped.
  - Not explained yet: Mezzocorona 7980357 (1 failure, only Clhs deletes; its FM24 2019 row is odd: 67 pts in
    21 games, lost / gfor blank). Two "Reggina": 1165 = the 2003 club (the mod's), 2000294941 = FM24's
    refounded Reggina 1914 (no division, history after 2003 deleted, finances cleared) - extinct? user's call.
    Ancona: only 1104 has changes (Ancona Lumignacco / Portuali Ancona are other clubs). File 284,001 records.
  - FM17 coverage measured (Italy file, 1,062 FM23 players, surname + real birth date): FM17 has them as
    PLAYERS: born <=1970 0%, 1971-74 1%, 1975-78 6%, 1979-82 35%, >=1983 91%; CA >= 140: 15 of 104. The rest
    are non-players (no hidden attributes / positions) or absent. An FM11-FM13 save would cover 1971-78.
  Re-import 2026-12-12 #3 (user): olvl <large> did NOT fix the reserve-team (CSrs) failures → FM19 copies
  (version <= 2961) of base-row edits / deletes dropped (52; structure follows FM23 / FM24, merge_rules.md).
  Mezzocorona: FM24 2017 row has -2 points (signed i16; read as 65534) → fm24_club_history reads points signed,
  -1 = blank (65535). Reggina 1914 2000294941 made extinct (user; rosters json "extinct", Cext true).
  Hidden attributes (PDcy, PDdt, PDim, PDij, PDvs) are set by BOTH mods (FM19 patch ~4-5k each, FM23 port
  16-35k each) and ~1,750-1,890 each reach the Italy file: the FM17 pass is not needed for them.
  Re-import 2026-12-12 #4 (user): Mezzocorona OK (history ends 2003 = 2002/03, correct), Reggina 1914 extinct
  OK. Left: Treviso 1 income edit (FM19 edit of a base row, no deletes) → now clear + add as Napoli; ~18
  reserve-team (CSrs) EDITS of base rows by the port itself (versions 3029 / 3507; Union Brescia 3, Virtus
  Verona 2, 1 each at Legnago, Giana, Fiorenzuola, Olbia, Latina, Turris, Virtus Francavilla, Mantova, Monopoli,
  Alessandria, Benevento, Pisa, Sassuolo) - some edits of the same kind pass, so FM24's stored row differs per
  club; effect: the youth team's league. Known residual unless FM24's CSrs rows get decoded.
  Re-import 2026-12-12 #5 (user): Treviso OK. 14 clubs left, all CSrs edits (Union Brescia 3, Virtus Verona 2,
  12 clubs 1 each). USER DECISION (a): accepted as a known residual. Italy's club tab is done.
  - Persons: created persons (Buffon, Ekong, Couto, Berlusconi...) got deletes / sets / clears of FM19 /
    FM23 base rows on lists that start empty → drop_ops_on_empty_lists (ops before the first add of the
    list, created persons only): 7 sets, 21 deletes, 312 clears dropped. Base persons in FM24: language
    deletes FM24 differs on (Zé Maria, Dida, Pincolini: pending low priority); Giraldi 1403533: non-player
    history clear (Pnph) - a clear of an empty list seems to fail sometimes; D'Arrigo (created, 2 fails, no list
    op): cause unknown - needs the editor's detail.
- NATION TABLES (user 2026-12-12: "the FM23 port does not adjust Italy's transfer values / weekly wages?"):
  confirmed - the FM19 original has 19 sets for Italy (NTRv 8, NWGv 11: 191-200 transfer 85M → 55M, wage
  245,000 → 100,000), the port none. nation_table_records writes them in FM24 form (table type 10, olvl =
  FM24 stored value from reference/2003/nation_tables/italy.json, copied from the 2001/02 project's editor
  readings). File 285,365 records. To test (transfer / wage screen of Italy).
  Audit of FM19 non-person records the port lacks: NTRv 213 / NWGv 207 (all nations), Tchl 628 (national
  team competition history deletes; Italy 18 - FM24's post-2003 national rows, World Cup 2006 etc., stay),
  Tcap 6 / Tvcp 5 (national captains nulled; Italy 1 each - FM24's captain is an Empty Database delete),
  club finance fields Ctbu / CMWE / Crmb / Ccba / Crep of 36 non-Italian clubs. NEXT candidates: national
  team history (Tchl) from FM24's rows like the club history; other countries' nation tables need their
  FM24 values (editor readings) per country.
- Orphans: FM19-base Totti (12230) is not in the FM23 base; his 131 FM19 records in the FM23 file apply to
  nobody; the FM20 port re-created him (uid 3965281820113271952) without history, weight, wage... ~1,810 FM19
  persons are orphaned this way (2,556 orphan base persons in the FM23 file). Match FM19 → re-created by
  birth date (+4) alone: 441 of 1,141 unique (Totti right) → names from the FM19 save needed.
- FM24 editor opens the FM23 .fmf (warning "base de dados antiga") and the FM19 .fmf: records unchanged, only
  header, nmcl → number_colour, FM19 kit colours red/blue swapped, 4 created-club refs renumbered. Dates NOT
  shifted: the porter shifted them in the XML text each year (2,595 of 2,666 persons +4 years FM19 → FM23 with
  the FM19 record version kept). (First plan "FM23 .fmf as base + separate layer XML" dropped: the user opens
  XMLs over the default FM24 database → one file per country, port records + layer.)
FM13 REPLACES FM17 as the late overlay source (user, 2026-12-13): wider coverage of 2003/04-era players (FM17 had born <=1970 0%, 1971-74 1%, 1975-78 6% as players). Scope = ALL fields suggested for the FM17 pass (merge_rules.md tables + hidden attributes + job preferences / future coaches), not only personality and relations; FM13 installed (game + editor); save / database reader not written yet.
FM13 decisions (user, 2026-12-13): (a) FM13 REPLACES in every REPLACE field above (personality, positions, feet, preferred number, birth-date fix, staff attributes) - as planned for FM17; ADD fields as above. Hidden attributes (PDcy, PDdt, PDim, PDij, PDvs): FM13 value REPLACES the FM19 / FM23 one - those come from the original 2003/04 mod, taken from CM 03/04, where many values are inflated for FM. Persons absent from FM13 keep the current values.
In-game minimum checklist (reusable per country): `docs/checklists/ingame_checklist_2003.md`.
Merge 2026-12-14 (user): "Serie A 19, Serie C Girone B 21" - Perugia 1157 stayed in Girone B: the orphan filter (persons the port re-created, italy_orphans.json) dropped every record whose uid matched, any table; orphan PERSON 1157 = CLUB 1157 → Perugia's Cdvi and 43 other club records lost. Filter now person records only (table type 1); rebuild: only club 1157 changed (40 → 84 records). File 284,016 records. To test.
Failed changes after that merge (user, 2026-12-14): clubs = the 15 accepted CSrs residuals (Union Brescia 3, Virtus Verona 2, 13 x 1); Perugia gone from the list. Persons: 'Kishan Raj' 2002042212 (88) = FM19-base 956682, port type 5, kept by the 'alive in the FM19 save' exception on a misaligned save record (DOB 1900, three persons' names) and created → exception now needs a real birth date: delete instead (216 type-5 deletes). The other ~20 persons (1-5 each: Martins, Coe, Dida, Seedorf, Tare, Zé Maria...) = language list (PElg) deletes / sets on rows FM24 holds differently, plus P2ni deletes (Martins, Montezine) and one career-plan delete (Migliaccio) - the low-priority item. File 283,925 records.
In-game check 2026-12-15 (user, `reference/2003/ingame_checklist_italy.md`; Serie A + B loaded; '?' = not checked; save `anexos-claude/Sem Título - Football Manager 24 (Itália - teste de merge).fm`): league sizes, squads, ages, Roma history, first matchday OK. Fixed: (1) Fernando Couto twice - absent orphan 1108 had no name at merge time (FM19 names written later) → merge_orphan_duplicates reads FM19-save names + 4th signature (shown name + birth date): merged into the port's re-creation. (2) Juventus legends Marchisio / Chiellini / Pirlo / Barzagli / Bonucci → LEGEND_MIN_AGE 25 (file birth date, game = real + 20): the row's person or its re-creation under 25 in 2003 → delete; a row without a person or whose FM24 person outlives the merge = namesake, untouched (Paolo Rossi). 187 legend / icon rows deleted. OPEN: Chiellini (831079, Livorno, 75 records, Empty Database delete) is NOT in the game (no person carries the file's surname) - cause unknown; wages: the port's 2961 layer raises FM19 wages x2.5 median (228 persons: Montella 49,500 → 175,000, Chivu 140,000) - FM19 vs port, user decision; Mancini history (Roberto 12523: Pnph cleared, nothing added; player history = FM24 real years) - details asked; club favourite persons (Cfvp) still FM24's (Pirlo, Bonucci at Juventus) - item 7 decision (b). Merged save: persons re-created by the merge get NEW ids (2002042xxx), so a mass check must match by name + birth date, not uid. File 283,645 records.
2026-12-15 (user): LEGEND_MIN_AGE REVERTED (a player under 25 may already be a club legend - alternatives to propose). WAGES: FM19 original (user decision) - the port's last Pcwg differing from the FM19 XML's last one → a set to the FM19 value (238 persons: Montella 49,500, Chivu 40,000); the port's value only where FM19 has none. ID check (user: ports kept the original ids - conflicts person/person and person/club): fm24_layer filters now all test the table type; person/person: 986 file base persons also in FM24 have the same surname in FM24 (1 spelling: Bojinov/Bozhinov). Mancini (Amantino, Roma): Venezia row in 2001/02 Serie A (13 apps) = the FM19 original's own error (real: 2002/03 Serie B, 13 apps 0 goals, from January 2003); his 2001 loan row is club 104776, named Coritiba by the FM19 mod (Wikipedia: Portuguesa / São Caetano loans in 2001).
Merged editor check 2026-12-15 (user): Ancelotti, Quagliarella, Galliani, Chiellini absent; Nedved only as a retired person 2002041317 (the editor's nameless stub, Buffon pattern). Two causes: (1) persons FM24 retired under new ids (Chiellini, Quagliarella, Nedved: not in the FM24 save) but listed among the Empty Database's deletes got no ADDR → create_absent_persons now creates every base person absent from the FM24 save (347 ADDR, was ~123; fields filled from the FM23 / FM19 saves: 18,160); (2) non-players without a person type (Ancelotti, Galliani) are not re-created by the merge → ptyp_first writes Ptyp 1 first for base persons with non-player data (ND*, PCJO, N* reputations) and no player data (136). File 297,052 records. To test: the 89-person screening list `output/2003/fm24/italy_missing_after_merge.md`.
PERSON CHECK (user 2026-12-15, option 1): fm24_layer.person_check prints, at the end of every build, the persons the merge would not have: (1) changed, not deleted, absent from the FM24 save and without an ADDR before their first change; (2) deleted by the Empty Database, alive in the port's game (FM23 save type 1 / 2, else FM19) and whose first change is not the person type. Both lists must be EMPTY before an import. First run: (2) found 8 coaches / presidents with only a contract change (Ballardini, Cellino...) → ptyp_first gives Empty-Database deletes without data their type from the port's game (1 non-player, 2 player; 16 deleted / 5 stub left out - the merge drops them as the port's game did). Italy: Ptyp 1 added 145, Ptyp 2 added 307; both lists 0; file 297,073 records.
Re-import 2026-12-15 (user): Chiellini, Quagliarella, Ancelotti, Galliani OK. Nedved twice: 2002042462 (the file's 8440, created, player, 30 - right) and 2002041317 'Pavel Nedvěd', retired person, 5 changes = FM24's retired person (in the Empty Database's delete list, never named by the file; the file's only other mention of 8440 is the Juventus legend delete) - its 5 changes asked to the user. Answer: 5 x 'Removido', success = the Empty Database deleting it; the editor lists it until the data is saved / reloaded, gone in the game (same as Redondo 2002041143, 2026-12-12). RULE: a retired-person duplicate whose changes are only 'Removido' is an Empty Database delete, not a fault.
ITEM 4 STARTED 2026-12-15: `merged_check.py "<merged save>" <country>` → output/2003/fm24/<country>_merged_check.md. Reads the day-one save on the merged database (user: Italy, all divisions; user confirmed Chiellini, Ancelotti, Nedved, Couto OK in it). Matching: uid, or old id in the uid's high half (the merge re-creates a person as old id << 32 | new id: Nedved 8440 << 32 | 2002042462), or name + birth date; a raw trailer search covers the walk's false trailers at the table's start (Maldini 45, Baresi 52, Tassotti 68 were read as missing). Deleted persons keep a nameless record: 'present' needs a live (named) record. Italy result: 9,830 live persons; missing 11 (7 SV Mattersburg players - Austria not loaded; Raimondi 7986841 Gallipoli, Bracaloni 2763 Savona, L. Vitiello 836982 Melfi; 1 nameless port creation at Sampdoria) - asked to the user whether they exist in the merged editor (game pruning vs import); duplicates 9 pairs, ALL from the port itself (both uids live in the port's FM23 save): Baiocco, Garilli, Masiello, S. De Angelis, Servi, Bolzan, Proietti, Iori, Morgia - rule asked to the user. Not yet: type, club / contract, squads, club lists (next steps of item 4).
User 2026-12-15 (merged editor prints): Raimondi 7986841, Bracaloni 2763, L. Vitiello 836982 and Gregoritsch EXIST in the merged database (changes OK) - pruned by the game at start: Gallipoli / Savona are in no loaded division, Mattersburg is Austrian (not loaded); Vitiello (Melfi) gets reputation 0 / weight 0 from the port's own 2640 layer (FM19 save: weight 73) - low priority, port data. RULE: a person missing in the game but present in the merged editor = game pruning, not an import fault.
DECISION (user 2026-12-15): port duplicates are MERGED. fm24_layer.merge_port_duplicates: same first name + surname + birth date, neither deleted → the person with more records is kept, the other's missing properties move to it, its creation record goes, references to it name the kept one. Italy: 10 (the 9 of the check + Morgan Egbedi, two port creations born 1/1/2000); base copies dropped (Morgia 3803724) are all Empty Database deletes. File 296,639 records; to confirm in the next merged save (merged_check.py duplicates = 0).
FM13 PASS STARTED 2026-12-15: the user's FM13 save (`anexos-claude/Sem Título - Football Manager 2013 (Todas as ligas).fm`) is ENCRYPTED (container 'afe.', each file [16][16][16-byte block][cipher]) - not readable. The FM13 install's database (data/db/1330/*.dat, 'tad.' + zlib) is not, and holds every person (no game pruning): `fm13_db_reader.py <country>` → output/2003/src/<country>_fm13.json. Decoded: names, birth date, nation, personality (9-byte table, FM17 order), positions, feet, hidden attributes (70-byte player table) - field order by correlation with the FM19 save (3,117 matched persons); TO CONFIRM in the FM13 editor (Totti / Pirlo; Totti's adaptability reads 0). Italy: 409,443 FM13 persons decoded, 2,521 file persons matched (2,135 with personality, 1,752 player data); 577 not found - mostly retired before 2012 (lower-league players born ~1970, presidents). Not decoded yet: staff attributes (ND*), preferred moves, relations, achievements, preferred number, second nationality, job preference, career plans; not applied to the file yet.
FM13 mapping CONFIRMED by the user (FM13 editor, Totti / Pirlo, 2026-12-15; Totti's adaptability is 0 there too). APPLIED: fm24_layer.fm13_records - REPLACE of personality, positions, feet, hidden attributes (PDdt, PDcy, PDim, PDij, PDvt) and the birth day on a first name + surname + year match (106; review list output/2003/fm24/italy_fm13_birth_dates.md - FM13 mostly right: Mancini / Miccoli / Bothroyd; Igli Tare the file right). Italy: 2,390 persons, 51,165 values written, 28,217 older records dropped; file 319,587 records. Staff table found (42-byte records, Ancelotti 20178) but the FM19 correlation is weak (329 staff matched) → FM13 editor values of Ancelotti asked to the user; relations, preferred moves, preferred number, achievements not located yet (Totti's FM13 editor values asked). DECISION (user 2026-12-15): the FM13 birth-day rule applies to ALL 106 (Igli Tare included). FM13 editor prints of Ancelotti (staff) and Totti (relations, moves, achievements) 2026-12-15 → decoded: staff record = FM17's staff byte order - 23 (all 28 values exact; 0 = not set → not taken; CA/PA in the person record [index][01][rep x3][CA][PA]); preferred moves = u64 before the first-name id (FM21 bit list; Totti's 5 exact); relations = list at birth date +19 ([table][kind][level][extra 79 = permanent][u32 index]; persons by person-table index, clubs by the server_db club table, SI ids = FM24 ids: Roma 1100, Inter 1135, Juventus 1139, Lazio 1140). APPLIED: staff attributes + staff CA/PA (89 non-players, game type 1), preferred moves (union, 792 persons). Birth-day fix now compared with the file's date before the pass (the reader matches the built file). RELATIONS (user 2026-12-15): persons NOT taken (2012 relations clash with 2003/04, merge_rules (b)); clubs APPLIED - fm24_save_relations.py reads FM24's club rows from the 'Todas as ligas' save (16-byte entries, club table Roma 741 → 1100): Italy 1,145 favourite + 251 disliked added, 222 level sets on FM24 rows, 523 equal, 93 already added by the file, 1 own-club dislike left out; base persons absent from the save (301, retired / pruned) get adds - a duplicate row is possible there. ACHIEVEMENTS (user 2026-12-15) APPLIED: FM13 'Feitos' table found in server_db.dat (tagged records, SI ids; Totti's 25 rows = the editor list, same order). Added to the FM19 rows where the layer rebuilds achievements (persons with an FM19 block), same cutoff (before 1 July 2003), only (team, competition, year) FM19 lacks: Italy 432 rows (Totti: Serie A 4th 1998, Euro qualifying 1999, World Cup qualifying 2001). 37 FM13 rows differ from an FM19 row only by one year (season convention or a real next title) - added, check in the editor. PREFERRED NUMBER not located: squad number = byte after the contract start date ([start][00][19][squad], Totti 10, De Rossi 16, Giovinco 12, user prints); the preferred number (De Rossi 10, Giovinco 10, Anelka 39) not found anywhere: person record, contract block, statistics over 20,000 players, the tagged tables of server_db, id / index cross-references in people / server / client / basic_people, and lang_db.dat (169 language sections of translated names, zlib after a [language id][offset] table). NOT APPLIED yet: preferred number, achievements, second nationality, job preference, career plans (not located).
PENDING, FUTURE (user 2026-12-15): Mancini (Amantino, Roma) history errors of the FM19 original itself - Venezia 2001/02 Serie A should be 2002/03 Serie B (13 apps, 0 goals), the 2001 loan row is Coritiba 104776 (real: Portuguesa and São Caetano, ids to confirm in the editor), 2000 Atlético Mineiro 18 apps (Wikipedia 20). Same kind of check for other persons later.
PENDING, MEDIUM PRIORITY (user 2026-12-15): legends / icons keep the current rule (joined the club from 2000/01 on → deleted); to adjust later (alternatives: seasons at the club up to 2002/03 - legend >= 5, icon >= 3; exceptions per club). DECISION: club favourite persons (Cfvp) follow the SAME rule as legends / icons (user: one decision for the three) - needs FM24's Cfvp rows located (not decoded yet).
(Old) FM17 pass: left out of the first 2003/04 flow, done at the end (user, 2026-12-06). Add/replace rules
for every overlay source: `docs/rules/merge_rules.md`. Required fields so far (user, 2026-12-10, Totti pilot):
hidden attributes consistency PDcy, dirtiness PDdt, important matches PDim, injury proneness PDij, versatility PDvs
(user 2026-12-10) (not decoded
in fm17_save_reader.py yet).
Open: Pcti/Cdvi ownership in split pass 1 reads every layer (a last null keeps an earlier layer's value) -
use the last record / the save's club lists; comp_names.json for 2003; rosters FM23→FM24.
FUTURE COACHES 2003/04 (user 2026-12-15, the 2001/02 rule on FM13 + FM24; all 5 recommendations approved): fm24_layer.future_coaches. FM13 club job decoded (contract [02 ff 00x6][start][00 19][squad][00x7][person index][team index][job]; FM17 codes: Totti 1, Ancelotti 16). 2003/04 players with an FM13 coaching job (17 = player-manager counted, Davids) born <= 1973 → A: Ptyp 3 + FM13 staff attributes + staff CA/PA + job preference 20; younger → B (preference); other jobs → C (preference); no FM13 job → FM24 2023 job (fm24_save_relations.py writes <country>_fm24_jobs.json, FM24 uid = SI id: Pirlo / Nesta / Gattuso 16) → B / C preference only; 2003/04 non-players → S (FM13 job preference). Codes 21 / 5 and FM13 staff without a club left out. Italy: A 125, B 209, C 83 (186 from FM24), S 60; file 330,423 records.
FM13 zeros (user 2026-12-15, Totti seen in FM24: adaptability 1, empty positions 1): personality and position 0 now written as 0 (the game draws the personality value at start; position 0 shows 0).
DAYS IN CLUB / NATION (user 2026-12-15, Pirlo seen in FM24: United States 1,091, Juventus Next Gen 335, Fatih Karagümrük 353 - FM24's own post-2003 values, the file wrote nothing): fm24_layer.days_in_nation_clears empties Pdcn for every 2003/04 person (game type 1 / 2) the FM19 original does not already clear (FM19: 568). Italy: 629 clears, file 331,052 records. How the game fills an empty list: to check in game.
REVIEW 2026-12-16 (user prints after the 16/12 import): FUTURE COACHES group A now requires FM13's staff CA / PA (Davids had 3 staff attributes, no CA / PA; FM13 staff records with CA / PA average 12.8 attributes, without 4.4) → Italy A 78, B 259, C 83, S 67; file 333,310 records. GOALKEEPER: FM13's value kept as it is (Totti GK 1, user). Failed persons: Buglio = job edit on club 6100166 (FM23 base club, absent in FM24; as D'Arrigo 1133); Conte / Gemiti = language row edits (PElg lsop 1, FM24's row differs; file: 47 edits, 22 deletes). Panucci achievements: the 'R. Madrid C' Champions League 1998 row is team 1738 in BOTH FM19 and FM13 (source data); the FM13 rows one year off FM19 are real other seasons (LaLiga 4th 1998 next to the 1997 title). Lanzaro / Curci: matched since the widened FM13 / FM19 matching (history, relations, ambition written).
2026-12-16 (user decisions): (1) CLUB CHECK = HIGH PRIORITY manual item: fm24_layer.club_check lists the persons whose last Pcti names a club absent from FM24 (club ids of the FM24 database dumped by retro2003.fm24_save_relations → output/2003/src/fm24_club_ids.json, 47,226 clubs) → <country>_absent_clubs.md. Italy: 17, all Valenzana 6100166 (Buglio + 16 players). (2) Champions League rows of team 1738 (Real Madrid C in FM24) → Real Madrid 1736 in the rebuilt achievements (FM19 + FM13 both carry 1738; Italy 1 row, Panucci). (3) FM19 pairs by surname + first name + day / month, any year, both sides unused / unmatched (fm19_match.loose_matches, identity from the built country file): Italy 61 (Pirlo, Del Piero, Pazzini, Lippi, Materazzi, Della Valle...), review list output/2003/fm24/fm19_loose_matches.md (REJECTED (user) rows stay out); 1,768 Italy persons with an FM19 counterpart; file 334,144 records.
2026-12-16 (user): Valenzana's 17 persons → free agents (free_absent_club_persons: 26 contract records, 1 relation row dropped); CLUB CHECK 0. FM19 loose matches: Carmine Esposito rejected (FM19 person born 1955, file 1973), the other 60 accepted (Bettega: same id, the port's year off); 60 pairs. Roma manual edits (roma_att.xml): extra edits beyond attributes = Lanzaro (hidden, weight, personality, positions, squad number 55, a move, favourite clubs), Curci (ambition, weight 90, hidden, club relations), Longo (positions), Tomic (long name cleared); none in the file since the csv was deleted (user, FM07-08 first) - Lanzaro's / Curci's values equal FM13 / FM19's (sources), except number 55 and Curci's weight (FM19 95). File 334,117 records.
2026-12-16 (user): the Roma manual edits had become the default of the user's editor database (an attribute the file does not name keeps the edited value). Decision: write every attribute of Roma's players from the FM23 save, then the FM13 pass (not FM19: attributes come from FM23, merge_rules). fm23_save_reader now also decodes the port-created persons (surname + birth date, 1,885 of 1,915 → <country>_fm23_created_persons.json; De Rossi, Aquilani, Zotti...). attribute_reset: 59 players, 1,040 attributes; the 1,069 edited attributes all covered. File 335,104 records.
2026-12-16 (user): FM07-08 overlay decisions - hidden attributes from FM07-08 even though 4 years older (Maldini injury proneness 17); personality only where FM13 has none, partial = only the fields FM07-08 names (Maldini keeps FM13's); coaches and directors too. Matches: 869 by id, 368 by surname + birth date (review list). Italy: 278 persons filled. File 335,655 records.
2026-12-16 (user): FM07-08 surname + birth date pairs (98) accepted as reviewed; a wrong pair found later is marked REJECTED in italy_fm0708_matches.md (the reader keeps it out).
2026-12-18 (user's notes, italy_fm24_final_att_manual_update.xml): (1) history - the FM19 save's block of a person the FM19 base holds as a stub (Ptyp 5) and the MadScientist revives is another person's (Kaka had Pirlo's career, Pirlo a Milan reserve's, Del Piero a Udinese player's, Baggio a Brescia player's; 11 of 13 contradict the XML rows). Fix (user: start with histories): fm19_lost_fields.stub_history replays the FM19 XML's Plhs operations on an empty list (the whole career, the stub has none) → compare json 'xml_history', used by fm24_layer instead of the save block (14 Italy persons). The other 803 FM19 save blocks spot-checked plausible. (2) positions (user): every player the file gives positions gets all 14, 0 where no source names one (positions_complete: 994 players, 9,909 values) - Rui Costa's centre-back value was FM24's, Emerson's / Nakamura's the editor default of a created person. File 345,776 records.
2026-12-18 (user): applied A - injury proneness (PDij) from FM07-08 over FM13 where FM07-08 has it (FM13 = 2012, veterans inflated: Buffon 17 → 10, Nesta 19 → 9; the other hidden attributes - versatility, consistency, dirtiness, important matches - stay FM13's; 345 persons); C - a favourite / disliked club row the file adds for a club FM24 already holds is dropped (Del Piero / Juventus; 5); D - FM07-08 matching by birth date + first name and similar surname, or common name (Cafu de Morais / de Moraes, Fernando Couto, Guly do Prado, Sereni; 6 pairs, flagged in the review list); E - POSITIONS_FROM_PORT exception list, Mancini (Roma) keeps the port's positions. B (FM13 club relations decoding) later. File 345,763 records.
2026-12-18 (user: B): FM13 relation entries end with a reason byte (0-10), not always 0 - fm13_db_reader rejected every list holding a non-zero reason (Buffon, Kaka, Nedved, Del Piero, Zambrotta, Coloccini... had none). Now read (reason kept in the json, not written): 1,752 Italy persons with relations (was 1,211), no other FM13 field changed. Build: FM13 clubs 1,763 Pfvc + 387 Pdsc added, 904 same as FM24, 281 FM24's level kept. Note: FM13 relations are 2012's (Zambrotta favourite Milan, Nedved dislikes Roma) - clubs taken by the rule of 2026-12-15. File 347,693 records.
2026-12-18 (user): capture and apply the attribute edits of italy_fm24_final_att_manual_update.xml (62 players: Roma 27, Milan 25, Juventus 10; 1,619 values incl. Astori CA 73 → 95) → reference/2003/manual_edits/italy.csv, applied last (all 1,619 are the file's last value). FM13 relations describing 2012 (Zambrotta favourite Milan, Nedved dislikes Roma) kept: they make a more realistic future scenario. File 347,720 records.
2026-12-18 (user): the 4 FM07-08 surname-variant pairs accepted (Fernando Couto, Guly do Prado, Cafu de Morais / de Moraes, Marco Sereni / Serena, same birth dates).
2026-12-20 (user's notes on the Inter / Juventus manual round, all proposals approved):
- Edits of italy_fm24_final_att_manual_update.xml (2026-12-20: 48 players, Inter 33 / Juventus 15) added to reference/2003/manual_edits/italy.csv: 1,195 new values, 663 replaced; csv 2,814 values of 110 players, all the file's last value.
- Weight 0: the port writes Pwes 0 (odvl 55 / 120 / 0) - Kallon, Martins, Biabiany without weight; dropped in port_record (259), FM24's value stays. Missing height / weight of port-created persons (Cristiano Zanetti, Beati): FM13 location not found (people_db person / player records, basic_people_db: no byte correlates with ~1,000 known heights); waiting for the user's FM13 editor values of Totti / Buffon / Del Piero as anchors.
- Empty histories (Kily Gonzalez, Buruk Okan, Helveg: base persons cleared, no FM19 / FM23 block - retired in those bases): FM13 player history decoded (fm13_db_reader.player_history: pl_hist_index / _id / _dt, raw, 30-byte rows, FM ids, real season years), 2,486 Italy persons; used after the FM19 and FM23 blocks: 108 persons written back. Still without rows: 98, mostly youths born 1986+ (no career before 2003 - correct).
- Port-created persons FM24 already holds (ADDR under a base id the Empty Database deletes: 277, Obafemi Martins - FM24 career to 2020, non-player history, later achievements): Plhs / Pnph / Pacl cleared right after their Ptyp (existing_created_clears), the port's clears / deletes of those lists dropped.
- Farinos: FM07-08 CA 126 / PA 150, FM13 CA 92 / PA 130 (basic_people_db.dat: [u16 CA][u16 PA]... before the trailer; Totti 150/160, Buffon 160/170).
- The user's two rule-of-thirds practices documented in merge_rules.md (not automated); the Helveg practice not recorded (user).
File 354,997 records, PERSON / CLUB CHECK 0.
- Height / weight (2026-12-20): FM13 field found on the user's FM13 editor values (Totti 180 / 82, Buffon 190 / 80, Del Piero 173 / 73): people_db.dat player block [u32 person index][02]... +39 u16 weight, +41 u16 height (fm13_db_reader.heights_weights; 314,470 blocks; 255 of 410 Italy heights = FM19's, most others 1-2 cm off; 2012/13 non-players - Brunner, Jancker, Longo - have none). FM07-08 covers far less (a change file: ~11,000 persons; of the created persons without a value 12 heights / 156 weights vs FM13 67 / 777; where both have one, 6 / 8 heights and 89 / 137 weights equal). DECISION (user): FM13 first, FM07-08 where FM13 has none, only for persons the file creates and writes no value for. Italy: 63 heights, 796 weights filled (Cristiano Zanetti 180, Beati 76); FM07-08 review list +1 row (Diomansy Kamara, height / weight only). File 355,856 records, PERSON / CLUB CHECK 0.
- Height / weight, same day: DECISION REVISED (user) - FM07-08 first, FM13 where FM07-08 has none (2007/08 closer to 2003/04, more realism). fm0708_fill: FM07-08 over FM13 on 180 heights / 255 weights of matched persons (written only where the file creates the person with no value: still 63 heights / 796 weights). FM07-08 review list 103 → 176 rows: 74 name + birth date pairs whose only use is height / weight (Adriano, Luca Toni, Cassano...). File 355,856 records, PERSON / CLUB CHECK 0.
- Height / weight divergences (user, 2026-12-20): a doubtful value takes the FM version's value closest to the real one (Wikipedia), not the Wikipedia value itself. Vives (Wikipedia 1.78): FM19 / FM23 178 (FM13 180, FM07-08 166); Sedivec (1.81): FM23 181. Jiranek / Adriano: FM13's heavier weight = ageing, FM19 / FM23 values kept. All four already written that way (file values, the fill does not apply) - nothing changed.
- FM07-08 review list (user, 2026-12-20): height / weight pairs listed only when the value reaches the XML - the reader leaves height / weight out of its review rule; the build appends a section "Height / weight written from FM07-08" (fm24_layer.fm0708_body_review; REJECTED marks there read back by the reader). Italy: main list 102 rows (Kamara out), height / weight section 20 rows (19 weights, 1 height). File 355,856 records, PERSON / CLUB CHECK 0.
- FM07-08 height / weight pairs checked on the internet (user, 2026-12-20): all 20 the same person (name, birth date, clubs) - none rejected. Six weights where FM13 is closer to the published one (aggregator sites) put in the manual edits csv as FM13's value: Ghomsi 78, Tognozzi 74, Moro 65, Minelli 76, Gragnaniello 78, Danilevicius 81. File 355,856 records, PERSON / CLUB CHECK 0.
- Obafemi Martins missing in game (user, 2026-12-21): FM24 holds his player retirement 30/6/2023 (PErt, editor 'Reformas'); the merge re-creates persons kept under an FM24 id with FM24's list rows, the date is before the game start → retired. 715 persons under an FM24 id had no retirement clear from the port (285 absent from the FM24 save - Martins' profile; 67 players in 2003/04 who are FM24 coaches - Inzaghi, Legrottaglie, Galante...). DECISION (user): retirement list cleared for all 715 (fm24_layer.retirement_clears, after Ptyp); empty FM24 lists give 'Lista limpa' failures (noise). File 356,571 records, PERSON / CLUB CHECK 0. Same cause, open: FM24 languages (PElg - Martins: Chinese, German, Russian, Spanish from his later career) and favourite clubs of persons absent from the FM24 save (Martins: Inter twice - favourite_club_duplicates reads the FM24 save, which lacks them).
- A / B (user, 2026-12-21): languages (PElg) cleared for every person under an FM24 id (1,425 - the port's / FM19's rows written after stay; Martins' Chinese / German / Russian / Spanish came from FM24); favourite / disliked clubs cleared for those absent from the FM24 save (375; Martins had Inter twice). One function: fm24_layer.fm24_list_clears (retirements, languages, clubs). Relations > Others (Phgn, home-grown nation) of Martins = the port's Italy row, kept.
- Wrong careers (user, 2026-12-21: Fabio Cannavaro had Hernan Crespo's - River, Parma, Lazio, Inter): FM19 save history blocks have no pointer from the person and are aligned by anchors (fm19_save_reader.align_history); Crespo's block (last club Inter 2002) anchored on Cannavaro (Inter 2003). Every FM19 / FM23 block is now checked against FM13's player history (the person's own id): fewer than half of its (season, club) rows matching FM13's in the seasons both have → FM13's rows written (fm24_layer.checked_block). Italy: 48 persons (41 + 7; Cannavaro → Napoli / Parma / Inter, Nesta → Lazio only, Bonomi, Della Morte, Handanovic...). 31 FM19 blocks have no FM13 history to check (Di Biagio, Montero, Pagliuca, Dahl Tomasson...): spot-checked, careers right. File 358,843 records, PERSON / CLUB CHECK 0.
- Block check refined (user's print 2026-12-21, Handanovic got FM13's 2002 Slovan / 2003 Domzale 7 apps): FM13 is often one season later than FM19 → the match is taken at the best shift (0, +1, -1); and FM13 rows are written only before the retro season (its 2003 row holds the 2003/04 games; the FM19 blocks end in 2002) - also for the FM13 fallback of persons with no FM19 / FM23 block (Helveg: 2003 Inter row gone). Italy: 34 + 5 blocks replaced (Cannavaro, Nesta...), Handanovic / Jaime Gonzalez back to FM19. Martins' languages: none left (OK, user). File 358,606 records, PERSON / CLUB CHECK 0.
- Rule of thirds v3 (user, 2026-12-22; manual calibration, documentation only) recorded in merge_rules.md, replacing the two practices of 2026-12-20 and the user's v2: thirds rounded up, then ±1, then a cap of 3 points from the reference; FM13 as the reference, FM07-08 for the higher-value list of players born up to 1983; leadership, strength, jumping and balance added to that list; flair above the reference by age; no CA compensation. No comparison of the 2003 base with FM07-08 used as evidence (user: the 2003 base comes from CM, other criteria).
- CA / PA rule for players aged 14-18 (user, 2026-12-22; manual calibration, documentation only) recorded in merge_rules.md.
- Italy rebuilt without the user's manual edits (user, 2026-12-22: "simplesmente os valores da db original"): `fm24_layer italy --no-manual-edits` skips the rows of manual_edits/italy.csv captured from an editor XML (2,814); the 6 weights stay. No visible attribute differs from the port; FM13 / FM07-08 overlays kept. 135 of the edited attributes (25 players) have no record in the file: FM24's value, or the user's edit if the editor database holds it. File 358,471 records; the build with the edits kept as italy_fm24_final_manual_edits_2026-12-21.xml.
- Spain, first build (user, 2026-12-22). Split 4,685 persons; divisions reference/2003/rosters/spain.json (target = FM23 day-one lists for the top four, FM24's list + the port's moves for the Segunda Federacion). FM19 loose matches +52, no Italy match changed. Fixes the run needed: (1) fm24_identity: city index table not found from Spain's own pairs (the port changed 8 of its 9 cities) → another country file's pairs; anchor search faster; Italy's json identical. (2) fm23_save_reader squad check: base persons only - port-created persons are re-keyed in the save and came out as missing (13 of 15; 8 with an undecodable identity "born 1864"). (3) fm24_layer.future_coaches skipped while the FM13 json does not exist (first build). (4) COPIED_PERSONS: Luis Enrique 1123, duplicated (property COPY) and deleted by the port, was lost → kept under the base id. (5) SAME_PERSON: Figo, Canizares, Angel Cuellar, Alberto Lopez were twice at the same club → merged. File 291,876 records, PERSON / CLUB CHECK 0, no visible attribute differs from the port.
- Spain, not done: possible duplicate Miguel de las Cuevas (3390287558707944648 / 2110168175268503564, same club and birth date); 2022/23 rows of competitions 68, 1301422, 1301423 by hand; captains, retired numbers.
- Spain, second build (user, 2026-12-22): Segunda Federacion ids 2000099903-07 confirmed in the editor (COMP_NATION; none in the 2001/02 MASTER). That alone did not bring in the 4 foreign players: the split knew a club's nation only from player-history rows → the "target" lists of reference/2003/rosters count too (2003 profile): 30 persons more, none in Italy's file. The ids also brought six clubs the port puts in the Segunda Federacion (814834, 4212316, 109013, 59147824, 6703592, 67243421; no name in our tables) → left out (null), to keep the lists the user checked. Miguel de las Cuevas merged. Name matches: same name / surname and birth date accepted (user). fm19_match keeps a loose pair of the last run while its person is in a built file (the build writes FM13's birth day: Raul Garcia lost his pair). File 293,470 records, PERSON / CLUB CHECK 0.
- Scale of the FM23 save's attributes against the port's own values (Spain): within 1 point for 80-99% at CA 100+, but the save lowers a player whose attributes exceed his CA: Messi (CA 115) acceleration 22 → 16, pace / agility 18 → 14, stamina 14 → 10. Copying the save needs a per-player correction (Messi about +4).
- Spain, third build (user, 2026-12-22): 293,523 records, +53 against the second, none removed. (1) Segunda Federacion II and V equal to the user's prints. (2) Competition history: the user's editor export (reference/2003/comp_history/spain_2022-23.xml, 7 rows: 67, 68, 1301422, 2000048840 / 44 / 46, 2000099903; its Primera row = the one rebuilt from the league history, now written once) + the 2021/22 rows of 2000048844 / 46 and 2000099903-07 read from the FM24 save (spain_save_rows.json; team table agrees on 83 of 83 known rows).
- Correction to the scale note above: the save's CA-weighted attributes are 5 x editor + d, one d per player (Messi -22, the same on pace, agility, stamina, strength), so the editor value is recovered exactly, except those cut off at 1-2 (Messi marking, long throws: at most 4, written 4). Of Spain's 75 players with 20+ unnamed attributes, 37 give a single d, 7 several, 31 have no named attribute to read it from. Unnamed attributes are FM23's own 2022 values, not 2003 ones.
- Spain, fourth build (user, 2026-12-22): 293,529 records, +6: the user's second editor export (Supercopa 1301423 and Segunda Federacion II-V 2022/23, added to spain_2022-23.xml) and the 2021/22 play-off final 2000048840 (venue = stadium 1050, from the FM24 save's stadium table, 12 of 12 known venues agree).
- List of the other young players for review (user, 2026-12-22; not applied): output/2003/fm24/spain_save_attributes.md, 31 players, 1,176 values. Of the 37 with a single shift d (Messi not counted), 6 left out (Pedro Hernandez 813620, Cobos, Melero, Hernan Perez Cuesta, Pablo Villanueva, Escalona): save - d must be a multiple of 5 for every unnamed attribute too, and theirs is not (probably generated by the game). Goalkeepers: the shift covers the goalkeeping attributes and the shared ones; crossing, dribbling, finishing, long shots, long throws, marking, off the ball, tackling are stored 5 x editor without it. Single values off the grid are left out (20).
- The 31 approved and applied (user, 2026-12-22): ATTRIBUTES_FROM_SAVE; fifth Spain build 294,705 records, +1,176, exactly the listed values, none removed.
- Italy, list for review (user, 2026-12-22; not applied): output/2003/fm24/italy_save_attributes.md, 74 players, 2,416 values, of 285 with 20+ unnamed attributes (205 with a single d). Stricter test than Spain's: values generated by the game can fall on the d grid by chance, so a player enters if born from 1985 on (Spain + Italy: 1 of ~85 off the grid) or if the FM19 save agrees (mean difference < 1 point after removing the shift; the off-grid ones differ by 1.0-2.4). Goalkeeping values of outfield players and the outfield skills of goalkeepers are random in each game: left out.
- By that test 9 of Spain's 31 already written are not confirmed: Benito, Espana, Lozano, Pinola, Gancedo, Vera, Pindado, Marrama, Gaspar (268 values).
- FOUND, not fixed: attribute_reset (Roma, 2026-12-16) writes the save's CA-weighted attributes without taking the shift out. 15 youngsters with d <= -7 are 1-4 points low (Cerci, Scurto, De Martino, De Vita, Palermo, Virga, Simonetta, Petroccia, Briotti...).
- Applied (user, 2026-12-22): Italy's 74 (2,416 values, equal to the list), Spain's 9 unconfirmed out (268 values), Roma's shift taken out (attribute_reset: 149 values of 25 players changed, 144 up 1-4 points, 5 down 1). Italy built with --no-manual-edits.
- Spain import, failed changes (user's prints): 27 persons (3 changes at most) and 3 clubs. Cause of most: the port's language deletes / edits come after fm24_list_clears has emptied PElg → always fail, and the edited language was lost. New language_ops_after_clear: deletes dropped (Spain 55, Italy 21), edits written as adds (8 / 35, Ronaldo, Roberto Carlos), club history deletes after a clear dropped (Logrones, Extremadura). Not explained yet: Malaga 4 (its 4 old affiliation deletes, probably), Salgado 2, Queiroz 1 of 2, Guti 2 (two identical career plan deletes, no FM24 row matches, probably), Casillas 2, Ivan de la Pena 1, Inaki Saez 1. Files: Spain 294,392 records, Italy 360,906.
- Spain re-import (user's prints, 2026-12-22): clubs with failures = Malaga only, its 4 old affiliation deletes (rows FM24 lacks; no effect). Languages written as adds work (Ronaldo, Roberto Carlos: language 15 = Italian). Salgado 2 + Casillas 2 = one FM19 achievement each with year 1900 (= no year): the year is not stored, so the competition and team sets that name it fail. Only these two rows in Spain, none in Italy. Salgado = U21 title with Spain (150783 / 796): 1998, as his team-mates' rows (FM19 4, FM13 7). Casillas = Portuguese cup (1301421) final with Porto (1478): after 2003, does not belong. Applied (user): Salgado's year 1998 (ACHIEVEMENT_YEARS), Casillas's row out; Spain 294,387 records.
- Italy re-import (user's prints, 2026-12-22, file of 360,906 records): clubs = the same 15 accepted CSrs residuals (Union Brescia 3, Virtus Verona 2, 13 x 1). Persons = 7, 8 failures, no language failure left: Eddy Baggio 2 (favourite person 1915386331 does not exist in FM24; Roberto Baggio is 1270587255283826674 in this file and lists Eddy back), Diego Maradona junior 1 (favourite person 2000190, not in the file), Leonardo and Giraldi 1 each (contract expiry, known), Javier Zanetti 1 (career plan delete, known), Sabatini 1 and Berlusconi 1 (field not seen: probably contract expiry without a club / a clear of an empty list). Fixed the same day (user): PERSON_REF_FIX (Eddy → Roberto; Maradona's row out), SURNAME_FIX (Abruzzese, Cacciaglia, Gentilini). The typo hid a duplicate: Giuseppe Abruzzese 3801814 + 606092558227635673 (same birth date, club, CA / PA), now merged; FM13 / FM07-08 readers rerun. Italy 360,808 records, checks 0. User: Totti, Pirlo ok; Edgar Davids as decided (coach only in job preferences).
- Italy's medium / low items, investigated 2026-12-22, all PROPOSED, NOT applied:
  - Weight 1 kg: the port's 2640 layer writes Pwes 1 (Italy 214 persons, Spain 61: Messi, Sergio Ramos, Martins, L. Vitiello...); the port's FM23 game holds 0 for the Italian ones checked. Same family as the weight 0 records already dropped. Source by the height / weight order: FM19 save 146 / 48, FM07-08 21 / 6, FM13 39 / 7, none 8 / 0. FM19 = FM13 in 61 of Italy's pairs, most others within a few kg, a few 10-30 apart (review). The same players have reputation 0 (Italy 127, Spain 39): effect in game not known.
  - Random-uid persons with changes but no creation record: Italy 26 (105 records), Spain 13 (127). person_check only tests base ids, so it does not list them. Two are full players alive in the port's FM23 save: Catoldo Graziano 3609067089617673252 (Italy), Roberto Canella 3558242564057666261 (Spain) - missing in FM24 unless the editor creates them (to look up). The others hold 1-13 records and no name (the two nameless Valenzana players are among them).
  - Legends / icons: "seasons at the club" (legend >= 5, icon >= 3) would delete 148 rows the current rule keeps (Signori / Foggia, Baggio / Vicenza, Hubner / Brescia...) and bring back 9 icons: current rule better. Left over: rows of persons the file does not have, from after 2003 (Mourinho, Milito at Inter; Vidal, Lichtsteiner at Juventus).
  - National team history (Tchl): the FM19 XML has the deletes of the 2004-2018 rows (Italy 18, Spain 13; olvl complete), later tournaments not covered. FM24 match untested.
  - Retired numbers: no 2003 source (FM07-08 only clears the list of 142 clubs); six Roma / Milan rows known from the samples.
  - Mancini (Amantino): the file has Venezia 2001 Serie A, 13 apps; should be 2002 Serie B (32 → 33). Coritiba loan row: ids still to confirm.
- APPLIED the same day (user): unit_weights (Italy 206 values + 9 dropped without a source, Spain 62; review lists output/2003/fm24/<country>_weights.md, 8 + 2 players where FM19 and FM13 differ by 10 kg or more: De Falco 100 / 70, Piovaccari 103 / 77... FM19 kept, to decide); persons_without_creation (Graziano and Canella created, 25 + 12 persons dropped; person_check now tests random uids too); mancini_venezia; national_history_deletes (Tchl, Italy 18, Spain 13, FM24 match to be seen in the import). Italy 360,757 records, Spain 294,343, all checks 0, no other difference from the previous files.
- Weights of De Falco 70, Piovaccari 77, Salviato 82, Gerardi 79 from FM13 (user, WEIGHT_FROM_FM13: teenagers with 100+ kg in the FM19 save); the other six 10 kg differences keep FM19. Italy rebuilt, only these four values changed.
- Brazil, first build (user, 2026-12-22): 164,385 records. Serie A / B = the FM23 day-one save's club lists (equal to the port's Cdvi for all 40). Serie C: the port moves only 15 clubs there; the 5 vacancies PROVISIONALLY go to the best placed of the real 2003 Serie C not already in it (Santo Andre, Botafogo-PB, Campinense, Palmas, Tuna Luso; RS Futebol, 5th, left out). ABC, Sao Bernardo, Floresta, Altos, Pouso Alegre, Amazonas leave the three divisions (null). The Serie D is not tracked.
  - New json key "next_division" (Brazil only): the port writes Cndi (next division) with the division; the clubs the json moves, and three the port moves without it (Brusque, Mirassol, Novorizontino), get Cndi = the division: 15 records. Effect in game untested.
  - fm24_save_relations read reference/rosters (2001) instead of the profile's folder: fixed (it failed for Brazil). Italy / Spain not rebuilt; their club lists only locate the club table.
  - Squads: Serie A 28-54 persons with CA, Serie B 27-38; in the Serie C 12 clubs have 12 or fewer, 8 of them none (the port has no players for them).
  - Possible duplicates left, NOT merged: same club, birth date, CA and PA: Jonatas Domingo(s) (Flamengo); same club and birth date: Danilo Larangeira / Laranjeira (Paulista), Diogo / Diego Barcelos (Internacional; perhaps twins), Antonio Barbosa (Lima) (5661087); other clubs: Lopes (Fluminense / Palmeiras, same CA and PA), Flavio Kretzer (Avai / Sao Paulo), Gabriel Limeira (Santo Andre / Sao Caetano), Fabio Costa (1301102 / Santos), Geraldo (Joinville / America-RN, probably two persons).
  - Skipped for lack of data: nation tables and Tchl deletes (no nation_tables/brazil.json), the competition history rows after the port's deletes (up to 2021 / 2022).
- Brazil import, failed changes (user's prints, 2026-12-22; 164,411 changes in the editor), investigated, fixes PROPOSED, NOT applied:
  - Clubs: almost all are kit edits (Tko1 home / Tko2 away, port version 2636 mostly, 745 edits): each sets one cell of an FM23 kit row, FM24's rows differ. The chains of edits give the final rows (olvl holds the whole row; colours are signed ARGB integers in the edit, r/g/b in the olvl). The FM23 save and the FM24 server database were searched for the kits: not found.
  - 12 clubs have one failure more, plus Londrina and Anapolina: Csxp, a record of ours. club_nulls (the "blank" loop) takes Csxn (six-letter name, emptied before being set) for a club record name and nulls a player property that does not exist. No Csxp in Italy / Spain.
  - Persons, 5 (8 failures): Allan Delon and Tiba 2 each = the club of one history row set three times; Alex Lopes 1 = Phgc clear written between the port's adds and their set (his home-grown club is lost); Levir Culpi 1 = a port edit of an FM23 Pnph row, before our clear; Rogerio Ceni 2 = career-plan (Pcpl) row deletes FM24 has no row for.
- APPLIED (user, 2026-12-23): Brazil rebuilt, 163,695 records (+78 / -768). rebuild_kits: 38 kits written whole (29 home, 9 away; clear + row list, the form Spain's import accepted), 171 edits of 25 kits with parts missing or repeated dropped (FM24's kit stays: Flamengo home, both of Gremio...). club_nulls: record families only (no Csxp). clears_before_adds: a home-grown / job-history list the port adds to and deletes from gets its clear before the port's rows, own-row deletes kept (Alex Lopes). repeated_history_sets (Tiba, Allan Delon, 4 sets); career_plan_deletes (Rogerio Ceni, 2). Kits not verified as 2003 ones: they are the port's.
  - Test builds of Italy and Spain with the same code (their files NOT rewritten): only home-grown lists change, 4 persons in Italy and 9 in Spain, the clear no longer wiping the port's rows.
- Brazil, second build imported (user, 2026-12-23): 0 failed changes in persons and clubs; the whole-kit form (clear + row list) is accepted.
- Brazil, third build (user, 2026-12-23): Jonatas (Flamengo) merged, SAME_PERSON: 3377796011315068225 'Domingo' (port) → 1423738882665121517 'Domingos' (FM19 original, FM13's spelling), which takes the nickname, the home-grown club and 6 attributes it lacked. 163,614 records, checks 0, nothing else changed. A merge leaves the FM13 / FM07-08 files stale: readers rerun, then the build. The other 8 pairs stay as they are.
- Layout (user, 2026-12-23): 2001/02 data and outputs moved to reference/2001 and output/2001, split_fm_xml to fmretro/; docs/new_country.md written. Paths in older entries of the logs are the ones of their time.
- Player attributes (user, 2026-12-23): Ronaldinho calibrated by hand keeping acceleration, agility, pace and determination above FM13. Discussion, ageing measured FM07-08 → FM13 and a proposal in docs/discussions/player_attributes.md; no rule changed.
- Injury proneness (user, 2026-12-23): persons born 1984 or later keep FM13's value, FM07-08 only over FM13 for those born up to 1983 (fm24_layer.fm0708_fill). In the code, country files NOT rebuilt yet (the user is editing Spain); goes in at each next build.
- Rule of thirds v3, step 5 corrected (user, 2026-12-23): the ±1 also reaches the reference from below.
- Rule of thirds v3 (user, 2026-12-23): teamwork added to the higher-value list, FM13 as its reference at every age (manual calibration, documentation only). Growth cost: fm-arena.com, thread 152 'Summary of recent findings for optimal play in FM24', pages 3 and 10 (a forum, the figure's baseline not stated).
- CA / PA rule (user, 2026-12-23; manual calibration, documentation only): extended to ages 19-21 (gaps 35 / 30 / 25), and a negative PA replaced by FM13's fixed PA when it is 170+ and inside the draw range (18 players in Spain, Brazil and Italy). FM13 CA / PA found in people_db.dat (docs/discussions/player_attributes.md, technical note).
- CA rule, ages 22-23 (user, 2026-12-23; manual calibration, documentation only): CA = PA - 20, upwards only, when FM13's CA is 170+. Reason: after Iniesta's 124 → 152 Xavi (150, gap 34) fell behind him; Xavi → 164.
- Rule of thirds v4 (user, 2026-12-23; manual calibration, documentation only): FM13 is the only reference (FM07-08 when FM13 lacks the player); born up to 1983, physical attributes only raised and determination above the reference kept. Puyol's mental attributes checked: all 14 right.
- Rule of thirds v4 adjusted (user, 2026-12-23, on Riquelme): strength, jumping and balance above FM13 follow the thirds and ±1 at any age; only acceleration, pace, agility, stamina and natural fitness are never lowered (born up to 1983).
- Rule of thirds v4, review of decline / growth evidence (user, 2026-12-23; docs/discussions/player_attributes.md): leadership out of the higher-value list, natural fitness above FM13 follows the thirds, goalkeepers' reflexes kept when the anchor shows them at 35+. Anchor values are read in the editor, not on the game screen (Rüştü: CA-weighted ones mostly 1 higher on screen).
- CA of players aged 14-21, downward exception (user, 2026-12-23, on Saviola): CA 10+ above the editor's recommended CA after the calibration → the higher of the recommended and the safe CA (180 → 162). Documentation only.
- Second Luis Enrique at Barcelona (user, 2026-12-23: 2002043015 in the editor, CA 170, age 53, one change; also the nameless player seen in the game): the port's 'duplicate person' operation (property COPY) was still in the file, and the FM24 editor runs it on import - a new person from FM24's data under the next free id. fm24_layer.port_file now drops every COPY. Files had: Spain Luis Enrique 1123, Casillas 6700151 (retired one, deleted); Brazil Renaldo, Reginaldo Nascimento; Italy none. The current country files still have them (not rebuilt): delete the copies in the editor.
- Spain calibrated (user, 2026-12-23: 'apply it to the whole Spain xml', original values, not the manual edits): new module `retro2003/calibration.py`, run by fm24_layer before manual_edits; `--no-calibration` leaves it out. 3,178 players: anchor FM13 1,448, FM07-08 175, none 1,555 (attributes unchanged). 26,625 values written, about 8,500 of them attributes that had none; CA raised 165, lowered 7, PA fixed from FM13 13. The recommended CA is estimated from the FM23 day-one saves (attributes already fitted to the CA there), wrong by up to about 15 on stars, so differences of 7-12 are listed, not written (Torres 165, estimate 155). Originals above 20 count as 20 (the game cuts them), 100+ (131, 1113: port typing errors) as no value. 1,455 attributes of base persons the file does not name are left as FM24 has them. Against the previous build only attributes, CA / PA, injury proneness (67, FM13 for born 1984+), home-grown rows (9) and the two COPY records differ. Checks 0.
- Recommended CA read in the editor on the calibrated Spain file (user, 2026-12-23): Fernando Torres 150 (estimate 155) → CA 165 → 150; Joaquin 178 → CA 175 stays. In calibration.RECOMMENDED_CA; Torres is still 165 in the file of that day (edited by hand).
- Second calibrated Spain build (user, 2026-12-23, 'fix and generate'; Pique showed determination 3, Busquets 10, Messi CA 115): the attributes of base persons the file does not name now come from the anchor (1,455 values, 84 persons, about 35 of them with nearly every attribute missing: Pique, Busquets, Albiol, Jordi Alba, Parejo, Aspas, Adan, Diego Lopez); a PA the file does not name is taken from the port's day-one save and written (7 persons; Messi 200 → CA 115 → 140, Danilo Arrieta CA 45 → 76); Torres CA 150. This replaces the 'left as FM24 has them' of the entry above. Still open: 935 persons with a CA but no anchor have 20 or more outfield attributes missing (Carboni, Sonny Anderson) - the game draws them.
- Third calibrated Spain build (user, 2026-12-23, 'fix and generate'; Fabio Aurelio, left back, finishing 17): he had no anchor because both readers compared surnames only - the file has Fabio / Aurelio, FM13 and FM07-08 Fabio Aurelio / Rodrigues, common name 'Fabio Aurelio'. fm13_db_reader and fm0708_reader now also match the same full or common name with the exact birth date (whole_names; 'full name' in the review list). Spain: FM13 matches 2,427 → 2,495, FM07-08 798 → 812, none lost; anchors FM13 1,497, FM07-08 168, none 1,513. The new matches also bring personality, positions, feet, hidden attributes, moves, relations. Javi Martinez PA -10 → 175, CA 70 → 75. Italy (7 persons, Tomasson, Makinwa) and Brazil (10) gain them when their readers are run again; not done. Pere Marti is twice in the port (two file persons, one FM13 person 7453257): open.
- Import of the third calibrated Spain build (user's prints, 2026-12-23): Malaga 4 (old affiliation deletes, known), Guti 2, Queiroz 1, Ivan de la Pena 1, Inaki Saez 1 (all as on 2026-12-22), Pepe Reina 2 (not noted before; the change lines not seen yet, perhaps 2 of his 14 deletes of titles after 2003). Pere Marti twice at Villarreal: 7453257 kept (career history), 912091656549211339 (2002043215 in the user's editor) dropped by SAME_PERSON (user), its all-zero personality not moved. Checked in a test build only: 1 person fewer, no other person changes; the Spain file is not regenerated, the user deletes the copy by hand.
- Relations seen in the editor but not in game (user, 2026-12-23: Ronaldo; Messi without Barcelona the same day): the editor shows FM24's rows + the file's changes, but the Empty Database deletes the FM24 person and the merge re-creates him with the file's records only. Evidence: Italy save on the merged database (2026-12-18), 0 of 1,495 favourite / disliked clubs only FM24 had are in game, 80 of 96 the file wrote are (the other 16 not looked into). So 'FM24 already holds it, not written' was wrong for these persons. New fm24_layer.fm24_club_rows (inside fm24_list_clears): list cleared, FM24's rows written, then the file's own rows; a disliked club = own 2003/04 club left out. fm24_save_relations now also reads the persons without an FM13 match (Spain 322 → 941 persons; save = 'Todas as ligas', 47,226 clubs - 'Ligas Jogaveis' holds fewer clubs and persons). Spain: 333 persons, 703 favourite + 98 disliked rows; replay of the lists: editor = merge for every person, no club twice. Later clubs come along (Ronaldo: Corinthians, FM13 has it too). Fourth build 307,857 records, checks 0. Italy (647 persons, 1,556 rows counted on FM13-matched persons only) and Brazil not regenerated: rerun fm24_save_relations first. Favourite PERSONS of FM24 are lost the same way; not written (user 2026-12-15: no person relations from FM13).
- Italy, calibrated build (user, 2026-12-23: 'the complete pipeline, same as Spain'), original values (`--no-manual-edits`): fm13_db_reader, fm0708_reader, fm24_save_relations rerun (FM13 +6 persons, FM07-08 +2, club relations 648 → 923 persons, nothing lost), calibration.COUNTRIES + italy. 2,880 players: anchor FM13 1,764, FM07-08 265, none 851 (Peruzzi, Montero, Candela, Albertini, Roberto Baggio...); 44,763 values, CA raised 315, lowered 41 (Martins 157 → 145, estimate 137), PA from FM13 1 (Marchisio 175); FM24 clubs of 687 persons written (1,392 + 253 rows), replay editor = merge. 382,478 records, checks 0.
- PA correction (found on Italy, 2026-12-23): the PA taken from the port's day-one save when the file names none is real only for base persons (Messi 200, Pellicori, Foti); for persons the port creates the game had drawn it (Onwuachi 187, FM13 115) → now left empty, no CA / PA rule. The fourth Spain build still has it for 6 persons: Coromina 135, Arrieta 136 (and CA 45 → 76), Moso 130, Manga 129, Juvenal 125, Babangida 122.
- Alessandro Servi (1983-10-12) is twice in Italy's file, also before this build: 7985169 (club 1157, career history) and 3271151483813797090 (club 831161, no history). Open.
- Italy, calibrated build imported (user's prints, 2026-12-23): clubs = the 15 accepted residuals; persons: Schopp 2, Eddy Baggio 2, and the known 1 each (Sabatini, Giraldi, Leonardo, Zanetti, Berlusconi). Martins: editor recommends 138 (estimate 137), 145 = the safe value, right. Fixed (user):
  - Schopp: level byte 246 = -10 (i8) of a club he dislikes, read as a favourite → fm24_save_relations leaves out levels above 100 (only case; Spain none).
  - Eddy: his favourite, Roberto, is created further down the file (probable cause, to confirm at the re-import) → late_person_refs_last (only case in Italy).
  - Servi: one person. 2003/04 = Pizzighettone (C2, 7 games: tuttocalciatori.net, it.wikipedia squad; FM13: on loan, Perugia the season before) → SAME_PERSON 7985169 → 3271151483813797090, the 2002/03 Perugia row moves to him.
  - Italy 382,377 records, checks 0. After a new SAME_PERSON pair: build, fm13_db_reader, fm0708_reader, build again (the readers take the persons from the built file; else the dropped one gets FM13 records without a creation).
- Repository reorganised around the approach (user, 2026-12-23): `docs/approach/` (method), `docs/formats/` (one page per format), `docs/case-studies/` (2003/04 here, 2001/02 in one page). `retro2001/`, `reference/2001/`, its logs and `tools/` removed from the tree (tag `retro2001-final`); `save_club_nations.py` moved to `fmretro/`; `<country>_save_comp_history.json` copied to `output/2003/src/`. Proof: Italy, Spain and Brazil built before and after, no record differs; Brazil's split identical. MIT license added.
- Italy re-imported with the three fixes (user, 2026-12-23): persons with failures = Sabatini, Giraldi, Leonardo, Zanetti, Berlusconi (1 each), clubs = the 15 accepted ones. Schopp and Eddy Baggio have none: the order of the creation was the cause of Eddy's.
- Rule of thirds and CA / PA rules moved out of the conversion to `extras/player_balancing/` (user, 2026-12-23): optional, off by default, on with `--balance-players`. The data repairs that were in the same code (missing attribute, typing error, above 20, missing PA) became `retro2003/attributes.py`, always on, so Brazil gets them too in its next build. `calibration.py` = `balance.py` now; `player_attributes.md` = `evidence.md` there. Proof: Italy and Spain with the option have no record different from before; Brazil differs only by its 10,846 repairs.
- Brazil rebuilt with the attribute repairs, without the balancing (user, 2026-12-23): 174,898 records (163,614 before), checks 0, no duplicated attribute. New against the third build: 10,846 repairs; FM24's favourite (423) and disliked (63) club rows for persons the Empty Database deletes; injury proneness of 49 persons (FM13 for those born 1984 or later); 2 COPY records dropped (as in Spain).
- Fifth balanced Spain build (user, 2026-12-23): the drawn PA is gone for Coromina, Arrieta, Moso, Manga, Juvenal and Babangida (empty, the game draws it) and Arrieta's CA is the original 45. No other record differs from the fourth build: 307,851 records, checks 0. Previous file: `spain_fm24_final_before_arrieta_fix_2026-12-23.xml`.
- Brazil balanced (user, 2026-12-23): fifth build with `--balance-players`, 174,898 records, checks 0. 11,586 attribute values of 1,188 players, CA raised for 231 and lowered for 3, PA from FM13 for 4 (Thiago Silva 183, Marcelo 175, Hulk 172, Willian 172). 727 of 2,069 players have no anchor: attributes unchanged. To read in the editor: Marcos Tavares, Jairo, Lira, Neto (recommended CA near the limit).
- Sixth Brazil build (2026-12-23; the user asked why the balancing had been so quick): Brazil's FM13 / FM07-08 / relations files were from 00:21, before the full-name match existed (Spain and Italy had been read again). Read again: 7 more persons in FM13 (exact birth date and full name: Fabinho Capixaba, Ricardo Bovio, Tiago Soler...), 1 in FM07-08, FM24 relations of 16 more persons. 175,073 records, checks 0; 11,623 attribute values of 1,195 players balanced, the CA / PA list is the same, 720 players without an anchor.
- FM13 matches confirmed one by one (user, 2026-12-23): 34 persons in Spain and 40 in Brazil whom the reader left out (birth date days or years off, or two candidates), found by full or similar name + the same club in the same season, or the same birth date; three checked in public sources (Jersinho, Rodrigo Posso, Jessui). Pairs in `reference/2003/fm13_matches/<country>.csv`, read first by `fm13_db_reader`; the file's birth date is kept (sources gave the file right for Daniel Carvalho, Jersinho and Posso, FM13 for Jessui). Builds: Spain 308,570 records, Brazil 175,649, checks 0; only the 74 confirmed persons differ from the previous builds. Players without an anchor: Spain 1,479 of 3,177, Brazil 681 of 2,069. Italy's 6 pairs are recorded too and enter with its next build (its file is already imported). List of the doubtful names: `output/2003/fm24/doubtful_names.md`.
- CA of players of 22+ far above the recommended one (Vieri 188 / 149): left as it is, recommended to the user, who accepted the explanation for Vieri (2026-12-23) and has not asked for a rule. For the record: 457 of 1,983 players with an estimate are 10 or more above it, 149 are 20 or more.
- Eighth Brazil build (user, 2026-12-23): Alexandre Pato (13, turns 14 in September; CA 19 and no PA in the database) set to CA 72 / PA 172 (FM13's PA, minus the 100 of age 14), `DECIDED` in `extras/player_balancing/balance.py`. 175,650 records, checks 0, no other record differs.
- Young players absent from the port (2026-12-23), list for the user to choose from: `output/2003/fm24/young_absent_players.md`. Born 1981-07-02 to 1989-12-31, PA 140+ in FM13 or FM17: Italy 12, Spain 38, Brazil 87 (by the club of 2003/04 in FM13's history, else nationality); most were deleted by the port. Nothing created yet.
- User (2026-12-23): creating the absent young players is future work, perhaps together with clubs FM24 lacks, from the complete FM 2008 database; reading FM 2008 is the next general step.
- FM 2008 database read (user installed it, 2026-12-23; 'create reader and list'): `retro2003/fm08_db_reader.py`, patch 8.0.2, 326,773 of 347,896 persons. The 2007/08 XML was almost certainly built on it (81-97 % of the values equal). Surname + birth date finds the same person as the FM13 pair in 4,491 of 4,501 cases. (Not an independent measure: both sides used the same name rule, see the correction below.) Players without an anchor who get attributes: Italy 559 (394 with 30 or more of 36), Spain 702 (359), Brazil 381 (158). CA / PA not used: 2007/08, many in decline (Delvecchio 155 in the file, 112). Of the 137 absent young players 112 are in it, none with attributes FM13 lacks. No build changed.
- FM 2008 pairs rejected (user, 2026-12-23), marked in the lists: Ruben Souto / Ruben Fernandes, Roberto Rodriguez / Jorge Alejandro Rodriguez, Joan Manuel Nieto / Pedro Antonio Nieto, Henrique da Silva Gomes / Carlos Henrique, Andre Melo Alves / Andre Nicolodi. Totals now: Italy 559, Spain 699, Brazil 379. The FM13 reader had paired Joan Manuel Nieto (1768780522197524618) with that Pedro Antonio too (4203860, same surname and birth date), so the Spain file has his personality and a favourite club (1725): pair rejected in `spain_fm13_loose_matches.md` (user), readers rerun, no other person changes. The Spain file is not regenerated: the next build drops both (personality back to the source's 0). FM 2008's Juan Manuel Nieto (4210751, same birth date) is probably him, without attributes.
- Pairs by a common name alone (user, 2026-12-23: 'correct the rule'): the readers took 'Moises' / 'Moises' with the same birth date for one person whatever the surnames, and the FM 2008 reader inherited the FM13 pairs. Careers compared: in Spain 29 and in Brazil 19 of the FM13 pairs of this kind were probably another person, 23 had no career to compare. Rule now (`same_person` in fm13_db_reader, used by the three readers): first name and surname agree (spelling variants accepted; another birth date only with the same first name and surname and the same day or month), or the file's own id, or a club in common until 2004, or a confirmed pair. Added to `reference/2003/fm13_matches/`: Vouzela, Ion Erice, Pablo Cendros, Antonio Cazorla (same surname and birth date, first name in another language or spelling).
  - FM13 pairs: Spain 2,528 -> 2,487 (47 out, 6 in: Carricondo, Arnau Riera, Roberto Pazos...), Brazil 1,562 -> 1,540 (27 out, 5 in, 1 changed: Francis), Italy 2,598 -> 2,602 (the 6 confirmed ones in, 2 out, Federico Del Grosso no longer paired with Cristiano). 2007/08 XML: Spain 2 out (Gustavo Montana, Carlos Lopez). FM 2008: Italy 2,989, Spain 3,153, Brazil 1,920.
  - Check: every pair now kept by a common club has it in the source file too, not only through history written from the pair itself. The price: a few right pairs are lost (Arrigo Sacchi, Eurico Miranda in FM 2008: birth year off and the career not at hand). No file built.
- FM 2008 attributes in the build (user, 2026-12-23: 'apply and generate'): `attributes.anchors`, third source, only players without FM13 / 2007/08 values and with 10 or more of the 36 (1,319: Italy 505, Spain 527, Brazil 287). No recommended CA is estimated from them, so no CA / PA of theirs changes (0 records).
- A wrong pair proved itself (found while building, 2026-12-23): the build writes FM13's birth date into the file, and the readers read the built file, so a person matched on name + year had the 'exact date' of the other one in the next reading. Now the build keeps the dates before the fix (`output/2003/src/<country>_original_dob.json`) and `fm13_db_reader.file_persons` returns those; fm0708_reader may use FM13's date, as the pair is already proved. This also explains the odd birth years (Vagner 1992 -> 1971, Eduardo 1994 -> 1970, Martinez 1990 -> 1981, Reginaldo 1990 -> 1966).
  - The figures of the entry above are of the intermediate state. Final, against the files built before: FM13 pairs Italy 2,598 -> 2,601 (3 out, 6 in, 1 other person), Spain 2,528 -> 2,483 (51 / 6 / 15: David Garcia of Espanyol, Pedro Lopez of Valencia, Raul Garcia...), Brazil 1,562 -> 1,537 (30 / 5 / 3).
  - Eleven pairs that lost their proof were confirmed (same name, the only one of that name in FM13, same birth year: Zurutuza, Valdson, Viola, Marcelo Cordeiro...). Left out: Fabio Costa (the file's is at Chernomorets, FM13's is the Santos goalkeeper), Miguel Angel Nunez (two clubs in 2003), and common names.
- Builds of 2026-12-23, late (balanced; Italy without the manual edits): Italy 384,933 records, Spain 310,419, Brazil 177,235; person and club checks 0. Differences from the previous files only in persons with an FM 2008 anchor, a changed pair, or Joan Manuel Nieto (rejected pair). Reading the new files again gives the same pairs. CA changed by the rule: Daniel Chafer 71 -> 55, Fabio (Goias) 74 -> 75, Wilson back to 112.
- Italy merged (user, 2026-12-24): merged with the Empty Database and a game started; no new failure in persons. The contents of the game were not checked against the [checklist](ingame_checklist.md) yet.
- Championship Manager 03/04, original database (files of 2003-11-21; user, 2026-12-24): read complete (237,204 persons, clubs, careers, division of each club). The retro database comes from it: in Italy 76 % of the comparable attributes are still equal.
  - Decision (user): NOT a reference of attributes, for good. The rule of thirds stays with FM13 first, because FM13's weight on the attributes of a more technical game is the wanted effect; moving away from the 2003 values is not a defect.
  - Decision (user): league rules and formats are not changed in any country. The database may be used only to complete clubs and squads.
- Italy's squads completed (user, 2026-12-24: include them, if no duplicate is made and the author had no reason to leave them out). Of the 162 players of 17 or more and CA 60 or more under contract at a playable club in CM 03/04 and missing from our file, 147 are in now.
  - Reason of the deletes: none about these players. The port deletes 593,116 of its 656,299 persons in batches (the whole modern database, by layer) and creates the 2003 players again; 613 of the Italian players we matched to CM 03/04 have their original id among the deletes. These had no re-creation.
  - 10 were missing by our own faults, and with them 24 more persons. (a) Italy had been split on 2026-12-06, before the rule that gives a file every player of the clubs in the rosters json; and the splitter took club 1171 (Sora) for the free agents of the 2001/02 source: 21 persons of Sora, Giulianova, Valenzana and Lucchese. (b) The layer applied a delete of an early layer to persons a later one had brought back: 13 in Italy (Pinna, Serao, Morganti, Avallone, Bernardi, Tarantino...), 2 in Spain (Geli 894, Mateo 813811). The port's day-one save tells them apart: a deleted person has type 16, these have type 2 (`revived_persons`).
  - 137 come from CM 03/04 itself (`cm0304_reader`, `reference/2003/cm0304_players/italy.csv`), with its values, under their original id. The FM13 / 2007/08 / FM 2008 passes, the attribute repairs and the balancing then treat them like everybody else; 44 have no attributes and 73 no height in any source (the game draws them).
  - 15 left out: 13 already in the file under another id, some without a birth date, with another spelling or date (Zoro, Zaaboub, Molinari, Cristiano, Colletto, Masciantonio, Cutolo, Raul Gonzalez, Anderson, Batista Machado, Cavalheiro, Ballarin, Nomvete); Mandelli, a non-player in the retro; Dino Baggio, whom the retro has at Blackburn.
  - Doubtful clubs decided by the data: on players both have, the CM club is the retro's in 165 of 177 without a career row to compare, and in 67 % (against 28 %) when the career names another club; the database is of 2003-11-21, after the transfer window. The CM club is used.
  - Duplicate check: against every living person of both retro files and saves and the three country files before; again on the built file (same date or same name, surname variants, clubs in common), where Nomvete / Nomvethe appeared. `merge_orphan_duplicates` had merged Andrea Natali into Cesare Natali (surname + birth year): players of the csv are not merged.
  - Build: 398,943 records, PERSON / CLUB CHECK 0, no person lost, none shared with Spain or Brazil. Other persons changed: 12 (Baldini and Battisti now with the port's own records, Abruzzese matched to FM19, small effects of the balancing on Maggi and Panepinto, record order).
- Italy's clubs against CM 03/04 (user, 2026-12-24: 'correct and generate'). The retro already uses its values for most of Serie A and B, which shows the errors and what was left at FM24's present-day values.
  - Stadium: the port changes Juventus' only. Chievo (FM24: 286 places) to Verona's, Torino to the Delle Alpi, AlbinoLeffe to Atalanta's, Frosinone, Viterbese and L'Aquila to the ones CM 03/04 gives; all ids exist in FM24.
  - Typing errors: average and minimum attendance swapped in Udinese and Parma; Brescia had Chievo's attendance, training facilities and balance.
  - Last position (77 of 97 clubs) and last division (46 records) follow FM24's own table of 2002/03; the old C1 / C2 groups are written as a Serie C group of today. Written only where the file had no value: training 32, junior coaching 29, balance 35, attendances.
  - Not touched: reputation (the author's levels), league rules, stadium capacities (CM 03/04 has two numbers that disagree), competitions (not decoded in CM 03/04; ours show nothing to correct).
  - Build: 399,164 records, checks 0; compared with the previous one, only the nine club properties changed and no person. Effect in the game not tested.
- Import of that file (user's print, 2026-12-24): clubs = the same 15 accepted reserve-team residuals (Union Brescia 3, Virtus Verona 2, 13 x 1). None of the new club fields failed, the 6 stadiums among them. Persons tab, merge and game not reported yet.
- Persons tab of the same import (user's print): 5 failures, all known since 2026-12-22 (Sabatini, Giraldi, Leonardo, Berlusconi contract; Javier Zanetti career plan). Eddy Baggio and Maradona junior no longer fail.
- Nation tables: FM24's own NTRv / NWGv values are in the installed database (table_9.dat, 56 nations; docs/formats/fm24_save.md), equal to the user's editor readings of Italy and Spain (80 bands, 3 off by 1 euro of rounding). Italy's 19 changes all name the stored value: none should fail. Brazil's values are there too (FM19 has 12 sets), so no editor reading is needed. Not applied yet: proposed.
- Nations (user, 2026-12-24: include Italy's reputation 9000 of CM 03/04; Brazil's values proposed in the same question): `nation_records` reads FM24's stored values from the installed database, so `reference/2003/nation_tables/` (editor readings of Italy and Spain) is only kept to check it: all 80 bands agree. Brazil: 12 sets of the FM19 original, now possible. The first reading of Brazil hit a false block (olvl 93,440 for 24,130,808); the lists must grow band by band.
  - Table type: every nation record FM24 itself wrote (2007/08 file, version 3561 or later, 8 properties) has type 10; type 9 appears only with older versions. Our national-team deletes (Tchl) went out as type 9 with FM24's version, so they probably did nothing: now type 10 (Italy 18, Spain 13, Brazil 17). Not tested in the editor.
- CM 03/04 step for any country (user: is it in the pipeline? test another country). It applied a list but the list was made by hand: `cm0304_find` now makes it. Control on Italy: none of the 14 known duplicates is proposed. It found 4 players of Vicenza (Magnani, Abubakari, Di Gennaro, Lirussi) the first list had skipped, included; Ze and Peccarisi are in the retro with a wrong birth year (1982, 1972), from which the rule 'same name, another date, club / birthday / year in common' comes.
  - Spain: of 3,831 players under contract at our 172 clubs in CM 03/04, 1,811 of 17 or more and CA 60 or more are in the file; 190 included; 38 are elsewhere in the retro (Insua, Serrizuela...) and the doubtful stay out (`spain_cm0304_doubtful.csv`). 8 refounded clubs paired by the players in common.
  - Clubs: FM24 had Barcelona at Montjuic, Espanyol at Cornella (2009), Athletic at the new San Mames, Xerez on a ground of 800. Real Sociedad and Las Palmas left: the id read for the first is Oviedo's ground, the second moved in 2003.
  - The club reader missed the clubs followed by a B team without a nation (Real Madrid, Valencia...): it now follows the unbroken series of positions (16,066 clubs); Italy's values did not change.
- Club stadiums and facilities (user's prints of Barcelona, Athletic, Espanyol, 2026-12-24): the 3 stadiums are right.
  - Stadium moves (Cstc 1131639907): FM24 sends Barcelona to the Camp Nou on 1 Dec 2024. Editor sample spain_fm24_remove_stadium_change.xml (lsop 2, full olvl); the 2007/08 file clears the list with lsop 3, used here: 6 clubs of Spain, 13 of Italy, none of Brazil (table_22). The club's stadium equals the row's old one, so it stays at home. Not tested in the editor.
  - Youth fields: `cm0304_clubs` had written CM 03/04's second youth value (recruitment, Crcb) into youth facilities (Cyfb): 29 clubs of Italy, 3 of Spain. Now the first value → Cyfb, the second → Crcb (44 + 3 clubs). Youth importance (Cyim), youth coaching, corporate facilities, supporter profile and objectives: not found in CM 03/04. Barcelona's youth importance 19 (user's choice, no source).
  - Compared with the build before: only these club records changed.
- Club favourite / disliked persons (Cfvp / Cdsp) read from the installed database. Linked rows: Spain 773 + 196, Italy 1,440 + 379, Brazil 331 + 87. Favourites of Spain / Italy / Brazil: person absent from the file 435 / 786 / 213; the file has another version of him (Iniesta 824041 → the created one) 146 / 101 / 83; same id 192 / 553 / 35. Nothing written yet: the rule waits for the user.
- Club favourite / disliked persons applied (user, 2026-12-24: "Aplicar e gerar"; `fm24_club_relations.py` → `club_relation_records`). Replaces the decision of 2026-12-15 (same rule as the legends) for these two lists; legends / icons keep theirs (De Rossi out).
  - Rule: row linked to the file's version of the person (not a namesake, birth year more than one apart); person absent from the file: row left. Favourites: out are the players who arrived in 2003/04 (Kaka / Milan) or were not at the club yet (Villa, Belletti / Barcelona; user's idea: keep everybody who came before 2003). Disliked: a player stays when he is or was at a rival (FM24's list of rivals) or at the club itself (user's idea, instead of a minimum age); coaches and directors stay.
  - Favourites linked / deleted / same person / left: Spain 67 / 103 / 152 / 451, Italy 38 / 210 / 401 / 791, Brazil 41 / 39 / 27 / 224. Disliked: Spain 24 / 12 / 45 / 115, Italy 20 / 44 / 138 / 177, Brazil 16 / 2 / 10 / 59.
  - Rows as the editor writes them: 49 of 49 rows of its sample equal to the ones read; the set of `pers` has the form of the port's. No link to a missing person, none before the creation record. Compared with the build before, only these records were added. Not tested in the editor.
- Blank rows in the clubs' favourite / disliked persons: cause found (user's screens of Barcelona, 2026-12-24). The editor applies the file in order, and a row loses its person when the file deletes him (Xavi, Puyol, Villa) or turns a non-player into a player (Luis Enrique, Valdes, Nadal, Roberto Carlos, Ronaldo; FM24's type 1 → 2). Changes of those rows came later and failed. The legends do not have the problem: their rows are found by `stid`.
  - Fix (user: "ok, prossiga"): every row of a person of the file is deleted at the start of the file; the ones that stay are added at the end (lsop 0, then `pers`, `leve`, `perm`, `rrea` on the default row 100 / null / false / 1 / false, the form of the persons' own list `Pfvp`, accepted by the editor). Default row of the disliked list assumed equal (100 / null / false).
  - Replay of the files over FM24's rows in the editor's order: 0 failed changes; Barcelona 23 favourites, none blank. Over the Empty Database, which empties every row first, the added rows still name the right persons; the deletes find nothing and the emptied rows remain.
- Contracts and later persons (user, 2026-12-24: "sim", and "e quanto aos jogadores com situacao salarial semelhante ao de messi?").
  - Contracts (`contract_leftovers`): Messi's 367,050 a week, contract type and old transfers were FM24's own, shown by the editor because the file did not write them. For every base person at a club: wage 0, signing date and release clause empty where the file has none (Spain 671 persons, Italy 1,352, Brazil 103; 36 / 94 / 21 of them had a wage of today). Wage 0 = the game draws one: 600 of the 601 zero wages of the port in its day-one save.
  - Dropped: the 151 release clauses of Spain (port only; the FM19 original has none) and the 7 wages above the FM19 original's highest, 90,000 (Figo 250,000, Rustu and Saviola 150,000, Raul 110,000, Canizares, Baraja, Aimar 100,000).
  - Not written: contract type, extension options, old transfers. No sample names their properties; the merge should drop them. To check in a merged database.
  - Later persons: rows of persons absent from the file who came to the club from 2003 on are deleted, by FM24's own player / staff history. Deleted favourites / disliked / legends / icons: Spain 226 / 73 / 101 / 75, Italy 435 / 126 / 225 / 167, Brazil 104 / 44 / 39 / 74. Disliked: only a rival of level 50 or more explains the row (Sergio Ramos, Barcelona: Sevilla is 35).
  - A later job counts only for a person whose playing career FM24 has: Domenghini, Pruzzo and Branco have only their later jobs there and would have left the legends of the clubs they played for.
  - Checks: person and club checks 0; replay 0 failed changes in the two lists; no person lost; only these records differ from the build before. Not tested in the editor.
- Fields the merge loses (user, 2026-12-24, prints of Messi in the merged database): contract type and old transfers go, as wanted, but so do full name, height, appearance, squad number and preferred number. A base person is created again with the simple fields the file carries only; lists (languages, second nationality) stay. Squad number not returned (it is of today's club).
  - Preferred number found in FM24's database after the relation rows, on six values the user read in the editor (Messi 10, Pedro 7, Navas 22, Ramos 15, Busquets 5, Aspas none).
  - `Porl` = the player's preferred role, one bit per role (value 1: 602 of 608 are goalkeepers): inferred, not checked in the editor. Not written.
  - Saves hold drawn numbers too: of the visible attributes missing in Spain's file, 66 of 333 are equal in the FM19 and FM23 saves; of the personality ones, 101 of 244 (92 % of those the file has).
- The 2007/08 retro XML retired (user, 2026-12-24: 'apply and generate'), FM 2008's own database in its place. `fm08_db_reader` now reads preferred moves (player block +95, u64), staff attributes and staff CA / PA, and the release database (811 players the patch left without attributes: Stam, Romario). `fm0708_reader` removed.
  - Lost with it: attributes of 35 players (172 values; Pedraza 39, Paoletti 17, Vanigli and Riccio 16, Narciso 13...). Moves only the XML had: 127 (gained: 945).
  - Four of the five players the rules had not paired are twice in the retro database under two spellings (status.md).
- Hair colours our layer had written in FM19's scale (345 records, 1-6) go to FM24's (2 x old + 5); skin / hair 255 dropped.
- Staff block of FM24: [u16 n][n x 3 bytes] before the reputations (Culpi, Tedino); without it their values were read 3 or 6 bytes off - caught before delivery.
- Builds: checks 0, no person lost, no CA / PA changed. Not tested in the editor.
- 2003 positions restored (user, 2026-12-24: 'restore and generate'): the 155 players (Spain 71, Italy 53, Brazil 31) whose main position FM 2008 changed entirely. Same record counts; only their position records differ from the build before; checks 0.
- The same for the 34 players (Spain 14, Italy 16, Brazil 4) who had later positions since the 2007/08 XML (user, 2026-12-24: 'restore and generate'): 189 in all, no exception list. Only position records differ; checks 0. Records: Spain 332,338, Italy 412,764, Brazil 180,541.
- Import of the Spain file with the lost fields and the 2003 positions (user's print, 2026-12-24): Messi and Helguera right; 7 persons with failed changes: Reina 2, Valdano 2, Guti 2, Queiroz 1, Ivan de la Pena 1, Inaki Saez 1, Rustu 1. Five are those of 2026-12-23; Rustu and Valdano were not noted then.
  - Compared with the 4,793 persons of the file (what only they have): Guti = his two identical career plan deletes, the only ones in the file; Rustu = a language edit just before the list is cleared, the only one, no effect; Queiroz = probably the squad number 1 of a non-player. All three records are in the builds of 2026-12-23 too. Reina: only 2 of his 14 title deletes stay as a guess. Valdano, Saez, de la Pena: not explained, the change lines are needed.
- Brazil: the 5 filled clubs of the Serie C confirmed (user, 2026-12-24).
- Brazil's 527 doubtful players tested against every similar person, by first name and nickname instead of the surname: 155 differ in both and would go in, 372 stay out (251 same first name or nickname, 62 same birth date, 59 similar name). The 261 / 266 given before looked at the surname only. Nothing written yet.
- Failed changes of Spain, causes read in the user's prints (2026-12-24): Reina = his only two title deletes with a year and no date (Bayern 2015, Liverpool 2009); de la Pena = contract expiry of 2028 on a person without a club (the only one in Spain; Italy has Storari and Sabatini); Valdano = signing date and release clause emptied where they already are empty (`contract_leftovers`). Saez not seen. Fixes proposed, not made: clear Reina's titles (his edited list keeps titles of Liverpool, Napoli, Bayern, Milan, Aston Villa), no expiry without a club, no emptying where FM24 has no contract, and the three of Guti, Rustu, Queiroz.
- Brazil, all 1,027 candidates of CM 03/04 validated by script (user: too many to review by hand; result to be reviewed before they go in). The retro comes from CM 03/04: a similar retro person who is another player there (id, or birth date and name) is proved to be someone else.
  - In: 635 (345 without any similar person, 156 whose similar ones are all other players of CM 03/04, 134 with another first name, nickname and birth date). Of them 285 of the 325 missing, 252 of the 527 doubtful, 98 of the 175 filtered.
  - Out: 199 already in the retro (mostly the same full name with another date: Marcos, Alex Dias, Jairo; 16 of them among the 325, which `cm0304_find` had not seen because the dates are more than two years apart) and 193 without proof. Italy and Spain used the same `cm0304_find`: their 141 + 190 to be checked with this test.
- Brazil completed from CM 03/04 (user, 2026-12-24: 'yes, go on' to the 635 validated players, the clubs' data and the fixes). Built, not tested in the editor.
  - 634 players written. The 635th, Ishdorj Otgonbayar (5634564, Internacional), is left out: his nation (number 202 of CM 03/04) is not decoded. 483 have few or no attributes in any source: the game draws them from the CA. The CA / PA rule for young players raised 375 of them (Floriano 70 to 123): an error, corrected in the next entry.
  - Clubs: the reader took one nickname only; clubs with two (`general_block`) and records without the usual name block are read now: Brazil 55 of 60, Italy 99 of 100, Spain 140 of 172, no value read before changed. Italy gained 34 club values, Spain 33.
  - Stadiums of 2003 for 13 Brazilian clubs, id from CM 03/04 where FM24's own is later or another ground. FM24's kept for CSA, Gama and Palmas.
  - Last position / division: FM24's table of 2003, only of the three national divisions (the clubs have rows of state championships too).
  - Italy's 141 and Spain's 190 players checked by full name: no clear duplicate.
- Failed changes of Spain, last cause (user's prints of Saez, 2026-12-24): the emptied signing date of his national-team contract; the date stays. All seven fixed (`refused_records`, `contract_leftovers`, `career_plan_deletes`). Same cause elsewhere, in Italy: Sabatini and Storari (expiry without a club), Bettega (as Valdano), Trapattoni (as Saez), Thuram and Motta (languages). Reina's list is cleared: his debut for Barcelona goes too.
- Compared with the build before: Spain and Italy differ only in these records and the new club values; no person lost, no CA / PA of an earlier person changed.
- Brazil's players from CM 03/04 cut from 634 to 92 (user, 2026-12-24: 'apply and generate'). The user saw Levi (Atletico Mineiro, PA 167, 2 attributes) and Floriano (PA 148, none).
  - The PA is CM 03/04's own, read correctly: the retro keeps the same high PAs on empty profiles (Renato Medeiros 107 / 171). The error was ours: the CA / PA rule takes the PA as true, and it ran on profiles nothing supports (Levi 81 to 127); the checks looked for duplicates and lost records, not at the highest values.
  - The empty profiles were probably left out on purpose: of CM 03/04's players at the 60 clubs, the retro has 26 % of those without attributes, 49 % with 1-4, 70 % with 5-9, 86 % with 30 or more; low CA counts more (below 90: 15 %).
  - Now: only players with 20 or more of the 50 attributes in the built file (CM 03/04 + FM 2008 + FM13; a complete outfield player has about 39), with CM 03/04's CA and PA. No PA is altered. The 634 are in `brazil_cm0304_validacao.xlsx` (gitignored output).
  - CA / PA rule: not applied to players with fewer than 20 attributes, in any country (`balance.MIN_ATTRIBUTES`). `<country>_balancing.md` now ends with the extremes to look at before a delivery.
  - Cost: Sampaio Correa, Botafogo-PB, Campinense, Brasil de Pelotas, Palmas, Tuna Luso and Operario-PR have no player.
  - Club legends / icons are linked by name, and the added players had entered that match: Josimar (born in 1985) became a legend of Ceara, Tite and Dudu lost their link. They no longer take part (`legend_records`); 7 rows back as before in Brazil, 7 corrected in Spain, 1 in Italy.
  - Builds: checks 0, no PA changed; CA back to the original for 80 players in Brazil (61 of them added ones), 62 in Italy, 10 in Spain. Not tested in the editor.
- The same cut in Italy and Spain (user, 2026-12-24: 'remove and generate'): players from CM 03/04 with fewer than 20 attributes left out, Italy 141 to 72, Spain 190 to 67. Records 409,604 and 325,538, checks 0, no other person changed. The lists before: `output/2003/src/<country>_cm0304_players_before_cut_2026-12-24.csv`.
  - Two of Italy's removed players came back as loose overlay records: the FM13 / FM 2008 files still had them, and the readers match against the built file, so they kept themselves alive. Removed from those files by hand (step in new_country.md).
  - Their CA too stays CM 03/04's, as in Brazil (user, 2026-12-24: 'put back and generate'): 26 players in Italy, 2 in Spain (Ceccarelli 115 to 81, Cebolla 110 to 82); nothing else changed. Not tested in the editor.
- Careers, birth dates and favourite clubs completed (user, 2026-12-24, after Marques in a game of Brazil: 'ok, agreed' to the three). Not tested in the editor.
  - Careers of CM 03/04 (`cm0304_history`) for created persons with an empty history: Brazil 894, Italy 971, Spain 2,016. No existing history changed; no person lost.
  - FM 2008 pairs by CM 03/04's id, name and date: Brazil +18, Italy +10, Spain +20; no pair lost. Birth date corrected where both databases agree: 26, 14, 28.
  - Favourite / disliked clubs of FM 2008 decoded (fm08_database.md) and added where FM13 has none: 87, 148, 151 persons; clubs FM24 lacks left out.
  - The careers reach the legend rule (joined from 2000/01 on = deleted): 19 more rows in Brazil, 25 in Italy, 28 in Spain (Fernando Diniz at Fluminense, Clemer).
  - Leonardo Silva: FM13 has one favourite club, Bahia (75), not Atletico Mineiro.
  - Players without a club table entry stay in the file of their nationality (user: so that they appear although their league is not built).
- Wages of 35-40 euros at Atletico Mineiro (user's print): the file states no wage and the game seems to take it from the reputation; those players have CM 03/04's 30-70 (Alexandre CA 143, 60). CA 110+, reputation below 80 and no wage in the national divisions: Brazil 165, Italy 15, Spain 13. Copying CM 03/04's wages does not help (few, 250-375). Decided (user: 'ok, we can test'): their three reputations are left out, in Brazil only (`drop_low_reputations`).
- Atletico Mineiro in the editor (user's prints and decisions, 2026-12-24):
  - Mineirao is an alternative stadium too: FM24's own list (`Calt`, user's sample `brazil_fm24_atm_alt_stadium_delete.xml`: lsop 3), cleared now for every club whose stadium the file changes.
  - Legends / icons who came from 2003 on but are persons of the file stay (Hulk, Leonardo Silva, Tardelli): the test ran only for persons the file lacks. Now for all (`legend_records`, `later`). Count before the fix, by FM24's / FM13's career: Brazil 43, Italy 287, Spain 138.
  - Affiliations: cleared only where the original does (Italy 28 clubs, Spain 21); Brazil keeps FM24's. Stays so (user).
  - Final build: Spain 372,204, Italy 430,450, Brazil 204,248 records, checks 0, no person lost. Legends / icons deleted among the file's persons: 45, 287, 135 (Brazil, Italy, Spain). Alternative stadiums cleared at 13, 7, 10 clubs. Low reputations left out: 145 players. Not tested in the editor.
  - Old legends linked to a namesake (Paulo Isidoro of Atletico Mineiro, Paolo Rossi of Vicenza; 99 suspects: Brazil 42, Italy 36, Spain 21) stay as they are (user, 2026-12-24: no; some legends only have namesakes, not every one has a profile with history and relations).
- Brazil merged and in a game (user, 2026-12-24): wages right after the reputation test, so it now covers Italy (10 players) and Spain (11) too.
  - Legends and favourites of 2023 still shown (Hulk, Keno, Jair...) although the file deletes them; the rows it adds were there. Likely cause: the Empty Database deletes the persons first, and the delete no longer finds the row (the merged file is encrypted, not confirmed).
  - The four lists (legends, icons, favourites, disliked) are written anew: clear + the rows that stay (user: 'redo and generate'), as the FM23 port does. Persons found by id first (Marques, nameless in the save). Coaches follow the date rule (Cuca). FM13's careers cover those FM24 does not tell (Ronaldinho, Fernandao, D'Alessandro; `fm24_club_relations --fm13`).
  - Replayed: no record needs an old row, nobody twice in a list, checks 0. Spain 374,785, Italy 435,925, Brazil 206,456 records. To see in the game: rows of persons the file lacks (Reinaldo, Taffarel).
- Import of that Brazil file (user's print, 2026-12-24): persons 0 failures; in the editor Hulk, Jair and Keno are gone and Reinaldo, Eder and Taffarel stay (not merged yet). Clubs 13, one each: the alternative stadiums, written with a property that does not exist ('Cast', the sample's number read wrong; it is `Calt`). Fixed in the three countries, nothing else changed.
- Brazil: young players, duplicates, competition history (user, 2026-12-24: 'apply and generate'). 206,456 -> 213,317 records, checks 0; nothing changed outside these three groups.
  - 79 young players no retro database has (`young_reader`; `reference/2003/young_players/brazil.csv`), PA 115-173. User: no new rule is needed, FM13 is the first source of attributes and rule 2 gives the CA; club = the first one known (Dede, PA 173: Volta Redonda, his next club after SE Alianca). No 2003 value to compare with, so the attributes are FM13's of 2012; the game fits the CA-weighted ones to the CA. Left out: Walter and Bruno (no attributes in any source), six of 13 years (wait for Pato in a game). Cortez has no club (his of 2006 is not in FM24).
  - SAME_PERSON, six pairs: Danilo Larangeira, Lopes (Fluminense), Flavio Kretzer (Avai), Gabriel Limeira (Sao Caetano), each with one id in FM13; Antonio Barbosa Lima and Geraldo (America RN), same birth date and CA. Kept apart: Diego / Diogo Barcelos (two ids in FM 2008 and FM13) and the two Fabio Costa (birth dates and ids differ).
  - Competition history: 138 rows of 2004-2023 of 11 competitions survived the port's deletes (chtf 0 against FM24's 2 in the state championships, dates two years late from 2015 on, last seasons missing). Read now from the installed database (`fm24_comp_history`, table_26; equal to the user's export of Spain in 12 of 12 rows): 219 exact deletes replace the port's 287.
  - Divisions in the file: Serie A, B, C 20 clubs each; Serie D 73, FM24 has 64. No state championship is changed by the file.
- 2026-12-25 (user): Pato (13) appears in the game. Prints of failed changes: they are of the import of the previous Brazil file (206,456 changes; the current one has 213,317), so the missing Dede and the failed competition deletes say nothing about the new file. It is the build before the `Cast` -> `Calt` fix too (13 `Cast` records), which explains the 13 failed clubs.
  - National team history: `table_34.dat` of the installed database holds it: [u32 competition index][u32 team index][u16 start year][u16 end year][u32 stage index][u32 second stage index][u8 won][u8 result][5 x ff or value][u32 opponent team index]...[u32 index][u32 id][u32 id]; stages in `table_23.dat`. The 48 deletes of the three countries compared with it: one differs, Brazil's 1301389 of 2016 (file: stage 77, no second; FM24: 73, second 77), the one that failed in the editor. Not deleted by the files, after 2003: Brazil 4 (1301389 of 2019 and 2021, 1301387 of 2021, 1301385 of 2022), Italy 10, Spain 4.
- 2026-12-25 (user: 'apply and generate'): three files rebuilt. Compared with the previous builds, nothing else changed. Checks 0. Not tested in the editor.
  - `retro2003.fm24_national_history`: the national team's rows come from the installed database, no longer from the FM19 original; `national_history_deletes` writes them. Copa America 2016 corrected, later results added: Brazil 17 -> 21, Italy 18 -> 28, Spain 13 -> 17; the other 47 records came out identical.
  - Six Brazilians of 13 added (`young_players/brazil.csv`), real birth dates, CA = PA - 100: Sidnei (Internacional), Elkeson (Vitoria), Pedro Botelho (Figueirense), Alan (Londrina; his other club of that year, Vasco, is a loan), Rene Junior (Criciuma), Edenilson (Caxias).
  - Records: Brazil 213,902, Italy 435,935, Spain 374,789.
- Brazil imported (user, 2026-12-25; the file of 213,902 records): no failed change in persons, clubs, competitions and nations. Dede is at Volta Redonda, Elkeson at Vitoria. Merge and game not done yet.
- Birth date of Ricardo Annes Guimaraes, president of Atletico Mineiro (user, 2026-12-25: 'correct and generate'): the port creates him with 1991, CM 03/04 and FM 2008 have no date. Now 1962-03-27, from Banco BMG's public reference form of 2019 (`fm24_layer.BIRTH_DATES`). He was the only dated person of the three files born after 1989. Brazil built again: 213,902 records, checks 0, only this record differs.
- Supporters (user, 2026-12-25: keep FM24's values). FM13 has loyalty, passion, patience, affluence and temperament (Csly, Csps, Cspt, Csaf, Cste in its editor; not expectations) with values of its own for 160 of our clubs (Brazil 41, Italy 86, Spain 33), the others 10 in all; FM 2008 has only a percentage of hardcore fans; nothing found in CM 03/04. Supporter objectives: in none of the three.
- Italy imported (user, 2026-12-25; the file of 435,935 records). Clubs: the 15 known reserve-team changes. Persons: 9. Eight are presidents or directors: the emptied signing date and release clause of `contract_leftovers` (+ contract expiry of Berlusconi, Giraldi, Leonardo) are refused for the board jobs (PCJO 1, 2, 38); no longer written (`refused_records`, also Alemany in Spain). Javier Zanetti: his career-plan delete, dropped.
- Retired numbers (user, 2026-12-25: 'apply and generate'). FM24's rows found in `table_extra_3.dat` of the installed database: [u8 count] + rows [u8 number][u32 person position, ffffffff none][u8 reason], sorted by number. Checked against the user's print of Roma and the editor sample of Milan / Roma. 106 rows in the clubs of the three countries; 10 roster clubs not located.
  - Rule: a number stays if the tribute was already valid in 2003/04 and nobody of the file wears it. Aldair's 6 stays (user: he left Roma in 2003; retired that year, back in use in 2013). Vasco 11 stays (reserved to Romario since January 2002).
  - 68 deleted (Italy 41, Spain 20, Brazil 7), exact rows in `reference/2003/retired_numbers_<country>.json`, written first in the file: the rows must still name FM24's person (the file deletes FM24's De Rossi). Left as FM24 has them: rows without a year found. Years from numericalcio.it and other pages, listed with links in `output/2003/fm24/retired_numbers.md`; for five numbers only the year of the honoree's death is known.
  - A club without a located start gives its rows to the club before it: Rogerio Ceni's 1 was read at Uniao Sao Joao (336), it is Sao Paulo's (337, by position and person). Xerez 1 has the same doubt, not touched.
  - Records: Italy 435,954, Spain 374,807, Brazil 213,909. Compared with the previous builds: only these records differ. Not tested in the editor.
- Italy imported again (user, 2026-12-25; 435,954 records): persons no failed change, clubs only the 15 known reserve-team ones, none from the retired numbers. Roma showed only the 6, without a player.
- Four retired numbers given back (user, 2026-12-25): Roma 7 Bruno Conti, Sampdoria 10 Mancini, Athletic 1 Iribar, Betis 3 Gordillo. They had been deleted because a player of the file wears the number, but reason 4 ('Famoso') is a historic number others may wear: Pellegrini has worn Roma's 7 since 2017, Sartor did in 2003-05. Now deleted: Italy 39, Spain 18, Brazil 7 = 64. Italy 435,952, Spain 374,805 records; only these rows differ, checks 0.
  - Roma 6 stays without a linked player, as FM24 has it (user: only the four numbers back). Not tested: whether the rows keep their person after the merge with the Empty Database.

## 2026-12-25 - history moved from status.md

Text as it stood in status.md; superseded by its current state.

**Italy (pilot):** `python -m retro2003.fm24_layer italy` → `output/2003/fm24/italy_fm24_final.xml`. Imported over the
default FM24 database, merged with the Empty Database, failed changes checked in the editor.

**Done:** the port's records in FM24 form, divisions, competition / club / player history, identity, finances,
records, legends / icons, captains, orphans, port duplicates merged, person check before import (both lists 0).
FM13 overlay: personality, positions, feet, hidden attributes, birth days, staff attributes, preferred moves,
club relations, achievements, future coaches (groups A / B / C / S; A needs FM13 staff CA / PA). FM 2008 overlay
for the groups FM13 lacks (Maldini, Nedved, Panucci...). Height / weight of created persons without one: FM 2008, else
FM13. Days in club / nation emptied. Last build 360,757 records (2026-12-22), with `--no-manual-edits` (user: the
original database's values only): the 2,814 values captured from the editor are not applied; the 6 hand-checked
weights and the FM13 / FM 2008 overlays are.

**Italy, balanced build (`--no-manual-edits --balance-players`; 2026-12-23; merged with the Empty Database and a game started by the user 2026-12-24, no new failure in persons; next: [in-game checklist](ingame_checklist.md)):** same pipeline as Spain (rule of thirds v4, CA / PA rules, full-name matches,
FM24's favourite clubs written), `--no-manual-edits`, 384,933 records, checks 0; previous file:
`italy_fm24_final_before_calibration_2026-12-23.xml`.

**Italy, squads completed (2026-12-24; not imported yet):** 171 persons added: 137 players of the
[CM 03/04 database](../../formats/cm0304_database.md) and 34 of the port that our split or layer had lost (log, 2026-12-24).
The file merged and in a game is the one before it: `italy_fm24_final_before_cm0304_2026-12-24.xml`.

**Italy, file before it (2026-12-24, 406,860 records, checks 0; not imported yet):** the one below + reputation 9000, the national-team deletes in
table type 10 and 4 players of Vicenza the first list had skipped.

**Italy, clubs completed (2026-12-24; imported, clubs and persons tabs ok; includes the squads above):** `retro2003/cm0304_clubs.py` with
`reference/2003/clubs/italy.json`: stadium of 2003 for 6 clubs (Chievo had one of 286 places), attendance typing errors, last position
and division of 2002/03, missing facilities / balances / attendances from CM 03/04. 399,164 records, checks 0; only club records changed.
Previous file: `italy_fm24_final_before_cm0304_clubs_2026-12-24.xml`. Not done: capacities smaller than in 2003 (Udinese, Ascoli, Cagliari...).

**Spain, file before it (2026-12-24, 326,919 records, checks 0; an earlier build of the day was opened in the editor by the user):** first country done with the whole CM 03/04 step (`cm0304_find`, `cm0304_reader`,
`cm0304_clubs`): 190 players, Geli and Mateo back, clubs completed (6 stadiums, 66 last positions, attendance / training facilities);
previous file `spain_fm24_final_before_cm0304_2026-12-24.xml`.

**Spain before it (2026-12-23):** calibrated build, rule of thirds v4 + CA / PA rules on every player (`--balance-players`, the optional
[player balancing](../../../extras/player_balancing/README.md); changes in `output/2003/fm24/spain_balancing.csv` / `.md`), 308,570 records (sixth balanced build, 34 more persons matched to FM13 one by one; since the fourth: drawn PA of 6 created persons left empty, Arrieta CA 45, attributes missing in the file from the anchor; FM13 / FM07-08 matched by full name too; FM24's favourite / disliked clubs written for the persons the Empty Database deletes), original values only (the user's manual edits not
used, user), not imported yet. Before it (2026-12-22): `spain_fm24_final_before_calibration_2026-12-23.xml`, 294,343 records, PERSON / CLUB CHECK 0, division sizes
20 / 22 / 20x2 / 18x5. Imported by the user but for the last fix (see "Waiting for the user").

**Brazil (eighth build, Pato's CA / PA set; the seventh: 40 more persons matched to FM13 one by one, 2026-12-23; `--balance-players`):** `output/2003/fm24/brazil_fm24_final.xml`, 178,264 records (2026-12-24: 12 transfer / wage values, 17 national-team deletes and the club favourite / disliked persons added), PERSON / CLUB CHECK 0, divisions
20 / 20 / 20; attribute repairs and player balancing (12,216 values; `brazil_balancing.md`); not imported yet. Previous file:
`brazil_fm24_final_before_pato_2026-12-23.xml`; the second build was imported by the user with no failed change. Division list for review: `output/2003/fm24/brazil_divisions.md` (the 5 filled clubs of the Serie C confirmed by the user, 2026-12-24).

**2026-12-16:** FM13 / FM19 matches widened (birth year off by one or more, surname spellings, first-name
variants; review list `output/2003/fm24/italy_fm13_loose_matches.md`, rejections marked "REJECTED (user)" there:
Sereni, Lenzi); FM13 goalkeeper byte fixed (byte 2 = sweeper, was read as GK); after the user's import: FM13
staff values dropped for persons the file makes players (Valoti), FM13 level sets on FM24's club rows dropped
(Sicignano). Manual editor edits: `python -m retro2003.editor_edits` captures them into
reference/2003/manual_edits/<country>.csv, applied last by the layer (Italy: 1,619 values, 2026-12-18).

**HIGH PRIORITY - persons at a club the FM24 database lacks (user 2026-12-16):** the club cell stays empty and
their job / contract changes fail. Rule: they become free agents (`free_absent_club_persons`: contract records and
relation rows naming that club dropped); every build still prints the CLUB CHECK (must be 0) and writes
`output/2003/fm24/<country>_absent_clubs.md`. Italy: Valenzana 6100166, 17 persons (Buglio + 16 players, PA <= 115)
now free agents; 2 of them have no name in the file (3266182137932848476, 4110142666136002064) - to investigate.

**2026-12-18 (user's notes on the manual-update XML):** histories of the FM19 base stubs the MadScientist
revives (Kaka had Pirlo's career; Pirlo, Del Piero, Baggio, Vieri, Thuram... another player's) now come from the
FM19 XML's own rows (14 persons); all 14 positions written for 994 players (0 where no source names one: Rui
Costa / Emerson / Nakamura centre-back values). Applied the same day (user): injury proneness from FM07-08 over
FM13 (345 persons), no second favourite-club row where FM24 holds the club (5), looser FM07-08 matching (6 pairs,
accepted by the user: Cafu, Fernando Couto, Guly, Sereni / Serena), Mancini's positions from the
port (exception list POSITIONS_FROM_PORT). FM13 club relations decoded for all (the reason byte was read as a
parse failure): 1,752 Italy persons with relations (was 1,211); 1,763 favourite + 387 disliked clubs added. The user's
attribute edits (62 players of Roma / Milan / Juventus, 1,619 values) captured into
reference/2003/manual_edits/italy.csv and applied last (user 2026-12-18); 2026-12-20 round (48 Inter / Juventus players) added: 2,814 values
of 110 players.

**Waiting for the user**
- Italy: import the file with the completed squads and clubs; look at the stadiums of Chievo, Torino and AlbinoLeffe (first use of `Csti` by the layer).
- Spain: import the new file; the 7 persons with failed changes should be gone. Then a new game.
- Brazil: import the new file; look at the clubs with a new stadium. Look at the legends, icons and favourites of Atletico Mineiro: the names of 2023 gone, Reinaldo, Eder and Taffarel still there (they are persons the Empty Database deletes). The other candidates of CM 03/04 stay out: 392 not proved new, 542 with fewer than 20 attributes (`output/2003/fm24/brazil_cm0304_validacao.xlsx`). In all three countries: look at the failed changes in the Nations tab, never checked.
- Brazil: merge with the Empty Database and a new game (postponed by the user). To see there: the Serie D, 73 clubs in the file against 64 in FM24. State championships: the file moves no club, their sizes are not known.
- All three: no failed change is left to expect in the Nations tab; look at the national team's history (nothing after 2003). Least certain: Spain's World Cup of 2022, the only row with a stage of a long id (2000223074).
- Spain's file still has 3 records of the port that delete Joaozinho (19010554), a young player now in Brazil's file.
- Spain: every division down to Segunda Federacion checked in the editor (user 2026-12-22, equal to the file). Imported
  by the user 2026-12-22: `spain_fm24_final.xml` (293,529 records). Competition history complete, nothing left to delete by hand.
- Messi test (7458500, `ATTRIBUTES_FROM_SAVE`): his 40 unnamed attributes written from the FM23 save. These are FM23's
  own 2022 values (the port does not edit them), not 2003 research. Checked by the user (2026-12-22): ok. Same for 22 more in Spain and 74 in Italy
  (`output/2003/fm24/<country>_save_attributes.md`). Both files rebuilt 2026-12-22 (Spain 294,343 records, Italy
  360,757), Spain imported by the user but for the last fix (Salgado / Casillas achievement without a year, log).
- Italy re-imported 2026-12-22: 15 clubs (accepted) and 7 persons with failed changes, none serious (log). Merged and a
  game started 2026-12-24, no new failure in persons. Next: the in-game checklist and a day-one save.
- Manual Roma edits (`anexos-claude/italy_fm24_final_roma_att.xml`, 693 values of 24 players): NOT in the file
  (csv deleted at the user's request, 2026-12-16; user: the FM07-08 overlay comes first). They became the default
  of the user's editor database, so the file now writes EVERY attribute of Roma's players (`attribute_reset`,
  FM23 save values, then the FM13 pass): 59 players, 1,040 attributes; all 1,069 edited attributes covered.
- FM 2008 overlay done (`python -m retro2003.fm08_db_reader <country>`, then the build): fills the groups FM13 has
  no value for; Italy 278 persons (positions 264, feet 258, hidden 260, moves 157, personality 45, staff 3).
  Its 98 pairs by surname + birth date (`output/2003/fm24/italy_fm0708_matches.md`) accepted by the user
  2026-12-16; a wrong one found later: mark it REJECTED there and rerun the reader.
- Earlier checks still open:
  - Future coaches of group A: Aloisi (Totti, Pirlo and Davids ok, user 2026-12-22).
  - FM13 achievements, including 37 rows that differ from an FM19 row by one year.
- Item 4 (mass check of the merged save, `python -m retro2003.merged_check`) still open:
  - check person type, club / contract, squads and club lists;
  - confirm duplicates = 0.

FM 2008 row of the open items, as it was:

| Item | Priority |
|---|---|
| **FM 2008 (original game), complete database** ([format](../../formats/fm08_database.md)): second source after FM13 for every field group since 2026-12-24 (the 2007/08 XML is retired): Italy 505, Spain 527, Brazil 287; attributes only, not CA / PA. The three files were rebuilt with it and with the corrected pairs: Italy imported, merged and in a game (user 2026-12-24); **import Spain and Brazil** (the previous Spain and Brazil files hold data of other persons; Italy's of four). Still open: values against the FM 2008 editor (Totti, Delvecchio, Marcelinho Carioca), rows 'not used' in `output/2003/fm24/<country>_fm08_matches.md` | **next step: import Spain, Brazil** |

## Spain imported, retired numbers of Barcelona and Celta (2026-12-25)

- Spain imported (user's print; 374,805 records): clubs with failures = Malaga only, 4 of its 225 changes, the count of its known old affiliation deletes. Persons and Nations tabs not reported.
- Barcelona still showed five retired numbers: 1, 3 and 5 without a player, 4 Koeman, 4 Guardiola. Cause: the scan of `table_extra_3.dat` accepted only lists without a repeated number, and Barcelona has two 4s. Scan repeated without that condition for the three countries: only Barcelona and Celta (two 10s) had been missed.
- FM24's rows: Barcelona 1 Victor Valdes, 3 Pique, 5 Puyol; Celta 10 Iago Aspas and a 10 without a person. Deleted (user: 'delete and generate'): these four named ones. Kept: both 4s of Barcelona, Celta's 10 without a person (honoree unknown).
- Spain 374,809 records; only these 4 rows differ from the file before, checks 0. Deleted now: Italy 39, Spain 22, Brazil 7 = 68.
- Current Spain file imported (user, 2026-12-25; 374,809 records): Barcelona shows only the two 4s (Koeman, Guardiola), Celta only the 10 without a player; other tabs ok (user). Next: merge and game.
- Current Italy file imported (user, 2026-12-25; 435,952 records): Roma's 6 without a player and 7 Bruno Conti, Nations tab ok (user). Stadiums right (user's prints): Chievo Marcantonio Bentegodi, Torino Stadio delle Alpi, AlbinoLeffe Gewiss Stadium (Atalanta's, under FM24's present name). `Csti` written by the layer works. Next: merge and game.
- Current Brazil file imported (user, 2026-12-25; 213,909 records): Atletico Mineiro right - retired 1 and 12 gone, Mineirao, Reinaldo / Eder / Taffarel among the legends, Hulk / Jair / Keno not.
- Review list for the user, nothing applied: `output/2003/fm24/review_duplicates_young.md` - the four duplicate pairs (one person each in FM13, FM 2008, CM 03/04 and on the web) and 48 absent young players (Italy 12, Spain 36), clubs checked on the web.

## Four duplicates merged, 48 young players added (2026-12-25, user: "apply and generate")

- Duplicates (`SAME_PERSON`): Vashchuk 106993, David Castedo 9350, Mohamed Sarr 837276 (surname Sars -> Sarr), Possato (Bahia) keep their record and CA / PA; the copies go. Their entries in `fm08_db_reader.CONFIRMED` are no longer needed.
- Young players: `reference/2003/young_players/italy.csv` (12) and `spain.csv` (36). PA of FM13, CA = PA - the age's gap, first club known from 2003 on. Seven clubs changed by public sources (Azpilicueta, Ekiza, Xumetra, Aleix Vidal, Sergio Escudero, Hervas, Marilungo). Club of 2003 not confirmed: Viera, Ibai Gomez, Borja Gomez, Viola, Matilla, Nsue, Victor. Left out, no attributes: Mandi, David Lopez.
- Found by the comparison with the build before:
  - The new persons brought back rows of FM24's present club lists: Zapater (18) favourite and icon of Zaragoza, Cala and Jonathan Viera (13) disliked by Valencia, Tenerife... A young player added from FM13 is now left out of the four lists (10 rows, Spain only).
  - With the careers of CM 03/04 in the file, a common name + a club in common paired Roberto Gomez Lopez (815002) with Roberto Gonzalez Fernandez (6703243): kept apart (`fm13_db_reader.NOT_SAME`). The same rule now pairs Chupi (Alberto Moreno, 811150, the same id in FM 2008 and CM 03/04): attributes and birth date (14 October, was 24 March as in CM 03/04) of FM13.
- Italy 436,913, Spain 377,639, Brazil 213,796 records; checks 0; besides the 52 persons only Chupi and Zaragoza's two lists differ. Not imported yet.
- 2026-12-25 (user): countries are built by persons at a club, descending; England first (4,876 in the source, then France
  3,098, Germany 2,272). A size cutoff for an own file was questioned (a small country with active leagues); proposed instead:
  every country with an active league, pending.
- England, first build (2026-12-25): 630,413 records, checks 0. Seven tracked divisions (to National League North / South,
  ids 5123054 / 5123055 taken from the saves' club lists and the port's Cdvi, editor confirmation pending); target = FM23
  day-one save's lists. South Shields and King's Lynn, moved there by the port, are dropped. A source value `08q` broke the
  FM 2008 reader: attribute values that are not numbers are now dropped before the repairs. Spain not rebuilt with the new
  ids: one person (Barandiaran) is in both files.
- 2026-12-25 (user): no size cutoff, every country with an active league gets its own file. National League North / South ids
  confirmed in the editor (5123054 / 5123055). England imported: failed changes in persons and clubs, under investigation.
- England import (user's prints, 2026-12-25): about 33 failed changes in persons (Cristiano Ronaldo 9) and 10 in clubs
  (Chelsea 4), none in competitions or the nation. Found so far: Ronaldo's port delete of Juventus (level 50) misses FM24's
  row (level 70), so Juventus stays; the port's delete of Real Madrid (FM24 90, FM13 70) works. Henry's finishing 19 is the
  rule of thirds as defined (FM13 18, one point above stays). Open: whether Ronaldo keeps Real Madrid.
- 2026-12-26 (user's prints, then 'ok' to the exception): failures of Ronaldo = the port's deletes naming FM23's rows
  (favourite persons 8, Juventus 1); of Chelsea = the port's sets in a list the build writes anew. The blank favourite of
  Chelsea was Gudjohnsen's deleted record. Fixed; Ronaldo keeps Real Madrid (FM24's level 90). England rebuilt, 629,442.
- 2026-12-26 (user: automate the 81 rows; keep the captains' research as a step of every country): England's history rows
  carried the final's stadium (table_26's 4th extra = index of table_21.dat), now decoded: 185 rows deleted by the file, none
  by hand; the two null and void 2020/21 seasons of the sixth level written with cnod = true (untested). 6 failures fixed
  (retirement delete after a clear, favourite-person edits with no row, Delap's career plan). England 629,517.
- 2026-12-26 (user's prints of Nuneaton, Milner, Gascoigne): a club history delete of the port naming another competition than
  FM24's row is replaced by ours (England only: 3 rows); Gascoigne's career plan (added, then filled: the sets fail) and the
  wage of a person without club dropped; Milner's achievements replaced by a clear (as Reina).
- 2026-12-26 (user's prints of Whitley, Cheyrou, Juninho): created persons whose port deletes leave fewer history rows than
  the sets name are replayed with the rows meant (3 persons); port list sets naming a person by <integer Pers> alone are
  written <large> + DBID (FM24 took them and left the person blank); Juninho's delete of an FA Cup row is Middlesbrough's
  League Cup 2004 (by the final's date); translated common name written without odvl.
- 2026-12-26 (user's prints, fourth build): Juninho's achievements rebuilt (clear + FM19 + the 2002 World Cup; rewriting
  the port's delete failed); translated common name not written; Hasselbaink's deletes before his list's clear dropped; no
  provisional-contract flag for Reeves / Clough; no contract expiry for board members the file creates; Pwbr dropped for
  non-players. User: import and merge are slow - collect work and all failures before asking for an import.
- England, additions before the next import (2026-12-26): 26 players of CM 03/04 (55 proposed; 29 left out by the registered cut of 20 attributes), 14 young players (FM13, PA 140+; clubs of Smalling, Sturridge and Gibbs by public sources), 23 captains, 15 retired numbers, club data of CM 03/04, England added to LOW_REPUTATION.
  - FM17 tried for England (user): only 2 more young players (Ritchie, Mee); in the lists of the other three countries 20 of 137 are there only thanks to FM17. A fix of the search added Sam Hutchinson (negative PA in FM13). The three wait for the user's decision; the XML is to be built once after it.
- User (2026-12-26): the search for missing young players uses FM13 only from here on. England closes with 15 (Hutchinson included, PA -8 in FM13, written as 145).
- England in game (user's print of Arsenal, 2026-12-26, build before the captains): Henry, Vieira, Bergkamp, Adams, Bould and Brady in neither the legends nor the favourites panel, although the file writes them in both lists. Cause not found; all six are in both. Pirès shown as an icon: the file had no career for him (fixed by cm0304_history in the next build).
  - User: a test for errors the editor does not report → `retro2003/silent_check.py`.
- Legends read in the user's save (2026-12-26): a row linked to a person that does not exist becomes a name-only legend (Dixon); created persons show; the six missing ones all exist in the game under their FM24 id and are also in the favourites. To tell the two causes apart: Nottingham Forest, Peter Taylor (legend only) against Stuart Pearce (both).
- John Terry (user, 2026-12-26): acceleration 12, agility 11, pace 11 (FM 2008's; CM 03/04 and FM13 give 8-10), `DECIDED_ATTRIBUTES` in balance.py.
- Nottingham Forest (user's print): Peter Taylor (legend only) is missing like Stuart Pearce (both), so being a favourite is not the cause. One icon row is blank.
- England, final build with Terry (2026-12-26), not imported. A wider search for silent errors, candidates presented to the user before entering silent_check: Bury without a squad (the roster names 2000230152, the persons are at 623, which the file marks extinct), weight 120 / height 0 or 73, legends linked to a person under his FM24 id (218, cause not proven), a nameless player, a contract ending before the start, CA 100+ without a wage.
- User (2026-12-26): silent_check gets candidates 1-3 (squad under 18, height / weight, nameless player or contract ending before the start); the others are discarded, the favourites + legend check removed.
  - Bury: the FM23 game's new Bury (2000230152) is not in FM24; rosters json back to 623. A roster club the port marks extinct loses that record (also Virtus Entella, Lugo, Málaga B at the next builds of Italy and Spain).
  - Heights / weights no player has (port, 120 kg / 0 cm / 73 cm) are dropped.
  - The user's editor prints of Nottingham Forest (merged database): favourites, legends and icons are written and linked; the game shows fewer (cause not found). Blank favourite rows are persons without a record in England's file.
- England in game (user's print, 2026-12-26): Rooney natural centre back; the file writes 0. Save of the imported build against the file: 18 of the players found show Pdce 20 (17 created, 1 base), no other position differs. Their records do not differ from the others' (1,758 with 0 in the file have 1, the stored empty, in the game). Cause not found. Seen before in kind: 2026-12-18, players without position records got the editor's centre-back value (positions_complete).
  - Fix to be confirmed at the next import: an empty Pdce is written 1 (centre_back_empty), not 0.
  - silent_check: empty Pdce written 0, club history row after 2003, duplicate person operation; with --save, positions of the game against the file (part of the England persons are not found in the save, Rooney among them).
- England built (2026-12-26): 635,921 records, person and club checks 0; Bury 19+ players after 4 more of CM 03/04 (Woodthorpe, Preece, Porter, Nugent); 3,004 empty centre backs written 1; no height or weight out of range. Not imported.
- England imported (user, 2026-12-26, 635,921 records): no failure in persons; clubs: Macclesfield 2, Chelsea 1. Rooney still a natural centre back: writing 1 instead of 0 did not help.
  - Cause of the centre backs: order of the records. The fourth build against its save, 1,791 players: with a 20 written before Pdce, 0 of 396 affected; without any 20 in the file, 8 of 8 outfield players affected; Pdce written before the 20, 11 affected (10 outfield, 1 goalkeeper) and about 1,370 not (why only some: not known). The editor seems to give the default centre back 20 back when a change leaves the person without a natural position.
  - Fix: `natural_position_first` (natural position, others, centre back last; no 20 at all → the best position raised to 20); `centre_back_empty` removed. To be confirmed at the next import. Same pattern in the current files of Italy (1,676 + 20 without a 20), Spain (1,651 + 8) and Brazil (1,370 + 3): they get the fix at their next build.
  - Cause of the club failures: icons Zola (1 set) and John Askey (2 sets). `port_person_refs` writes the person in full since this day, the next sets of the row still named him by the short id in "stid". Fixed; 3 such sets in England, none in the other countries.
  - silent_check: natural position missing or written after the centre back, legend / icon sets naming another id (in place of the check of the empty centre back).
- England rebuilt (2026-12-26) against the imported file: same number of records; changed: empty centre back 1 → 0, 23 best positions raised to 20, the 3 icon sets, CA of 10 young players (the 1 had entered the ability estimate: Baros 154 → 141, exactly at the limit of the rule: estimated recommended CA 141, 13 below his own; to be checked against the editor's recommended CA). Checks 0. Not imported.
- England imported again (user, 2026-12-26): no failure in clubs. Rooney now a goalkeeper (print: goalkeeper 20, midfield and attack 1, defence 0): his goalkeeper 5 (FM13) was written after the outfield positions.
  - The editor's rules found from it (docs/formats/editor_xml.md): the simulation gives Rooney's 14 values and 1,790 of the 1,791 players of the fourth build's save (exception: Steve Daly). It explains the 11 cases left open above, but Daly.
  - Fix: goalkeeper value of an outfield player → 0, outfield value of a goalkeeper → 0. silent_check runs the simulation on every player. Changed by the editor in the current files: Italy 113, Spain 76, Brazil 146 players (England, the file just imported: 57).
- England rebuilt (2026-12-26): only position records differ from the imported file; the simulation finds no player the editor would change; checks 0. Not imported.
- Prediction checked in the editor, same import (user's prints): Alan Tate a goalkeeper, all 14 values right; Billy Turley (goalkeeper 20, striker 2 in the file) no longer a goalkeeper, as predicted, but a striker 20, not a centre back: when the centre back is lowered after the change to outfield player, the best other position becomes 20. Rule completed from him; the new build has no player with both kinds of positions.
- England's last build imported (user, 2026-12-26): Rooney, Alan Tate and Billy Turley right in the editor. John Terry's acceleration, agility and pace (12, 17, 11) confirmed in the file imported.
- Henry favourite of Arsenal in the editor and not in the game (user), and the same for legends: the earlier conclusion that the game hides them was wrong, the rows are lost in the merge. Fourth build against its save, 219 lists of favourite / disliked persons: 638 persons under an FM24 id missing, created persons nearly all there (243 of 245).
  - Rule: docs/formats/editor_xml.md, "A person under an FM24 id in a list". The simulation (`fm24_layer.merged_lists`) gives every FM24-id person of the 161 lists where it leaves one, 0 differences. Legends / icons: same form of records, the save was not decoded for them.
  - Fix: `persons_last` writes such a person as the last set of his row; favourites / disliked get levels that differ (362 lowered, Arsenal: Vieira 99, Adams 98, Henry 97, Bergkamp 96). 1,704 rows. Simulated: 0 sets fail, 0 blank rows of an FM24 person.
  - England rebuilt: 636,121 records, checks 0, only the five list properties differ from the file imported. Not imported. Lists with rows lost in the current files: Italy 490, Spain 206, Brazil 136; they get the fix at their next build.
- silent_check reviewed (user, 2026-12-26). Wrong before: a value of `odvl` could be read as the current one; attributes counted by the prefix PD instead of the profile's list; the birth date read from other bytes of the save (Rooney, Ledley King not found); captains without a club in the file passed; the save was walked from six persons, one is enough. New: lists with rows lost in the merge (in place of the check of the "stid"), and with --save the persons missing from the clubs' lists.
- England audited from end to end (user, 2026-12-26): code of the session, input data, pending reviews, steps against Italy / Spain / Brazil, full run.
  - The build of 636,121 records had an error of the code: a constant with a name used twice (`PERSON_LISTS`) turned off the clear of the
    favourite / disliked persons whose port only deletes rows (Cristiano Ronaldo's case). Renamed `NAMING_LISTS`.
  - Step 10 (pairs with FM13 confirmed one by one) had been skipped: 187 pairs, same name with the same birth date or the same club in
    2001-2004. Many had not matched because the reader took a look-alike of Asian characters for a name ("Dean", "Mark").
  - Contracts at the extinct Rushden & Diamonds (6, goalkeeper Turley among them) and Chester City (1) → the clubs that play the season
    (`contract_successor` in the rosters json).
  - One person twice at one club, birth years one or two apart: O'Leary, Souness, Redknapp, Royle, Osibov; Tolson (one copy nameless).
    Merged (`SAME_PERSON`), Pekerman of Spain as well.
  - Andrew Davies born 17 December 1984, not 1979; Paul Groves' contract a year later; PA below the CA → the CA (Filan, Tom Williamson).
  - Pairs confirmed one by one: the date FM 2008 and CM 03/04 agree on goes over the file's.
  - Save of the fourth build against its file, 3,676 players: CA, PA, reputations, height, weight, feet, hidden attributes, skin, hair and
    nation equal but for 4 values (Filan and Williamson, PA below the CA; Jimmy Davis, 73 cm; one foot 18 → 20). A foot of 22, 43... is
    a 20 in the game. A file without nationality gives England. Players not in the save: clubs of divisions the game did not load, and Bury.
  - silent_check: new checks from these cases (probable duplicate, extinct club, club without a goalkeeper, PA below the CA; with
    --save the fields above and the players of loaded divisions who are missing), run on the four countries' files.
- User (2026-12-26): permanent rule, every error found becomes a check run on every country; no country is done before a day-one save has been
  compared with its file (new_country.md).
- England confirmed (user, 2026-12-26, 638,331 records): no failure in persons or clubs; in the game Henry is favourite and legend of Arsenal,
  Rooney a striker, Rushden has its goalkeeper, the four managers appear once.
  - Day-one save against the file: positions of 3,353 players, 0 differences; 219 of 220 lists of favourites / disliked compared, nobody missing
    (638 missing in the save before); 3,719 players compared field by field, 2 values differ (a foot 18 → 20; Tom Williamson's PA 61 → 129,
    cause not found: 103 other players with a PA within 5 of the CA kept it). This proves the rules of the merge (`persons_last`) and of the
    positions (`natural_position_first`) in the game.
  - Found by it: Mário Jardel twice at Bolton, one copy with the names split in another way. Merged; silent_check now compares, inside a club,
    persons of the same birth date by common names or one letter of difference.
  - A few persons are in the save and not decoded by our reader (Robbie Fowler, first record of the table; Proudlock; Jason Fowler).
- Italy, Spain and Brazil rebuilt with England's corrections (user, 2026-12-26: "generate the three, one round of import"): full pipeline, then
  compared by property with the file before. Italy 437,088, Spain 377,195, Brazil 214,725 records, checks 0. Not imported.
  - Lists with rows lost: Italy 490, Spain 206, Brazil 136 → 0. Positions the editor would change: 113, 76, 146 → 0.
  - Merged (`SAME_PERSON`): Aldo Spinelli, Bruno Saitor / Saltor, Dmitry Torbinskiy, Manuel Carou, Arnau Riera. Joseba Barandiaran only in England's file.
  - Creation records (ADDR) gone for 7 (Italy), 30 (Spain) and 61 (Brazil) persons added from FM13 / CM 03/04: FM24 has them, so none is
    needed; the identity step had not seen them before. They carry a person type and the clears of FM24's lists, as 16 in England do.
  - Captains: Spain 8 clubs, Brazil 2 (`captains_spain.json`, `captains_brazil.json`); no source found for the others.
  - Birth dates corrected: Spain about 20, Brazil 12. The CA of young players follows them (at most 14 points).
  - A person whose id is in the FM24 save without a record of his own stopped `fm24_identity` (Italy): the next one is tried.
  - Order: the first layer still uses the readers' old output, so a person who left the file can keep loose changes (PERSON CHECK 2 in
    Spain); the second build has none. Judge the checks on the last build only.
- Positions of 2003 over FM13's where FM 2008 supports them, and Robert Pirès by hand (user, 2026-12-26; merge_rules.md). The four countries rebuilt: 414
  players, the ones of the reviewed list (`output/2003/fm24/positions_fm13_review.md`), nobody else's positions changed; checks 0, same number of records.
  The CA of 6 young players moves with the positions (Godfrey 77 → 62, Rickards 52 → 66, Paro 110 → 119; three by 1-3). Not imported.
  - Rule of thirds unchanged: a new anchor (the higher of FM13 / FM 2008) for dribbling, work rate and off the ball was studied and dropped, it raised too many players.
  - silent_check: positions other than the rule's; with --save the players of the rule whose CA-weighted attributes the game lowered by more than 0.5 on
    average. The game moves all of a player's by the same amount. In England's day-one save, before the rule, the players of the rule (158 compared: mean
    0.14, 61 over 0.5) are like the others (3,518: 0.13, 1,190), so read the list against the others' share, which the check prints.
- Empty careers filled from FM13 (user, 2026-12-26; merge_rules.md), found from Cesc Fàbregas. Players: England 354, Brazil 383, Spain 174, Italy 50;
  3,466 seasons, 1,691 of them with unknown games. The reviewed list (`output/2003/fm24/empty_history_review.md`) but for 18 players whose only clubs FM24
  lacks, and one more (Tyrone Berry). Records: Italy 438,130, Spain 379,927, Brazil 221,479, England 647,160; checks 0. Not imported.
  - Persons under an FM24 id need no clear: in England's day-one save none of the 108 without a career row in the file has one in the game.
  - Simulated: every set of the filled rows finds its row. Legends and icons follow the new careers: a few who came to the club later left the lists
    (Michu, Rafael Sóbis, Jesús Gámez).
  - silent_check: every player at a club without a career row whom FM13 can fill, a lone clear not counted as a career. The older check needed CA 130+
    and took the clear for a career.
- Rule of thirds, largest loss (user, 2026-12-26; extras/player_balancing/README.md, step 7): dribbling, work rate and off the ball of 18 or more lose 3 at
  most. 130 values of 125 players raised, none lowered (work rate 82, off the ball 25, dribbling 23), and Pirès' dribbling, 17 by the rule itself: his entry in
  `DECIDED_ATTRIBUTES` removed. One estimated CA follows (Craig Dobson 58 → 71). Goalkeepers are reached too (Riesgo's off the ball 8 → 15). The four
  countries rebuilt, same number of records, checks 0. Not imported; the effect in the game is not known.
- Italy imported (user's print, 2026-12-26, file of 12:31): 438,236 changes loaded, as many as the file holds. Clubs = the same 15 accepted reserve-team
  residuals (Union Brescia 3, Virtus Verona 2, 13 x 1; decision of 2026-12-12), nothing new. Persons tab, merge and day-one save not reported yet.
- Italy's day-one save compared with the file (2026-12-26; Serie A and B loaded).
  - Right: every player of Serie A and B but three; no duplicate, no deleted person left; all 217 favourite / disliked lists; no position differs; careers of
    2,711 players, 2,647 of them equal row by row; the empty games / goals cells arrive as unknown (255). CA-weighted attributes lowered by 0.25 on average, almost
    only young players with a low CA (at CA 140+ the mean is not lower than the file's).
  - Missing in the game: Raúl González, Domenico Cristiano, Morris Molinari, the only created players without a birth date in the four files. Dates of CM 03/04
    (same club and CA; FM13 and FM 2008 agree): `fm24_layer.NO_BIRTH_DATE`.
  - 64 careers with rows without a club: clubs FM24 lacks. Six are in the file under another id (Avezzano, Fermana, Aquila Montevarchi, Turris,
    Viterbese, Valenzana Mado) → `successor` of `rosters/italy.json`. The others stay so (defunct or foreign clubs, 1 to 8 rows).
  - The game raises the stronger foot to 20 when the file has less (22 players): normal, no longer reported.
  - Other players not found (C1, C2, Mattersburg): leagues not loaded; not judged.
  - Reader fault: `walk_person_records` took look-alikes for the trailers at the start of the table and lost Maldini and Davids (both in the game, user). Now the
    entity ids must rise, stay under 2,100,000,000 and be confirmed by the next trailer. FM23's day-one save: 334,231 persons instead of 331,224. The readers
    were run again. In the files: Calvaresi (career, contracts), Johnson Hippolyte (attributes, positions), Juan José Cañas (Spain; exists in FM24, so
    he is no longer created). Brazil: no record changed.
  - New checks in silent_check: created player without a birth date; career rows at a club the file has under another id. Left there: AS Cosenza (1404802), 1 row,
    another club than Cosenza (1124) as far as known.
- Careers that start late completed from FM13 (user, 2026-12-26; merge_rules.md), found from César (Lazio). 2,082 players, 5,819 seasons: Italy 587 / 1,670,
  Spain 444 / 1,093, Brazil 274 / 865, England 777 / 2,191. Numbers of a season in common changed: 1,009 (Italy 283, Spain 387, Brazil 89, England 250); 36 left, two rows
  of the same season and club. Mostly seasons that had 0 games; 16 seasons go from 5 games or more to 0 (Kaká 2000: 27).
  - Simulated: every career as the rule gives it, no set that finds no row but England's 5 of before, no other record changed. Nine rows are of children
    under 10 (Amelia 1987, Konchesky 1986), all with 0 games: FM13's, kept.
  - In Italy 8 more careers have rows of Fermana and Viterbese (FM13 rows left out before, the clubs now known by their new id).
  - silent_check: a career FM13 starts earlier. Records: Italy 447,233, Spain 386,668, Brazil 226,609, England 659,178; checks 0. Not imported.
- The 16 seasons FM13 gives 0 games and the file 5 or more keep the file's numbers (user, 2026-12-26; `fm24_layer.PLAYED`). 993 seasons with FM13's numbers. Built
  and compared: only those 16 changed. Records: Italy 447,229, Spain 386,664, Brazil 226,607, England 659,164; checks 0. Not imported.

## 2026-12-26 - readers reviewed (`fmretro/readers/`), every error now in `fmretro/readers/check.py`
- FM13: 17 clubs had the wrong id in the club table, a legend of the club read as the end of its record (Alavés 1688, Torquay 727,
  Independiente Medellín 425, Alcoyano, Primeiro de Agosto...). Their favourite / disliked rows were lost: 32 persons in Spain
  (Alavés), 18 in England (Torquay); Italy and Brazil have none. Spain and England get them with their next build.
- FM13: the cache of the decompressed files did not tell one database folder from another (`--db`).
- CM 03/04: Algeria (id 5, not 1) and the nations with long ids (Mongolia, Dominican Republic...) read; record type 4 = referee.
- FM13's personality and player tables hold 132,946 more ids than the reader returns: rows left without a person record (checked: about ten
  real persons are missed, Benjani Mwaruwari and Nadjim Abdou among them).

## 2026-12-26 - builds that repeat, and their comparison (`fmretro/record_ids.py`, `fmretro/compare_builds.py`)
- `db_random_id` now comes from a generator seeded with the country; before, two equal builds gave different files.
- Tested in copies of the project, the four countries: old code against new code = same records, same order (Italy 447,335, Spain 387,165,
  Brazil 226,632, England 659,570 as the comparison counts them: a little above the build's own count, which takes some groups of
  records as one); two builds with the new code = identical files. No XML of `output/` was written again.
- Against the files of the same day, before FM13 was read again: Spain 55 favourite / disliked records more, England 33, as expected. One more in
  England, not expected: Andrew Davies (1915388492), injury proneness 14 → 10. `england_fm13.json`, read again, has him born in 1979, not 1984, so the
  rule for those born from 1984 on (FM13's value stays) no longer takes him. Corrected below.

## 2026-12-26 - injury proneness by the corrected birth date
- The rule (born 1984 or later: FM13's; before: FM 2008's) ran before the birth date was corrected. Andrew Davies (1979 in the file, 1984 by hand)
  10 → 14 and Paul Gallagher (1983 in the file, 1984 in FM 2008 and CM 03/04) 2 → 6. `fm24_layer.born_from_1984`.
- New check in silent_check: an injury proneness other than the source of the birth date gives. On the current files: Italy, Spain, Brazil 0,
  England 1 (Gallagher; Davies was right in it, and wrong only from FM13's new reading on).
- The four builds simulated without writing an XML, old rule against new: only these 2 records of England change; the check is 0 in all four.

## 2026-12-26 - tests with one command (`tests/`, `python -m unittest`) and `requirements.txt`
- 59 tests: split (the null-Pcti pattern, ownership), FM24 form of the records, dates, port records dropped, PA, injury proneness, positions, history,
  silent checks, comparison of builds, reference data (a club in one division only), and `fmretro.readers.check` on the games extracted.
- Proved by breaking 22 rules one at a time in copies: each one made a test fail. In a clean clone, without the games' files, 58 pass and 1 is skipped.
- No code of the conversion changed.

## 2026-12-26 - fm24_layer.py split by subject, first four parts (`retro2003/layer/`)
- `records`, `lists`, `positions`, `careers`, one commit each. The definitions were moved, not rewritten: the 232 of the old file
  exist once each, with the same syntax tree and the same comments.
- Each part built in memory for the four countries, without writing an XML: the bytes of the file are those of the code before (16 of 16), and so are the
  other files and messages of the build. The scripts that import the moved functions (silent_check, readers) give the same results.
- Seen on the way, there before: `fm19_lost_fields` writes its json in another order at each run (a Python set), so the records of a build after a new
  run of it can come in another order. Not changed.

## 2026-12-26 - fm24_layer.py split by subject, the rest (parts 5 to 19)
- First, on its own: `fm19_lost_fields` writes the persons in the order of their ids (they came in the order of a Python set, another one in each run).
  The next run of it changes the order of the records of a build once, and never again (`tests/test_lost_fields.py`).
- `fm24_layer.py`: 4,522 lines → 285: the steps of the build and the order of the rules. `retro2003/layer/`: 17 modules, 93 to 553 lines. The country is a
  parameter (it was a global), and `main` is a list of steps; the rest was moved, not rewritten.
- Each part built in memory for the four countries: the same bytes as before (60 of 60). `--layer-only` and `--club` compared for Brazil, and 11 scripts that
  import the moved functions run before and after with the same results; `fm24_save_relations` and `editor_edits`, which need a file of the user, only imported.
- Found by reading, before any build: a comment left behind by its constant (BIRTH_DATES) and a wrong name in the step that writes the single file.

## 2026-12-27 - a command for old data (`retro2003/stale_data.py`)
- The dates of what each script reads and writes, in the order of new_country.md; it warns and runs nothing (user). The table of files was checked with a
  trace of 19 scripts run on Brazil: only reports are not in it. The readers of the built file and the build feed each other, so that pair is not compared.
- First result: Spain and England wait for a build (fm13 json of 17:39, built file of 17:26 / 17:29); the readers of all four are older than the
  identities and FM23 persons read again at 16:23 - 16:33, and the splits older than Italy's rosters json (6 successors added, no division changed).
- Brazil run again in a copy, most of the steps listed: the content is the same (the XMLs differ in `db_random_id` only), so its warnings are about dates
  only. Not checked: `fm24_db_persons.json` (the copy had only Brazil's built file), the scripts that need the FM24 save, and the other countries.

## 2026-12-27 - Who owns a person: the club's own nation, FM24's nationality
- Asked by the user: Marques (Nagoya Grampus) is in Brazil's file, is Guardiola in Spain's? He was in none: a base person at a club of Qatar, and the
  port writes no nationality of his. `retro2003.fm24_nations` reads it from FM24's installed database (3,644 of 3,644 persons as in the FM24 save),
  else from the FM19 save. Only persons with a club or a CA in the source: the others (a date, a former contract, type 5) stay out.
- The country of a club came from the career rows of its players: one wrong row each took Spartak Moscow to Spain (1988), Mattersburg to Italy (1996)
  and Hapoel Petach-Tikva to England (1992); 55 clubs in all. Now: rosters json, the club's own record (662 of 662 right), a career row last.
- Clubs of a country with its own file that no career row named are recognised too, so their foreigners go there.
- A club of a country without a file decides nothing: nationality (Marques, Batistuta → Argentina), as in practice until now.
- Persons, compared on the whole source (in / out): Italy 59 / 27, Spain 8 / 58, Brazil 58 / 38, England 553 / 34. Spain's 8 include Guardiola and
  Hierro (11949). No file split or built yet: all four have to be split, read and built again before the next import.
- `silent_check` looks for the squad of a club of another country; `tests/test_split.py` has the cases.
- Goal (user): every country and league of the original CM 03/04 (43 countries). The FM23 port has 35 of them playable; per version: [leagues.md](leagues.md).
  Each of the 43 gets a file of its own (user): none is in a region any more, and the file comes when its competition ids are in `fmretro/nations.py`
  (the tables left the splitter). Colombia had them: 744 persons, 4 of them from Brazil and 7 from Argentina. The other 29 wait for their ids
  ([ids_to_confirm.md](ids_to_confirm.md), read by `retro2003.competition_ids`); until then their persons go by nationality (Marques stays in Brazil's file).

## 2026-12-27 - Spain and England built; a person in two files
- Built with FM13 read again (and FM 2008, CM 03/04, FM24's relations and database after it). Spain 58 records more: favourite / disliked clubs, and Juan
  José Cañas (1401), now with FM24's relations. England 659,197 records: 33 more, and Paul Gallagher's injury proneness 2 → 6. Checks 0.
- Joãozinho (19010554), a young player added to Brazil, was deleted by Spain's file, where the source has his old club: the splitter left the added
  players out of their own country's file only. Now out of every file (`tests/test_split.py`), and silent_check looks for a person in the built files
  of two countries: he was the only one of the four. Already in the files of 2026-12-26.
- Spain split, read and built again: 386,719 records, 3 fewer, all his. Kept as `spain_fm24_delivered_2026-12-27_v2.xml` (the one without `_v2` still has
  him) and `england_fm24_next_import_2026-12-27.xml`. Not imported yet.

## 2026-12-27 - Spain imported: affiliations of Málaga
- The file `_v2` (387,165 changes in the editor). User's prints: failures only in Málaga (6 of 222) and Málaga B / Malagueño (1 of 34); no other club or
  person was reported.
- Málaga 4: its known old affiliation deletes (since 2026-12-22, no effect).
- Málaga 2 + Málaga B 1, new: the port marks Málaga B extinct, takes the mark back and writes the affiliation of the two clubs again. Since 2026-12-26
  `drop_extinct_roster_clubs` left the mark out, so the edits had nothing to write again. Now the mark stays where the port takes it back itself
  (Málaga B, Lugo); Bury and Virtus Entella still lose it. New check in silent_check: 3 edits in this file, none in the file of 2026-12-24
  nor in Italy, Brazil and England.
- Spain not built again: the fix goes into its next build.

## 2026-12-27 - B teams without their main club (Spain)
- User, in game: Barcelona B is not linked to Barcelona. The link is a row of the main club's affiliations (Cafl, type 4). The source deletes two old
  partners of Barcelona; `deletes_only_lists_to_clear` (2026-12-12) made one clear of it, as if the source deleted every row, and the B team went too.
- FM24's links read from its installed database (`club_links.dat`, new `retro2003/fm24_club_links.py`). Lost in the Spain file: 20 B teams (Castilla, Atlético
  de Madrid B, Sevilla Atlético...). Italy, England and Brazil: none; their clubs have no link of type 4 or 5 in FM24.
- New `layer/affiliations.py`: after our clear the reserve teams are linked again (type 4 and 5, 29 in Spain), without those linked after 2003 (Celta 2009,
  Eibar 2015, Osasuna 2020). A list the source clears itself (Eibar) stays empty. The start date is not written (Basconia, 1977). silent_check reports a
  B team lost this way. Tried on the current file in memory only: 270 records more, 0 lost. The form is the port's own for a new row.
- Confirmed in the editor (user, 2026-12-27): `spain_barcelona_b_test_fm24.xml`, only Barcelona's 10 affiliation changes, all applied; Barcelona shows
  in Barcelona B's affiliations, so the editor fills the B team's side itself. Still to be seen in game, after Spain's next build.
- FM24 already links Málaga and Málaga B (type 4): the three failed edits of this import wrote a link that was there.

## 2026-12-27 - Seasons lost in the careers of created persons
- User, in game: Amedeo Carboni (Valencia) without 1990/91-1996/97. The source has them (Roma). Also lost: Fernando 1995-1996, Marchegiani 1986-1990 and
  1992. One cause: some of the port's operations have the cell `hsfl` as text in the old row and the rows of the list have it as a number. They named no row
  for the port's author either, who did the edit again right after; the FM24 form writes both alike, so here they counted.
- `layer/port_history.py`: such operations are left out of a career when more of its other operations then find their row. Scored in the four countries:
  without them nothing is left over in any of the 29 careers concerned. Built in a separate folder with and without the rule: only career records change, the
  three careers get their seasons back; England 4 careers change in one row (3 nearer to CM 03/04, 1575600194583167811 loses one goal).
- silent_check: a season the port writes for a created person and the file lacks. Current files: these 3 persons only; after the rule 0 in the four countries.
- Seasons the source itself lacks inside a career, FM13 or CM 03/04 having them: 187 persons, 275 seasons, listed for the user in
  `output/2003/fm24/career_gaps_to_check.md`; NOT applied. Of them 12 are no gap: the season stands under another year with the same games and goals
  (Marchegiani, Seaman, José Mari, Yordi), and filling it would write it twice; 28 name a club FM24 lacks.
- No country built again: the rule goes into the next builds (Spain, Italy, England).

- User, same day: apply group A of the list only (131 persons, 189 seasons: Italy 102 / 137, Spain 6 / 6, Brazil 4 / 5, England 19 / 41). New
  `layer/career_gaps.py`, by the list's criteria and not by a list of names. Built in a separate folder: the same persons and seasons as the list, the 56 of
  groups B, C and D untouched, no failing edit, checks 0. silent_check reports a sure season still missing. In the next builds of the four countries.

## 2026-12-27 - Future coaches and the clubs' lists
- Future coaches without staff attributes (user, 2026-12-27; found with Luis Enrique 1123): without a club in FM13's 2012 database, he took his job from FM24
  and with it only the job preference, although FM13 has his 29 staff attributes and staff CA / PA 140 / 165. The FM24 job now counts like FM13's for
  group A (born up to 1973, coaching job, staff CA / PA in FM13): 29 persons more (Italy 19, Spain 4, Brazil 1, England 5), the others unchanged.
  `layer.overlay.coach_group`; silent_check "future coach without FM13's staff attributes". In the next builds of the four countries.

- Club favourites / disliked (user, 2026-12-27; found with Alex Rae, who stayed disliked at Derby once he had type 3): `person_facts` counted only type 2 as a
  player, so the rules for players skipped who is player and coach. Type 3 counts now: 29 rows fewer (England 25, Spain 2: Simeone at Athletic, Paco Jémez at Las
  Palmas; Italy 2: Pecchia at Latina, Vecchi at Pergolettese; Brazil none), nothing else changed. silent_check "favourite / disliked person the rule leaves out"
  applies the rule to the finished file. In the next builds of the four countries.

## 2026-12-27 - the clubs' international competitions (`retro2003/international_clubs.py`)
- Complement of `retro2003/international.py`: 184 editions of 10 club competitions (seasons starting in 2003 or later, the countries' rule) and 118 cleared
  record fields (the port's for the Champions League, UEFA Cup, Super Cup and Euros; the World Cup's from the user's editor export). Imported in the joined file, 0 failures (section below).
- World Cup test: the 5 deletes failed with season 2000, the value stored; the editor writes the year of the edition. Its export is
  `reference/2003/comp_history/world_cup_editor.xml`; the 5 rows of `international_fm24.xml` are equal to it.
- Not known: whether the editor takes a clear whose old value is the port's (FM23, dates shifted) and not FM24's; AFC 2023 has a flag (chtf 16) not decoded.
- Rows of 2016 stored with season 2000 in 43127172 and 43127173: skipped by the filter of the countries' files, still to look at.

## 2026-12-27 - Titles of national teams and awards: a file of no country
- User, in game (prints): Spain's honours still show World Cup 2010, Euro 2008 / 2012, youth titles and awards up to 2023. The splitter gives each record to a
  country, and the history of these competitions and the awards (62 lists the source clears or cuts from 2004 on) are of none.
- New `retro2003/international.py` and reader `fm24_awards.py`: 606 titles from 2004 on, 864 years of awards, 13 lists cleared, all rows read from FM24's
  installed database. The five World Cups equal the user's editor export (`world_cup_test_fm24_editor.xml`): host nation in `hst1`, season = the
  year when the database has 2000. Award columns: types and order equal the source's; the values differ only where FM24's row has other persons or ages.
- Left out: 31 tournaments without a winner (2020 / 2021 mostly), 1 row of 2006 (chtf 1), the rows of 2003, the awards the source does not touch (Spain's
  young player of the year among them), the national team's records. No competition is also in a country's file.
- `fm24_club_history.index_table` took "none, none" for an id: nations 752, 767, 800, competition 1 and one team were lost. Fixed.
- First import: see below. Least certain: the award rows (no editor export of one).
- Imported by the user, same day: 12 of the 1,483 changes failed in the Competitions tab, in 11 African and Arab competitions. All 12 named team 83886080:
  `index_table` read row 0 of the team table three bytes early (team 5; nation 5 as 327680). Fixed, with a test; no country's file or data has these ids. The
  Awards tab was not reported; 3 award rows (102412 of 2016, 102411 of 2016 and 2019) had the same error with nation 5. The editor loads one XML at a time.
- Awards tab of the same import (user's prints, 2026-12-27): 603 of the 733 rows of 39 awards failed. In each award the failures are exactly the rows with a
  position written or without a third name (102411: 2 more, nation 5); all the other columns are right. So 16384 is the FM19 form of "none"
  and the position bits and the empty place have another FM24 form. `international_awards_test_fm24.xml` gives each candidate form its own award.
- Result (user's prints): right are the position as FM24's own number (36 of 36 rows), null for 16384, and an empty place as null team + empty name (20 of 20);
  the 12 competition rows passed. One failure left, award 8425287 of 2013: a tab inside a name of FM24's row (7 rows, also the one failure of 127210), now written `&#9;` (not tried yet).
  `international_fm24.xml` generated again with these forms.

- Search for the missing young players as a command (user, 2026-12-27): `retro2003/young_find.py`; section "Extra step, every country" in `new_country.md`. It
  proposes only; no list and no XML changed. Against the four lists: all the listed with PA 140+ in FM13 are found (Italy 12, England 15, Spain 31, Brazil 58
  proposed, and 3 of Brazil among the doubtful); the others came from FM17's PA. Not listed yet, for the user to decide: Italy 1 (Casarini), Spain 1 (Raúl
  Baena), Brazil 11 (Ganso, Leandro Damião, Réver, Marcos Rocha, Guilherme, Lucas, Ernando, David Braz, Leandro Almeida, Wallyson, Leandro Donizete).
  - The name rule of `cm0304_find` does not serve FM13's persons (Pedro Botelho = Zé Roberto, "certain"): `who_is` asks for more of the name the less of
    the date agrees. The nation of a club comes from FM13 (`fmretro.readers.fm13.club_nations`).
  - FM13 has another nation for 13 of the 662 clubs of the rosters (Goiás under Iraq, Vitória under Bulgaria): the rosters json comes first now. Two more
    players of Brazil found: Ânderson Martins (2114099) and the left back Márcio (311916, 6 attributes).
  - 14 added to the lists (user, 2026-12-27; no XML built): Brazil 12, Italy 1, Spain 1. Club of 2003/04 confirmed by public sources for 9 (David Braz:
    Palmeiras, not FM13's Mirassol); first club known for 5 (Leandro Damião, Marcos Rocha, Lucas, Leandro Almeida, Wallyson). Márcio left out. Casarini
    keeps FM13's birth date (7 August 1989; public sources say 7 September). Next: `young_reader` for the three countries, then the build from step 1.
  - Deola (316612) is in two lists of Brazil, `cm0304_players` and `young_players`, with two birth dates; the file has one person. Not changed.
- `retro2003/international_all.py` joins both files (the editor loads one XML at a time): `international_all_fm24.xml`. The clubs' half was checked against
  FM24's rows: no edition from 2004 on is left in the 10 competitions. Imported by the user, same day:
  1,785 changes, no failure in the Awards (61) and Competitions (108) tabs. So the tab as `&#9;`, the clears whose old value is the port's and the AFC row
  with chtf 16 are taken too. Still to be seen in game, after the merge.

## 2026-12-27 - One file for every country, and Barcelona's icons
- User: the countries joined in one file with `international_all_fm24.xml` once is left for the END of the project (tested then; he expects the editor to take
  it at a high cost in speed). Until then the international file stays out of the countries' files. No command for it yet.
- User, in game: Xavi and Puyol twice in Barcelona's icons, in neither legends nor favourites. In the editor (prints) each is once in the legends and once in the
  favourites, linked, and not in the icons. Cause not proven. Luis Enrique, also in the squad and in both lists, was not reported; he has FM24's
  own id, Xavi and Puyol were created by the retro. In squad + legends + favourites: Spain 49, Italy 50, England 81, Brazil 9. FM24 itself has active players
  in both lists of their club (Koke), so the form alone is not the error.
- Rejected by the user (2026-12-27): taking out of the favourites those who became famous after 2003 (Messi, Piqué, Valdés). Kept on purpose: the project wants
  the players to have a chance to repeat part of their real careers.
- Xavi and Puyol twice, continued: both entries open the same profile (user), so no second person is made from the name; the save has no name-only
  legend of them, and its favourites have each once. Luis Enrique appears once. Open idea, not proven: the level as favourite (95 against 90). To
  be tried in game on Real Madrid (Raúl 100, Roberto Carlos 90) and Deportivo (Mauro Silva legend only, Manuel Pablo and Fran icons).
- Spain's day-one save read (`silent_check --save`, `merged_check`): no position differs, 95 of 95 favourite / disliked lists compared, no person deleted
  by the file is present; 3 persons missing, 6 pairs of the same name and birth date.
- Legends twice in game, pattern found (user's prints, 2026-12-27, Barcelona, Real Madrid, Deportivo): a CREATED person who is legend and favourite shows twice
  (Raúl, Xavi, Puyol, Songo'o, Djukic); a created one who is legend only does not show (Mauro Silva; Djalminha and Naybet are not in the print either); a
  created one who is favourite only shows once (Iniesta, Casillas, Capdevila), as does a person of FM24's own id (Roberto Carlos, Makaay, Luis Enrique). The level has
  nothing to do with it (the idea above is refuted). To test: a created person written as favourite only.
- The four of Spain's save (2026-12-27):
  - Ángel (6704094, Valencia) IS in the save, as 28793866481352836, with a first name only and no usable identity, so `silent_check` did not find him. The id is not in
    FM24 (nor in the FM19 save); the port gives it first name, birth date and contract only. CM 03/04 has the id: Angel Amarilla, 27.7.1981, CA 123 as in the
    file. The save also has Ángel Roberto Amarilla Lezcano with the same date.
  - Álex Monserrat (Calahorra / Villajoyosa) and Jorge Fernández (Calahorra / 67082860, which is Corralejo in FM13): each written twice by the retro database, same birth date, city,
    height and positions. CM 03/04 has each once: Monserrat at Villajoyosa, Jorge Fernández López at Corralejo.
  - Miguel Ángel: two persons, not a duplicate: goalkeeper González Álvarez (1.86, Caudal) and defender Martín Tejedor (1.82, Pájara Playas), with the same common
    name, birth date and city. `merged_check` compares the common name.
- Messi in game (2026-12-27): 3.6 lower in each attribute that counts for the CA (technique 20 -> 16.4). Positions equal in every kept build since 2026-12-22, so
  not the 2003 positions; CA 115 until 2026-12-23, 140 since. General: of 2,232 players of Spain compared, 1,185 lose more than 0.5 on average, 297 more than 2. The
  attributes ask for more than the CA. The section of `silent_check` shows only players with 2003 positions.
- Three duplicates of Spain merged (user, 2026-12-27; `SAME_PERSON`, takes effect at the next build): Ángel 6704094 → Ángel Amarilla; Álex Monserrat → the
  Villajoyosa copy; Jorge Fernández → the Corralejo copy (67082860), which receives the career of the Calahorra one. Tried on the records of the built file: nothing
  of the dropped copies is left. New checks in `silent_check`: "probably one person at two clubs" and "player without surname and nation": these
  three in Spain, none in Italy, Brazil and England.
- Messi, the user's idea (2026-12-27: off the ball and work rate took CA points) fits: between the two kept builds of 2026-12-23 off the ball went 13 → 18 and work rate 7 → 9
  (balancing), with CA 115 → 140. Cost per point estimated from 1,124 attackers of the save (R2 0.93, mean error 5 CA): the two take about 4 CA,
  0.2 less in every attribute: 16.4 / 16.4 / 15.4 (technique, dribbling, finishing) would be 16.6 / 16.6 / 15.6, shown as 17 / 17 / 16, the values the user remembers. No kept
  build has that state, so it is an estimate. Nothing changed.
- Test of the created legends: `output/2003/fm24/created_legends_test_fm24.xml`, eight created persons at Deportivo: A legend + favourite, B legend, C favourite, D icon,
  E icon + favourite, F legend without name, G favourite of level 100, H legend without name + favourite (the others 95). To be imported alone over the default database.
- Messi CA 140 → 144 (user, 2026-12-27; `DECIDED` in `extras/player_balancing/balance.py`), attributes and PA 200 unchanged; from the next build of Spain on.
  Expected in game: technique 17, dribbling 17, finishing 16. To be checked in the next day-one save.
- Test of the created legends in the game (user's prints, 2026-12-27): A and H (legend + favourite, with and without a name) twice among the icons; E (icon + favourite) once
  among the icons and once among the favourites; B and F (legend only) once among the icons; C (favourite 95) once among the icons; G (favourite 100) once among
  the legends; D (icon only) once among the favourites. Rule: legend / icon row left out when the created person is a favourite too (`layer/created_legends.py`): 212
  rows in the built files (Spain 67, Italy 34, Brazil 38, England 73), no other row changed; new check in `silent_check`. From the next builds on.
- Legends that vanish (Mauro Silva, Djalminha, Naybet), probable cause: the merge renumbers the created persons into 2002040996-2002071685 (Spain's save), and
  the numbers these three have in the file (2002042806, 2002042811, 2002042789) belong to other persons in the game; those of Raúl, Xavi and Songo'o to
  nobody. B and F of the test have numbers outside that range and show. Created persons who are only legend / icon with a number inside it: Spain 14, Italy 73, Brazil 25,
  England 13. Favourites are not touched by it (Iniesta, 2002042858, shows). Not proven, nothing changed: open.
- Off the ball and work rate, all of Spain (user, 2026-12-27; estimate with the balancing's CA model and the day-one save): 1,133 outfield players with
  one of the two changed measured; 94 lose a step of 0.2 (two of them 0.4) in every CA attribute, 83 gain one, 956 neither. Shown value lower in most attributes, as Messi: 23 players, 8 of
  CA 120 or more; higher: 14. List: `output/2003/fm24/spain_offball_workrate.md`. Goalkeepers not measured.
- The legends that vanish become favourites (user, 2026-12-27; `created_legends.lost`), same level and role: Italy 72, Brazil 25, Spain 14, England 13 = 124 (125 above counted one
  Italian who is legend and icon of one club twice). Cause checked in the day-one saves of Spain, Italy and England: the merge's new numbers start at 2002042189 in all
  three (the range given above, 2002040996-2002071685, had persons under FM24's ids in it), no created person keeps the number of the file, and every one of these rows of the
  three countries has a number another person has in the game (14, 73, 13). Tried on the four built files: no other row changes, no set
  fails, the lists are the same after the merge. New check in `silent_check`. To be seen in the game: Mauro Silva, Djalminha and Naybet at Deportivo.
- Spain built for import (user, 2026-12-27; `--balance-players`), 386,833 records, kept as `spain_fm24_delivered_2026-12-27_v3.xml`; person and club checks 0. The
  preparation steps were run again (Raúl Baena, Barcelona, added to the young players), and the readers of FM13 / FM 2008 and the build twice: the dropped copy of Jorge
  Fernández still had FM13's data (step 11 of new_country.md). Against the previous delivery 24 persons differ: the three pairs, Baena, Messi's CA, the
  four future coaches, careers. Ángel Amarilla's career is CM 03/04's now: 27 games of 1999 at 102472, only in FM13, are out.
- Spain in the game (user, 2026-12-27, third delivery): Barcelona B linked; Xavi, Puyol, Raúl, Djalminha, Naybet, Songo'o, Djukic once each; Messi technique 17, dribbling 17,
  finishing 16. Mauro Silva, Djalminha and Naybet were in the favoured personnel, not among the legends / icons: the column `perm` of the favourite decides the list
  and our rule wrote false for all. Now true for a `Clgl` row, false for a `CIcl` row (99 and 25 of the 124: Italy 59 / 13, Brazil 19 / 6, Spain 10 / 4,
  England 11 / 2). `silent_check` compares `perm` too. No XML built; the delivered Spain file still has it wrong.
- Save of Spain's first day, third delivery (2026-12-27): no position differs, 95 of 95 favourite / disliked lists agree, no deleted person present, the pairs Amarilla,
  Monserrat and Jorge Fernández are one person each; "duplicate" left: Miguel Ángel, two real persons. Dzyuba, Oleg Ivanov and Shishkin (1529) still missing.
- Verza (José Antonio García Rabasco, 3558242564055669964) is in neither save of Spain: his uid has the same high half as Roberto Canella's (3558242564057666261), and
  the merge keeps one person per high half. England's save the same: Chris Smith (Peter Cavanagh stays) and Daryl Allen (Steve Daly stays). Italy and Brazil have
  no such pair. New check in `silent_check`.
- Repaired (user, 2026-12-27): Verza, Chris Smith and Daryl Allen get a high half of their own in the split (`fmretro/created_ids.py`). The prepared files of Spain and England
  (country file, FM13, FM 2008, CM 03/04 careers) had the same change made in place. Trial builds outside the output folder: the three persons have the same records
  as before under the new id; in Spain nothing else differs but the `perm` of the favourites (7 clubs). No XML of the output folder was built. To be seen in game.

## 2026-12-27 - Natural fitness and FM 2008 (player balancing)
- User: Ronaldo (Real Madrid) with natural fitness 4. The 2003/04 database has 5, FM 2008 has 3, FM13 has no attributes of him: the rule of thirds wrote 4.
- 515 players lowered this way: Italy 138, Spain 59, Brazil 33, England 285; 105 of them by 4 points or more (Iuliano 18 → 7, Romário 14 → 6).
  276 were born 1970-1974, so FM 2008 may show veterans near the end; not proven, and some originals may be too high.
- Rule (user): FM 2008 no longer lowers natural fitness, whatever the birth year; it still raises it, and FM13's rule is unchanged. Replayed on the four
  countries' `<country>_balancing.csv`: only those 515 values change. Test: `tests/test_balancing.py`. In the next builds of the four countries.

## 2026-12-27 - Spain built with the owners by nation (fourth delivery)
- `retro2003.fm24_nations` run (84,255 clubs, 636,219 persons); Spain split again, all its readers run again, built with `--balance-players`: 382,112 records, kept as
  `spain_fm24_delivered_2026-12-27_v4.xml`. Person and club checks 0; `silent_check`: only the known leftovers. Not imported yet.
- Against the third delivery: Spartak Moscow (1529) and its players out (they wait for Russia's file), with two deleted base persons (485651, 7508952). In: Guardiola,
  Hierro, Manjarín, Carlos Varela, Barila, Rómoli, Valery Sone. Verza under his own id. Natural fitness of 59 players; club lists of 8 clubs. No person is in the
  built file of another country.
- Nolito (67017094) was in no country's file and the build took him from the day-one save, with the PA the save had drawn (174). He comes from the source now: PA -9.
- Error found by the PERSON CHECK: Belozorov and Bagui (Spartak) came back without a creation record. The readers of FM13 / FM 2008 take their persons from the built file, so
  one who leaves the country stays in their data for ever. The build now leaves out the readers' persons who are not in the file
  (`layer.overlay.of_the_file`, with a test); Italy (Mattersburg) and England (Hapoel Petah Tikva) would have had the same.
- Fourth delivery in the game (user, 2026-12-27): no new failed change in the editor; Guardiola, Verza and Mauro Silva right. Deportivo's three lists (print) are the
  file's, 16 of 16 persons. Among the created favourites with `perm` true the level places them: Mauro Silva 100 = legend; Djalminha 90 and Naybet 60 = icons.
- Its day-one save against the file: nobody missing (Dzyuba, Ivanov and Shishkin were, in the third), no deleted person present, no position differs, 96 of 96
  favourite / disliked lists agree; "duplicate": Miguel Ángel, two real persons. One value of 3,217 players differs: Guardiola's world reputation, 160 in the file
  and 148.5 in the game; cause not found. Spain is done by the permanent rule.

## 2026-12-27 - England, Italy and Brazil built with the owners by nation
- All steps run again (young readers, split, readers, two builds), kept as `<country>_fm24_delivered_2026-12-27.xml`. Records: England 702,496, Italy 447,218 (with
  `--no-manual-edits`), Brazil 230,050. Person and club checks 0; `silent_check`: only kinds already known. No person is in two of the four files. Not imported yet.
- Persons, against the files before: England 544 in (525 at about 60 small clubs the old rule did not see as English: Windsor, Slough, Whitby) and 37 out (Hapoel Petah Tikva).
  Italy 59 in (46 at Rotonda, 43048153; Zenga, Allegri, Scala, Marco Simone; Casarini) and 26 out (Mattersburg). Brazil 61 in (Brazilians at clubs of
  countries without a file, Kléber Pereira, Ramón Menezes; the 12 young players) and 38 out (35 at Portuguese clubs: Portugal's file).
- Changed in the others: natural fitness (Italy 139, Brazil 33, England 288), careers, club lists, 19 + 6 + 1 future coaches. Two copies found by the new persons and merged:
  Dominic Reece and Steve Jones (same name and birth date).
- The estimate of the recommended CA is fitted on all persons of the four countries, so a player at the limit of the rule can flip when the persons change: Baroš 141 → 154,
  Gaggiotti 45 → 58, Rizzi 61 → 74 (now "CHECK IN THE EDITOR" in `<country>_balancing.md`), Vitali 73 → 60, Probets 63 → 50. The rest moves by 1.
- Open, found by comparing the four files with each other (no effect on a country imported alone):
  - Danilo Larangeira (1564610717597466168, Brazil) and Paul Scally (1564610717597477925, England) have one high half: with both countries in one merge one is lost.
    `silent_check` looks inside one file only.
  - Stadiums (type 21) share ids with clubs: 1134 is a Swedish stadium (Eyravallen), taken as Gualdo's, and 1120 is taken as Cesena's and as Guardiola's; both are in Spain's
    and in Italy's file with the same values.
- Repaired the same day (user): Scally gets a high half of his own (`fmretro/created_ids.py`), not in use in the source, the four built files or FM24. The port had made him
  from a copy of Danilo's records. England built again, 702,496 records, kept as `england_fm24_delivered_2026-12-27_v2.xml`: equal to the first one but for his id.
  New check in `silent_check`, `high_halves_elsewhere`: created persons with the high half of one in another country's file; it found the pair from both sides in the files
  before, none in the four now. The source has 20,499 groups of created persons with one high half (75,726 persons), so new countries can bring more.

## 2026-12-27 - Transfer budgets of the big clubs
- Spain in the game: Real Madrid starts with a transfer budget of 200,000,000 (file units; 233 M € on screen), Barcelona 101 M, Deportivo 54 M, Valencia 27 M. The file
  writes the balance (Ccba: CM 03/04's own, 185 / 102 / 47.5 / 56.7 M) and empties the budget (Ctbu), so the game computes it. The FM19 original has the same values and
  its day-one save the same problem: 175 / 134 / 38 / 62 M. No transfer budget was found in CM 03/04's club records.
- A budget that is filled seems to be respected: Atlético, whose Ctbu no source touches, has FM24's 4.29 M. Left as it is (user): no budget written, no balance changed
  (Leeds -155 M is the author's; eight Brazilian Serie B clubs have the port's 194,272).
- Other income (Coin): the port keeps or edits one row at 10 clubs. In the game's calendar 2023/24 is 2003/04, so Real Madrid's 2021-2024 (66 M) is 2001-2004; only
  Liverpool's (40 M, 2027-2032) starts after the game. The others: Getafe, Juventus, Napoli, Treviso, Internacional, Burnley, Cardiff, West Bromwich.
- Rules to drop these rows and to empty Deportivo's wage budget of the other players (Crmb, FM24's 5,144 a week) were tried and undone: income and budgets stay as they
  are (user).

## 2026-12-28 - Brazil in the game (`brazil_fm24_delivered_2026-12-27.xml`)
- No failed change in the editor (user). Day-one save against the file: deleted persons present 0, position differences 0, favourites / disliked 52 of 52 lists,
  players of the three divisions loaded 1,879 of 1,880.
- The one not loaded: Rodolfo Bispo Dantas (Fluminense, CA 127, 120715568212507962), only an empty record in the save. The high half of his id, 28106283, is the id of a base person whom
  the Empty Database deletes and the file does not touch; he is the only created person of the four files like that. Daryl Clare (England) has a deleted base person's id too
  (Widdrington), but the file re-creates that one, and both were in England's day-one save. Likely cause, not proven: the deletion of the base person takes the created one. OPEN.
- Six persons not in the game, all deleted by the Empty Database and at clubs outside the divisions: Ferretti (Toluca), Adilson (Dalian), Fernando Rech (Parramatta), Luiz Antônio
  (MyPa), Renan (CFZ), Leandro Damião (Hermann Aichinger). Of 39 such persons outside a division 33 are loaded.
  The game trims persons of clubs outside the loaded divisions: a created one leaves an empty record in the save, a base person the Empty Database deleted leaves nothing (no exception in
  the four day-one saves). Why it keeps one and drops another is not known (Marcos Rocha, alone at Democrata SL, is loaded).
- User: put them at the next club of the career, reputation left to the game. `young_players/brazil.csv`: Renan CFZ → Botafogo (2007), Leandro Damião Hermann Aichinger →
  Internacional (2009; Marcílio Dias and Tubarão, 2008, are outside the divisions too). `brazil_young.xml` written again, only the two clubs differ; no XML built yet.
  The other four stay: their clubs are those of 2003/04, and FM13 has no later club in the divisions for them (Ferretti has no career there).
  The same for the three other young players the game trimmed (user): Diguinho Canoas → Internacional (2003), Ramón Vitória (ES) → Internacional (2006), João Filipe Mesquita →
  Figueirense (2009). The 16 others of the list at clubs outside the divisions were loaded and stay.
- The other 25 players of CA 100+ "not found" are outside the divisions, nearly all abroad, and have only an empty record, like others at clubs that are not loaded.
- Reputation: 44 values of 24 players are higher in the game than in the file, none lower. The "duplicate" Paulinho = two persons (Atlético Mineiro, Aarau).
- Rodolfo gets a high half of his own (user; `fmretro/created_ids.py`, 9183221864148401466), no XML built. He is in `fm19_fm23_match.json` under the source's uid, unlike the four before
  him: `fm19_match` writes the new ids too, else he would lose what comes from FM19. The prepared data of Brazil changed in place, dates kept. New check in `silent_check`,
  `deleted_high_halves`: it finds him in Brazil's present file and nobody in the other three. Whether the new id brings him into the game: next day-one save.

## 2026-12-28 - Italy and England built again, Italy imported
- Both files equal byte for byte to those of 2026-12-27 (England v2); a new split of both is identical too.
- Italy imported (user's print): 447,322 changes loaded, as many as the file holds. Clubs = the same 15 accepted reserve-team residuals (18 changes, decision of 2026-12-12); their
  `CSrs` records are those of the file imported on 2026-12-26.
- After the merge (user's prints, 1,122,398 changes): 18 more failures in 14 clubs, and 1 each in Sabatini (3803615) and Margiotta (11274).
  - The 18 are the deletes of retired numbers (`Cren`) whose row names a person, club by club: Cagliari 3, Milan 3, 12 x 1. The Empty Database deletes the honoree first, so the row
    no longer names him and the delete finds nothing; the deletes of rows without a person all pass. So these numbers probably stay in the lists without a name (Maldini's 3,
    Zanetti's 4). It answers the question left open on 2026-12-25 for Roma ("whether the rows keep their person after the merge"): they do not. Repaired below.
  - Probable, by what only they have among the 1,186 deleted base persons the file writes: Margiotta, the delete of a second nationality (776) from a list the Empty Database emptied;
    Sabatini, contract fields emptied with no club. The same end state either way.
- Italy's day-one save (2026-12-28, 02:04) against the file: position differences 0, favourites / disliked 226 of 226 lists, deleted persons present 0, duplicates 0; 3 world
  reputations differ (Rivaldo 185 → 175, Jancker, Maradona junior). Seven persons not there, Raimondi, Bracaloni and L. Vitiello among them as before.
- Retired numbers: the rows that stay after the merge do block the number. The file gives Maldini 3 and Zanetti 4, the game shows 17 and 16. Eight players of the file wear a number of
  reason 2 that stayed (Maldini, J. Zanetti, Mignani, Sullo, Cammarata, Esposito, Marco Rossi, Cardone), four one of reason 4. Repaired below.
- Shevchenko weak, Vieri too strong (user). Measured in 930 outfield players of CA 100+ with every attribute: the game moves all the CA-weighted attributes of a player by the same
  amount, about 0.053 x (CA - estimated recommended CA), r = 0.98; so what the game shows can be foretold from the file.
  - Shevchenko (CA 186, estimate 201): -0.6. Most of the loss is the rule of thirds with FM 2008: finishing 19 → 17, technique 18 → 16, anticipation 18 → 15. Work rate 12 → 18
    costs about 2.4 CA, 0.1 per attribute; off the ball and natural fitness were not changed, and natural fitness does not count. Without the balancing the game takes 1.0.
  - Vieri (CA 188, estimate 161 after the thirds): +1.6, which gives back much of what the thirds took.
  - Players of 22+ (740): the seven key attributes of the position end 1.5 or more below the original in 98, 10 of CA 150+ (Appiah, Jørgensen, Nedved, Thuram, Totti, Mancini,
    Shevchenko, J. Zanetti, Claudio López, Zauri); the game raises 114 by 1 or more, 15 of CA 150+ (Delvecchio, Bazzani, Mihajlovic, S. Inzaghi, Corradi, César, Vieri...).
  - A rule "with FM 2008 as reference, technical and mental attributes of 15+ lose 1 at most" simulated: 160 players, +0.18 on average, 48 get worse. Not worth it: by player.
- Retired numbers written again in the four countries (user; Shevchenko and Vieri stay as they are), no XML built. `retired_number_deletes`: a club all of whose rows go gets one
  clear (20 clubs, `_whole_lists` in `retired_numbers_<country>.json`; the full lists read again in `table_extra_3.dat`, the club found by its place between its neighbours); where a
  number stays (Milan 6, Roma 6 and 7, Napoli 10...) the row is deleted without the honoree, as the merge leaves it. No sample of a row added in the editor, so no list is rewritten.
  - To expect in the editor: these 22 deletes (Italy 7 in Milan 3, Roma, Genoa, Napoli, Parma; Spain 11, England 2, Brazil 2) FAIL after the import and pass after the merge.
  - New check `retired_numbers_that_stay`: 18 / 6 / 16 / 4 in the present files of Italy / England / Spain / Brazil, 0 in the new records. To be seen in the game: Maldini 3, Zanetti 4.
- Legends / icons: the cut is 2003/04 instead of 2000/01, no exception (user, 2026-12-28: Roberto Baggio, at Brescia since 2000/01, was in none of the club's lists; FM24 has
  him as legend, 100). `LEGEND_SINCE = RETRO_YEAR`, the same cut as the favourites; it closes the item left pending on 2026-12-15. No XML built. Rows that come back, none goes:
  Italy 143, England 123, Spain 91, Brazil 38, among them Zidane, Nedved and Buffon, and also De Rossi, Caracciolo, Messi and Piqué. Test: `tests/test_club_legends.py`.
  De Rossi was already shown as a legend of Roma: his favourite row (100, permanent), which the cut of 2000/01 never reached.
- England built again (user): 703,292 records, against 702,918 of the file of 2026-12-27 (v2). Two differences only: 6 `Cren` records in the new form (4 clears, 2 deletes without the honoree)
  and the new cut of the club legends (`cd936e0`, 2003/04 instead of 2000/01): 73 legends, 22 icons and 1 favourite more, none lost; the lists written anew stand in another order.
  Checks: no retired number stays; the 5 other findings of `silent_check` are single cases (Cheyrou, Doung Thach, club 109201 with 17 players, Worthing, one blank favourite).
- England merged (user's print): NO failure in the clubs, so the new form of the retired numbers passes after the merge (Brighton 25 and Crewe 25 too). Persons: 12 failed changes in 8:
  Wheeldon 3 (20503021), Klug 2 (103617), Martin Edwards 2 (103644, shown as 2002042393), Nugent 2014449, Bromby 121858, John Murphy 2005002, Dichio 707874, Peeters 8716 1 each.
  - Club, CA and PA of the six players in the print are those of the file. Which changes failed is not proven: Peeters is the only one of the file with a `Pdcn` row delete of its form, on a list
    the Empty Database emptied; Dichio deletes a second nationality (364), as Margiotta did, but others with such a delete are not in the print; Klug and Edwards set job and wage without a club.
    `Pirc`, shared by Nugent, Bromby and Murphy, is not the cause by itself: six others have it without a failure. To compare in the day-one save.
- England's day-one save (2026-12-28) against the file: positions of 4,977 players, 0 differences; 5,192 players compared field by field, 3 values differ (Tom Williamson's PA 60 -> 137, seen before;
  Ryan King's feet 13 / 144 -> 20 / 8: the 144 is an error of the file); 234 of 235 lists compared, nobody missing; duplicates 0, deleted present 0.
  - No player of the clubs of the 2003 divisions is missing. 44 are absent at 14 clubs only of FM24's lower divisions (Braintree 13 of 13, King's Lynn 12 of 12), CA 75 at most;
    12 base persons as well (Bould, Book, Wheeldon, Kazim-Richards...). Same trimming as in Brazil's game.
  - The 8 persons with failed changes: the five players of English clubs equal the file in every field compared; Klug is there; Wheeldon was trimmed; Martin Edwards not compared (no player).
  - Baros: recommended CA 145 for 154, the game raises him by 0.6. Chris Smith (two) and Daryl Allen are in the game: their own ids work.
  - New check `typing_errors`: attributes of 100 or more. The game cuts 21 to 99 to 20 (525 such values in England, 142 in Italy, most of them feet of 43 and 22), but 144 -> 8, 199 -> 16. Four in England
    (Paul Ince PDld 199, Ryan King PDri 144, Colin Flood PDlf 343, Mike White PDri 343), none in the other three. NOT repaired.

## 2026-12-28 - Brazil's data made again (no XML built)
- The 13 data steps before the build, compared with a copy of the files before: 29 equal, 1 with the same content in another order. What changed:
  - `brazil.xml`: only the contract of the five young players who got another club (Diguinho, Ramon, Renan, Joao Filipe, Leandro Damiao).
  - Fabricio Carvalho (104339 in the source, merged by the build with 1036299555245964760): FM13, FM 2008 and CM 03/04 data now under the id that stays, so the next build gives them to him.
  - Emerson Pereira (308073) out of the FM 2008 data, four ids no built file has out of `fm24_db_persons.json`.
  - Rodolfo: the readers of the built file (`fm13_db_reader`, `fm08_db_reader`, and `cm0304_history` after them) wrote his old id again, as the XML of 2026-12-27 still has it. Corrected in the three
    jsons with `with_own_ids`. The same happens at any new run before the next build; after it the built file has the new id.
- Persons left out for lack of a name (user: rule with a test, no XML built). An absent orphan no source names is dropped, as the port has him again under another id (user 2026-12-12). New script
  `retro2003.fm08_names`: those who have no copy get FM 2008's name and nation (same id and birth date there) and are created.
  - Emerson Pereira da Silva (308073, CA 133, club 120064 outside the four countries): no copy, comes into Brazil's file. Tried with `--uids` in a temporary folder: created with name, nation, club, attributes.
    The readers of the built file were run for him alone on that file, and his entries added to `brazil_fm08.json` (personality) and `brazil_cm0304_history.json` (two rows of 2000), so one
    build is enough; FM13 does not have him. `cm0304_history` now takes the base persons the build creates (`fm08_names`) too, not only the port's created ones.
    As with Rodolfo, a new run of these two readers before Brazil's next build loses his entries.
  - Stephen Thomas (108294) and Julian Watts (2005865), thought to be the same case, are copies: Steve Thomas (2198323873669496231, already in England's file) and Julian Watts
    (1819751463196606486, same club, outside the four countries). So the copy is looked for in the whole port and by any word of the name.
  - Found by the rule in England, for its next build: Leigh Cowlishaw (1201468), Mark Proctor (4000618), Derek Shaw (5108104), all three staff without CA. Italy and Spain: nobody.
  - Test: `tests/test_fm08_names.py`. New check in `silent_check`: a person of `<country>_fm08_names.json` who is not in the file.

## 2026-12-28 - Argentina prepared (user: "prepare a argentina")
- 'Squads' of leagues.md = clubs with 16 players or more: a threshold of that count only, no source or decision behind it is recorded; no rule of the build uses it.
- Split 2,498 persons, 137,730 records. Working build 239,524 records, checks 0.
- Divisions. FM24 has the second level in two groups, 2000298336 (19) and 2000298338 (18), ids read from its data; the port moves 34 clubs to 102422, which
  FM24 gives no club. 34 + Almagro, Defensores de Belgrano, Gimnasia (J), there already = 37. The port leaves 27 clubs in the first division; the 28th is Olimpo (108542): not moved
  by the port, 28 players there, and one of the 20 clubs of the real season (es.wikipedia, RSSSF). The FM23 save keeps no club list for Argentina (its league files have another form).
- Title rows of the Apertura and Clausura: the last unknown column of table_26 is the stage's name, index of table_23 (95 -> 97 Opening Stage, 96 -> 98 Closing Stage, names in the
  language file). 22 rows that were left to delete by hand are now deleted by the file. Not yet seen in the editor. The port's own deletes name 97 / 98 in one version and 98 / 156 in another.
- A new country's first build stopped: `fm13_histories` and `attributes.anchors` asked for the FM13 data, which is made from the built file. Now they say so and go on.
- `history_records`: rows with games or goals empty stopped the build; they stay empty.
- `cm0304_find` / `young_find` had a fixed list of the four countries: 1,270 players of Argentina's own file counted as outside it. Now every country with a built file.
- `silent_check` found, corrected: four created persons with the id of a deleted base person as the high half (Peppino, Cardone, Demaldé, Oscar López: ids of their own in `created_ids`);
  Miguel Ángel González twice at Ferro (kept = FM13's birth year). FM13 pairs confirmed: Belforti, Edilio.
- Left as they are: Mascherano and Oscar Ariel González without a career, 11 with PA 140+ and few attributes, Primerano's left foot 122, Jair Benitez's club history row of 2010, a favourite person of 2000067741 who is nobody.
- Argentina added to LOW_REPUTATION, as the other four.
- Shared code changed: Italy, Spain, Brazil and England built with the code before and after, in a temporary folder and with the same data: same records, same order. 162 tests pass.
- Players added (user, 2026-12-28: 'as suggested'): 27 of the 155 of CM 03/04 (20 or more of the 50 attributes in CM 03/04 + FM 2008 + FM13; 126 of the others have none in any source) and
  the 19 young players of FM13. Clubs of the young in 2003/04 by public sources (en / es.wikipedia, press):
  - with years that cover it: Canteros, Matías Rodríguez, Sara, Vecchio; same youth club without years: Tobio, Cerro, Lisandro López, Broun, Monetti, Canuto, Villalba, Bella, Cháves, Carniello, Corvalán;
  - changed: Laso, Olimpo instead of Banfield (youth club there, no years);
  - not confirmed, FM13's first club kept: Matías Martínez (Racing Club), Cristian García (Banfield; before it Atlético San Luis and Monte Comán, no years), Neira (Gimnasia (LP), came at 15, so perhaps in 2004).
  - Working build 243,821 records, person and club checks 0; the 46 are in the file at their clubs, no duplicate found; silent_check's counts as before.
- Argentina, retired numbers, club data and captains (user, 2026-12-28: 'do the three'). Working build 244,121 records: 310 club records more, 10 replaced, nothing else changed; checks 0.
  - Retired numbers: 25 rows of 12 clubs go (9 lists cleared, 6 rows deleted without the honoree). The reader is now a script, `retro2003/fm24_retired_numbers.py`: it finds all 83 rows the
    four other countries' files name. Kept: Independiente's five, Gimnasia (LP) 21 (Troglio, end of career not found), rows without a name.
  - Club data: 81 of the 118 clubs are in CM 03/04 with values, same ids; the other 37 have none, 23 of them no club of CM 03/04. FM24's table has two rows a season, Apertura then Clausura (checked: each a full 1-20):
    `two_tournaments` takes the Clausura's; before it River was 3rd instead of 1st. Position 255 = unknown, no longer read as a position. The other four countries' values: unchanged.
  - Stadiums: Godoy Cruz, Juventud Antoniana, Sportivo Italiano; the doubtful ones are listed in `reference/2003/clubs/argentina.json`.
  - Captains: Cagna (Boca), Daniel Quinteros (Independiente). Sources of other seasons only, not written: Banfield Javier Sanguinetti (captain 'for many years'; 2004/05), Colón Fuertes ('several seasons', no years),
    Vélez Fabricio Fuentes (Clausura 2005), Newell's Sebastián Domínguez (Apertura 2004), River Cavenaghi (vice in the Clausura 2003) and Coudet (third).
- Vacancies of a division, global rule (user, 2026-12-28: 'adopt and swap'; `new_country.md`): real clubs, FM19's own, relegated of the season before, best placed below. Argentina: Almagro in the first division, Ferro in group A.
  - FM19's save (`rgman/comp_102421.dat`, list after `ytCC`) has 26 clubs: the 20 real ones + Argentinos, Belgrano, Godoy Cruz, Huracán, Unión, Tigre, which its XML does not name (left from FM19's own database). The FM23 port
    has no Tigre, adds Ferro, Instituto, Huracán (TA) and leaves Olimpo out.
  - The other countries: Spain and England have no vacancy; Italy's first division (18 real, 20 places) was filled by the port with Torino and Palermo; Brazil's third with the best placed.
- Argentina, second and third level (user, 2026-12-28: 'apply the three'). Tables: rsssf.org arg2-04, arg3-04, arg3-int04, arg4-04, arg4-int04. Working build 244,274 records, checks 0; only the records of the 42 clubs moved changed.
  - Groups: in neither port. Zona Metropolitana (19) = A, Zona Interior (18) = B, instead of the squads' CA. The port filled its second division with 15 clubs of the Metropolitana B and 10 of the Argentino A.
  - Third level: the 7 other clubs of the real Metropolitana B and the 10 of the Argentino A are all in now (new: Laferrere, La Florida, Ñuñorco, 13 de Junio, Brown (Arrecifes)); the 8 places left by the fourth level's results:
    Argentino (R); Candelaria, Rosario Puerto Belgrano, Desamparados, Concepción FC, Atlético Uruguay, Mac Allister, Juventud (Pergamino). Out: the 13 clubs that were there only because FM24 has them there today.
  - 12 of the port's 35 are in no table of the third or fourth level that season: Riestra, Fénix, Sp. Barracas, Berazategui; San Martín (T), Dep. Maipú, Central Córdoba (SdE), Camioneros, Estudiantes (SL), Mitre (SdE), Güemes, Agropecuario.
- Rule of the divisions in two questions (user, 2026-12-28: 'adjust and review'; `new_country.md`): who really played (CM 03/04 first, then the season's tables) wins over the port; who fills FM24's extra places is a choice. The 12 clubs stay.
  - CM 03/04 has each club's division (`retro2003.cm0304_divisions`): Argentina 20 / 20 / 42, the same clubs as the real tables; Brazil 24 / 24. Its 'last division' is not always the season before (Belgrano, down in 2002).
  - The 8 places of the third level again, relegated of 2002/03 first (rsssf.org arg3-03, arg3-int03): in Juventud Alianza, Independiente (VO), 9 de Julio (Rafaela); out Atlético Uruguay, Mac Allister, Juventud (Pergamino). Argentino (R) stays:
    relegated too, with a better average than San Miguel. Ituzaingó, Huracán (LH) and Liniers (BB) are 'relegated' in CM 03/04 only, not in the 2002/03 third level. Working build 244,272 records, checks 0.
- Argentina: ids 2000298336 (Second Division Group A) and 2000298338 (Group B) confirmed in the editor by the user, 2026-12-28.
- Argentina imported (user's prints, 2026-12-28; 244,435 changes in the editor). Failed changes in the clubs: Lanús 3, Gimnasia (LP) 3, 1 each in Tigre, Boca, River, Racing, Independiente, San Lorenzo, Vélez, Estudiantes (LP), Newell's,
  Rafaela, General Belgrano, Américo Tesorieri, Andino, El Linqueño, Luján de Cuyo.
  - Retired numbers: 6, as expected (Gimnasia 3, Lanús 2, Tigre 1); they pass after the merge.
  - Season 2013 of the first division: 10 (Lanús the third). The port's delete has orde 1, FM24's row 2. `club_history_records` did not compare it. Nine of the clubs have the list cleared later: nothing left. Rafaela keeps 2013.
  - Federal B with a position over 127 (129 to 160): 5 rows, 5 clubs. The editor refuses them, each club keeps that season (2016 or 2017).
  - Fixed: the orde is compared; a list all of whose rows go, one of them over 127, is cleared (`fm24_club_history`, "clear"). New check in `silent_check` (`refused_history_deletes`): 6 clubs in the imported file, 0 in the next one, and no such case in the other four countries.
  - Persons, 1 each: Daniel Dobrik (2000067741, the favourite-person set `silent_check` had named), Martín Romagnoli and Ricardo La Volpe (which change is not proven). The Empty Database deletes all three and the merge writes them again.
- Declared for the country (user, 2026-12-28: 'adopt it'): senior caps, or youth caps with one nationality -> PnrI 83; youth caps with two -> not written. Model: before 2004 an official match of any age group tied a
  player for good (FIFA's commentary on the eligibility rules); friendlies cannot be told apart in the data. Seen in the day-one saves: 66 players with senior caps undeclared in England (Riise, Rooney, Tim Howard), 12 in Italy
  (Coloccini, Pandev). `layer/declared.py`, check in `silent_check` (file and save, byte 122 of the player's record). For the next import of the five countries.
- Reference versions (user, 2026-12-28): report in `docs/approach/reference-versions.md`. Tevez's FM13 personality (professionalism 2) is contradicted by CM 03/04, FM 2008, FM17 and FM24; 28 persons of the five countries are in that case.
- Old local files removed (user, 2026-12-28; 28.8 GB, not in the repository): the builds this log names as `*_final_before_*`, `*_final_manual_edits_*`, `italy_layer_fm24.xml`, the replaced `delivered` / `next_import` files
  (England 2026-12-26 and 27, Italy's next_import 2026-12-26, Spain up to v3, Brazil 2026-12-26), the `*_test_fm24.xml` files, the `calibration` and `fm0708` files, identical copies of caches, temporary folders of old sessions.
  Kept: each country's `_final` and last delivered file, the imported files, Argentina's next import, `anexos-claude/`, `output/extract/`, the rest of `output/2001/`.
- Personality from one game (user, 2026-12-28: 'apply and update'): FM24 -> FM13 -> FM 2008 -> original, whole, never field by field; FM17 out. `layer/personality.py`, tests, check in `silent_check` (file; save: the 8 bytes from the birth date + 17).
  - First version wrong, found the same day (Tevez, Mascherano): FM24 was searched by the file's id only, and whom the port created again has another one there. Now also by the id of his FM13 / FM 2008 pair, with the same birth date
    (`by_file_id`; `fm24_db_reader` reads them too). 125 with the same id and another birth date are left to FM13.
  - Persons by source (FM24 / FM13 / FM 2008 / original): Argentina 872 / 360 / 55 / 1,146, Brazil 543 / 954 / 259 / 592, Italy 1,643 / 831 / 206 / 536, Spain 1,158 / 600 / 274 / 1,393, England 2,438 / 1,579 / 569 / 1,284.
  - Changed against the current files: 3,307 persons (3,071 to FM24, 235 to FM 2008, 1 to FM13). 293 of them lose 439 values to a draw, where the chosen game leaves a field empty (André Cruz's adaptability 15 -> 0, FM 2008).
  - The four day-one saves: no personality field differs from the file in the 13,303 players compared. Argentina built aside as a test: only personality and declaration change; no XML delivered. For the next import of the five countries.
- What 'original' means for CA and attributes (measured 2026-12-28; Argentina, Brazil, Italy, Spain): the port's value, not CM 03/04's. Of 7,823 players paired with CM 03/04 the port has the same CA in 41 % (within 5: 55 %) and
  76 % of the attributes equal. The build keeps the port's CA in 92 % (the rest: rule of the young). Mascherano: CA 115 in CM 03/04, 125 in the port, 139 in the file.
- Preferred moves of FM19 that the port lost (user, 2026-12-28: 'recover the moves'; Mascherano, dives into tackles): `layer/moves.py`, check in `silent_check`. Next import: 321 players, 599 moves (Argentina 41 / 86, Brazil 20 / 41,
  Italy 120 / 222, Spain 35 / 55, England 105 / 195); 87 of the players had none. Nearly all come from the FM19 save, not from the MadScientist's XML: they are FM19's own research (2018). Left out: 29, moves that go together
  at most a fifth as often as chance gives in FM13 (72 pairs, among them dives into tackles / does not dive), and moves the file sets to false.
- Argentina built again for import (user, 2026-12-28), before the merge of the first import: `argentina_fm24_delivered_2026-12-28.xml`, 244,759 records, person and club checks 0. Every reading made again (the roster json was newer than
  they were): the 32 files came out equal. Against the imported file only personality, declaration (86 players), FM19's moves (41 players) and the clubs' history (`Clhs`) differ. `silent_check`: only the known leftovers.
- Argentina's second import (user, 2026-12-28): only the expected failures; merged, to be tested in the game. Seen there: Mascherano without Barcelona, a favourite club of his in FM24. The clubs of FM24 were looked for only
  under the id of the file, so a player the port created again got none. Rule and check added (`layer/favourite_clubs.py`), no XML: Argentina 307 players / 510 clubs, England 256 / 354, Spain 221 / 313, Italy 184 / 261, Brazil 71 / 98.
  Test build of Argentina: only `Pfvc` / `Pdsc` records added, none gone. Source: `fm24_db_reader` now reads them from the installed database, which also has who is not in a save; of 3,240 persons of the save's reading 3,146
  are equal, 84 have more in the database, 1 differs by a wrong club of the save's reading (131 for 263), 9 have no name block the reader finds.
  The same for who keeps FM24's id but is not in the save's reading (user, 2026-12-28; Abbondanzieri, Frey, David James): 207 persons / 299 clubs (Italy 78, England 57, Argentina 51, Spain 15, Brazil 6), written behind the
  list's clear by `fm24_club_rows`; what the port deletes stays out (David Kitson, 2). Test builds of Argentina and Spain: one clear a list, no club twice, no club lost, `silent_check` without a new finding.
  And for the 22 persons / 38 clubs of whom the save's reading has only some, its club table lacking River, Boca, Newell's (Samuel, Crespo, Trézéguet; Spain 11, Italy 5, England 4, Brazil 2; user, 2026-12-28). Found by the new check on
  the way: Michele Anaclerio (FM24 has him under another id than the file), and a wrong club of the save's reading (201052: 131 for 263), which goes. A list the port clears on purpose stays empty (Fernández Sama).
  Test builds of the five countries: one clear a list, no club twice, none lost but the wrong one, person and club checks 0.
- Argentina's day-one save (2026-12-28) against the file: position differences 0, favourites / disliked 123 of 123 lists, deleted persons present 0; 2,309 players compared field by field, only reputations differ (115 values of 59 players,
  all higher in the game, as in Brazil). The 118 players declared for Argentina are declared in the game, no personality differs (Tevez 13 / 7 / 14, Mascherano).
  - Players of the first two divisions 2,069 of 2,069. Of the third level 6 of 84 are missing (Dávila, Ferrantino, Cambi, Galant, Berra, Abad): of the list of CM 03/04, reputation 0, persons of FM24's base the Empty Database deletes; the
    trimming seen in Brazil and England. 30 more are not there, at clubs outside the divisions or without a club (Bracamonte, Gustavo Pinto, Hugo Castillo, Lavallén, Cuberas).
  - The "duplicate" Daniel Díaz = two persons (born 13 and 16 March 1979; a centre back of CA 137 and a left back of San Martín, Mendoza).
  - Attributes: the game lowers all of a player's by the same amount, as measured before: Tevez 1.0, Mascherano 1.8, Villagra 3.65 (the most of those with 2003's positions).
- Germany prepared and built (user, 2026-12-28: 'generate the xml'); 258,171 records, person and club checks 0, no import yet.
  - Divisions 18 / 18 / 20 / 18 x 5: first two and the 36 clubs of the real Regionalliga as in CM 03/04; its 20 clubs whom the port has in the 3. Liga stay there, the rest and the Oberligen's best fill the five groups (rsssf.org duit04, duit03). Provisional.
    The fifth group, Regionalliga West (35010927), was missing in the configuration: read from the data, to confirm in the editor.
  - Sachsen Leipzig (35105532) came out with 0 players: the list of FM24's clubs is a save's, and a save leaves out small clubs without a league (680 of Germany's 1,663 of the lowest division). The clubs of the rosters json, read from the installed
    database, now count as present (`checks.roster_clubs`).
  - René Schnitzler's birth date (day 177 of month 12 of 1900, corrected by the port's next record) stopped the reader of the FM23 save, and stayed as an old value in the file. Read over, corrected (`port.possible_old_date`), check in `silent_check`.
  - The old values restored from FM19 went by `db_random_id` alone; 801327086 belongs to two records of different persons, and the build stopped. Now by random id, person and property.
  - Christian Schwend, a goalkeeper made out of Patrick Milchraum's record (wing back 20, then goalkeeper 20), came out as a wing back: of goalkeeper and outfield with the same value the one written last counts. Walter De Lemos (Argentina,
    over Gabriel Cela Ruggieri; goalkeeping coach in FM13) was a striker in the delivered file: right in the next build.
  - Rainer Schütterle is twice in Karlsruhe's legends in FM24 itself: once when the list is written anew.
  - Sebastian Boenisch shared the high half of his id with a person of Spain's file: own one (`created_ids`). Six more pairs of one person (`SAME_PERSON`): Kuffour, Beckenbauer, Vogts, Callsen-Bracker, Geissler, Hecking.
  - Captains of ten clubs with a source of the season. Retired numbers: all but two are number 12, the fans'; Wolfsburg's 15 and Burghausen's 11 have no honoree in the data: left.
  - Players to add, the user chooses: 13 young ones (Thomas Müller, Wollscheid, Diekmeier, Flum, Höger, Matuszczyk, Gebhart, Risse, Ben-Hatira, Sararer, Naki, Grün, Prib). CM 03/04: 856 whom no person of the retro can be, 781 with fewer than
    5 attributes, 8 with 20 or more: Amos Sasy (116586), Grzegorz Lekki (710859), Janosch Dziwior (2895), Michael Anicic (2019115), Adolphus Ofodile (3201910), Bob Mulder (601092), Michael Rösele (500084), Thomas Richter (12392).
- Germany, the 21 players added (user, 2026-12-28: 'add the 21'); 260,359 records, checks 0. Against the build before only their records are new; nobody else's values changed.
  - Clubs of the young ones by public sources (Wikipedia, ligainsider): 11 as proposed; Wollscheid at VfL Primstal (2002 to 2004) instead of Hasborn (2007); Naki was at FC Düren-Niederau, which FM24 lacks: Leverkusen, his first club known (2004).
- Comparison of the finished countries (user, 2026-12-28: 'once, at the end' and 'keep the last build as the reference'): `retro2003/baseline.py`, references in `output/2003/baseline/`. Equal to the reference = one build a country instead of two.
  The old code is built again only when the result differs and the data changed. Every build reads the `fm23_persons` files of ALL the countries (scales of the attributes), so a new country is a change of data for the others.
  Tested with real differences on a copy (Argentina): Boca's captain taken out = 'the code changes nothing'; the captain and the old rule of positions together = only De Lemos's two records listed.
- Germany imported and merged (user, 2026-12-28; 260,556 changes in the editor). Regionalliga West (35010927) confirmed in the editor, divisions accepted. No failed change in the clubs, six persons:
  - Gerhard Glogowski 5, Frank Kapp 2, Frank Rohde 1: positions on persons who are no players (type 1); the numbers are those of the position records. Dropped now (`positions.without_positions_of_non_players`).
  - Martin Przondziono 1: the port sets "no nation" on a blank second-nation row and then Poland; our set ntin 80 -> 0 went before both, the second one named no row. The empty one is dropped (`records.port_pnrs_to_fm24`).
  - Christian Heidel 2, Dieter Hecking 1: base persons the Empty Database deletes; gone after the merge, which change is not proven. The other four failed after the merge too.
  - The same two causes in the finished countries (`baseline check`; Italy, Spain, Brazil without a difference), right in their next build: Argentina Daniel Dobrik (one failed change in his import, until now put down to a favourite person) and
    Juan Manuel Vinci; England Toby Oshitola and Wayne Daniel (second nation), David Lloyd (position). References saved again, Germany's added.
  - Both causes are checks of `silent_check`: the imported file has the 8 positions and Przondziono, the next one none. Between the two files only those 10 records differ.
- Germany's day-one save against the file: position differences 0, favourites / disliked 79 of 79 lists, duplicates 0, deleted persons present 0; 2,041 players compared field by field, only two reputations differ (Endler, Lesch).
  - Not in the game, an empty record (type 5) in their place: Aytaç Sulu, Nils Petersen, Karim Dietz, Timo Gebhart, André Gumprecht; clubs of the lowest level or outside the divisions, the trimming seen in Brazil, England and Argentina.
    Theo Bücker, a non-player of a foreign club, is missing too. 20 of the 21 players added are in the game (all but Gebhart, Memmingen).
- France prepared and built (user, 2026-12-28: 'generate the xml'); 362,726 records, person and club checks 0, no import yet.
  - The first country with more clubs than FM24's places: 20 / 20 / 20 / 18 x 4 in the season, 18 / 20 / 18 / 14 x 4 in FM24. The lowest of the final table go one division down (rsssf.org fran04, equal to CM 03/04): Le Mans and Montpellier to the
    Ligue 2, Besançon and Rouen to the National, Louhans-Cuiseaux, Angoulême, Beauvais and Bourg-Péronnas to the National 2, which has the 51 first teams of the real CFA and Auxerre's reserves besides. Provisional.
  - Sète (2008) and Poissy (2041) are extinct in FM24 and were not in FM23, so the port has no record for them: `revived` in the rosters json (`clubs.extinct_records`). ASOA Valence (829), the old Besançon (1975) and La Chapelle-des-Marais
    (8162198), to which the port gave the squad of La Chapelle-Saint-Luc: `contract_successor`.
  - Three created persons got a high half of their own (`created_ids`): Ahmed Kantari (Spain's file), Rodolphe Guimard (a deleted base person), Frédéric Sebag (Tagro Baléguhé). Five more pairs of one person (`SAME_PERSON`).
  - Dalibor Mitrović and Laurent Delchié had no birth date (FM13, FM 2008 and CM 03/04 agree on it). The port empties the end of Denis Arnaud's contract: the old value a year later (`contract_ends`).
  - 19 pairs with FM13 confirmed one by one. Left out: Alcaly / Meta Camara (same surname and birth date only, no club in common).
  - Captains of ten clubs with a source of the season. Retired numbers deleted: Nantes 9, Nice 17, Lyon 8, Sedan 29, Rennes 29, Clermont 14; Lens 17 (Foé, 2003) stays.
  - The first build shows many findings that are none (25 players without a name, attributes above 100, empty careers): the readers that need a built file come after it. The second one left records of three persons the port had created again
    (Clément, Ettori, Othon); reading FM13 and FM 2008 once more and a third build cleared them.
- France, the 42 players added (user, 2026-12-29: 'add the 42'): 25 young ones (Rainford Kalaba left out, Braga) and the 17 of CM 03/04 with 20 attributes or more; the other 368 of CM 03/04 have nearly empty profiles. 366,835 records, checks 0.
  - Clubs of the young ones by public sources (Wikipedia), 9 of them other than the first club in FM13: Traoré at Racing (to Monaco in 2004), Sertic at Brétigny, Cissé at Les Lilas, Obertan at Paris SG, Poujol and Rodelin at Millau, Mouyokolo
    at Le Mée, Sagbo at Air Bel, Lautoa at Sannois. No source for 2003/04: Boudjemaa (UJA, 2006) and Dufau (Monaco, 2005), at their first club known. Nestor: Le Havre from 2002 or 2004, the sources differ.
  - Mouyokolo and Lautoa got FM13's row of 2003 at another club (Châteauroux, Épernay), which the sources contradict: the rule of the empty careers (`empty_careers`) leaves that season out for the players of `young_players`, whose club was checked. Nobody of the six finished countries changes.
- Vieri and Shevchenko set by hand (user, 2026-12-29; extras/player_balancing/README.md), in the code, no XML built. It replaces 'left as it is' of 2026-12-23 and 2026-12-28.
  - Vieri: CA 188 → 160, attributes and PA 195 as they are (`DECIDED`). Recommended CA: 149 in the editor (2026-12-23, before his off the ball went up), 154 by the shift in the day-one save, 161 by the build's estimate.
    By the model any CA up to about 164 shows the same numbers.
  - Shevchenko: acceleration and pace 17, finishing 18, CA 186 as before (`DECIDED_ATTRIBUTES`). CM 03/04 and the retro database have 19 / 19 / 19, FM 2008 13 / 14 / 16.
  - Tried and left out (user: only these two, at least for now): the CA of every player of 22 and older near the recommended one, never above the PA. The build's estimate foretells the game's shift in the
    day-one saves of five countries with a mean error of 0.13 (3,948 players, r 0.97-0.99). Italy: 417 of 1,248 shown 1 point or more too high, 321 too low. A margin of 5 above the recommended CA leaves 122 of 1,019 still too high, 2 leaves 31.
  - To be seen in the next day-one save: Vieri with pace 16, Shevchenko with 17 / 17 / 18.
- France imported and merged (user, 2026-12-29; 366,943 changes in the editor, 1,042,019 after the merge): one failed change after the import, two after the merge, all three harmless and repaired for the next build.
  - Albert Cartier (400115): the port deletes a title without a competition, FM24's row differs; two later titles stayed. His list is cleared and FM13's five rows up to 1999 written (`ACHIEVEMENTS_REBUILT`). The only delete of
    that form in the seven countries.
  - Laurent Courtois (3501607), "Criado" in the editor = the property `P2ni`: the delete of a second nation (390). The day-one saves of Italy, England and Argentina have none of the nations so deleted (Margiotta 776, Dichio 364, Begovic,
    Nagamura, Romagnoli): the Empty Database has emptied the list, the delete finds nothing. Proves the supposition of 2026-12-28 on Margiotta. Not written any more for persons it deletes.
  - Stéphane Stassin (623): contract expiry emptied for a player without a club, as Sabatini; the only one of the seven countries. Not written.
  - Check `refused_after_merge` in `silent_check`. `baseline check`: Italy 1 record less, England 4, Argentina 1, all `P2ni` deletes; Italy also has the user's CA of Vieri and attributes of Shevchenko (commit e48737f). References saved.
- OPEN, found on the way: second nationalities of the base persons the Empty Database deletes are missing in the day-one saves, where the file does not write them: Argentina 108 of 109, Italy 57 of 59, England 174 of 196 (Zanetti, Diego Milito,
  Trezeguet: Italian or Argentine). The rule of 2026-12-12 (`WRITE_PNRS = False`, "the merge keeps FM24's rows") rests on what the merged editor showed for Samuel, not on a game. To confirm on a person's page in the game.
- OPEN: FM13's titles have place 6 for a relegation, FM24 50 (Cartier: Nancy 1987, team 172 in 2009); the build writes FM13's 6 as it is (Italy 115 rows with a 6, England 75, Germany 30, not all from FM13).
- Signature set pieces kept by the player balancing (user, 2026-12-29; Beckham's free kicks 20 → 18, Juninho Pernambucano's 20 → 17): free kicks, corners and penalties of 18 or more stay when FM 2008 gives 18 or more too and FM13 is at most
  5 points below. FM 2008 had both at 20 at 32 years old; FM13 has them at 37, and its high values are about 2 points lower at every age. Reach: 49 values of 43 players in the seven countries; seven more were left out by the limit (Zecchin,
  Parratt, Coudet, Palacio, Jorge Pérez, Lockwood, Pendín). The XMLs were not built again: in effect from the next build of each country.
- France's day-one save against the file (user, 2026-12-29): `merged_check` missing 3, duplicates 0, deleted present 0; positions of 2,699 players, 0 differences; 2,959 compared field by field, 0 differ; favourites / disliked 62 of 62.
  - Missing: Titi Buengo (Grenoble) and two of the young players, Grégory Sertic (Brétigny) and Loïc Poujol (Millau), at clubs outside the divisions: the trimming seen in the other countries. The other 23 and the 17 of CM 03/04 are there.
- The two open points above, corrected for every country (user, 2026-12-29: 'yes'; Zanetti has no Italian nationality in the game of Italy):
  - Second nationalities: `layer/second_nations.py`. In the four saves none of the rows the file is silent on is left (476 persons); about 50 show one of info 85, which the game itself gives to who was born in that country
    (Videira, France). No row twice where the file writes a nation FM24 has (Bernt Haas, Austria). Rows written: Italy 61, Spain 124, Brazil 39, England 220, Argentina 113, Germany 78, France 182. They are those of FM24, so also
    nationalities obtained after 2003. A delete of the port becomes a clear, which passes, unless the port has added a nation before it (Margiotta).
  - Relegations: FM13's place 6 is FM24's 50 (572 rows of the same person, team, competition and year in the FM19 database, 1 other). Records changed: Italy 460, Spain 168, England 300, Germany 120, France 560. FM13's 0 looks like
    a promotion (52), 8 rows of one team and year only: left as it is.
  - Found on the way: `declared` did not see the port's form of a second nation (`P2ni`), so players with youth caps only and two nations were declared: Italy 5, Spain 9, Brazil 1, England 32, Argentina 1, Germany 9, France 14.
  - Checks: `lost_second_nations` (file) and `game_second_nations` (day-one save) in `silent_check`; France's old save against the new file shows 156 missing, as it must. References saved, France among them.
- More clubs than FM24's places: the rule used for France is now the rule of every country, and France's divisions are final (user, 2026-12-29: 'adopt as a rule'; `new_country.md`). FM24's format stays, the lowest of the season's final table go one division down.
  - The FM19 original does not answer it: FM19's Ligue 1 and Ligue 2 have 20 places. It moves 7 clubs in and 7 out of the first, 12 and 12 of the second, and does not rebuild the National. The FM23 port has the same clubs in both as the season.
  - Not adopted: the season's own formats (20 / 20 / 20 / 18 x 4) by a competition rules file, a work of its own.
- Portugal prepared and built (user, 2026-12-29: 'can we start with Portugal'); 214,692 records, person and club checks 0, no import yet.
  - Divisions: the season had 18 / 18 / 59 in three zones (54 first teams, 5 reserve teams), FM24 has 18 / 18 / 10 + 10 / 14 x 4. The first two are the season's own 36 clubs (CM 03/04, rsssf.org port04, en.wikipedia agree). Liga 3 = the clubs the port puts
    there that really played the II Divisão B, 21, exactly those with a squad; Leça, last of its zone, goes down. Campeonato de Portugal = the other 34, the 15 the port moves there, 7 of the 8 relegated in 2002/03 (rsssf.org port03). Provisional.
  - Aves (1472) and União da Madeira (1475) are extinct in FM24 and the port has no record for them: `revived`. The mark was found in the installed database: no nation in the first field of the club's record (table_3.dat). It is right for every
    extinct club known. New check of `silent_check`, "club of the divisions that stays extinct".
  - By the same mark 11 clubs of finished countries have no record that brings them back: Italy Chievo (1122), Reggina (1165), Belluno, Pordenone, Pro Piacenza, Sicula Leonzio; Spain Extremadura, C.F. Palencia, Reus, Vecindario, Lorca F.C. (67121454).
    LEFT AS THEY ARE (user, 2026-12-29: a club may have closed and opened again under another id or name). True for at least six: F.C. Clivense 2000126908 (Chievo), La Fenice Amaranto 2000294941 (Reggina; made extinct by the user's decision of
    2026-12-12), Dolomiti Bellunesi 2000111884, S.S. Leonzio 2000114490, Palencia C.F. 2000052593, Reus F.C. Reddis 2000282426. Portugal's Aves has one too (AVS SAD 2000263090, in no division of the season).
  - The port gives Lusitânia de Lourosa (2404) the players of Lusitânia dos Açores (7000008): the five found in CM 03/04 are all at the second. `contract_successor`.
  - Nine persons the port has twice (`SAME_PERSON`), four of them future internationals or regulars (Coentrão, Pereirinha, Nuno Coelho, Marcos). Artur Major got a high half of his own. The two Ricardo Fernandes (Porto, Moreirense) are two persons; FM13 had both
    under one id: `fm13_matches`, with six pairs more.
  - Retired numbers deleted: Boavista 29, Porto 99 (Vítor Baía), Beira-Mar 18, Benfica 29 (Fehér, who plays with it until January 2004), Vitória 12.
  - `split_fm_xml` opened the rosters json without an encoding: stopped at a letter of Portugal's.
- Portugal imported and merged (user, 2026-12-29; `portugal_fm24_delivered_2026-12-29.xml`): failed changes, clubs 1, persons 4 in one person.
  - Club: Porto's retired number 99 (Vítor Baía). Expected: a delete without the honoree fails after the import and passes after the merge (`retired_number_deletes`).
  - André Cunha: his debut of 2001 is against FM13 / FM19's "Unknown Club" 16027118, which FM24 lacks. The change that names it says yes and stores nothing, the four after it fail and an empty row stays. Achievements at or against a club FM24 lacks,
    and that no successor replaces, are now left out (`port_base.of_known_clubs`); check "achievement of a club FM24 lacks". Italy had three such rows (Alberga 2, De Canio 1), out of its next file.
  - Day-one save against the file: missing 0, deleted present 0; positions of 1,622 players, 0 differences (2 not found); 1,807 compared field by field, 1 differs; favourites / disliked 64 of 64.
  - Five players twice in the game: Hélder Sousa, Rómulo, Hugo Santos, Filipe Gonçalves, Paulo Gomes. The port has the full name in two ways, so neither the build nor `silent_check` saw them; in `SAME_PERSON` now, kept at CM 03/04's club. New check: same
    common name and birth date. In the eight files it finds these five and one pair of Spain who are two persons (Miguel Ángel; `TWO_PERSONS`). Pelé (Belenenses) and Pedrinha (Paços de Ferreira), both Pedro Monteiro, are two persons.
  - Serginho (Salgueiros): right foot 743 in the port, 10 in the game, which made him left-footed. He and Kali (343) get CM 03/04's 20 (`fields.TYPED_FEET`). The same typing errors stay in England and Argentina.
- Added for Portugal's next import (user, 2026-12-29: 'you can include them all'): the 82 players of CM 03/04 with 20 attributes or more (73 others, with fewer, left out by the rule) and three young players, whose clubs of 2003/04 were read in public sources:
  Pizzi (Bragança), Sílvio (Benfica), Diogo Salomão (Damaiense, not Casa Pia as FM13 begins).
- Portugal's divisions are final (user, 2026-12-29: 'I approve the divisions'); the six ids of the Liga 3 and the Campeonato de Portugal agree with the editor (user). The 73 players of CM 03/04 with fewer than 20 attributes stay out: PA 120 at
  most, 9 with a drawn one (-1) and 0 to 6 attributes.
- Two careers of Brazil seen in the game (user, 2026-12-29):
  - Fernandinho (8825061, Atlético Paranaense) with Shakhtar and Manchester City, to 2022. The file had his clear and the day-one save has no row of his: for a person without rows in the save the game reads the installed database by id. The
    conclusion of 2026-12-26 ("without career rows in the file he has none in the game") came from the save alone and was wrong. 454 players of the eight countries: Italy 106, Brazil 84, England 77, France 58, Spain 58, Argentina 45, Germany 21,
    Portugal 5. 34 get FM24's own seasons before 2003/04, 420 one row, 2003/04 at their club without games (our choice: true, and no season invented). Not seen in the game yet.
  - Left as they are: 19148958 (Brazil, no club in the file), 8602374 (England) and 7450515 (Spain), no players.
  - Alex Mineiro (4046432018830621831) only with 2001 and 2002: the rows of CM 03/04. FM 2008 has him from 1994, the two seasons equal. FM 2008 was not a source of careers: now the last one: first only the seasons before the file's first one, 879 players, 3,156 seasons (263 had no career before 2003/04).
    Left out: pairs with most seasons in common at other clubs (14: a wrong pair or shifted years).
  - Checks in `silent_check`: both in the file, and FM24's career shown in the game with `--save`. Counted on the present files; none built again for delivery.
  - Four more of Atlético Mineiro (user, 2026-12-29). Rafael Scheidt (2742680754752634190) lacked 1995-1996, 1998, Grêmio 1999 and Corinthians 2000-2002: FM 2008 now also gives the seasons inside and after the file's: 1,784 players, 4,443 seasons.
    Marcelo Silva and Marquinhos: every source has the same rows, nothing to add.
  - Alexandre (1973117611309434683): the first version of the rule would have written his 1993 a second time, the port has it as 1994. Such players take nothing. OPEN: 258 players have two seasons or more one year off against FM 2008 (England 88,
    Italy 42, Brazil 33, Spain 29, Germany 27, France 24, Argentina 8, Portugal 7); the years are not corrected.
  - His first touch of 6: the port, CM 03/04 and FM 2008 all have 6 (FM13 lacks him); no rule of ours touched it. Passing 16, technique 15: probably an error of the research, but it stays at 6 (user, 2026-12-29: the value of the three sources).
- Seasons one year off corrected with two sources (user, 2026-12-29): 362 players, 1,123 seasons: England 123, Spain 58, Italy 49, France 47, Germany 38, Brazil 25, Argentina 12, Portugal 10. Builds of the eight countries made for comparison only: outside the
  careers nothing changes but 14 title records of Italy (person 1156, clubs FM24 lacks: Portugal's rule). No season of the port lost. The records removed are numbers the FM13 step had taken from the wrong year.
  - The "258 players" above were counted on files where that step had already changed numbers.
  - `lost_seasons` knows a season that moved by its games and goals.
- Doubtful careers, now lists of `silent_check` (`layer.career_doubts`); no rule corrects them. Players, in the last accepted builds → now: a season at another club than two sources 455 → 336; the same numbers in two years in a row 132 → 72; one season and
  club twice 212 → 217. 14 of today's cases are new, from the added seasons. OPEN: to be decided in the pilot of the next country.
- Order of the flows to rebuild (user asked, 2026-12-29): pairs and careers in the pilot; legends / favourites and positions: proposal made, not decided.
- Sweden (2026-12-29): ids of the first four levels and the cup confirmed in the FM24 editor (user). Persons at a club of the country, whatever its division: Sweden 1,848, Denmark 1,334, Greece 1,291, Scotland 1,249, Turkey 1,189,
  Russia 1,175, Norway 1,156, Netherlands 1,154. Places in FM24: 16 / 16 / 16 + 16 / 14 x 6. CM 03/04 has 14 / 16 / 12 x 6. The port's 14 of the Allsvenskan are the same clubs as CM 03/04's.
- Sweden's divisions proposed (2026-12-29; `_rule` of the rosters json). CM 03/04 = rsssf.org zwed03 in the first two levels (14 / 16); third level 12 x 6. Against the port: Norrköping up and Häcken down (relegated of 2002 first), Brage and
  Ängelholm in the Superettan, Mjällby and GAIS in the Division 1, Gute to the North. Brought back: Karlskrona, Lundens, Topkapi. Kirseberg is Malmö City FC in FM24, Wolfram BK Derby, Heimer Lidköping FK, Malmö Anadolu FC Rosengård.
- Sweden's divisions approved (user, 2026-12-29). Its first readings gave no identity at all: every anchor of `fm24_identity` led to another table of the save (56,292 records, the case `merged_check` already knew), and `fm23_save_reader` stopped
  at an anchor without a record. Both now use `fm24_identity.person_records`: only a walk whose records decode as persons counts, Ancelotti when none does (`tests/test_person_walk.py`). Portugal's four files read again: identical.
- Sweden's readers done (2026-12-29), on a first build of 137,567 records made only for them; its person and club checks 0. Of 1,877 persons in the file: FM 2008 1,167 (24 to check), FM13 805, careers of CM 03/04 946.
- Sweden: 16 players the port has twice joined (user, 2026-12-29), each one id in CM 03/04 and FM 2008. Fifteen were a base id without a name + the port's re-creation; without a pair, the rule for absent orphans would have dropped the base id
  once `fm23_history` had run, with what only it had. Robert Karlsson (today Vilahamn, 614787) keeps the base id and Göteborg, Rönneklev the Husqvarna copy, both as in CM 03/04. FM 2008 pairs 1,167 → 1,187, careers of CM 03/04 946 → 966.
- Sweden, five findings of `silent_check` settled (user, 2026-12-29): Tom Prahl, manager of Malmö FF, joined (`SAME_PERSON`, the base id 1100218 stays); Tony Wessberg has a high half of his own (`created_ids`; split and
  dependent readers repeated); Nikolaj Rasmussen has CM 03/04's birth date; Michael Allyn's blank second-nation row is set once (`second_nations.without_repeated_blank_sets`, every country).
  Café Opera (2533) was a false alarm: FM24 has the club as extinct and without any link, so the affiliation edits write a new row; the check now leaves such clubs out.
  The first form of the second-nation rule also dropped real nations (one person in Sweden, three in France, one in Portugal): found by comparing every country's records before and after, now a test.
- Sweden, players added (user, 2026-12-29): 155 of CM 03/04 (`cm0304_players/sweden.csv`; 20 attributes or more, among them Hjálmar Jónsson, of whom the port has only the name) and Joel Ekstrand (Lunds BK in 2003/04). Working build of 190,404 records, checks 0;
  every added player compared with CM 03/04 (club, CA, PA). Clubs without a player 66 → 30. Left out: 128 with fewer than 20 attributes, Edenvik and Dolkow (another club in 2003 in FM 2008).
  - Ghassan Heamed (1100322) was approved and stays out: the port gave his id to Ken Fagerberg (born in 1989), whom the split would have dropped. `cm0304_find` now lists such a player as doubtful.
  - `cm0304_reader` looked for the bytes of the id and found 10000 (Jonas Lindstrand) inside another record; it stopped by its own name check. The table is read in order now: the same result for the 395 players of the other countries.
  - Lundmark and Martinsson: pairs with FM13 confirmed by id and career (`fm13_matches/sweden.csv`), the birth dates differ.
- Sweden, captains and retired numbers (user, 2026-12-29; sources in `captains_sweden.json` and `retired_numbers_sweden.json`): 7 captains (AIK, Djurgården, Halmstad, Hammarby, Kalmar FF, Malmö FF, Brommapojkarna), no source for a vice-captain;
  Jönsson and Jensen are less certain for 2003 (2004 in one source / the only one). 7 numbers deleted (AIK 1, Gefle 17, Hammarby 10, Helsingborg 17, Kalmar FF 8, Assyriska 18, Ljungskile 24). Working build of 190,411 records: against the one
  before only these 14 records differ, `silent_check` the same.
  - Where captains were found: the players' own pages in the country's Wikipedia (full-text search "lagkapten" + club), a club's list of captains and a club's statistics site (matches as captain); the season and club pages name none.
- Finished countries compared (user, 2026-12-29): the eight built with the code of the last commit and with the present one, on the same data: same records, same order in every one, so Sweden's changes of shared code change nothing there.
  Against the references (older than the rules for careers of commit 1a3a1e4): career rows (Portugal 576 added, Brazil 3,371, Argentina 1,362, Spain 2,304, Germany 1,440, France 2,825, Italy 5,400, England 8,275), 14 title records of
  Italy less (person 1156, known), and the CA of 14 players. The CA comes from data: the scales of the balancing read the persons of every country, now also Sweden's. Eleven move by 1; three cross the limit from which the CA is lowered,
  -13 each: Antonio Tomillo (Spain, 88 → 75), Nicola Vitali (Italy, 73 → 60), Ben Steane (England, 54 → 41). A 15th, Marco Russo (Italy, 73 → 72), differs only from the old reference. The eight builds saved as the new references (user, 2026-12-29); the delivered files are the same.
- FM 2008 uninstalled during the comparison (2026-12-29): every build reads its careers, so none could be made. Its databases 8.0.0 and 8.0.2 are now a copy in `anexos-claude/` (user), the 326,773 persons equal to those extracted from the
  installation; `fm08.py` and `baseline.py` read it there. Portugal added to `baseline.COUNTRIES`.
- Sweden built for its first import (user, 2026-12-29): `sweden_fm24_delivered_2026-12-29.xml`, 190,411 records, with `--balance-players`; person and club checks 0. Against the working build only CA (92 players: 72 up, 20 down) and
  attributes (12,065 values) differ, no PA. Extremes looked at: CA up to 149 (Zetterberg), PA up to 172 (Källström); largest rises Granqvist and Laitinen (+38), both by the rule for players of 14 to 21. Every club with fewer than 18 players or without
  a goalkeeper (82 / 42) is in the Division 2. Feet of 43 (112) are the port's, as in the other countries: the game cuts them to 20.
- Sweden imported and merged (user, 2026-12-29; `sweden_fm24_delivered_2026-12-29.xml`): failed changes after the merge, clubs 5 in 4 clubs, persons 1.
  - Clubs: IFK Malmö 2, Stenungsund, Enköping and Västra Frölunda 1: edits of base rows of reserve teams (`CSrs`), the residue accepted since Italy. The retired numbers of Hammarby and Helsingborg failed after the import only, as expected.
  - Filip Apelstav: "trained at the club" 93082517, which FM24 lacks, then Västra Frölunda. As with André Cunha's achievement, the first change stores nothing and the next fails. `trained_at_known_clubs` (`layer/person_lists.py`) writes only the
    known club and drops the rows with an absent club alone, which stayed empty (Sweden 3, Italy 6); England has one case like Apelstav's (596196442). Check "trained at a club FM24 lacks". The other six countries: identical builds.
  - Day-one save against the file: positions of 1,728 players and the fields of 1,922, 0 differences; favourites / disliked 52 of 52; duplicates 0, deleted present 0. Missing 3, all at clubs abroad: Jesper Ljung, Peter Lindau, Daniel Nannskog.
  - `silent_check --save` refused the save: it wanted more than half of the players with an FM24 id under that id, and the merge had renumbered 188 of 288. It now finds them by the high half, as `merged_check` does. All nine day-one saves read.
  - Sweden added to `retro2003.baseline`; references of the nine saved. The corrected build has 7 records fewer than the imported file: not worth another import, it goes into the next one.
- Denmark prepared (2026-12-29). Divisions 12 x 4, provisional (`_rule` of the rosters json): the season's own Superliga and 1. division; against the port six clubs move. 1,400 persons in the split. No missing young player.
  - Joined: Sören Åkeby (1950 / 1952) and Peter Nymand / Nymann, one id each in FM13 and FM 2008, both found by the table of pairs. Bo Thomsen (Holstebro) gets a high half of his own. Jetsmark (2116) is brought back.
  - Captains: only Blavnsfeldt (Fremad Amager) has a source with the years; Michael Hansen (Midtjylland) is not in the retro. Retired numbers deleted: Midtjylland 23 and 32, Næstved 7, Viborg 22, Nordsjælland 26.
- Table of pairs (`retro2003/pairs.py`, Denmark): 1,292 persons, 1,245 with a pair, 2 undecided. Same as the readers: FM13 716, FM 2008 1,058, CM 03/04 766; only in the table 17 / 17 / 18, only in the readers 6 / 3 / 2, another id 1.
  - The readers give Jonathan Richter FM13's id of his twin Simon; the table does not. Some persons have a new id in a later game (Anders Jensen), so a person has an id per game, a second one only when no game has both.
- Careers, stage 1 (`layer/one_career.py`): the same records in the same order as the steps, in Denmark and in the nine finished
  countries. The first comparison found five players different (Ian Woan, Adauto Neto, two of Argentina, one of Sweden): they lose their club after the steps choose their career, so an empty career is still chosen at the steps' own moment.
  The change of shared code itself (`late_career` taken out of `late_careers`): `baseline check` on the nine, same records, same order.
- Careers, stage 2 measured against the steps (seasons before 2003/04 of the players at a club), NOT adopted:
  - Denmark, 1,227 players: 6,298 → 6,465 seasons: 241 gained (157 of players without a career in the port), 74 lost (69 of them of players whose career is empty in the port, 60 where another source is preferred and 9 of the step for FM24's own career, which the
    count leaves out). A season at another club than two sources 23 → 13 players.
  - Sweden, 1,921 players: 7,398 → 7,520 seasons: 142 gained, 20 lost.
  - CM 03/04 has 0 games where the later games have "unknown": of 1,232 such seasons without goals in Denmark that FM 2008 has too, 716 unknown, 267 played, 249 zero. The steps write the 0, with goals 196 times in Denmark ("0 games, 17 goals"); stage 2 leaves
    the games empty (known games 6,126 → 5,168). The countries already built have such rows too: not counted there but in Sweden (2).
  - One season and club twice (106 players in Denmark) is no error in most cases: FM13 marks one of the two rows as a youth or reserve team (flag 2), and the other sources have both rows too. Stage 2 has 140: it takes both rows.
  - A pattern of the port: a row with the numbers of the season next to it, which is then missing (2769402645317321813, Vejle 2000 / 2001). Stage 2 corrects both.
- Careers, stage 2 adopted for Denmark only (user, 2026-12-29: 'adopt it in Denmark'; the finished countries stay as they are). Working build 141,477 → 146,343 records, only career records differ: 6,440 → 6,652 seasons in all, no career lost.
  Most of the added records are no seasons: an unknown number is written as empty (283 → 1,444 seasons without games), and FM13's rows bring the division (2,606 → 4,028). `silent_check` names what the steps would have added (17 players) as left out
  by the criterion.
- Denmark delivered for import (2026-12-29). The user approved the divisions, the captain, the retired numbers, and the players missing with CA 80+ and 20 attributes or more (in the best of CM 03/04, FM 2008 and FM13, as in Sweden): Kenneth Jensen,
  Andreas Østergaard, Saad Saltam Al-Shammari, Michael Larsen, Henrik Bøgebjerg, Casper Jacobsen. The others stay out.
  - The club table of CM 03/04 was read wrong at three positions: the numbers of a record's end can also be found one byte off, before its name. Position 256, Independiente Santa Fé, had HIK's id, so nine of the missing "players of HIK" (51 → 42) were its
    players; Seraing and Hoogstraten had Anderlecht's. `club_chain` now takes the end after the name and stops at a repeated id (`tests/test_cm0304_clubs.py`). Only the contracts used the table (`cm0304_find`), not the careers; no finished country has one of
    these clubs in its divisions.
  - 15 pairs with FM13 the readers left out, confirmed from the table of pairs (`fm13_matches/denmark.csv`; most changed their surname later). Not taken: 25 (Toni Ruiz in FM13), 13928 (born 1985 there), 928250 (Ronnie Bendtsen in every game, Oldřich Kugen in
    the retro). Jonathan Richter / his twin's id: `NOT_SAME`.
  - Morten Olsen twice in the port (1947 / 1949), neither with a club, so no check saw him: joined, and `silent_check` now lists "same name, day and month, birth year up to 3 apart". None in the nine finished countries.
  - "Oldřich Kugen": seven Danes had this name from the FM23 save, and two reached the file (Brian Pedersen 12889, Ronnie Bendtsen 928250). `fm24_identity.identity` took the bytes 00 01 48 07 of another list for a birth date (12/09/1864). The wrong
    names also kept `fm23_save_reader` from finding the save's table of nations: 45 persons of Denmark had no nationality. Both corrected; 519 → 561 of the port's own persons decoded. Check "name of the FM23 save is not FM24's".
  - The same in countries already imported: the table of nations was not found for Portugal and Argentina (0 persons with a nation of 258 and 465). Players created again without one: Portugal 20, Argentina 36, England 2, France 1. In the day-one save of
    Portugal, Yannick Quesnel is Portuguese. Persons of the port's own without one are English, which is right (Pavey, Bothroyd). Check "base player created again without a nationality". Those files are NOT corrected yet.
- Denmark imported (user's print, 2026-12-29; 147,203 changes in the editor). Failed changes: no print of the clubs; persons 6 in 5, all of them persons the Empty Database deletes, so without effect after the merge:
  - Jess Thorup, Christian Lønstrup, Thomas Thomasberg 1 each: the port deletes a title without a competition, as Cartier's in France; no other person of the file has that form. Not written any more for persons the Empty Database deletes.
  - Michael Laudrup 2: probably his two career-plan deletes (`CAREER_PLAN_DELETES_DROPPED`); no other form of his is his alone. Jeppe Tengbjerg 1: cause not found.
  - The day-one save was started with two databases, Denmark's and Sweden's (`rgman/rgman.dat` in the save names them; the other nine saves have one): 1,628 persons of Sweden's file are in it, and of Denmark's base players the Empty Database deletes 124 are
    empty records (type 16) and 3 absent. In Sweden's own save the same kind are 97 complete. The 1,083 players the port created are there. `merged_check` counted the empty records as present (missing 1).
    Both checks now refuse a save with more than one database (`silent_check.one_database`).
- Denmark's second day-one save, with its database alone (2026-12-29), against the delivered file: positions of 1,107 players and the fields of 1,225, 0 differences; nationality of 1,285 persons, 0; favourites / disliked 51 of 51; duplicates 0, deleted present 0. The
  players the Empty Database deletes are complete. Missing 1, Anders Nielsen (2812, club abroad); empty records 7, two of them at Slagelse (Martin Hove Christensen), the others abroad.
  - Careers, the first with the criterion of trust: of 946 players with two seasons or more, 940 have every season of the file in the game (`pl_hist_dt.cmt`). Of the other six, Nielsen is not in the game and Ambrosius has no record. Sweden: 1,132 of 1,142.
  - The bytes 00 01 48 07 also come after a name index that is not 0: 109 persons of this save were read as "Eddie" and "Nasary". `identity` never takes them for a birth date now. No such name in the data of any country.
- `anexos-claude/` is `input/` now (user, 2026-12-29), with `databases/`, `saves/` and `day_one/`; the ten day-one saves are named by the country (`denmark.fm`). 71 files moved, sizes and dates equal. Older entries of this log keep the old name; the
  editor samples they and the format pages name are no longer kept.
- Denmark, two errors of the careers in the delivered file (a parallel session's findings, 2026-12-29; those marked * checked here in the file too, the outside pages not):
  - Seasons of the port one year early stay: `career_trust` keeps every row of the file. Superstats confirms, says that session, Lykke 2482082626138702974* (Lille in 1993, should be 1994), Vestergaard 3556072750788019331*, Hust 2787005835067950164,
    Lundberg 2407215380459848725*, Westh 3659990923328783492* (2 games for FC København in 2000, should be 2001). By its count 11 players have two such seasons or more.
  - The same season at two clubs: 20 players, 26 seasons with equal numbers*, 13 of the players with 10 games or more*; 8 of the seasons are Farum 2108 / Nordsjælland 932443* (2585205240573755, 2000-2002*). Some with few games may be chance. Clubs are compared by id
    only. Other pairs: Herfølge 517 / 27035536, Ikast 7300002 / Midtjylland 526, Randers 930621 / 547, Skjold 3400016 / 925010 (may be two clubs), Aarhus Fremad 485 / 925050: each to be confirmed before use.
  - Proposed: confirmed pairs count as one club in the comparison only, ids written unchanged; no season added that stands at the other id; the year corrected when two sources have the whole run a year later, one source only listed; both errors a check for every country.
- The two errors corrected (user, 2026-12-29: correct, no file now, Denmark closed with the new XML pending). Careers of the delivered file against the build kept aside, players: one season at two clubs 15 (24 seasons) -> 1 (Fredericia and Silkeborg 2001, 8 games and
  2 goals each: the sources have 8 and 9 games, right as it is); seasons in another year by two sources 6 -> 0; a season at another club than two sources 13 before, 4 when the ids of one club count as one, 3 now. 72 careers changed, 66 seasons out, 148 in (147,629 records): most of these at Aarhus
  Fremad and Aalborg Chang, whose old ids (485, 926866) FM24 lacks and which were left out. (The 20 players and 26 seasons above counted equal numbers from 1 game on.)
  - Why the years had stayed: `shifted_years` asks for FM 2008 and one more, one year at most, and refuses a season when the next one is in its way, so a whole career that is off never moved. The port errs both ways in one career (3551670645532820638) and by three years (Hust).
  - Superstats read again from the pages the parallel session kept: Lykke, Vestergaard and Westh confirmed, `career_years_denmark.json`; Hust and Lundberg need no confirmation, two sources agree. Lykke's career is now the page's in clubs and years.
  - FM 2008 has seasons of its own twice (Lykke, 17 games of 1996 in 1994 too): one source alone no longer adds what the file has in another year.
- Greece prepared, first part (2026-12-30; the user: ids, divisions and squads now, the XML after Denmark). The ids confirmed in the FM21 editor (129651, 690094, 694365) are divisions no club has in FM24: its clubs, and the port's, are in 36086001 / 36086002 and
  36087243 to 36087246, now in `COMP_NATION`, to be confirmed. Divisions provisional (`_rule` of the rosters json): the port's own 14 in the Super League 1; Veroia and Olympiakos Volou go down against the port, though they have squads (23 and 21).
  - The port gives Kastoria's squad to 2000126219 (14 of CM 03/04's 15 persons by name) and Kassandra's to 36076047, Aris Kassandreias, with the name. Four reserve teams of FM24 leave the Super League 2 (their parent's C2dv, as in France).
  - Split: 1,320 persons, 68,737 records. The 38 clubs of the first two levels all have 22 persons or more. Clubs 2000207681 and 36110638 (the port puts them in the C Division): no name found in any source. Retired numbers to look at: AEK 11, PAOK 12 and 17, Panathinaikos 13.
- Greece's divisions approved (user, 2026-12-30), with Veroia and Olympiakos Volou in the C Division.
- Greece, ids and first readers (2026-12-30). The user's prints of the FM24 editor confirm the seven ids; the super cup 130930 is extinct there. Clubs without a name: 2000207681 AE Kaisareias-Kipou-Spartou, 36110638 AO Esperos Zakynthou.
  - Ten readers run. `fm23_history` and `fm08_names` stop: they want `greece_history_missing.json`, which the build writes. `fm13_db_reader` and `fm08_db_reader` read the built file; `fm24_save_relations` and `cm0304_history` need theirs.
  - FM23 save: 405 of the port's 1,188 created persons decoded (34 %; Denmark 50, Portugal 50, France 47, Sweden 44). The cause was not looked for.
  - Competition history: `fm24_comp_history` looks only at competitions whose rows the port deletes one by one. Greece keeps 47 rows of 2004 on: the four C Division groups 8 each, 694365 10, 690094 2, 36086001 / 36086002 / 130930 1 each.
    The same in the ten built files, counted there against FM24's installed rows, lists the file clears left out: Sweden 156, Germany 109, France 91, Italy 52, England 52, Denmark 22, Brazil 21, Argentina 20, Portugal 16, Spain 5. Not corrected.
- Champions after 2003/04 corrected in every country (user, 2026-12-30; no XML built). `fm24_comp_history` takes every competition of `COMP_NATION` and all its rows. Rows left in the files before -> with the new deletes: Sweden 163, France 136, Germany 110,
  Greece 56, England 53, Italy 52, Denmark 22, Brazil 21, Argentina 20, Portugal 16, Spain 5 -> 0 in all; no delete of before is lost, none is written twice. (More than counted above: rows without a season and four editions of 2003 were not seen.)
  - Two causes: competitions the port never touches; lists the port clears AND deletes rows from (5123054, 5123055, 35010926, 55006606, 223470), where the build replaced the clear by the rows from the port's first deleted year on.
  - Seen in the game: the day-one saves of Italy (Serie C1 and C2 to 2014), France, Sweden and England have those rows.
  - Rows with season 2000 / 2000 whatever the year (CFA, Greece's level 2, Italy's Serie C 2016): written with the year of the edition. Italy's two of 2016 were deleted so and are gone in its day-one save, which closes the question of 2026-12-27.
  - Editions of 2003: the Community Shield (10 August) and Svenska Cupen (final on 1 November 2003, rsssf.org and en.wikipedia; by name in `DECIDED_LATER`), which the port keeps, go too. Without a date, the month of the other editions decides: Supercopa do
    Brasil stays, Trophée des Champions, DFL-Supercup and Sweden's Division 2 go.
  - Italy and Spain use the same reader now: every row they had from the FM21-format save is equal. The old files are kept as `<country>_comp_history_fm21_save.json` in `output/2003/src/`.
  - Check of `silent_check` for every country ("competition history: edition decided after the game starts"); `tests/test_comp_history.py`.
- Greece, first working build and the other readers (user, 2026-12-30: 'first internal build and the remaining readers; Denmark waits'). 137,377 records, not for import. Two errors of the code found, each with a test:
  - `rebuild_kits` stopped: 27 of the port's 31 kit edits have the new value as a colour element, not an integer (`kit_value`). Germany (3) and Sweden (12) have some too, in kits the rule leaves as they are.
  - 77 created persons had records (ethnicity, hair, skin) before their creation record, in the port's file already; none in Italy, Brazil, Germany, Portugal, Sweden, Denmark. PERSON CHECK 76 -> 0 (`port.creation_first`).
  - Readers: FM13 912 matched and about 50 loosely; FM 2008 1,146 of 1,247; CM 03/04 careers for 867 persons. `fm24_db_persons.json` has 639 persons more, those of before unchanged.
  - Missing players: CM 03/04 175 proposed, 83 with 20 attributes or more (18 in the Super League 1, 1 in the Super League 2, 64 in the C Division); young players: none (six of FM13 are in the retro).
  - Of the FM19 original's Panathinaikos the FM23 port lacks Michalis Konstantinou (CA 126) and Goran Vlaović (120) and has Emmanuel Olisadebe (140) at a created club, in no country's file. CM 03/04 has the three at Panathinaikos.
  - Look like one person twice, not joined: a base id as staff at Panathinaikos or Proodeftiki and a player the port created: Frantzeskos 114695 / 2657651865472892084, Papadopoulos 675282 / 3010814927386755469, Medan 690217 / 3583791615104565369,
    Georgiadis 2008286 / 3608590661782388853, Drenova 688108 / 3700453823109299403 (first names Endrit / Andreas); and Paraskevas Antzas, 1979564344335828606 (Panathinaikos) and 2988890416334142779 (Olympiakos), born a year apart.
- Greece, players added and pairs joined (user, 2026-12-30: 'follow the three'; Drenova only if confirmed). 83 of CM 03/04 with 20 attributes or more, and Olisadebe, Konstantinou and Vlaović at Panathinaikos: all 86 in the working build with the club and CA of
  CM 03/04 (147,156 records, checks 0).
  - Six in `SAME_PERSON`. Drenova confirmed: CM 03/04 has 688108 as Andreas, with the birth date, club, CA and PA of the port's copy; FM 2008, FM13 and FM24 have the same id and date as Endrit. Antzas: the one at Panathinaikos has a career at Olympiakos from 1998 to
    2002, so the Olympiakos one stays, with that career and his real birth date (1976-08-18).
  - The join gave four of the players the type of FM24's coach (Ptyp 1). `move_records` leaves it out for a person with a CA; check "player written as staff" and `tests/test_joined_type.py`. None in the ten built files.
  - Papadopoulos (Proodeftiki) stays without a CA: the port has him as no player, CM 03/04 as a player of CA 105.
- Greece, captains, retired numbers and pairs (user, 2026-12-30: 'research captains and retired numbers, review the pairs; no final XML'). Working build, checks 0.
  - Captains (en.wikipedia): AEK Kasapis, vice Tsiartas; Olympiacos Djordjevic; Panathinaikos Basinas, vice Goumas: the squad table of the season has Goumas as captain, the line-up of the 2004 cup final Basinas with Goumas on the field. No source for the other clubs.
  - Retired numbers: AEK 11 goes (worn in 2004/05). PAOK 12 (2000) and 17 (Katsouris, died in 1998) stay. Panathinaikos 13 (Gate 13) stays without a year: nobody wears it in the squads of 2003/04 and 2004/05.
  - Pairs: 13 in `fm13_matches/greece.csv`, four in `fm08_db_reader.CONFIRMED`. Papadopoulos of Akratitos (2338586742368812690) had the career of another one with his birth date, at Panaigialeios (`NOT_SAME`): gone. Left without a pair: Abatzidis
    and Armatas, whom FM13 has with another birth date and no attributes. 13 pairs only with CM 03/04 are right, but the file has those careers already.
  - Three more duplicates of the same kind as the six, joined: Bartzokas 675773, Kapsis 520841408771950207 (Panathinaikos; kept the AEK one), Tzorbatzakis 2471435861773417624 (Kallithea; kept the Irodotos one, his club of 2003 in FM13).
    `silent_check` had missed the last two because it asked for one birth city: no longer. The ten built files give no new pair.
  - Kapsis: his seasons of the 1990s stand one year early in the port (Arta 1991; CM 03/04 and FM 2008 1992). Listed by `silent_check`; that correction runs for Denmark only.
- Greece built for its first import (user, 2026-12-30: 'can Denmark stay pending? If so, go on with Greece'): `greece_fm24_delivered_2026-12-30.xml`, 147,236 records, `--balance-players`; checks 0, no person in another country's file. It is the
  first file to test the champions after 2003/04 in the editor. CA: 27 up, 4 down; highest Karembeu and Tsiartas 150.
  - Three created players had no contract in the port: Kyrgiakos and Konstantinidis (Panathinaikos; CM 03/04 and the FM19 original agree) and Koutroubis (Patraikos, CM 03/04). Written (`port.LOST_CONTRACTS`). `silent_check` compares with
    CM 03/04 now; of the 48 players without a contract in the ten finished countries it names 16 with a club there: Brazil 7, Argentina 6, Sweden 2 (Ingesson, Eskelinen), France 1. Nearly all at foreign or extinct clubs; not changed.
  - The criterion of trust tried on Greece (`--career-trust`): 152,233 records, only careers differ; doubtful seasons 25 -> 9, Kapsis, Giovanni and Marić right; new in the list: one season missing, ten of FM 2008. Kept as
    `greece_fm24_career_trust_2026-12-30.xml`; the user decides.
  - `baseline check`: the code changes none of the ten countries. The data do: the champions, and seven CA of the balancing, whose scale has Greece's players too (Baroš 141 -> 154, CM 03/04 153; the others by one or two). Saved as the new reference.
- Greece takes the criterion of trust for the careers (user, 2026-12-30; `one_career.PILOT`). File for the import: `greece_fm24_career_trust_2026-12-30.xml`, which the plain build now gives; the one with the old steps was removed.
- Greece imported and merged (user's prints, 2026-12-30; `greece_fm24_career_trust_2026-12-30.xml`, 152,235 changes in the editor). Failed changes: competitions 0 (12 with changes: the first test of the champions after 2003/04), nations 0,
  clubs 1 each in PAOK, AEK, Olympiacos and Thesprotos, persons 3 in one, Panagiotis Alexandropoulos (36157499, no player).
  - One cause for him and the three clubs: 2000230155, a club FM24 lacks. The port passes Panathinaikos' persons (62) and rivalries through it and back; he stays there, and the rival's way back starts from a club the editor has not stored. What the
    rivalries look like in the game was not read. The print does not name the clubs' failed change: the rival rows are the only form the three have and Panathinaikos has not.
  - England has the same with Bury (2000230152, 23 persons): Matt Barrass and Colin Kazim-Richards, players of 2003/04, were left without a club. Both stand-ins are in `successor` of the rosters json now; right in the next build.
  - `CLUB CHECK` had said 0: it read the club only from a DBID or an integer. `successor_refs` did not know a club with a random high half and closed the element twice where there was no DBID (in none of the files built so far). All corrected;
    check "contract or rival at a club FM24 lacks", `tests/test_stand_in_club.py`.
  - Thesprotos: probably the port's edit of a base row of its reserve team (`CSrs`), the residue accepted since Italy.
  - Day-one save against the file: missing 0, duplicates 0, deleted present 0; positions of 1,092 players, 0 differences; 1,231 compared field by field, 0; favourites / disliked 35 of 35. René Henriksen (id 40) is there: the walk loses the
    lowest ids at the start of the table (as Maldini 45).
  - Careers with the criterion of trust and the years corrected, first time in the game: the 1,017 players with two seasons or more have all the seasons of the file. Champions: no edition of 2003/04 or later left in the 12 competitions.
  - Not compared: career rows at clubs FM24 lacks, counted in the last builds: Italy 17, Sweden 15, Germany 7, Portugal 3, France 2, England and Argentina 1, Greece none.
  - New build, 152,229 records against 152,235: his contract and the six rival rows only. `COUNTRIES` of `baseline.py` has Greece.
- Teamwork in the rule of thirds: looked at again, left as it is for now (user, 2026-12-30). It does not fall with age (FM 2008 → FM13, aged 29-34: -0.06), so a lower FM13 is another opinion, not ageing. Two changes measured on the eleven files, not adopted: (1) the original never falls below the lower of itself and FM 2008 (840 players, +1.75 on average; Del Piero 13 → 16, Claudio Pizarro 9 → 16); (2) ages 14-21, at least the mean of FM13 and FM 2008 (both together: 1,410 players; Messi 13 → 15). Always the highest of the three was advised against: 3,732 players, 546 of them with only the original high (Kallon 20 / 7 / 7).
  - `baseline check` of the ten countries: nine identical, England only the two contracts at Bury. References saved, Greece's too.
- Scotland, divisions and split (user, 2026-12-30). CM 03/04 and the port have the same 42 clubs in the four divisions (12 / 10 / 10 / 10, FM24's sizes too); rsssf.org scot04 read for the first three. Lowland League, 18: without Celtic B, Hearts B and Gretna 2008 (the port marks it extinct
  and brings Gretna back); The Spartans, whom the port leaves in League Two, go there; Whitehill Welfare takes the last place (the user's choice). Split: 88,342 records, 1,308 persons, 0 shared with the eleven files; every club of the four divisions has 20 persons or more and a goalkeeper.
- Ids confirmed without the editor (user, 2026-12-30: 'can it be automated?'): `retro2003/check_ids.py` reads FM24's installed database. sortitoutsi.net agrees on five ids tried, two of them known right and one known wrong (23127172: not found in either).
  Of all the ids in `nations.py`, seven to look at: Peru's nation 156 (FM24: 1656) and, by it, its two divisions; no name for 43121712, 43121713 (Italy), 11505 (Portugal) and 920953 (Denmark, known extinct). Not corrected.
- Scotland, readers and internal build (user, 2026-12-30: 'internal build, no XML to import'). 158,354 records, `--balance-players`; PERSON CHECK and CLUB CHECK 0. FM23 save: 639 of the port's 940 created persons decoded (68 %; Greece 34).
  - Corrected: John Sutton twice at Raith (kept the birth date of CM 03/04 and FM 2008); Gavin Rae, whose fuller copy has the id of a deleted base person as its high half and would not be in the game (`SAME_PERSON` now wins over the number of records);
    Sandy Stewart's teamwork of 143 (20, CM 03/04's); Bajram Fetai without a nation: the FM19 index is mapped by majority and he is the file's only Macedonian, so `save_nationality.json` decides where no majority does. The last one is shared code and may fill
    nations in other countries too: `baseline check` still to run. `tests/test_scotland.py`.
  - John and Marco Maisano (Morton), one birth date, are two persons. Mathias Jack keeps the port's birth date (15/1/1969; FM13 and FM 2008 15/2).
  - Criterion of trust tried: careers with something to look at, steps -> trust: season at another club than two sources 9 -> 4, in another year 4 -> 0, at two clubs 4 -> 1, one season and club twice 16 -> 14; new in the list: 30 seasons of FM 2008 left out, 3 careers that start
    later than FM13's. The user decides.
  - Missing players: CM 03/04 87 with CA 60 or more, two of them with 20 attributes; 38 doubtful. Young players: Barry Bannan only, whose first known club is Aston Villa, 2006.
- Scotland, decisions (user, 2026-12-30: 'apply the suggestion'; Bannan stays out) and second internal build: 160,658 records, PERSON CHECK and CLUB CHECK 0.
  - Criterion of trust adopted. Lee Marshall (Gretna) and David Watt (Bonnyrigg Rose) added; a player added by `cm0304_reader` enters the build only after the split is run again (the first build after it had neither).
  - Captains of 10 clubs, retired numbers of 5 (Rangers 12, Hearts 26, Motherwell 10, Falkirk 37, St Johnstone 17 and 26): sources in the two json files. The 36 of Alloa, Annan or Arbroath is left, no source found.
  - Table of pairs, read by hand: three confirmed in `fm13_matches/scotland.csv`, ten in `fm08_db_reader.CONFIRMED`. Two more persons the port has twice, found by 'the id is another person's too': Andrew Bagshaw (Aberdeen) and "David Clark" = David Craig (Ayr),
    joined in `SAME_PERSON`. John and Marco Maisano stay two; Marco takes nothing from FM 2008.
  - Left: Raith Rovers with 16 players, Linlithgow Rose and Bonnyrigg Rose without a goalkeeper, no squads in most of the Lowland and Highland Leagues, Scott Booth (PA 140, 9 attributes).
- Scotland delivered for import (user, 2026-12-30: 'compare and generate'): `scotland_fm24_delivered_2026-12-30.xml`, 160,658 records. `baseline check`: Brazil, Sweden and Greece identical; in the other eight only `Pnti` records differ, because
  `known_nationalities` now names the nation before the later rule does. 50 records have the same nation in the other form; eight persons had none (Rasiak, Mphela, Galdames, Ormazábal, Wooter, Niculae, Alcaraz, Anders Andersson), all with the right one now.
  Five had another: Titi Buengo an id that is no nation, Firmin Sanon and Abdul Aziz Nikiema Algeria for Burkina Faso, Idrissou Benin for Cameroon, Pitroïpa Algeria for Burkina Faso (Nando Rafael: Angola in both, another form). They are wrong in the files of France and Germany already
  imported: right in the next build. New check: "nationality is not FM24's, to look at" (53 in the 12 countries, Scotland 0). Baselines saved.
- Scotland imported (user's prints and day-one save, 2026-12-30; `scotland_fm24_delivered_2026-12-30.xml`, 160,690 changes in the editor). Failed changes: clubs 3 in Gretna, competitions 2 in the Challenge Cup (120798), persons 8 in 4.
  - Challenge Cup, editions of 2020 and 2021: the title flags (`chtf` 5 and 12) hold a shared title (1) and "not played" (8), which the editor has in columns of their own. The deletes of the FM23 port and of the 2007/08 database show the form, for these two rows
    too. The byte after it is "not finished" (`cdnf`), written as `cnod` until now: editions of 2020 / 2021 of Argentina, England, France and Portugal were wrong as well. `chst_delete_record`, check "title flags the editor refuses".
  - Paul Lambert, 5: the port's deletes of titles with a year, no date and no job, the only five of the twelve files. FM19 has no titles of his; FM13's now replace the list of a base person the port edits (`port_base.achievements`): Lambert 12 rows, Larsson 10,
    Dodds 4, Bollan 3.
  - James McPake and Dick Campbell, 1 each: "provisional contract" unticked (`Pirc`), the only two of the file, not opened in the prints. The same as Reeves, Clough, Nugent, Bromby and Murphy (England): dropped for every person the Empty Database deletes.
  - Billy Dodds, 1: not opened in the prints; probably his only title delete, which is gone with FM13's titles.
  - Gretna's away kit, 3: colours of a row the port adds. Cause not found (Café Opera's, 2533, has the same form and passed): written whole (`CREATED_KITS`).
  - Day-one save against the file: positions of 1,044 players, 0 differences; 1,152 compared field by field, one (Ravanelli's world reputation 130, 125 in the game); lists 59 of 59; duplicates 0, deleted present 0; missing 1, Chris Bennion (CA 74, club 597).
  - The save was refused at first as another country's: only 4 persons in a sample of 50 of the person table have a name, 5 were asked. The sample has 500 now, 2 % asked, and `merged_check` uses the same function (`fm24_identity.person_records`). All twelve saves read.
  - `baseline check` of the eleven countries: only these three kinds of records differ, each one compared with its rule: titles from FM13 for 39 persons (Alex Ferguson 57, Markus Babbel 21; none after 2003), nine provisional contracts of England,
    60 editions of 2020 / 2021 and shared titles in the new form. They enter each country's next build. References saved; `COUNTRIES` of `baseline.py` has Scotland. Scotland is closed (user, 2026-12-30).
- Turkey built (2026-12-30; user: 'gere o xml da turquia'): `turkey_fm24_delivered_2026-12-30.xml`, 133,008 records, `--balance-players`. Not imported yet.
  - Divisions 20 / 18 / 19 + 19 / 15 x 4 (136 clubs; `_rule` in the json): the season's 18 and the two best of the relegated of 2003, Altay and Göztepe. The port has Sarıyer and Mardinspor in the second level, with squads; the season had Erzurumspor and Gümüşhanespor, without squads in the port.
    Ids of the 3. League 70043162 to 70043165: `check_ids`.
  - 32 careers are given as one value, the whole list (no `lsop`): turned into the operations of the same rows (`port_history.whole_list_operations`).
  - The Turkish ı was dropped when names are compared, and FM 2008 and CM 03/04 have most Turks with the surname first: pairs with FM 2008 711 -> 1,031 of 1,144 persons, careers of CM 03/04 370 -> 714. 45 pairs of the table read by hand (15 `fm13_matches/turkey.csv`, 30 `CONFIRMED`).
  - 32 players the port has twice, a base id without a name and a re-creation: `SAME_PERSON`.
  - Hakan Şükür (2000067135) had the full name of FM24's owner of that number, Liam Hjaltason Johannesen: ids from 2,000,000,000 on are given again by every game, so FM24's data are not read for them. Deisler, Knavs and João Pinto had the same error in the files of Germany and Portugal, already imported:
    right in the next build. New check: "full name of another person".
  - Alioum Saïdou came out as of Benin: the FM23 save's table of nations has ids of another table (7 for Cameroon). FM24's nationality comes first for persons the file creates (`absent_person_fill`). The open item of the lost nationalities is solved with it.
  - Yunus Altun without a birth date (`NO_BIRTH_DATE`); Mollaibrahimağaoğlu at Edmonton Aviators, a club FM24 lacks (`LOST_CONTRACTS`: Artvin Hopaspor, CM 03/04); Tamer Tuna's title delete, of the form of Lambert's: dropped (`undated_title_delete`).
  - Marco Aurélio is Brazilian in the file, Turkish in FM24: right, naturalised after 2003. Captains of 4 clubs, retired numbers of 12 (sources in the json files).
  - Criterion of trust compared, not adopted: 742 persons with a change, 621 without a career get one, 3,672 seasons added; seasons at another club than two sources 15 -> 9.
  - `baseline check` of the twelve countries: only `Pnti` differs by the code: Argentina 31 and Portugal 19 nationalities that were missing, Lee Phillips (England) Welsh as in FM13, FM 2008 and CM 03/04, one of Germany Cameroonian instead of Beninese. References saved; `COUNTRIES` has Turkey.
- Turkey, players added and criterion of trust (user, 2026-12-30: 'Aplique 1 e 2'): `turkey_fm24_delivered_2026-12-30_v2.xml`, 151,073 records; the first file is kept.
  - CM 03/04: 152 proposed with 20 attributes or more, 150 added. Erman Yıldırım (452569, Fenerbahçe) and Kemal Dulda (452605, Erciyesspor) are in the file already with another birth date. All 150 have the surname first in the database: `cm0304_reader.names_of` puts the names in the order of the list.
  - Cenk Gönen (8486100): Göztepe's youth from 1999 to 2004 (tr.wikipedia).
  - Trust: 845 persons with a change, 621 without a career get one, 3,910 seasons added.
- Turkey imported (user's prints and day-one save, 2026-12-30; `turkey_fm24_delivered_2026-12-30_v2.xml`, 151,135 changes in the editor, as many as the file holds). Failed changes: clubs 8 in 3, persons 2 in 2. The prints show how many, not which.
  - Denizlispor 4: its four retired numbers, deletes without the honoree, the only ones of the file. Expected: they fail after the import and pass after the merge (Porto, Hammarby).
  - Ankaraspor 3: the only club of the file whose kits the port creates row by row, as Gretna's. Both kits are written whole now (`CREATED_KITS`); `rebuild_kits` did not know a kit list the port clears first. Proven only by the next import.
  - Yozgatspor 1: cause not found. Its twelve season deletes equal FM24's rows, its stadium exists there, and no form of a change is its alone.
  - Mustafa Keçeli (454866) and İsmet Taşdemir (450104) 1 each, both deleted by the Empty Database: probably a title delete (32 persons have any). The merge empties the list, so no title delete is written for such a person any more
    (`achievement_delete`; Turkey 123 records); it replaces the narrower rules of Cartier and of Tamer Tuna. Check: `refused_after_merge`.
  - Day-one save against the file: positions of 1,071 players and the fields of 1,205, 0 differences; second nations 20, lists 40 of 40; duplicates 0, deleted present 0. Missing 1, Tolunay Kafkas (club 137957, outside the divisions). Not found by one check only:
    Axel Smeets, who is in the game (FM id 14; the walk of the table loses the first ids, as with Maldini), Faruk Atalay and Ümit Erbay (clubs outside the divisions).
  - The seasons of a club cannot be read from the save: the search does not find even the played ones, so it says nothing about Yozgatspor.
  - `baseline check` of the other twelve countries: only title deletes less (Denmark 152, England 29, Germany 25, Italy 24, France 16, Sweden 12, Brazil 5, Scotland 2, Spain 1; Argentina, Portugal, Greece identical); in England two list clears of
    James Milner also change places, without effect. References saved, Turkey's too.
- Russia built (2026-12-31; user: 'gere o xml do próximo país'): `russia_fm24_delivered_2026-12-31.xml`, 130,808 records, `--balance-players`. Not imported yet.
  - Ids: 24 competitions read in FM24's own database (`check_ids`: 25 of 25 with the nation). Divisions 16 / 18 / 10 + 10 / 14 + 18 + 18 + 9 (`_rule` in the json): the season's clubs by CM 03/04 and rsssf; more clubs than places, so the lowest go one division down and 16 stay out.
  - Pairs with FM 2008 1,156 persons of 1,188, with FM13 978. 44 rows for `fm13_matches/russia.csv` and 30 for `CONFIRMED`, read one by one in the table of pairs: one name in two transliterations, or a day / month apart.
    Lobanov and Fernando Martinez had the pair of another player of the same name, born in the same year: his birth date, positions and personality went into the file. FM 2008's pair is by hand now and FM13's refused
    (new: a row without `fm13_id` in `fm13_matches`). New check: "FM13 pair of another person"; seven more in England, Spain and Sweden (status).
  - Three players the port has twice, Stepanov and Volkov (Amkar) and Majidov / Medjidov (Kristall Smolensk): `SAME_PERSON`.
  - Six players without a contract in the port, whom CM 03/04 has at a club without an end of contract (Kalashnik, Pilipko, Leonenkov, Shpilev, Markov, Demchenko): left free.
  - Captains of 4 clubs, retired numbers of 3 cleared (sources in the json files).
  - `baseline check` of the thirteen other countries: the code changes nothing; England alone differs by the data (the scales of the attributes read every country, and Russia is new). References saved; `COUNTRIES` has Russia.
- Russia, players added and criterion of trust (user, 2026-12-31: 'Aplique as três'): `russia_fm24_delivered_2026-12-31_v2.xml`, 138,356 records; the first file is kept.
  - CM 03/04: the 14 missing players with 20 attributes or more (`cm0304_players/russia.csv`); none is in the file under another name or birth date.
  - Young: Parshivlyuk (Spartak's youth from 1996 to 2006, academic.ru) and Bezotosnyi (Saturn from 2002 to 2004, Wikipedia). Not added, club of 2003/04 without a source: Makeev, Dyadyun, Pomazan, Pesjakov, Yusupov.
  - Trust: 960 persons with a change, 7,077 seasons added.
  - `same_clubs.json`: FC Rostov / Rostselmash, FC Moscow / Torpedo-ZiL, FC Pskov / Mashinostroitel. The first file had 43 seasons twice, once at each id; none now. Seasons under the old name keep its id, which FM24 has.
    So the check "favourite person the rule leaves out" names Osinov (Rostov): he played there as Rostselmash, right as it is.
  - `baseline check` of the thirteen other countries: identical. References saved, Russia's too.
- Russia imported (user's prints and day-one save, 2026-12-31; `russia_fm24_delivered_2026-12-31_v2.xml`, 138,445 changes in the editor). Failed changes: clubs 11 in 3; no print of the persons.
  - Uralan 9 and Lokomotiv Chita 1, all in the kits: a colour written as a number. The FM24 editor reads it as blue, green, red; the records of versions 2636 to 2773 have red first, those of FM23 (2959, 2961) blue first. The print shows Chita's background as 22, 22, 127, and the port
    has 127, 22, 22. The colour is stored with red and blue exchanged, "Sim" in the editor, and the next edit of the same kit row, which names the right colour, finds nothing. The same cause explains Gretna's 3 and Ankaraspor's 3, until now without one.
    Corrected for every numeric colour (`layer/colours.py`: kits, background and text of a club, seats of a stadium, a competition's background); `CREATED_KITS` is gone. New check "kit edits the editor refuses": it finds the refused kits of Russia, Turkey and Scotland, and none in the files
    of England and Italy, which had none.
  - Sibir Novosibirsk (58001661) 1, the balance: cause not found. Extinct in FM24 and in no division of the file, so without effect; Reggina and Chievo, extinct too, passed in Italy.
  - Day-one save against the file: positions of 994 players, 0 differences; 1,090 compared field by field, two with a lower world reputation (Kanchelskis 124 / 122, Kulik 90 / 69); second nations 7, lists 20 of 20; duplicates 0, deleted present 0. Missing 5: Cherchesov (no club), Yermakovich, Startsev and
    Tkachov (clubs outside the country's divisions), Andrey Alenichev (Pskov). Alenichev: his records have the form of Nekrasov's, who is in the game; without a date of joining, as 496 others who are there. Open. Sonin, Ryabykh and Mandreko (CA 100+), not found by the first check: their ids are in the save, their rows were not read.
  - The finished countries compared (`baseline check`): only colours differ. Argentina, Germany, Portugal and Greece identical; Brazil 62 records, England 5, Sweden 4, Denmark 2, Italy, Spain and France 1; Scotland and Turkey also have the kits of Gretna and Ankaraspor back in the port's own form. New
    references saved. The refused edits the check counts in the imported files are those of the prints: Uralan 9, Chita 1, Gretna 3, Ankaraspor 3. The corrected form itself is proven only by the next import.
- Norway built (2026-12-31; user: 'gere o xml da noruega'): `norway_fm24_delivered_2026-12-31.xml`, 127,362 records, `--balance-players`. Not imported yet.
  - Ids: 38 competitions read in FM24's own database (`check_ids`: 39 of 39 with the nation). Divisions 16 / 16 / 14 + 14 / 14 x 6 (`_rule` in the json), by CM 03/04, rsssf and en.wikipedia: Moss and Start, relegated in 2002, take the two extra places of the
    top division, Åsane and Tromsdalen those of the second; seven reserve teams, extinct in FM24, are brought back (`revived`).
  - 14 rows for `fm13_matches/norway.csv`, 31 for `CONFIRMED`. 16 persons the port has twice: `SAME_PERSON` (13 without a name, Almqvist, Maitland / Matland, Norbye / Nordbye).
  - Christian Steen (Aalesund) had 1880 as birth year: `BIRTH_DATES`. New check: "player with an impossible birth year".
  - Marius Røvde (HamKam): the port empties the end of his contract, whose old value is 31 December 2022; `contract_ends` took old values from 2023 on only. Now from 1 July 2022, still valid a year later (`tests/test_norway.py`). No other country has the case.
  - Gunnar Norebø's pair with FM13 (53006864) is the right person, with another day of birth there.
  - Captains of 3 clubs, retired number 7 of Start cleared (Erik Mykland). Missing players of CM 03/04: 440, of whom 55 with 20 attributes or more; young players: Srdjan Luchin alone, of a Romanian club, left out. The user's choice; the criterion of trust too.
  - `baseline check` of the fourteen other countries: the code changes nothing. By the data (the scales of the attributes read every country), the CA of 19 players: England 9, Argentina 3, Italy and Germany 2, Spain, Sweden and Scotland 1. References saved; `COUNTRIES` has Norway.
- Norway imported (user's prints and day-one save, 2026-12-31; `norway_fm24_delivered_2026-12-31.xml`, 127,367 changes in the editor). One failed change in the persons; no print of the clubs.
  - Nils Johan Semb (115929), the emptied signing date of his national-team contract (`Pnjd`). The rule of Iñaki Sáez left such a change out for ids the port created only; Semb has FM24's own id, the Empty Database deletes him and the file creates him again.
    `refused_records` covers him now, and `refused_after_merge` is the check. In the fifteen files one person more has the case, 117722 in Argentina's.
  - Day-one save against the file: missing 0, duplicates 0, deleted present 0; positions of 1,003 players and the fields of 1,102, 0 differences; second nations 4, lists 66 of 66.
  - Five players the first check does not find (Frigard, Ståle Andersen, Bruer Hanssen, Christian Østli, Staurvik): their id is in the save with an empty record of 17 bytes. Russia's save has 37 of them, Sonin, Ryabykh and Mandreko too, whose rows "were not read".
    All are created persons, nearly all without a club, at a club outside the divisions or alone at their club: probably the game throws them away when it starts. Nothing in their records sets them apart. Alenichev is another case: he is not among them.
  - `baseline check` of the fifteen countries: one record less in Norway (Semb) and in Argentina (117722), the others identical. References saved. Corrected file: `norway_fm24_next_import_2026-12-31.xml`.
- Norway, players and criterion of trust (user, 2026-12-31: 'aplique as duas mas nao gere agora'): in the code and the data, no XML built.
  - CM 03/04: 53 of the 55 missing players with 20 attributes or more. None is in the retro under another name or birth date. Left out: Pål-Erik Ytreeide (13781) and Ole Sandven (759603), whose ids are Mats Solheim's and Didrik Thorbjørnsen's from FM 2008 on: FM24's data are joined by the id.
    New rule of `cm0304_find`, `later_owner`: such a player is doubtful (440 proposed → 421). The same case in Sweden and Brazil: status.
  - Trust, tried in memory on the last file (built with the steps, without the 53): 51 persons with a change, 31 seasons added, 82 numbers corrected, 3 seasons one year off.
  - `same_clubs.json`: Skjetten 754972 / 1390. The other successors (Borg, Oslo Øst, Fyllingen, FK Tønsberg, Larvik, Vesterålen) have no player with one year at both ids: left out, by the rule of the file.
- Ids of CM 03/04 that FM24 gives to somebody else (user, 2026-12-31: only Sweden, before the Netherlands): `layer/id_owners.py`. FM24's identity, clubs, second nations, personality and staff values were joined to an added player by the id alone;
  Daniel Edfalk (6411027, born 1979) had the favourite club, the birth city, the personality and the hair colour of Oscar Wretling (born 1987). Somebody else = another birth date and no name in common, or, without a name in FM24, birth years more than two apart. The id's lists are still cleared: FM24 has the id.
  - The other added players with FM24 data are the same person by this rule, in every country: a birth date a few days or months off, a first name in another form.
  - New check: "club of another person, today's owner of the id in FM24" (`tests/test_id_owners.py`).
  - `baseline check` of the fourteen countries other than Norway (which waits for a build): thirteen identical; Sweden 13 records less and 5 more, all of Edfalk. His personality is CM 03/04's again: ambition 11 in place of 3, the other four values were equal. References saved.
- The Netherlands (user, 2026-12-31: 'gere o xml da holanda'), built for the first import: 134,882 records, checks 0. The six groups of the Hoofdklasse of 2003/04 (862765 to 862770) added to `COMP_NATION`. Found on the way, each with a test (`tests/test_netherlands.py`, `test_split.py`):
  - Clarence Seedorf, of Italy's file, was in the Dutch file with 157 records: the split took two rows of his favourite persons, because they name his brother Jurgen, and the build wrote him whole. The split now leaves a person's records with his owner. The readers take the
    persons from the last build, so he stayed for one more round after the split was right.
  - Ronald Waterreus, first goalkeeper of PSV, was at Jong PSV: the port has him twice and the kept one had the reserve team. `contract_successor`; new check "contract at a reserve team without a division".
  - Jurgen Seedorf's favourite persons name 856032, whom the file deletes: `references.lists_of_deleted` leaves out the row of a deleted person (also in England, Kevin Dawson, and Italy, Elpys José Espinal).
  - Barry van Galen (10152), a base person the port leaves without a contract record: `port.LOST_CONTRACTS` takes base persons too.
  - High half shared with a person of another file: Zuiverloon (Sweden) and Rigters (Denmark), `fmretro/created_ids.py`. Telstar's old id (37013752) in `successor`.
  - `baseline check` of the fifteen finished countries: Italy 5 records less (Elpys José Espinal's only favourite person, deleted), England 10 less (Kevin Dawson: 142537, deleted, and his brother Andy, 2003912, whose row was blank before too: the file creates him after the list, and `port_person_refs` leaves such a name as an integer. OPEN: give him back), Norway its careers and players, which wait for a build; the others identical. References saved, but for Norway's.
- The Netherlands, 27 players of CM 03/04 and the criterion of trust (user, 2026-12-31: 'Inclua os dois'): `cm0304_players/netherlands.csv`, `one_career.PILOT`; second file, 139,257 records, checks 0. None of the 27 is in the source under another record (surname and birth date looked for in the whole source). Most are at Hoofdklasse clubs, so 17 clubs more have a player and no goalkeeper. No other country's rules changed: no `baseline check`.
- The Netherlands imported and merged, day-one save (user, 2026-12-31): one failed change in the Persons tab.
  - Day-one save against the file: positions of 951 players and the fields of 1,045, 0 differences; second nations 42, lists 42 of 42; duplicates 0, deleted present 0. Missing 4: Davy Zafarin, Dennis van Wijk, Danny Muller, Pavel Mikhalevitch (as in Norway: outside the divisions or nearly alone at their club).
  - Kofi Mensah (241315084577971668): the port adds two second nations, fills one and deletes the blank one by `info` 0; FM24's blank row has ntin 80. The delete now names 80, as those of Dillain, Cakir and Lennon already do. Two more have it: Scott Smith (England), Roberto Rodríguez (Spain). New check `blank_second_nation_deletes`.
  - Ibrahimović without Milan (user): he retired in 2023 and FM24's database has only his name, so his favourites were FM13's (Ajax 50, Juventus 25). FM23's base database, inside the port's save, has Milan 80, Malmö 70, Ajax 35, Juventus 25. New reader `retro2003.fm23_clubs`: 439 persons of all the files whom FM24 lacks, 300 with clubs in FM23.
    A club the file already gives keeps its level. The user confirmed the aim: the favourites of the most recent game, so that a player has more chance to repeat his career.
  - `baseline check`: clubs added, none removed, in Italy (Quagliarella, Soncin, Grassadonia), Spain (Jordi Cruijff), Brazil (Filipe Luís, Diego Souza, Fábio Santos), England (Deeney, Babbel), Argentina (Boselli, Cristante), Germany (4 persons, Eberl), France (4 persons, Ben Arfa), Denmark, Scotland and Norway; the others identical. References saved, but for Norway's.
- The Netherlands: divisions approved (user, 2026-12-31: 'Aprovo as divisões'), 18 / 20 / 18 / 18 + 18 as built. No record changes.
- Belgium (user, 2026-12-31: 'gere o xml da bélgica'), built for the first import: 111,453 records, checks 0; tests in `tests/test_belgium.py`. 24 competitions added to `COMP_NATION`, all confirmed by `check_ids`.
  - Divisions 16 / 16 / 18 / 18 x 3 by the rule of more clubs than places. Beveren (266) and Germinal Beerschot (6600031) are extinct in FM24; the port plays them with 539089 and 298, whose own clubs of 2003/04 (Red Star Waasland, Olympia Wilrijk) are left out. Provisional.
  - Gilbert Bodart (1742), coach of Oostende, would have had no name: a base person FM23 has, whom no save names. `fm08_names` looked only at those FM23 lacks; now at every base person of the file. New check "staff at a club without a name".
  - Five duplicates (`SAME_PERSON`: Bangoura, Dheedene, Huygens, Balette, Van Gyseghem), Ben Mbemba's birth date, 18 pairs in `fm13_matches/belgium.csv` and 17 in `CONFIRMED`, read by hand in the table of pairs. Three proposals refused: Ramcic, Adam Wallace and Michel Stuer are other players.
  - Captains of the 18 clubs of the season's first division (nl.wikipedia); retired number 23 of Club Brugge cleared (Sterchele, 2008).
  - `baseline check`: fifteen countries identical; Norway differs in what waits for its build (53 players, careers). References saved, but for Norway's.
- Belgium, players added and criterion of trust (user, 2026-12-31: 'Inclua os três'): second file, 141,377 records, checks 0; the first is kept. 236 of the 985 missing players of CM 03/04, those with 20 attributes or more (`cm0304_players/belgium.csv`); none is in the source under another record (birthday and names looked for).
  - Four young players, the club of 2003/04 confirmed on Wikipedia: Chadli (Standard's youth, 1998 to 2005), Wuytens (PSV's, 2001 to 2008; not in the list of the Netherlands), Lamah (Visé, first team from 2003), Brüls (Eupen's, 2002 to 2005; the English page has other years).
  - `same_clubs.json`: Germinal Ekeren / Germinal Beerschot, ACS / RACS Couillet, RFC Liège, Lommel. Harelbeke 252 / 201664 and Roeselare 270 / 6600032 left out: no season at both ids in the three games.
  - Seasons at another club than two sources 3 -> 2 (Emile Mpenza, Jestrović); in another year by two sources 2 -> 0; one season at two clubs 1 -> 0.
  - `baseline check`: fifteen countries identical, Norway as before. References saved, but for Norway's.
- Belgium: divisions approved (user, 2026-12-31: 'Aprovo as divisões'), 16 / 16 / 18 / 18 x 3 as built. No record changes.
- Belgium imported and merged, day-one save (user, 2026-12-31): five failed changes in the Clubs tab, none told of in the Persons tab.
  - Day-one save against the file: positions of 1,058 players and the fields of 1,164, 0 differences; lists 34 of 34; duplicates 0, deleted present 0. Missing 1: Regi Van Acker (200476), coach at SW Bregenz, whose country is not loaded.
  - Sint-Truidense (278), 4: the port deletes two supporters' objectives (`CAmb`, both name Japan), each twice. The rows are FM23's; FM24 has three others, so they are gone already. Adding and editing objectives works (Beveren).
  - La Louvière (169), 1: the first edit of the home kit gives part 5 the background it already has in FM23's row, and FM24's row is another.
  - `layer/refused_edits.py` leaves both kinds out; new check "edit the editor refuses, FM23's row". Next file: 141,372 records by the build's count, exactly those five less.
  - `baseline check`: one kit edit that changes nothing left out in Italy, England and the Netherlands, no other record; twelve countries identical, Norway as before. References saved, but for Norway's.
- Poland (user, 2026-12-31: 'gere o xml da polonia'), built for the first import: 128,870 records, checks 0; tests in `tests/test_poland.py`. 22 competitions added to `COMP_NATION`, all confirmed by `check_ids`.
  - Divisions 18 / 18 / 18 / 18 x 4. Ekstraklasa: the season's 14 and the best four of those relegated in 2003 (Zagłębie Lubin, Szczakowianka, Ruch, KSZO); the port has Pogoń Szczecin there. Second level: the other 14 of the season and Stal Stalowa Wola, Śląsk, Ruch Radzionków, Hetman Zamość; the port has Korona and Zagłębie Sosnowiec, promoted at the end of 2003/04. Provisional.
  - Club ids of CM 03/04 that are another club's later (129564: Stasiak Opoczno there, KSZO from FM 2008 on): `cm_successor` in the rosters json, 8 clubs; each career row translated once.
  - The letter ł went out of the names compared (Kryszałowicz = 'kryszaowicz'): `fm13_db_reader.norm`. 13 pairs in `fm13_matches/poland.csv`, 7 and 10 in `CONFIRMED` of the FM 2008 and CM 03/04 readers, read by hand in the table of pairs.
  - A base person's plain id in `fm13_matches` was left out without a word (Żewłakow, Belgium; the only row of this kind): `file_uid` takes both forms.
  - 16 duplicates of the port (`SAME_PERSON`): base ids without a name and their re-creation (Dawidowski, Choto, Niedzielan, Szala, Moskalewicz...).
  - Emmanuel Olisadebe: in Greece's list (710487, Panathinaikos) and, without a contract, in Poland's file by his nationality: `split_fm_xml.ADDED_UNDER_ANOTHER_ID`. New check "added by a country's list under another id"; the only case of the eighteen countries.
  - Retired numbers of Pogoń, Piast and Raków cleared. Captains: no source for any club of the Ekstraklasa.
  - `baseline check`: twelve countries identical; the CA of ten players, by the scales that count every country's persons (`EVERY_COUNTRY`), in England 5, Argentina 3, Greece 1 and Belgium 1; Norway differs in what waits for its build. References saved, but for Norway's.
- Poland: divisions approved, players added and criterion of trust (user, 2026-12-31: 'Aprovo, inclua os três'): second file, 138,681 records, checks 0; the first is kept. All 86 of CM 03/04 (`cm0304_players/poland.csv`) checked in the file: club, CA and 20 attributes or more.
  - Maciej Rybus (54007218): Pelikan Łowicz, his first club, from 2004 by Wikipedia (pl); no source for 2003/04 itself.
  - `same_clubs.json`: Stomil Olsztyn, Aluminium Konin, Górnik Polkowice; Piotrcovia and Stasiak Opoczno, whose seasons FM 2008 gives to the id that is another club's from then on (20 seasons stood twice in the first file); Salzburg (158 / 16023768), found in Zbigniew Szewczyk.
  - "The same season at two clubs" 22 -> 0; at another club than two sources 5 -> 3. Dariusz Kozubek's two seasons of 2000 are right: KSZO and Stasiak, which count as one only to compare.
  - 13 seasons only one source has, added by the old steps, are out by the criterion (`silent_check`).
  - `baseline check` of the eight other countries with the criterion: five identical; the Netherlands, three seasons of one player at Stomil's id of FM24 (234001768800484711); Russia, one season more (8626166938117492, Salzburg's pair: 1990 at 1066); both by `same_clubs.json`, in their next build. Norway as before. References saved, but for Norway's. The nine countries without the criterion do not read the file: not compared.
- Poland imported and merged, day-one save (user, 2027-01-01): three failed changes in the Clubs tab, none told of in the Persons tab.
  - Retired numbers: Pogoń 2 (9 Frączczak, 78 Moskalewicz), Piast 1 (21 Badía). Deletes without the honoree, as Porto's and Hammarby's: they fail after the import, when FM24 still has him, and pass after the merge (`retired_number_deletes`). Raków, one clear of the whole list, passed. Not seen in the merged database yet.
  - Day-one save against the file: positions of 1,041 players and the fields of 1,106, 0 differences; lists 45 of 45; duplicates 0, deleted present 0. Missing 2: Maciej Nalepa (711250, Karpaty Lviv), Rafał Skórski (710541, Hutnik Kraków, fourth level).
  - Three of CA 100+ not compared, all in the game: Maciej Kowalczyk and Seweryn Gancarczyk (Arsenal Kyiv), Tomasz Wisio (Pasching), clubs of leagues not loaded.
  - No record corrected, so no new file and no `baseline check`.
- Mexico (user, 2027-01-01: 'gere o xml do mexico'), built for the first import: 93,007 records, `mexico_fm24_delivered_2027-01-01.xml`, `--balance-players`, person and club checks 0; tests in `tests/test_mexico.py`. 32 competitions added to `COMP_NATION`, all confirmed by `check_ids`.
  - Divisions 18 / 15 / 18 + 18; the season had 20 / 20 and a third level in zones. First: the season's 20 without San Luis (29 points) and Querétaro (31), the lowest of Apertura + Clausura (rsssf.org); Jaguares and Irapuato, lower in the port, go up. Second: these two and the best 13 of the Primera A. Third: the other 7 of the Primera A,
    the four finalists of the Segunda División, 17 clubs CM 03/04 and the list of 2004/05 both have, and eight to fill. No table of the third level of 2003/04 found. Provisional.
  - Franchises move, so 14 club ids of CM 03/04 are another club's in FM24: `cm_successor`. 18 clubs extinct in FM24 brought back (`revived`).
  - Tapatío (Guadalajara's) and América Coapa (América's) are Monterrey's reserve teams from 2021 in the port, written as a whole list, a form not seen before (the build stopped on it): `affiliations.drop_later_lists` leaves out the lists later than the season and the sets on their rows. FM24's own links stay.
    The check "affiliations edited without the extinct mark" still names América Coapa: false alarm, the row it edits (América, type 24, no date) is FM24's own.
  - Duplicates of the port (`SAME_PERSON`): Johnny García, Mariñho Ledesma, Jesús Medina. Francisco Bolaños (Celaya) had the id of a deleted base person as its high half: a new one in `created_ids`.
  - 17 pairs in `fm13_matches/mexico.csv` and one refused (Antonio Martínez), 6 and 5 in `CONFIRMED` of the FM 2008 and CM 03/04 readers. FM13 gave many Mexican ids to somebody else (5662558, 5660427, 5662989, 5660279): the table of pairs proposes them by the names of the older games; not taken.
  - Retired numbers cleared: Pachuca 1 (Calero), Monterrey 26 (Suazo) and 28 (Arellano). Captain: Pumas (Joaquín Beltrán), the only one with a source.
  - Aldo de Nigris' blank favourite person (5662732) is added and deleted by the port itself: nothing stays.
  - Found on the way: 106 pairs with FM19 (66 Belgium, 37 the Netherlands, 3 Poland) that `fm19_match` gives now and the file did not have when these countries were built. Left out (status).
  - `baseline check`: seventeen countries identical; Norway differs in what waits for its build (careers, favourite clubs). References saved, Mexico's too, but for Norway's.
- Mexico: divisions approved, players added and criterion of trust (user, 2027-01-01: 'Aprovo, inclua os três'): second file, `mexico_fm24_delivered_2027-01-01_v2.xml`, 97,342 records, checks 0; the first is kept. All 39 added checked in the file: club, CA, PA and attributes.
  - CM 03/04: 13 of the 403 missing (`cm0304_players/mexico.csv`), those with 20 attributes or more in CM 03/04 (3), FM 2008 or FM13 (the best of the three, as in Denmark and Sweden). The other 390 have an empty profile in every source: CM 03/04 itself has no attribute for 399. So Tigrillos, Cruz Azul Oaxaca and the third level stay without them.
  - 26 young players (`young_players/mexico.csv`), all FM13 proposed. Club of 2003/04 by public sources for four (Ayala, Vidrio, Cortés, Carreño); the others at the club that formed them or their first one, the year not found (`basis` says which). 11 clubs are not FM13's: reserve teams → the main club, Gastélum → Morelia, Rodrigo Salinas → Puebla, Ríos → Mexiquense.
  - The criterion moved two seasons of Cuauhtémoc Blanco to years where he had another one at the same club (FM13 agrees with the port's years, FM 2008 and CM 03/04 have two a year later): `career_years._stands_right`, test in `tests/test_mexico.py`.
  - Careers, steps -> trust: the same season at two clubs 11 -> 0, in another year by two sources 3 -> 0 (Jorge Campos, 14 seasons), at another club than two sources 8 -> 6. Walter Gaitán's season of 1997 (0 games) stands in 1996, as in the port.
  - Finished countries compared (`baseline check`): 16 identical; Norway differs only in what waits for its build (the same numbers as before the rule). Turkey: one player, Ömer Çatkıç (1381321210124208083, goalkeeper of Gaziantepspor): three rows in 2000 (37 games and twice 33) -> one a season, as in CM 03/04. The Turkish file the user imported still has the old rows: in the next build. References saved, all but Norway's.
- Transfer values and weekly wages of Belgium, Scotland and Mexico (user, 2027-01-01: 'Investigar'): the FM19 original's 12, 3 and 17 changes were left out with "not found in FM24's database". FM24 has the three tables; `fm24_nation_values` asked for amounts that only rise. In Belgium and Scotland the highest bands are empty (0, from 161 and 151), in Mexico one amount is lower than the one before (22,853, 9,141).
  - Corrected (`references._bands`), and the search kept to the last 600 bytes of the record: nation 160 took another's values. The values read before for the built countries are the same; tests in `tests/test_nation_values.py`. All 32 changes name the stored value. In no XML yet.
  - Norway, Poland and Sweden: the FM19 original changes nothing there. Turkey's 0 in the three highest bands is the FM19 original's; FM24 writes empty bands so in other nations.
  - Seen, not touched: 5 wage changes of Russia and 2 of Turkey come from the port itself (version 2773, table type 9) and name values FM24 does not have (Russia, band 9: 3,654, stored 2,458).
- Mexico imported, day-one save (user, 2027-01-01): `mexico_fm24_delivered_2027-01-01_v2.xml`, two failed changes in the Clubs tab, none told of in the Persons tab.
  - Retired numbers of Monterrey: 26 (Suazo) and 28 (Arellano). Deletes without the honoree, as Pogoń's: they fail after the import, when FM24 still has him, and are written to pass after the merge (`retired_number_deletes`). Not seen in the merged database yet.
  - Day-one save against the file: 1,074 persons, missing 0, duplicates 0, deleted present 0; positions of 894 players and the fields of 994, 0 differences; second nations 19, lists 21 of 21.
    Six more players are in the save only as stubs (type 5), without positions to compare: three without a club, three at clubs outside the four divisions (51066844, 975911).
- Ukraine (user, 2027-01-01: 'gere o xml da ucrania'), built for the first import: 107,771 records, `ukraine_fm24_delivered_2027-01-01.xml`, `--balance-players`, person and club checks 0; tests in `tests/test_ukraine.py`. 16 competitions added to `COMP_NATION`, all confirmed by `check_ids`.
  - Divisions 16 / 10 + 10 / 15; the season had 16 / 18 / three groups of 16 (rsssf.org, en.wikipedia.org, FM24's own histories of 2004). First: the season's 16; Zirka, one level down in the port, goes up. Second: the season's 18, three reserve teams among them, and the best two of the third level by points, Stal Dniprodzerzhynsk and Desna. Third: 15 of the 46 others, no reserve team. Provisional.
  - Crimea is a nation of its own in FM24 (215446). Tavriya plays, as in the port; Dynamo Simferopol and Krymteplytsia, third level, are left out: no person in the port. `silent_check.foreign_squads` called Tavriya a club of another country: the clubs of the country's own divisions are not foreign.
  - Metalurh Zaporizhzhia's stand-in of the port (2000230153) as a rival of Dnipro: the club FM24 has, 1890 (`successor`).
  - Duplicates of the port (`SAME_PERSON`): Kostyantyn Sakharov, Gennadiy Kozar. 48 pairs in `fm13_matches/ukraine.csv` and one refused (Yuriy Dyak); 7 and 22 in `CONFIRMED` of the FM 2008 and CM 03/04 readers, read by hand in the table of pairs. Stanislav Popov's pair with FM 2008 (5310352) not taken: no club in common and the birth date turned round.
  - "One season and club twice" 56, nearly all in 1992: right, the Ukrainian league played a spring season in 1992 and began 1992/93 the same year.
  - Retired number cleared: Shakhtar 33 (Srna). Captains: no source for any club of the first division.
  - `fm19_match`: only Ukraine's 41 pairs were added to the file; those of the other countries are still left out (status).
  - `baseline check`: twelve countries identical; the CA of nine players, by the scales that count every country's persons (`EVERY_COUNTRY`), in England 5, Argentina 3 and Sweden 1; Belgium, Scotland and Mexico differ only in the transfer values and wages corrected before; Norway in what waits for its build. References saved, Ukraine's too, but for Norway's.
- Ukraine: divisions approved, players added and criterion of trust (user, 2027-01-01: 'Aprovo, inclua os três'): second file, `ukraine_fm24_delivered_2027-01-01_v2.xml`, 113,212 records, checks 0; the first is kept. All 19 added checked in the file: club, nation, CA and PA.
  - CM 03/04: 10 of the 134 missing (`cm0304_players/ukraine.csv`), those with 20 attributes or more in CM 03/04, FM 2008 or FM13.
  - 9 young players (`young_players/ukraine.csv`), all FM13 proposed. Club of 2003/04 by Wikipedia (en) for six; Yarmolenko, Chesnakov and Stepanenko were in youth teams that are not in the file: their first club.
  - Igor Armaș is Moldovan: proposed only because FM13 has Zimbru-2 under Ukraine. Kept, as the user approved the nine, at Zimbru and with his nation. `young_reader` would have made him Ukrainian: column `nation` in the list, and a message for whoever FM13 has under another nation (`young_reader.nation_of`, test in `tests/test_ukraine.py`). Eleven of the older lists are so (status).
  - Careers, steps -> trust: the same season at two clubs 3 -> 2 (Vitaliy Shumeyko, added now, had two clubs in 2001 in FM13 too), in another year by two sources 1 -> 0, at another club than two sources 2 -> 2.
  - `baseline check`: eighteen countries identical; Norway differs only in what waits for its build. References saved, Ukraine's too, but for Norway's.
- Ukraine, second file imported (user, 2027-01-01, seven prints): 8 failed changes, 2 clubs and 3 persons. New file `ukraine_fm24_delivered_2027-01-01_v4.xml` (v3 was never handed over), not imported yet; against the second only the records below differ.
  - Shakhtar's retired number 33 (Srna): expected, as Monterrey's and Pogoń's.
  - Denys Boiko (5328341), days in club / nation: a row delete right before the list's own clear. The same as Peeters (8716, England), the only two of the twenty countries. The delete is left out (`refused_edits.day_deletes_before_clear`); nothing was lost in the game.
  - Oleksiy Mykhaylychenko (2018833), job and signing date: the port gives him the job and no club. Manager of Dynamo Kyiv in 2003/04 (May 2002 to August 2004, Wikipedia (en); CM 03/04 has him there): the club is written before the job. Without it Dynamo had no manager in the file.
  - Oleksandr Slobodian (5312484), signing date and release clause: the editor refuses them for a president. President of Obolon from 1998 (Wikipedia (en)): job 1 written, the two records left out.
  - Seen on the way, not in the prints: a manager FM23 already had as one has no record of the job in the port, and the merge makes him an assistant. Day-one saves: everyone with PCJO 5 is a manager, but Trejo (5660022, Mexico), Janssen (6600605, Belgium) and Sandstø (8769, Norway), without it, are not. Ukraine: Kvartsyanyi (Volyn) and Ryabokon (Borysfen), job 5 as in the port's game.
  - Metalurh Donetsk (130869), balance, two changes: cause not found. Not the mark of extinct: 130495 and 130514 (Russia) and 5666371 (Mexico) took two or more balances before theirs was taken back. Tried for this club alone (`refused_edits.ONE_BALANCE`): one balance, with the last value, at the end. The next import tells.
  - Checks for every country in `silent_check`, tests in `tests/test_ukraine.py`.
- Ukraine, day-one save of the second file (user, 2027-01-01): 1,016 persons, missing 2, duplicates 0, deleted present 0; positions of 861 players and the fields of 944, 0 differences; second nations 11, lists 9 of 9.
  - Slobodian, Kvartsyanyi and Ryabokon are assistants (job 2) in it, as the three of the other countries: corrected in v4 (above).
  - Metalurh Zaporizhzhia (1890): eight players not in the game or only as an empty record (Zolna, Kolesnikovs, Resitca, Silyuk, Arzhanov, Kashevskiy, Dudnyk, Gai), nearly all its lowest CAs; no other club of the division lacks anyone. The only club of the twenty countries' divisions that the port marks extinct after the record of its division. The
    layer's `revived` took the mark back at the end and the division was not written again. Most likely it stood in no division and the game trimmed its squad; its league was not read in the save. Out of `revived`: the existing rule (`drop_extinct_roster_clubs`) now drops the mark. Check `marked_after_division`.
  - The other missing person: Yaroslav Vyshnyak (5312304), without a club in the file.
  - `baseline check` with the final code: changed only England (Klug and Bould get CM 03/04's club, Edwards loses the refused job, Peeters the useless delete), Germany (Streich, Freiburg), Denmark (Henning Pedersen, Jetsmark), Scotland (104218, manager) and Italy (Sabatini's job without a club); in each country's next build. Trejo and Janssen do not change: the port's game has no contract for the first and job 0 for the second. Norway not in the last round: Sandstø's job and what waits for its build. References saved, all but Norway's.
- Ukraine v4 not tested in the game (user, 2027-01-01: 'gostaria de pular esse teste do v4'): the balance of Metalurh Donetsk, the three jobs and Metalurh Zaporizhzhia's squad stay unconfirmed.
- Next country by the rule of order, persons whose last club in the source is of the country (2027-01-01): Serbia 1,020, Finland 844, Japan 842, Israel 811, Colombia 716, South Africa 606, Czech Republic 565, China 555. The USA (1,020) are not in CM 03/04.
- Serbia (user, 2027-01-01: 'Gere o XML da Sérvia'; divisions approved; then 'Inclua tudo'): built for the first import, `serbia_fm24_delivered_2027-01-01.xml`, 196,764 records, `--balance-players`, person and club checks 0; tests in `tests/test_serbia.py` and `tests/test_split.py`. 17 competitions added to `COMP_NATION`; `check_ids` 18 of 18.
  - Divisions 16 / 16 / 16 x 4, Serbian clubs only. The clubs of Montenegro came in the file with the old division in their record: `split_fm_xml` now leaves a club in a division of another country with its own nation (Sutjeska, Zeta, Kom, Budućnost Podgorica, Rudar, Jedinstvo BP, Titograd). Over all countries one more case: FC Rapid (57171586, Romania), in Denmark's next split.
  - `save_club_nations.load` kept the path of the first folder it was imported with: the new split test found it.
  - Duplicate of the port (`SAME_PERSON`): Nikola Žigić. Pairs read by hand: 176 rows in `fm13_matches/serbia.csv` and two refused (Skara, Mesaros), 41 in `CONFIRMED` of the CM 03/04 reader and 18 of FM 2008's; Radosav Petrović's with FM 2008 refused (a man born in 1981). Pairs where CM 03/04 has another first name at the same id (Kolarov, Đorđević, Zoran Knezevic) not taken.
  - Players added: 687 of CM 03/04 and 2 young ones (Tomić, Lekić), all checked in the file (club, CA). Of the 1,745 missing, those with 20 attributes or more in CM 03/04, FM 2008 or FM13 and, for FM13, the same name and the birth date or a season at the same club: FM13 gives some of these ids to somebody else (Goran Vasic, 1977 / 1988).
  - Of them 156 had no FM13 pair, the birth dates apart: without it they enter almost without attributes. Look at it in every country where the players of CM 03/04 are added for FM13's profile.
  - Marko Boskovic (5743151) was approved and stays out: he is the file's Marko Boskovic, born in 1982 there. Check `silent_check.added_twice` for every country.
  - Careers, steps -> trust, before the players were added: the same season at two clubs 2 -> 0, at another club than two sources 2 -> 1; Zoran Stjepanović loses 1998 to 2000.
  - Captains: Ivić (Partizan, en.wikipedia.org), Vidić (Red Star, deduced from his three years as captain). Retired number cleared: Partizan 22 (Ilić); Radnički Niš 10 (Krstić, 2000) stays; 11, 12 and 26 of one club not identified.
  - `fm19_match`: only Serbia's 5 pairs added to the file.
  - `baseline check`: the code changes nothing in nineteen countries; the CA of seven players, by one point, by the scales that count every country's persons (Italy 4, England, Argentina and Greece 1 each); Norway in what waits for its build. References saved, Serbia's too, but for Norway's.
- Serbia imported, day-one save (user's prints, 2027-01-01): `serbia_fm24_delivered_2027-01-01.xml`, 196,764 changes in the editor, as many as the file holds. Five failed changes: clubs 4 in 3, persons 1. Competitions and nations not told of; from now on they are looked at too, filtered by failed changes ≥ 1 (user).
  - Partizan 1: the retired number 22 (Ilić), expected.
  - Red Star 2: the port edits and deletes FM23's link with Grafičar (5743879, type 4); FM24 has it as type 1, so both were refused and the link of 2016 stayed. The list is cleared now, as the other lists with deletes (`base_lists.deletes_only_lists_to_clear`): a row the port edits and then deletes is no row it keeps.
  - OFK Beograd 1 and Saša Kocić (132795) 1: an edit of an old row (a debt, a job of 1993) before the list's own clear. The rule of Boiko's days holds for every list (`refused_edits.edits_before_clear`).
  - The five were read from the forms: the prints give numbers only, and no other edit of an old row of those lists is in the file. Proven by the next import.
  - Day-one save against the file: positions of 1,595 players and the fields of 1,735, 0 differences; second nations 31, lists 31 of 31; duplicates 0, deleted present 0. Missing 7: Milan Janković, Mrakic, Bojan Lazić, Kuzeljević, Pantelić, Ivan Petrovic, Lojanica.
  - Three players of the national team without a club (user's print). Ivica Iliev: wrong, at Partizan all season (Wikipedia (en); CM 03/04). Zoran Mirković: right, the port empties his contract; he stopped from summer 2003 to January 2004. Slobodan Komljenović: left, neither the port nor CM 03/04 has a club; Wikipedia (en) has him at Zaragoza without a game until he went to Burghausen in January 2004.
  - Cause of Iliev: a base player on the staff of the same club today, whose contract the port does not name; the merge loses it. Also Grubješić (Partizan), and in the saves of Argentina, Brazil and Mexico too. `layer/lost_clubs.py` writes the club.
  - Checks for every country: "player without a contract, at a club in CM 03/04", "edit of an old row before the list's clear", "edit of an affiliation FM24 has as another type"; on the imported file they find these cases and no other. Tests in `tests/test_serbia.py`.
  - `baseline check`: clubs written in Brazil (Naelson, Wanderson), Argentina (Espínola, Kmet), Mexico (Medina, Valdez), Portugal (Pedro Miguel Rocha), Ukraine (4) and Norway (Alexander Lund Hansen); needless edits before a clear left out in Spain 2, England 17, Argentina 27, Germany 1, Russia 7, Belgium 15. The other nine identical. In each country's next build. References saved, all but Norway's.
- Finland (user, 2027-01-01: 'gere o xml da Finlândia'): built for the first import, `finland_fm24_delivered_2027-01-01.xml`, `--balance-players`, person and club checks 0; tests in `tests/test_finland.py`. 19 competitions added to `COMP_NATION`; `check_ids` 20 of 20.
  - Divisions 12 / 12 / 12 x 3, provisional: the final tables of 2003 in FM24's own histories, the lowest one division down. KooTeePee and KuPS leave the first level; Jokerit and Hämeenlinna, which the port has in the second, go back to the first. Third level: the first eight of each of the four groups and the four that come down. Brought back: Tervarit, Riento, Kirkkonummi Salamat.
  - FC Jokerit and FC KooTeePee are extinct in FM24; the port plays the season with 33062383 and KTP (521105): `contract_successor`, which `cm0304_find` now reads too. FC Jazz is 810 in CM 03/04, 33004788 in the season: `cm_successor`, wrong (below).
  - Duplicate of the port (`SAME_PERSON`): Jermu Gustafsson, 519867 at Inter and the one at VG-62, kept.
  - Born the same day, at the same club or nearly, and given one id by the rules: the Heinänen twins, Peter and Tommy Lundberg, Markus and Magnus Berg. Read by hand: `fm13_matches/finland.csv`, `CONFIRMED` of the CM 03/04 and FM 2008 readers.
  - Captain: Ville Nylund (HJK, UEFA.com); no source for the others. Retired numbers cleared: Haka 14 (Popovitch), Jaro 14 (Eremenko, born 1964).
  - Young players: none proposed. `fm19_match`: only Finland's pair (Niklas Tarvajärvi) added to the file.
  - `baseline check` of the twenty-one finished countries: the code changes nothing but in Norway, which waits for its build. By the data (the scales that count every country's persons, `EVERY_COUNTRY`), the CA of ten players: England 5, Argentina 2, Germany, Belgium and Serbia 1 each; most by one point, three by more (England 3315270848167189730 81 -> 68, Argentina 2333432317757144487 64 -> 77, Germany 4214687676184035677 96 -> 100). References saved, Finland's too, but for Norway's.
- Finland, second file (user, 2027-01-01: divisions and criterion of trust approved, the 105 players asked for): `finland_fm24_delivered_2027-01-01_v2.xml`, 94,866 records, not imported yet.
  - The 105 read one by one in CM 03/04, FM 2008, FM13 and the source: 102 added (`cm0304_players/finland.csv`; 49 in group B, 26 C, 17 A, 6 at the first level, 4 at the second). Left out: Jukka-Pekka Kivimäki-Wikman (512471), in the file already as Kivimäki, at GBK (3327794822480445156); Mikko Kärki (514231) and Antti-Jussi Pölkki (514080), at other clubs in 2003 by FM 2008 (Virkiä, PP-70). Sampsa Isoaho: another month of birth in FM 2008 and FM13, his own id.
  - FC Jazz was `cm_successor`: FM24 has 810 too, and every game keeps the past there. Now `contract_successor`, and 810 / 33004788 in `same_clubs.json`; the favourites of a club look at the past under every id of it (`same_clubs.first_years`; Rami Nieminen, at Jazz from 1992, would be left out).
  - Juuso Ollikainen (511845): FM24 has him born in 1991, without a name, and he was taken for another person. Without a name the same day and month is now the same person (`id_owners.is_another`); no other player of any list changes.
  - `silent_check`: 32 clubs of the third level still have fewer than 18 players, 17 no goalkeeper (19 before).
  - `baseline check`: by the past under every id of a club, favourites come back in Denmark (Michael Gravgaard at Randers, Jeppe Tengbjerg at Nordsjælland; Dennis Danry among Herfølge's disliked) and Russia (Dmitry Kirichenko at Rostov), and Luiz Antônio at Jazz; each has his seasons at the old id. In each country's next build. The others identical, but Norway, which waits for its build. References saved, all but Norway's.
- Finland imported, day-one save (user, 2027-01-01): `finland_fm24_delivered_2027-01-01_v2.xml`, no failed changes.
  - Against the file: positions of 787 players and the fields of 775, 0 differences; second nation 1, lists 36 of 36; duplicates 0, deleted present 0.
  - The two first divisions complete, 660 persons of 660. Third level, not loaded in this game: 154 of 246 complete, 78 with an empty record, 14 absent; 12 more empty at clubs outside the divisions (Marko Tuomela, CA 100+, is one). The absent ones are base persons the Empty Database deletes, the empty ones created: the trimming seen since Brazil.
  - Of the 102 players added from CM 03/04, 29 are in the game: the 10 of the two first divisions and 19 of the third.
  - `merged_check` counted an empty record as present (known since Denmark); it lists them apart now.
  - FM24 offers two levels of Finland only, Veikkausliiga and Ykkönen (user's print, 2027-01-01): the third is in the database but cannot be played, so its players are trimmed in any game with the usual settings.
- Japan (2027-01-01): built for the first import, `japan_fm24_delivered_2027-01-01.xml`, 80,632 records, `--balance-players`, person and club checks 0; tests in `tests/test_japan.py`. 32 competitions added to `COMP_NATION`; `check_ids` finds all of them in FM24, none seen in the editor yet.
  - Divisions 18 / 22 / 20, provisional. The season had 16 in J1, 12 in J2 and the JFL with 16, by FM24's histories, CM 03/04, rsssf.org and Wikipedia (en). J1 is completed by the two relegated in 2002 (Hiroshima, Sapporo), J2 by the first 12 of the JFL, J3 by the rest of the JFL, the clubs relegated from it and the regional leagues. 14 clubs brought back, 7 `contract_successor`. The port moves no club of Japan: its rules file placed them.
  - Maya Yoshida shares the high half of his id with Daisuke Matsuda: own one in `created_ids.OWN_HIGH_HALF`.
  - Yutaka Akita had a PA and no CA, Myojin and Kenji Fukuda a CA and no PA: CM 03/04's (`fields.MISSING_ABILITY`). Check for every country in `silent_check`.
  - Matsuda: PA 187 in the port, 96 in CM 03/04; the rule of young players had raised his CA from 69 to 162. CA kept (`balance.DECIDED`), the PA as it is until the user decides.
  - Japanese clubs are not in FM13 or FM 2008: 92 of 836 persons paired, and CM 03/04 is the main source of the careers (654). 39 pairs read by hand in `CONFIRMED`: 36 by the spelling (Homma / Honma, Okubo / Ohkubo) or the date, and Emerson of Urawa, Keita Isozaki and Tatsuya Tsuruta, born on another date there, with the same club and CA. Emerson had CA 141 and no career.
  - Careers, steps -> trust: `silent_check` differs in one line only, "seasons of FM 2008 the file lacks" 0 -> 1.
  - Captain: Yuki Abe (JEF, ja.wikipedia.org). Retired numbers cleared: Marinos 3 (Matsuda), Tosu 17 (Sakata), Thespa 31 (Okuno).
  - `fm19_match`: only Japan's two pairs (Pim Verbeek, Tarik Oulida) added to the file.
  - `baseline check` of the twenty-two finished countries: the code changes nothing; Norway differs in what waits for its build. By the data (the scales that count every country's persons), the CA of seven players: England 3, Italy, Argentina, Germany and Turkey 1 each. References saved, Japan's too, but for Norway's.
  - The check of one of CA / PA missing, run on the last builds of the others: 130 created players, nearly all with a CA and no PA: Italy 60, England 23, Scotland 12, Germany 11, Spain 6, Denmark and France 4, the Netherlands 3, Argentina, Brazil, Norway, Portugal, Russia, Turkey and Mexico 1. Not corrected: the value of each has to come from CM 03/04, FM 2008 or FM13 and is the user's decision.
- Japan, second file (user, 2027-01-01: all the suggestions approved): `japan_fm24_delivered_2027-01-01_v2.xml`, 96,576 records, 1,087 persons, not imported yet.
  - Players of CM 03/04 (`cm0304_players/japan.csv`), 250: the 239 at the clubs of the divisions without a squad, 9 more with 20 attributes or more, and two regulars the build dropped, which were not in the list shown to the user: Choi Yong-Soo (JEF) and Hiroaki Morishima (Cerezo). 158 have no attributes there.
  - Both are in the port without a creation record: Choi without a name too, Morishima as an edited copy (COPY) of Keisuke Honda. Morishima's copy took the added player with it, as a duplicate: its records are not read any more (`port.REPLACED_COPIES`). Check `silent_check.dropped_players`.
  - Attributes: 27 players with fewer than 20 in the port, no pair in FM13 or FM 2008 and 20 or more in CM 03/04 get the missing ones from there; what the port has stays. Only for the countries of `attributes.FROM_CM0304`.
  - CA / PA: Matsuda 69 / 96, Myojin 130 / 150 (`balance.DECIDED`). Yuki Abe's PA stays the port's -8 (CM 03/04: 153).
  - The check of clubs "under another id" named Sun Miyazaki as itself: the save leaves out the extinct clubs of the divisions. Corrected.
  - `baseline check` of the twenty-two other countries: identical, but Norway, which waits for its build. References saved, Japan's too, but for Norway's.
  - The check of dropped players on the last builds of the others: 78 to look at in eighteen countries: Italy 17, England 8, Greece 7, Brazil, France, Portugal, Russia and Finland 5, Spain and Serbia 4, Germany, Sweden, Ukraine, Norway and the Netherlands 2, Scotland, Mexico and Belgium 1. Highest CA: Welington Nogueira Lopes de Avellar (club 329, 141), one without a name at 967 (140), one at 1341 (130), Mihalis Kapsis (983, 125). Not read one by one: some are second copies with other data. Not corrected.
- Japan imported and merged, day-one save (user, 2027-01-01; `input/day_one/japan.fm`, v2 alone in it): `merged_check` nobody missing, two empty records (Naoki Imaya, Toshiharu Morinaga), no duplicates; 1,057 players compared, no field differs.
  - "Players of other clubs" (user): every person who is not the file's was made by the game (1,116 players born 2005 to 2007, 1,115 of them without a club). The team is 22 bytes into a player's record: all at the file's club but for five on loan as they should be (Inamoto, Fujita, Toda, Moriyama, Kim Geun-Chol), Yohei Takasu at 45083269, a Japanese club not looked up, and eight back from a loan that the port ends before the game starts.
  - Loans: FM24's installed career has six of the eight at the loan's club in 2003, so the end goes a year later (`port.LOANS_A_YEAR_LATER`). Shingo Suzuki and Tsuruta have no career there and CM 03/04 stops at 2002: left. Checks: a loan ended before the game starts; a player in a team of another club's (`--save`).
  - Failed changes: 15 players seen with four each, ids 2002042203 to 2002042218 without 2002042205, by all signs Daisuke Matsuda, the sixteenth with the same records. PAfn, PAna, Pske and `port` are the only properties these 16 have and nobody else: copies of Morishima edited by the port. Not seen one by one in the editor. Left out (`port.REFUSED_PROPERTIES`).
  - Retired number 31 of Thespa: written without the honoree, as Monterrey's and Pogoń's: fails after the import, written to pass after the merge.
  - Third file, `japan_fm24_delivered_2027-01-01_v3.xml`, 96,512 records: 64 records less and six dates.
  - Inamoto (Fulham), Fujita (Utrecht) and Toda (Tottenham) in the national team's list (user's print): right by the rule of ownership, the club of the contract is Japanese and the other one a loan. They are in no other file (England, the Netherlands, France looked at). The same in the other countries: Italy has 21 players lent abroad in its file, England 32 (van Bronckhorst, Barcelona).
  - The game of Japan's save starts on 16 January 2023 (user's print): four of the six loans ended in the days or weeks before it, Kentaro Suzuki's on 31 January; he and Shingo Suzuki (20 January) were at their own clubs too, cause not looked for.
  - User (2027-01-02): the rule of ownership stays. `baseline check` of the twenty-two other countries: identical, but Norway as before; 470 tests pass; Japan's reference is v3.
- Israel built (user, 2027-01-02: "gere o xml de israel"): `israel_fm24_delivered_2027-01-02.xml`, 84,120 records, 790 persons, not imported yet.
  - Divisions: FM24's own club histories of 2004, CM 03/04 and en.wikipedia / rsssf.org (2003/04). The port has Hapoel Haifa and Hapoel Nazareth-Ilit, promoted in 2004, in the first level; the rule of the vacancies gives Kfar Saba and Rishon LeZion, relegated in 2003. Maccabi Be'er-Sheva (24 players) one level down, Kiryat-Ata (no squad) in its place. Provisional.
  - Seven regulars are in the port only as copies without a name nor a creation record, which the build drops (as Choi, Japan): Davidovic, Revivo, Nimni, Katan, Brumer, Benado, Badir. Added from CM 03/04 under their own ids.
  - Duplicates of the port (`SAME_PERSON`): Moshe Glam, Dandi Okongo, Gal Fibach, Lior Refaelov. 23 / 28 / 5 pairs read by hand for FM 2008, FM13 and CM 03/04: the port's spelling of Hebrew names.
  - Hezi Shirazi's aggression 145: no anchor has attributes of him, CM 03/04 has 10. A value of 100 or more without an anchor is now CM 03/04's, by the table of pairs (`attributes.repair`).
  - Captains: Abbas Suan (Bnei Sakhnin), Shimon Gershon (Hapoel Tel-Aviv), Itzik Kornfein (Beitar). Retired numbers of later honorees cleared: six, and the lists of three clubs.
- Israel, second file (user, 2027-01-02: the six suggestions approved): `israel_fm24_delivered_2027-01-02_v2.xml`, 87,212 records, 807 persons, not imported yet.
  - Players of CM 03/04: 21, not the 22 shown to the user. Ibezito Ogabuna (7862308) is the port's Ibezito Ogbonna (1864182835447241904), at Hapoel Tel-Aviv already and born four days later: found by `silent_check` after the build, by the id of FM 2008 and FM13. Jan Talesnikov (116559) is among the 21.
  - Young players: Omer Damari, Tal Ben-Haim (1989), Eden Ben Basat, Hen Ezra, Shlomi Azulay, Elroi Cohen.
  - Attributes of CM 03/04 for seven players: in Israel by the table of pairs too, as most have no career there; Japan stays with the pairs of `cm0304_history`.
  - `baseline check` of the twenty-three other countries: identical but for England, Paul Ince's leadership 199 -> 20 (CM 03/04's; the new rule), and Norway as before.
- Israel imported and merged, day-one save (user, 2027-01-02; `input/day_one/israel.fm`, v2): `merged_check` nobody missing, no duplicates by name and birth date, two empty records; 748 players compared, no field nor club differs.
  - The empty record of Ehud Cahila showed him twice: the port has him, with another birth date, at 42102990, Beitar Tel-Aviv Bat-Yam, the later id of Beitar Tel-Aviv. Looking for the same among all the added: Jan Talesnikov, who is the port's Jan Telesnikov at Ashdod. Mistakes of the list, not of the port. Check `silent_check.added_namesakes`, run on the last builds of the others: Christian Landu Tubi (Belgium) is twice too. Not corrected.
  - Failed changes of persons: only Asher Alon's, a non-player for whom the file writes no job, like Vino and Cellino (`checks.BOARD_PERSONS`). The same two changes of 70 such persons in other countries are not known to have failed, so the rule is not made wider.
  - Third file, `israel_fm24_delivered_2027-01-02_v3.xml`, 87,042 records.

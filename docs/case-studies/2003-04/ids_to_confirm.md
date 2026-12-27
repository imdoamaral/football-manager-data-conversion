# Competition ids to confirm in the editor

The 29 countries of [Championship Manager 03/04](leagues.md) without competition ids yet. Read from the data on 2026-12-27 (`python -m retro2003.competition_ids
<country>` lists every division): the id and name are FM24's own; "Clubs 2003/04" = clubs the source moves to this division, "Clubs FM24" = clubs in it in FM24's
installed database. **Not confirmed**: mark a row "yes" when the editor shows the same id. The confirmed ones go to `COMP_NATION` in `fmretro/nations.py` and to
[ids_confirmed.md](ids_confirmed.md); from then on the country has a file of its own.

- A low number under 2003/04 is not an error: a club already in the right division has no record. Where the source has none, the main divisions
  were picked by name.
- Still missing for every country: the national cup (required) and the super cup (recommended).
- The names are 2023's: a division of 2003/04 may have had another name or not exist (Belgium's Jupiler Pro League shows no club in FM24).

| Country | Id | Name in FM24 | Clubs 2003/04 | Clubs FM24 | Confirmed |
|---|---|---|---|---|---|
| australia | 129985 | Isuzu UTE A-League | 0 | 12 |  |
| austria | 136544 | Austrian First Division | 8 | 16 |  |
|  | 5607687 | Austrian Regional League Central | 7 | 16 |  |
|  | 136543 | Austrian Premier Division | 7 | 12 |  |
| belgium | 2 | Belgian Challenger Pro League | 16 | 16 |  |
|  | 1 | Jupiler Pro League | 10 | 0 |  |
|  | 8154824 | Belgian First National Amateur Division | 6 | 18 |  |
| china | 130931 | Chinese Super League | 18 | 16 |  |
|  | 131126 | Chinese National First Division | 16 | 16 |  |
|  | 1002872 | Chinese National Second Division Northern Group | 10 | 8 |  |
|  | 1002873 | Chinese National Second Division Southern Group | 5 | 8 |  |
| croatia | 129646 | Croatian Second League | 11 | 12 |  |
|  | 145436 | Croatian Third League | 5 | 16 |  |
|  | 129645 | Croatian First League | 5 | 10 |  |
| czech_republic | 131287 | Czech First Division | 13 | 16 |  |
|  | 131288 | Czech Second Division | 12 | 16 |  |
|  | 136042 | Czech Third Division MSFL | 6 | 18 |  |
| finland | 33021831 | Finnish Third Division | 13 | 107 |  |
|  | 129120 | Finnish Premier League | 12 | 12 |  |
|  | 129131 | Finnish First Division | 12 | 12 |  |
|  | 33000117 | Finnish Second Division Group B | 4 | 12 |  |
| hong_kong | 5624449 | Hong Kong Premier League | 0 | 11 |  |
|  | 5624450 | Hong Kong First Division | 0 | 12 |  |
|  | 7400579 | Hong Kong Second Division | 0 | 16 |  |
| hungary | 7520391 | Hungarian Division I | 12 | 12 |  |
|  | 152045 | Hungarian Division II | 11 | 18 |  |
| india | 5624525 | Indian National Football League | 0 | 13 |  |
|  | 40026565 | Indian National Division | 0 | 12 |  |
|  | 7640505 | Indian Second Division | 0 | 8 |  |
| indonesia | 41004312 | Indonesian League One | 0 | 18 |  |
| ireland | 129372 | Irish Premier Division | 10 | 10 |  |
|  | 129373 | Irish First Division | 7 | 10 |  |
| israel | 7860001 | Israeli National League | 16 | 16 |  |
|  | 7860000 | Israeli Premier League | 13 | 14 |  |
|  | 42016163 | Israeli A League North Division | 5 | 16 |  |
|  | 42016164 | Israeli A League South Division | 4 | 16 |  |
| japan | 102428 | J1 League | 0 | 18 |  |
|  | 115424 | J2 League | 0 | 22 |  |
|  | 107256 | Japan Football League | 0 | 15 |  |
| malaysia | 5624536 | Malaysian Super League | 0 | 14 |  |
| mexico | 2000017067 | Mexican Expansion League | 19 | 15 |  |
|  | 135973 | Mexican First Division | 18 | 18 |  |
|  | 51066837 | Mexican Premier Division Serie A | 4 | 0 |  |
| northern_ireland | 130023 | Sports Direct Premiership | 12 | 12 |  |
|  | 130024 | Playr-Fit Championship | 3 | 12 |  |
|  | 147023 | Playr-Fit Premier Intermediate League | 1 | 14 |  |
| norway | 1300398 | Norwegian First Division | 16 | 16 |  |
|  | 1300397 | Norwegian Premier Division | 13 | 16 |  |
|  | 1300603 | Norwegian Second Division Group 1 | 10 | 14 |  |
|  | 1300604 | Norwegian Second Division Group 2 | 9 | 14 |  |
|  | 53057344 | Norwegian Third Division Group 4 | 7 | 14 |  |
|  | 53162014 | Norwegian Fourth Division Hordaland 1 | 4 | 12 |  |
| poland | 129559 | Polish First Division | 18 | 18 |  |
|  | 129558 | PKO Bank Polski Ekstraklasa | 16 | 18 |  |
|  | 162504 | Polish Second Division | 11 | 18 |  |
|  | 96116934 | Polish Third Division Group 2 | 10 | 18 |  |
|  | 96116936 | Polish Third Division Group 4 | 9 | 18 |  |
|  | 96116933 | Polish Third Division Group 1 | 5 | 18 |  |
| russia | 130487 | Russian First Division | 17 | 18 |  |
|  | 130486 | Russian Premier League | 10 | 16 |  |
|  | 2000023603 | Russian Second Division - Group 3 | 7 | 0 |  |
|  | 2000023601 | Russian Second Division - Group 1 | 6 | 0 |  |
|  | 2000023604 | Russian Second Division - Group 4 | 4 | 0 |  |
|  | 2000023602 | Russian Second Division - Group 2 | 4 | 0 |  |
| serbia | 132321 | Serbian SuperLeague | 13 | 16 |  |
|  | 5776050 | Serbian First League | 13 | 16 |  |
|  | 5754884 | Serbian Second League Vojvodina | 8 | 16 |  |
|  | 5754885 | Serbian Second League Belgrade | 7 | 16 |  |
|  | 5770142 | Serbian Second League West | 7 | 16 |  |
|  | 5770143 | Serbian Second League East | 4 | 16 |  |
| singapore | 5395850 | Singaporean Premier League | 0 | 8 |  |
|  | 7801114 | Singaporean Football League Division One | 0 | 8 |  |
| slovakia | 7560276 | Slovak First Division | 12 | 12 |  |
|  | 7560277 | Slovak Second Division | 8 | 16 |  |
|  | 7560278 | Slovak Lower Division | 5 | 58 |  |
| south_africa | 131234 | South African Premier Soccer League | 16 | 15 |  |
|  | 131235 | South African National First Division Championship | 11 | 16 |  |
| south_korea | 136407 | Hana 1Q K LEAGUE 1 | 12 | 12 |  |
|  | 66029602 | Hana 1Q K LEAGUE 2 | 4 | 13 |  |
| sweden | 8114888 | Swedish First Division North | 17 | 16 |  |
|  | 52 | Swedish First Division Elite | 16 | 16 |  |
|  | 8114887 | Swedish First Division South | 16 | 16 |  |
|  | 50 | Swedish Premier Division | 14 | 16 |  |
|  | 55 | Swedish Second Division South Svealand | 6 | 14 |  |
|  | 58 | Swedish Second Division West Götaland | 5 | 14 |  |
| switzerland | 137889 | Swiss Super League | 6 | 12 |  |
|  | 137890 | Swiss Challenge League | 7 | 9 |  |
|  | 98027828 | Swiss Promotion League | 2 | 18 |  |
| thailand | 5624920 | Thai League | 0 | 16 |  |
|  | 5637986 | Thai League Two | 0 | 18 |  |
| ukraine | 149216 | Ukrainian Second League | 16 | 15 |  |
|  | 5314301 | Ukrainian Premier League | 12 | 16 |  |
|  | 5321663 | Ukrainian First League - Group B | 9 | 10 |  |
|  | 5321662 | Ukrainian First League - Group A | 8 | 10 |  |

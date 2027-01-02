# Confirmed ids

Read this before generating or regenerating any country.
**NEVER guess IDs for competitions, nations, clubs, or any FM entity** — they come from the data or the editor.

**How an id is confirmed** (user, 2026-12-30): `python -m retro2003.check_ids <country>` (or `<id>`) reads name, nation and clubs from FM24's installed
database, the one the editor opens. The editor is only needed for what it lists as "look". Second opinion: `sortitoutsi.net/football-manager-2024/competition/<id>/x`
(id, name and nation only: its number of clubs differs; an id that does not exist gives "Not Found").

## Minimum ID standard per nation (required before generating any new XML)

Every item below must be covered (configured in `fmretro/nations.py`, or explained) before splitting. The 2001/02 work had an
automated check of the configured ids against the source and a save (`check_country_ids.py`, tag `retro2001-final`).

### REQUIRED
| Item | Reason |
|---|---|
| Nation ID (`NNAT_NATION`) | Nationality fallback for players without a mapped club |
| Division 1 (top league) | Captures all elite clubs |
| Division 2 | Captures professional second-tier clubs |
| Division 3 | Captures relevant semi-professional clubs; without this, third-tier clubs are missed |
| Main national cup | Captures players in cup history records |

### RECOMMENDED
| Item | Reason |
|---|---|
| Division 4 | Covers the full professional pyramid; common in European retro patches |
| All variants/groups of level 3 | e.g. Serie C1/A, C1/B, C1/C — the database uses different IDs per group |
| All variants/groups of level 4 | e.g. Segunda B1–B5, German regional divisions |
| Super cup / secondary cup | Captures extra competition history records |

### UNNECESSARY (unless there is a specific reason)
- Division 5 and below — semi-professional/amateur, rarely present in the retro patch.
  Including them increases the risk of capturing clubs with colliding IDs without practical benefit.

### Pending IDs by nation
| Country | What still needs confirmation in the editor |
|---|---|
| Italy | Serie C/A = **43127172** (2026-12-05: 23127172 was a typo — absent from the MASTER and from both saves' competition tables; 43127172 is in both and in 153 MASTER rows) |
| Peru | 156 is no nation of FM24, where Peru is **1656** (its clubs too); `NNAT_NATION` still has 156 (`check_ids`, 2026-12-30) |
| Italy, Portugal | 43121712, 43121713 and 11505 have no name in FM24 (`check_ids`, 2026-12-30): extinct or wrong, not looked at |
| Other countries of CM 03/04 | Candidates read from the data: [ids_to_confirm.md](ids_to_confirm.md) |
| Other countries | All IDs — no new nation should be generated without confirming the minimum required |

---

## Nations (Nnat field / NNAT_NATION)
| Nation | ID |
|---|---|
| Italy | 776 |
| Spain | 796 |
| England | 765 |
| Scotland | 793 |
| Portugal | 788 |
| Netherlands | 784 |
| Turkey | 799 |
| Denmark | 764 |
| Greece | 772 |
| Brazil | 1651 |
| Argentina | 1649 |
| Chile | 1652 |
| Colombia | 1653 |
| Uruguay | 1657 |
| Paraguay | 1655 |
| Peru | 156 |
| Bolivia | 1650 |
| Ecuador | 1654 |
| Venezuela | 1658 |
| Mexico | 379 |
| USA | 390 |
| Costa Rica | 366 |
| Honduras | 376 |
| Panama | 382 |
| Jamaica | 377 |
| Haiti | 375 |
| Trinidad and Tobago | 389 |
| Canada | 364 |
| Belgium | 757 | Switzerland | 798 | Austria | 755 |
| Russia | 791 | Poland | 787 | Sweden | 797 |
| Czech Republic | 763 | Slovakia | 794 | Hungary | 773 |
| Romania | 790 | Bulgaria | 760 | Croatia | 761 |
| Serbia | 802 | Slovenia | 795 | Bosnia | 759 |
| Ukraine | 800 | Belarus | 758 | Moldova | 783 |
| Ireland | 789 | Northern Ireland | 785 | Wales | 801 |
| Norway | 786 | Finland | 768 | Iceland | 774 |
| Faroe Islands | 767 | Albania | 752 | Kosovo | 217945 |
| Montenegro | 62002127 | North Macedonia | 781 | Cyprus | 762 |
| Malta | 782 | Gibraltar | 214394 | Crimea | 215446 |
| Georgia | 770 | Armenia | 754 | Azerbaijan | 756 |
| Kazakhstan | 119 | Estonia | 766 | Latvia | 777 |
| Lithuania | 779 | Israel | 775 | Andorra | 753 |
| Liechtenstein | 778 | Luxembourg | 780 | San Marino | 792 |
| Others | **not confirmed** — ask the user |

> **Recorded corrections:**
> - ID 1655 was labelled "uruguay" — confirmed as Paraguay. Uruguay = 1657.
> - ID 785 was labelled "norway" — confirmed as Northern Ireland. Norway = 786.
> - ID 789 was labelled "scotland" — confirmed as Ireland. Scotland = 793.
> - ID 781 was labelled "ireland" — confirmed as North Macedonia. Ireland = 789.

Nation codes in the FM21 export (ITA, ESP…) → the 2001/02 converter (tag `retro2001-final`), plus majority vote
from the patch's Pnti records (learned extras e.g. FRA 769, GER 771, MAR 34, AUS 1435).

---

## Clubs
| Club | ID |
|---|---|
| AS Roma | 1100 (confirmed via Totti and Batistuta Pcti) |
| Barcelona | 1708 (→ competition 67) |
| Real Madrid | 1736 (→ competition 67) |
| Arsenal | db_unique_id 2585570312794 |
| Cremonese | 1125 |
| Pisa | 2215 |
| Frosinone | 2199 |
| Südtirol | 829172 |
| Catanzaro | 1119 |
| Avellino | 1108 |
| Virtus Entella | does not exist in FM21 |
| Sora | 1171. The 2001/02 source used this id as a free-agents team (`FREE_AGENT_TTEA`); in 2003/04 it is the club |

Full Italian club lists per division: `reference/2003/rosters/italy.json`.

---

## Competitions — Italy
| Competition | ID |
|---|---|
| Serie A | 32 |
| Serie B | 33 |
| Serie C1/A | 34 |
| Serie C1/B | 35 |
| Serie C2/A | 36 |
| Serie C2/B | 37 |
| Serie C2/C | 38 |
| Serie C1/C | 39 |
| Serie C1 | 145429 |
| Serie C2 | 145430 |
| Coppa Italia | 1301412 |
| Supercoppa Italiana | 1301414 |
| Serie C/A (v1) | 43127172 |
| Serie C/A (v2) | 43121712 |
| Serie C/B (v1) | 43121713 |
| Serie C/B (v2) | 43127173 |
| Serie C | 43127171 |
| Serie C/C | 43127174 |

Serie C Group A = 43127172, B = 43127173, C = 43127174 (confirmed in the editors); Serie D groups 1400400–1400408
(rosters in `reference/2003/rosters/italy.json`). 2003/04 DB (FM23 editor, user 2026-12-08): 1400403 = Serie D Girone D;
1301394 = UEFA Champions League, 1301397 = UEFA Super Cup.

## Competitions — France
| Competition | ID | Level |
|---|---|---|
| Ligue 1 | 16 | 1 |
| Ligue 2 | 17 | 2 |
| Championnat National (N1) | 18 | 3 |
| National 2 - A | 19 | 4 |
| National 2 (generic) | 145438 | 4 |
| National 2 - B | 914522 | 4 |
| National 2 - C | 914523 | 4 |
| National 2 - D | 914524 | 4 |
| Trophée des Champions | 109288 | cup |
| Coupe de France | 1301407 | cup |
| Coupe de la Ligue BKT | 1301408 | cup |

## Competitions — Scotland
| Competition | ID | Level |
|---|---|---|
| Scottish Premiership | 45 | 1 |
| Scottish Championship | 46 | 2 |
| Scottish League One | 47 | 3 |
| Scottish League Two | 48 | 4 |
| Scottish Lowland League | 61063387 | 5 |
| Highland Football League | 61006615 | 5 |
| SPFL Trust Trophy | 120798 | cup |
| Scottish Cup | 1301430 | cup |
| Betfred Cup | 1301431 | cup |

*Scotland has no super cup in this database (confirmed in the editor). The two of level 5: `check_ids` and sortitoutsi.net, accepted by the user, 2026-12-30.*

## Competitions — Germany
| Competition | ID |
|---|---|
| Bundesliga | 22 |
| 2. Bundesliga | 23 |
| Regionalliga North | 26 |
| Regionalliga Southwest (FM24's name; listed before as Southeast) | 27 |
| Regionalliga (generic) | 146957 |
| 3. Liga | 35010926 |
| DFB-Pokal | 1301410 |
| Regionalliga Northeast | 91107110 |
| Regionalliga Bavaria (FM24's name; listed before as Southwest) | 91107111 |
| Regionalliga West | 35010927 (confirmed in the editor by the user, 2026-12-28) |
| DFL-Supercup | 92030194 |

## Competitions — England
| Competition | ID |
|---|---|
| Premier League | 11 |
| Sky Bet Championship | 12 |
| Sky Bet League One | 13 |
| Sky Bet League Two | 14 |
| Vanarama National League | 109201 |
| National League North ('English Conference North') | 5123054 (editor, user 2026-12-25) |
| National League South ('English Conference South') | 5123055 (editor, user 2026-12-25) |
| FA Trophy | 109202 |
| FA Cup | 1301426 |
| Carabao Cup | 1301427 |
| FA Community Shield | 1301428 |
| Papa John's Trophy | 1301429 |

## Competitions — Argentina
| Competition | ID | Type |
|---|---|---|
| Primera División (generic) | 102421 | level 1 |
| Primera División - Apertura | 74 | level 1 |
| Primera División - Clausura | 75 | level 1 |
| Segunda División | 102422 | level 2 |
| Second Division Group A (FM24) | 2000298336 | level 2, from FM24's data, confirmed in the editor (user, 2026-12-28) |
| Second Division Group B (FM24) | 2000298338 | level 2, idem |
| Liga Metropolitana B | 108508 | level 3 |
| Third Division (generic) | 108573 | level 3 |
| Liga Interior A | 108509 | level 3/4 regional |
| Liga Interior B | 14037261 | level 4 regional |
| Copa Argentina | 14043892 | cup |
| Copa de la Superliga | 223470 | cup |
| Pre-Libertadores Argentina | 216347 | cup/qualifier |
| Supercopa Argentina | 14063636 | cup |

## Competitions — Brazil
| Competition | ID | Type |
|---|---|---|
| Brasileirão Série A | 102423 | level 1 |
| Brasileirão Série B | 107191 | level 2 |
| Brasileirão Série C | 107192 | level 3 |
| Brasileirão Série D | 19127222 | level 4 |
| Copa do Brasil | 102427 | cup |
| Supercopa do Brasil | 19106793 | cup |
| Campeonato Paulista | 102426 | state |
| Campeonato Carioca | 102424 | state |
| Campeonato Mineiro | 309682 | state |
| Campeonato Gaúcho | 302205 | state |
| Campeonato Baiano | 309678 | state |
| Campeonato Catarinense | 309688 | state |
| Copa do Nordeste | 309697 | regional |

*Remaining state championships (PE, CE, PR, GO, etc.) not confirmed — add on demand.*

## Competitions — Greece
| Competition | ID | Level |
|---|---|---|
| Super League Greece | 129650 | 1 |
| Football League (2nd div) | 129651 | 2 |
| Gamma Ethniki (generic) | 690094 | 3 |
| Gamma Ethniki - South | 694365 | 3 |
| Greek Cup | 129649 | cup |

FM24's clubs are in other divisions than the FM21 editor's above. Confirmed in the FM24 editor (user, 2026-12-30):

| Competition (name in FM24) | ID | Level |
|---|---|---|
| Greek Super League 2 North | 36086001 | 2 |
| Greek Super League 2 South | 36086002 | 2 |
| Greek National C Division Group 1 | 36087243 | 3 |
| Greek National C Division Group 2 | 36087244 | 3 |
| Greek National C Division Group 3 | 36087245 | 3 |
| Greek National C Division Group 4 | 36087246 | 3 |
| Greek Super Cup | 130930 | super cup, extinct in FM24 |

## Competitions — Denmark
| Competition | ID | Level |
|---|---|---|
| SAS Ligaen | 6 | 1 |
| 1. Division | 7 | 2 |
| 2. Division | 8 | 3 |
| 3rd Division | 2000016262 | 4 |
| DBU Pokalen | 1301406 | cup |
| Danish Super Cup | 920953 | cup — defunct in database (included for historical records) |

## Competitions — Turkey
| Competition | ID | Level |
|---|---|---|
| Süper Lig | 130286 | 1 |
| PTT 1. League | 463479 | 2 |
| Spor Toto 2. League (generic) | 463481 | 3 |
| Spor Toto 2. League Group 1 | 463485 | 3 |
| Spor Toto 2. League Group 2 | 463486 | 3 |
| 3. League Group 1 | 70043162 | 4 |
| 3. League Group 2 | 70043163 | 4 |
| 3. League Group 3 | 70043164 | 4 |
| 3. League Group 4 | 70043165 | 4 |
| Ziraat Turkish Cup | 130284 | cup |
| TFF Super Cup | 155007 | cup |

*The four of level 4: names, nation and clubs in FM24's own database (`check_ids`, 2026-12-30), not seen in the editor yet.*

## Competitions — Norway
| Competition | ID | Level |
|---|---|---|
| Norwegian Premier Division | 1300397 | 1 |
| Norwegian First Division | 1300398 | 2 |
| Norwegian Second Division (generic) / Group 1 / 2 | 145428 / 1300603 / 1300604 | 3 |
| Second Division Group 3 to 8 | 1300605 to 1300610 | 3, empty in FM24 |
| Norwegian Third Division (generic) / Group 1 to 6 | 1301420 / 53057341 to 53057346 | 4 |
| Third Division Group 7 to 12 / 13 to 24 | 53057347 to 53057352 / 53083513 to 53083524 | 4, empty in FM24 |
| Norwegian Cup | 1301419 | cup |
| Norwegian Super Cup | 53051837 | cup |

*Name, nation and clubs in FM24's own database (`check_ids`, 2026-12-31), not seen in the editor yet.*

## Competitions — Russia
| Competition | ID | Level |
|---|---|---|
| Russian Premier League | 130486 | 1 |
| Russian First Division | 130487 | 2 |
| Second Division A (generic) / Gold / Silver | 2000272297 / 2000272298 / 2000272300 | 3 |
| Second Division B (generic) / Group 1 / 2 / 3 / 4 | 2000272301 / 2000272302 / 2000272303 / 2000272305 / 2000272306 | 4 |
| Second Division (generic) / West / Central / South / East / Volga / Ural | 8051008 / 130488 / 130489 / 130490 / 130491 / 130492 / 130493 | 3, empty in FM24 |
| Second Division Group 1 / 2 / 3 / 4 | 2000023601 / 2000023602 / 2000023603 / 2000023604 | 3, empty in FM24 |
| Russian Cup | 130694 | cup |
| Russian Super Cup | 8053978 | cup |
| Russian Premier League Cup | 8053977 | cup, played in 2003 |

*Name, nation and clubs in FM24's own database (`check_ids`, 2026-12-31), not seen in the editor yet.*

## Competitions — Poland
| Competition | ID | Level |
|---|---|---|
| PKO Bank Polski Ekstraklasa | 129558 | 1 |
| Polish First Division | 129559 | 2 |
| Polish Second Division | 162504 | 3 |
| Polish Third Division Group 1 / 2 / 3 / 4 | 96116933 / 96116934 / 96116935 / 96116936 | 4 |
| Polish Third Division (generic) | 129560 | 4 |
| Polish Fourth Division (generic) | 96056824 | 5 |
| Polish Second Division Northeastern / Northwestern / Southern / Southeastern Group | 96055459 / 96055477 / 96055498 / 96055516 | 3 in 2003/04 |
| Polish Second Division West / East Group | 96004088 / 96004089 | histories |
| Polish First Division West / East / South / North Group | 96041163 / 96041164 / 96041204 / 96041205 | histories |
| Polish FA Cup | 129562 | cup |
| Polish Super Cup | 130937 | cup |
| Polish League Cup | 129561 | cup |

*Name, nation and clubs in FM24's own database (`check_ids`, 2026-12-31), not seen in the editor yet.*

## Competitions — Mexico
| Competition | ID | Level |
|---|---|---|
| Mexican First Division | 135973 | 1 |
| Mexican First Division Opening / Closing Stage | 84 / 85 | 1 |
| Mexican Expansion League | 2000017067 | 2 |
| Mexican Expansion League Opening / Closing Stage | 2000017075 / 2000017076 | 2 |
| Mexican Promotion League | 135974 | 2 until 2020 |
| Mexican Promotion League Opening / Closing Stage | 88 / 89 | histories |
| Mexican Premier Division Serie A (generic) | 51066837 | 3 |
| Mexican Premier Division Serie A Group I / II / III | 51066838 / 51066839 / 2000193550 | 3 (III empty in FM24) |
| Mexican Second Division | 135975 | 3 in 2003/04 |
| Mexican Second Division Premier League Group I / II / III | 51013963 / 51013964 / 51051467 | histories |
| Mexican Second Division New Talents League; Group I / II / III | 51013960; 51013965 / 51013966 / 51060286 | histories |
| Mexican Premier Division Serie B; Group I / II | 51066840; 51066841 / 51066842 | 4 |
| Mexican Cup; Opening / Closing Stage | 51013962; 86 / 87 | cup |
| Mexican Champions Trophy | 5666911 | cup |
| Mexican Super Cup / League Super Cup | 51045232 / 2000200067 | cup |
| Mexican Expansion League Champions Trophy | 2000026060 | cup |
| Interliga | 135977 | qualifier of the Libertadores |

*Name, nation and clubs in FM24's own database (`check_ids`, 2027-01-01), not seen in the editor yet.*

## Competitions — Serbia
| Competition | ID | Level |
|---|---|---|
| Serbian SuperLeague | 132321 | 1 |
| Serbian First League | 5776050 | 2 |
| Serbian Second League (generic) | 147006 | 3 |
| Serbian Second League Vojvodina / Belgrade / West / East | 5754884 / 5754885 / 5770142 / 5770143 | 3 |
| Serbian First League North / East / West | 5745011 / 5745014 / 5745017 | 2 in 2003/04 (empty in FM24) |
| Serbian Second League Danube / Morava / Timok / Niš | 5756173 / 5756176 / 5756178 / 5756180 | histories |
| Serbian Cup, qualifying group | 136499, 147027 | cup |
| Serbian Super Cup | 62015650 | cup |

*Name, nation and clubs in FM24's own database (`check_ids`, 2027-01-01: 18 of 18), not seen in the editor yet. The ids of Yugoslavia and Montenegro (5745020, 5754888, 147028) are not Serbia's.*

## Competitions — Finland
| Competition | ID | Level |
|---|---|---|
| Finnish Premier League | 129120 | 1 |
| Finnish First Division | 129131 | 2 |
| Finnish Second Division (generic) | 145450 | 3 |
| Finnish Second Division Group A / B / C | 33000118 / 33000117 / 33000120 | 3 |
| Finnish Third Division | 33021831 | 4 |
| Finnish 2nd Division South / East / West / North | 33044341 / 33044342 / 33044343 / 33044344 | 3 in 2003 (empty in FM24) |
| Finnish Cup, its two qualifying rounds | 129119, 223598, 223599 | cup |
| Finnish League Cup, First Division Cup, Second Division Cup, Regions' Cup | 33000001, 2000227159, 223597, 33052612 | cup |
| Finnish First Division Championship | 2000228209 | play-off |

*Name, nation and clubs in FM24's own database (`check_ids`, 2027-01-01: 20 of 20), not seen in the editor yet.*

## Competitions — Japan
| Competition | ID | Level |
|---|---|---|
| J1 League | 102428 | 1 |
| J2 League | 115424 | 2 |
| J3 League | 791180 | 3 (from 2014) |
| Japan Football League | 107256 | amateur, 3 in 2003 |
| Regional leagues: Hokkaido / Tohoku / Kanto / Hokushinetsu / Tokai | 788824 / 788825 / 788826 / 788827 / 788828 | regional |
| Regional leagues: Kansai / Chugoku / Shikoku / Kyushu | 788829 / 788830 / 788831 / 788832 | regional |
| Their second divisions: Tohoku North / South, Kanto, Hokushinetsu, Tokai, Kansai | 788839 / 45002926, 788833, 790071, 788837, 788834 | regional |
| Japanese National Regional League | 786418 | promotion to the JFL |
| All-Japan Cup (Emperor's Cup), League Cup, Super Cup | 102429, 102430, 107255 | cup |
| All-Star Soccer, Japan-South America Championship | 45003127, 19095789 | cup |
| Shakaijin Tournament East / West, National Club Team Championship | 45026056 / 45026057, 45037720 | cup |
| University Championship, High School Tournament, Inter High School, Club Youth | 45037719, 45037739, 45037740, 45037742 | cup |

*Name, nation and clubs in FM24's own database (`check_ids`, 2027-01-01: 33 of 33), not seen in the editor yet. Left out: the Japanese Youth Invitational (19174258), whose winners are national youth teams and whose rows are not fully known.*

## Competitions — Ukraine
| Competition | ID | Level |
|---|---|---|
| Ukrainian Premier League | 5314301 | 1 |
| Ukrainian First League (generic) | 5314302 | 2 (empty in FM24) |
| Ukrainian First League Group A / B | 5321662 / 5321663 | 2 |
| Ukrainian Second League | 149216 | 3 |
| Ukrainian Second League Group A / B / C | 5314303 / 5314304 / 5314305 | 3 in 2003/04 (empty in FM24) |
| Ukrainian Second League Group 1 / 2 / 3 / 4 | 71076386 / 71076387 / 71076388 / 71076389 | histories |
| Ukrainian High League Group A / B | 5321456 / 5321457 | histories |
| Ukrainian Cup | 5314307 | cup |
| Ukrainian Super Cup | 5320807 | cup |

*Name, nation and clubs in FM24's own database (`check_ids`, 2027-01-01), not seen in the editor yet.*

## Competitions — Belgium
| Competition | ID | Level |
|---|---|---|
| Jupiler Pro League | 1 | 1 |
| Belgian Challenger Pro League | 2 | 2 |
| Belgian First National Amateur Division | 8154824 | 3 |
| Belgian Second Amateur Division (generic) | 217951 | 4 |
| Belgian Second Amateur Division VV A | 18097860 | 4 |
| Belgian Second Amateur Division VV B | 18097862 | 4 |
| Belgian Second Amateur Division ACFF C | 18097863 | 4 |
| Belgian Third Amateur Division (generic) | 217952 | 5 |
| Belgian Third Amateur Division VV A | 18097864 | 5 |
| Belgian Third Amateur Division VV B | 18097865 | 5 |
| Belgian Third Amateur Division ACFF C | 18097866 | 5 |
| Belgian Third Amateur Division ACFF D | 18097867 | 5 |
| Belgian Third Division A / B | 3 / 4 | 3 in 2003/04 |
| Belgian Fourth Division (generic) | 146961 | 4 in 2003/04 |
| Belgian Fourth Division A / B / C / D | 6600088 / 6600089 / 6600090 / 6600091 | 4 in 2003/04 |
| Challenger Pro League Opening / Closing Stage | 89062118 / 89062128 | histories |
| Croky Cup | 1301404 | cup |
| Belgian Super Cup | 1301403 | cup |
| Belgian League Cup | 1301405 | cup |

*Name, nation and clubs in FM24's own database (`check_ids`, 2026-12-31), not seen in the editor yet.*

## Competitions — Netherlands
| Competition | ID | Level |
|---|---|---|
| Eredivisie | 29 | 1 |
| Keuken Kampioen Divisie | 30 | 2 |
| Tweede Divisie | 37059991 | 3 |
| Derde Divisie - Saturday | 37059992 | 4 |
| Derde Divisie - Sunday | 37059993 | 4 |
| KNVB Cup | 1301411 | cup |
| Johan Cruyff Shield | 120861 | cup |

*The season's third level, the six groups of the Hoofdklasse (`check_ids`, 2026-12-31: names, nation and clubs in FM24's own database; not seen in the editor yet): Saturday A / B / C 862765 / 862766 / 862767, Sunday A / B / C 862768 / 862769 / 862770.*

## Competitions — Portugal
| Competition | ID | Level |
|---|---|---|
| Primeira Liga | 60 | 1 |
| Segunda Liga | 61 | 2 |
| 3rd Division | 2000015975 | 3 |
| Liga 3 North / South | 2000112232 / 2000112233 (confirmed in the editor by the user, 2026-12-29) | 3 |
| Campeonato de Portugal A / B / C / D | 55065643 / 55065659 / 55065660 / 55065661 (same) | 4 |
| Taça de Portugal | 1301421 | cup |
| Taça da Liga | 55006606 | cup |
| Supertaça Cândido de Oliveira | 11505 | cup |

## Competitions — Sweden
| Competition | ID | Level |
|---|---|---|
| Allsvenskan | 50 | 1 |
| Superettan | 52 | 2 |
| Division 1 (generic) | 152046 | 3 |
| Division 1 Norra | 8114888 | 3 |
| Division 1 Södra | 8114887 | 3 |
| Division 2 (generic) | 126966 | 4 |
| Division 2 Norrland | 54 | 4 |
| Division 2 Norra Svealand | 57 | 4 |
| Division 2 Södra Svealand | 55 | 4 |
| Division 2 Norra Götaland | 56 | 4 |
| Division 2 Västra Götaland | 58 | 4 |
| Division 2 Södra Götaland | 53 | 4 |
| Svenska Cupen | 1301424 | cup |

*Confirmed in the FM24 editor by the user, 2026-12-29. The Division 3 groups (6400090 to 6400100 in the editor list) are below the levels tracked; super cup not confirmed — recommended, not required.*

## Competitions — Spain
| Competition | ID |
|---|---|
| Primera División | 67 |
| Segunda División | 68 |
| Segunda B1 | 69 |
| Segunda B2 | 70 |
| Segunda B3 | 71 |
| Segunda B4 | 72 |
| Segunda B (generic) | 121091 |
| Copa del Rey | 1301422 |
| Supercopa de España | 1301423 |
| Segunda B5 | 2000032789 |
| Second Division Pro | 2000048840 |
| Second Division Pro A | 2000048844 |
| Second Division Pro B | 2000048846 |

(2026-12-05: the Segunda B5 and Second Division Pro ids were written with an extra zero (20000032789…); the corrected ids are in the MASTER (B5: Cdvi rows) and all four are in the FM21 save's competition table.)

## Competitions — Israel
The ids are those of FM24's own database (divisions and club histories), 2027-01-02; the user has not seen them in the editor.

| Competition | ID |
|---|---|
| Israeli Premier League | 7860000 |
| Israeli National League | 7860001 |
| Israeli A League North Division | 42016163 |
| Israeli A League South Division | 42016164 |

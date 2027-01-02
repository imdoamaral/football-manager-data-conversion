"""
nations.py
Ids of competitions and nations, and which countries get a file of their own in the split (split_fm_xml.py).

A country has its own file when its competitions are in COMP_NATION and it is in no region of REGIONS. The aim is a file for each country of
Championship Manager 03/04 (user, 2026-12-27; docs/case-studies/2003-04/leagues.md): the ones without ids here get theirs when
the ids are confirmed (`python -m retro2003.competition_ids <country>` lists them from the data). Until then their persons go by nationality.
"""

CM0304_COUNTRIES = (
    "argentina", "australia", "austria", "belgium", "brazil", "china", "colombia", "croatia", "czech_republic", "denmark", "england",
    "finland", "france", "germany", "greece", "hong_kong", "hungary", "india", "indonesia", "ireland", "israel", "italy", "japan",
    "malaysia", "mexico", "netherlands", "northern_ireland", "norway", "poland", "portugal", "russia", "scotland", "serbia",
    "singapore", "slovakia", "south_africa", "south_korea", "spain", "sweden", "switzerland", "thailand", "turkey", "ukraine",
)

# ── Nation mapping tables ─────────────────────────────────────────
# IDs confirmed in the FM 2021 editor.
#
# MINIMUM STANDARD before generating the XML for any new nation:
#   REQUIRED     — nation (NNAT_NATION) + divisions 1, 2, 3 + main national cup
#   RECOMMENDED  — division 4 + all variants/groups of levels 3 and 4 + super cup
#   UNNECESSARY  — division 5+ (semi-professional/amateur, rarely in retro patch)
# NEVER guess IDs — always confirm in the FM 2021 editor.
COMP_NATION = {
    # Italy (IDs confirmed in the editor)
    32: "italy",        # Serie A
    33: "italy",        # Serie B
    34: "italy",        # Serie C1/A
    35: "italy",        # Serie C1/B
    36: "italy",        # Serie C2/A
    37: "italy",        # Serie C2/B
    38: "italy",        # Serie C2/C
    39: "italy",        # Serie C1/C
    145429: "italy",    # Serie C1
    145430: "italy",    # Serie C2
    1301412: "italy",   # Coppa Italia
    1301414: "italy",   # Supercoppa Italiana
    43127172: "italy",  # Serie C/A (v1) - was 23127172, an id that exists nowhere (MASTER, both saves); 43127172 is in both saves
    43121712: "italy",  # Serie C/A (v2)
    43121713: "italy",  # Serie C/B (v1)
    43127173: "italy",  # Serie C/B (v2)
    43127171: "italy",  # Serie C
    43127174: "italy",  # Serie C/C
    # Spain (IDs confirmed in the editor)
    67: "spain",          # Primera División
    68: "spain",          # Segunda División
    69: "spain",          # Segunda B1
    70: "spain",          # Segunda B2
    71: "spain",          # Segunda B3
    72: "spain",          # Segunda B4
    121091: "spain",      # Segunda B (generic)
    1301422: "spain",     # Copa del Rey
    1301423: "spain",     # Supercopa de España
    2000032789: "spain", # Segunda B5
    2000048840: "spain", # Second Division Pro
    2000048844: "spain", # Second Division Pro A
    2000048846: "spain", # Second Division Pro B
    2000099903: "spain", # Segunda Federación Grupo I (FM24 editor, user 2026-12-22)
    2000099904: "spain", # Segunda Federación Grupo II (FM24 editor, user 2026-12-22)
    2000099905: "spain", # Segunda Federación Grupo III (FM24 editor, user 2026-12-22)
    2000099906: "spain", # Segunda Federación Grupo IV (FM24 editor, user 2026-12-22)
    2000099907: "spain", # Segunda Federación Grupo V (FM24 editor, user 2026-12-22)
    # England (IDs confirmed in the editor)
    11: "england",        # Premier League
    12: "england",        # Sky Bet Championship
    13: "england",        # Sky Bet League One
    14: "england",        # Sky Bet League Two
    109201: "england",    # Vanarama National League
    109202: "england",    # FA Trophy
    5123054: "england",   # National League North (editor, user 2026-12-25)
    5123055: "england",   # National League South (editor, user 2026-12-25)
    1301426: "england",   # FA Cup
    1301427: "england",   # Carabao Cup
    1301428: "england",   # FA Community Shield
    1301429: "england",   # Papa John's Trophy
    # Germany (IDs confirmed in the editor)
    22: "germany",        # Bundesliga
    23: "germany",        # 2. Bundesliga
    26: "germany",        # Regionalliga North
    27: "germany",        # Regionalliga Southwest (FM24's name; was "Southeast")
    146957: "germany",    # Regionalliga (generic)
    35010926: "germany",  # 3. Liga
    1301410: "germany",   # DFB-Pokal
    91107110: "germany",  # Regionalliga Northeast
    91107111: "germany",  # Regionalliga Bavaria (FM24's name; was "Southwest")
    35010927: "germany",  # Regionalliga West (confirmed in the editor by the user, 2026-12-28)
    92030194: "germany",  # DFL-Supercup
    # Scotland (IDs confirmed in the editor)
    45: "scotland",       # Scottish Premiership      (level 1)
    46: "scotland",       # Scottish Championship     (level 2)
    47: "scotland",       # Scottish League One       (level 3)
    48: "scotland",       # Scottish League Two       (level 4)
    # name, nation and clubs checked in FM24's installed database (retro2003.check_ids) and on sortitoutsi.net, 2026-12-30
    61063387: "scotland", # Scottish Lowland League   (level 5)
    61006615: "scotland", # Highland Football League  (level 5)
    120798: "scotland",   # SPFL Trust Trophy
    1301430: "scotland",  # Scottish Cup
    1301431: "scotland",  # Betfred Cup
    # France (IDs confirmed in the editor)
    16: "france",         # Ligue 1                  (level 1)
    17: "france",         # Ligue 2                  (level 2)
    18: "france",         # Championnat National     (level 3)
    19: "france",         # National 2 - A           (level 4)
    145438: "france",     # National 2 (generic)     (level 4)
    914522: "france",     # National 2 - B           (level 4)
    914523: "france",     # National 2 - C           (level 4)
    914524: "france",     # National 2 - D           (level 4)
    109288: "france",     # Trophée des Champions
    1301407: "france",    # Coupe de France
    1301408: "france",    # Coupe de la Ligue BKT
    # Portugal (IDs confirmed in the editor)
    60: "portugal",         # Primeira Liga             (level 1)
    61: "portugal",         # Segunda Liga              (level 2)
    2000015975: "portugal", # 3rd Division              (level 3)
    # read from the data (retro2003.competition_ids) and confirmed in the editor by the user, 2026-12-29
    2000112232: "portugal", # Liga 3 North              (level 3)
    2000112233: "portugal", # Liga 3 South              (level 3)
    55065643: "portugal",   # Campeonato de Portugal A  (level 4)
    55065659: "portugal",   # Campeonato de Portugal B  (level 4)
    55065660: "portugal",   # Campeonato de Portugal C  (level 4)
    55065661: "portugal",   # Campeonato de Portugal D  (level 4)
    1301421: "portugal",    # Taça de Portugal
    55006606: "portugal",   # Taça da Liga
    11505: "portugal",      # Supertaça Cândido de Oliveira
    # Sweden (IDs confirmed in the FM24 editor by the user, 2026-12-29)
    50: "sweden",         # Allsvenskan                   (level 1)
    52: "sweden",         # Superettan                    (level 2)
    152046: "sweden",     # Division 1 (generic)          (level 3)
    8114888: "sweden",    # Division 1 Norra              (level 3)
    8114887: "sweden",    # Division 1 Södra              (level 3)
    126966: "sweden",     # Division 2 (generic)          (level 4)
    54: "sweden",         # Division 2 Norrland           (level 4)
    57: "sweden",         # Division 2 Norra Svealand     (level 4)
    55: "sweden",         # Division 2 Södra Svealand     (level 4)
    56: "sweden",         # Division 2 Norra Götaland     (level 4)
    58: "sweden",         # Division 2 Västra Götaland    (level 4)
    53: "sweden",         # Division 2 Södra Götaland     (level 4)
    1301424: "sweden",    # Svenska Cupen
    # Division 3 (6400090 to 6400100 in the editor list) left out: below the levels tracked. Super cup not seen in the editor list yet: recommended, not required
    # Netherlands (IDs confirmed in the editor)
    29: "netherlands",        # Eredivisie                      (level 1)
    30: "netherlands",        # Keuken Kampioen Divisie         (level 2)
    37059991: "netherlands",  # Tweede Divisie                  (level 3)
    37059992: "netherlands",  # Derde Divisie - Saturday        (level 4)
    37059993: "netherlands",  # Derde Divisie - Sunday          (level 4)
    1301411: "netherlands",   # KNVB Cup
    120861: "netherlands",    # Johan Cruyff Shield
    # the six groups of the Hoofdklasse, the third level of 2003/04 (retro2003.check_ids, 2026-12-31)
    862765: "netherlands",    # Dutch Vierde Divisie A = Hoofdklasse Saturday A
    862766: "netherlands",    # Dutch Vierde Divisie B = Hoofdklasse Saturday B
    862767: "netherlands",    # Dutch Hoofdklasse Zaterdag C
    862768: "netherlands",    # Dutch Vierde Divisie C = Hoofdklasse Sunday A
    862769: "netherlands",    # Dutch Vierde Divisie D = Hoofdklasse Sunday B
    862770: "netherlands",    # Dutch Hoofdklasse Zondag C
    # Belgium: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2026-12-31
    1: "belgium",           # Jupiler Pro League  (level 1)
    2: "belgium",           # Belgian Challenger Pro League  (level 2)
    8154824: "belgium",     # Belgian First National Amateur Division  (level 3)
    18097860: "belgium",    # Belgian Second Amateur Division VV A  (level 4)
    18097862: "belgium",    # Belgian Second Amateur Division VV B  (level 4)
    18097863: "belgium",    # Belgian Second Amateur Division ACFF C  (level 4)
    217951: "belgium",      # Belgian Second Amateur Division  (generic, level 4)
    18097864: "belgium",    # Belgian Third Amateur Division VV A  (level 5)
    18097865: "belgium",    # Belgian Third Amateur Division VV B  (level 5)
    18097866: "belgium",    # Belgian Third Amateur Division ACFF C  (level 5)
    18097867: "belgium",    # Belgian Third Amateur Division ACFF D  (level 5)
    217952: "belgium",      # Belgian Third Amateur Division  (generic, level 5)
    3: "belgium",           # Belgian Third Division A  (level 3 in 2003/04)
    4: "belgium",           # Belgian Third Division B  (level 3 in 2003/04)
    146961: "belgium",      # Belgian Fourth Division  (generic, level 4 in 2003/04)
    6600088: "belgium",     # Belgian Fourth Division A  (level 4 in 2003/04)
    6600089: "belgium",     # Belgian Fourth Division B  (level 4 in 2003/04)
    6600090: "belgium",     # Belgian Fourth Division C  (level 4 in 2003/04)
    6600091: "belgium",     # Belgian Fourth Division D  (level 4 in 2003/04)
    89062118: "belgium",    # Belgian Challenger Pro League Opening Stage  (histories)
    89062128: "belgium",    # Belgian Challenger Pro League Closing Stage  (histories)
    1301404: "belgium",     # Croky Cup  (cup)
    1301403: "belgium",     # Belgian Super Cup  (cup)
    1301405: "belgium",     # Belgian League Cup  (cup)
    # Poland: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2026-12-31
    129558: "poland",       # PKO Bank Polski Ekstraklasa  (level 1)
    129559: "poland",       # Polish First Division  (level 2)
    162504: "poland",       # Polish Second Division  (level 3)
    96116933: "poland",     # Polish Third Division Group 1  (level 4)
    96116934: "poland",     # Polish Third Division Group 2  (level 4)
    96116935: "poland",     # Polish Third Division Group 3  (level 4)
    96116936: "poland",     # Polish Third Division Group 4  (level 4)
    129560: "poland",       # Polish Third Division  (generic)
    96056824: "poland",     # Polish Fourth Division  (generic, level 5)
    96055459: "poland",     # Polish Second Division Northeastern Group  (level 3 in 2003/04)
    96055477: "poland",     # Polish Second Division Northwestern Group  (level 3 in 2003/04)
    96055498: "poland",     # Polish Second Division Southern Group  (level 3 in 2003/04)
    96055516: "poland",     # Polish Second Division Southeastern Group  (level 3 in 2003/04)
    96004088: "poland",     # Polish Second Division West Group  (histories)
    96004089: "poland",     # Polish Second Division East Group  (histories)
    96041163: "poland",     # Polish First Division West Group  (histories)
    96041164: "poland",     # Polish First Division East Group  (histories)
    96041204: "poland",     # Polish First Division South Group  (histories)
    96041205: "poland",     # Polish First Division North Group  (histories)
    129562: "poland",       # Polish FA Cup  (cup)
    130937: "poland",       # Polish Super Cup  (cup)
    129561: "poland",       # Polish League Cup  (cup)
    # Mexico: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2027-01-01
    135973:     "mexico",      # Mexican First Division  (level 1)
    84:         "mexico",      # Mexican First Division Opening Stage  (level 1)
    85:         "mexico",      # Mexican First Division Closing Stage  (level 1)
    2000017067: "mexico",      # Mexican Expansion League  (level 2)
    2000017075: "mexico",      # Mexican Expansion League Opening Stage  (level 2)
    2000017076: "mexico",      # Mexican Expansion League Closing Stage  (level 2)
    135974:     "mexico",      # Mexican Promotion League  (level 2 until 2020)
    88:         "mexico",      # Mexican Promotion League Opening Stage  (histories)
    89:         "mexico",      # Mexican Promotion League Closing Stage  (histories)
    51066837:   "mexico",      # Mexican Premier Division Serie A  (level 3, generic)
    51066838:   "mexico",      # Mexican Premier Division Serie A Group I  (level 3)
    51066839:   "mexico",      # Mexican Premier Division Serie A Group II  (level 3)
    2000193550: "mexico",      # Mexican Premier Division Serie A Group III  (level 3, empty in FM24)
    135975:     "mexico",      # Mexican Second Division  (level 3 in 2003/04)
    51013963:   "mexico",      # Mexican Second Division Premier League Group I  (histories)
    51013964:   "mexico",      # Mexican Second Division Premier League Group II  (histories)
    51051467:   "mexico",      # Mexican Second Division Premier League Group III  (histories)
    51013960:   "mexico",      # Mexican Second Division New Talents League  (histories)
    51013965:   "mexico",      # Mexican Second Division New Talents League Gr. I  (histories)
    51013966:   "mexico",      # Mexican Second Division New Talents League Gr. II  (histories)
    51060286:   "mexico",      # Mexican Second Division New Talents League Gr. III  (histories)
    51066840:   "mexico",      # Mexican Premier Division Serie B  (level 4)
    51066841:   "mexico",      # Mexican Premier Division Serie B Group I  (level 4)
    51066842:   "mexico",      # Mexican Premier Division Serie B Group II  (level 4)
    51013962:   "mexico",      # Mexican Cup  (cup)
    86:         "mexico",      # Mexican Cup Opening Stage  (cup)
    87:         "mexico",      # Mexican Cup Closing Stage  (cup)
    5666911:    "mexico",      # Mexican Champions Trophy  (cup)
    51045232:   "mexico",      # Mexican Super Cup  (cup)
    2000200067: "mexico",      # Mexican League Super Cup  (cup)
    2000026060: "mexico",      # Mexican Expansion League Champions Trophy  (cup)
    135977:     "mexico",      # Interliga  (qualifier of the Libertadores)
    # Ukraine: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2027-01-01
    5314301:    "ukraine",     # Ukrainian Premier League  (level 1)
    5314302:    "ukraine",     # Ukrainian First League  (level 2, generic)
    5321662:    "ukraine",     # Ukrainian First League - Group A  (level 2)
    5321663:    "ukraine",     # Ukrainian First League - Group B  (level 2)
    149216:     "ukraine",     # Ukrainian Second League  (level 3)
    5314303:    "ukraine",     # Ukrainian Second League - Group A  (level 3 in 2003/04, empty in FM24)
    5314304:    "ukraine",     # Ukrainian Second League - Group B  (level 3 in 2003/04, empty in FM24)
    5314305:    "ukraine",     # Ukrainian Second League - Group C  (level 3 in 2003/04, empty in FM24)
    71076386:   "ukraine",     # Ukrainian Second League - Group 1  (histories)
    71076387:   "ukraine",     # Ukrainian Second League - Group 2  (histories)
    71076388:   "ukraine",     # Ukrainian Second League - Group 3  (histories)
    71076389:   "ukraine",     # Ukrainian Second League - Group 4  (histories)
    5321456:    "ukraine",     # Ukrainian High League - Group A  (histories)
    5321457:    "ukraine",     # Ukrainian High League - Group B  (histories)
    5314307:    "ukraine",     # Ukrainian Cup  (cup)
    5320807:    "ukraine",     # Ukrainian Super Cup  (cup)
    # Serbia: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2027-01-01
    132321:     "serbia",      # Serbian SuperLeague  (level 1)
    5776050:    "serbia",      # Serbian First League  (level 2)
    147006:     "serbia",      # Serbian Second League  (level 3, generic)
    5754884:    "serbia",      # Serbian Second League Vojvodina  (level 3)
    5754885:    "serbia",      # Serbian Second League Belgrade  (level 3)
    5770142:    "serbia",      # Serbian Second League West  (level 3)
    5770143:    "serbia",      # Serbian Second League East  (level 3)
    5745011:    "serbia",      # Serbian First League North  (level 2 in 2003/04, empty in FM24)
    5745014:    "serbia",      # Serbian First League East  (level 2 in 2003/04, empty in FM24)
    5745017:    "serbia",      # Serbian First League West  (level 2 in 2003/04, empty in FM24)
    5756173:    "serbia",      # Serbian Second League Danube  (histories)
    5756176:    "serbia",      # Serbian Second League Morava  (histories)
    5756178:    "serbia",      # Serbian Second League Timok  (histories)
    5756180:    "serbia",      # Serbian Second League Niš  (histories)
    136499:     "serbia",      # Serbian Cup  (cup)
    147027:     "serbia",      # Serbian Cup Qualifying Group Serbia  (cup)
    62015650:   "serbia",      # Serbian Super Cup  (cup)
    # Finland: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2027-01-01
    129120:     "finland",     # Finnish Premier League  (level 1)
    129131:     "finland",     # Finnish First Division  (level 2)
    145450:     "finland",     # Finnish Second Division  (level 3, generic)
    33000118:   "finland",     # Finnish Second Division Group A  (level 3)
    33000117:   "finland",     # Finnish Second Division Group B  (level 3)
    33000120:   "finland",     # Finnish Second Division Group C  (level 3)
    33021831:   "finland",     # Finnish Third Division  (level 4)
    33044341:   "finland",     # Finnish 2nd Division South  (level 3 in 2003, histories)
    33044342:   "finland",     # Finnish 2nd Division East  (level 3 in 2003, histories)
    33044343:   "finland",     # Finnish 2nd Division West  (level 3 in 2003, histories)
    33044344:   "finland",     # Finnish 2nd Division North  (level 3 in 2003, histories)
    129119:     "finland",     # Finnish Cup  (cup)
    223598:     "finland",     # Finnish Cup (Premier League Qualifying)  (cup)
    223599:     "finland",     # Finnish Cup (First Division Qualifying)  (cup)
    223597:     "finland",     # Finnish Second Division Cup  (cup)
    33000001:   "finland",     # Finnish League Cup  (cup)
    2000227159: "finland",     # Finnish First Division Cup  (cup)
    2000228209: "finland",     # Finnish First Division Championship  (play-off)
    33052612:   "finland",     # Finnish Regions' Cup  (cup)
    # Japan: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2027-01-01
    102428:     "japan",       # J1 League  (level 1)
    115424:     "japan",       # J2 League  (level 2)
    791180:     "japan",       # J3 League  (level 3)
    107256:     "japan",       # Japan Football League  (amateur, level 3 in 2003)
    102429:     "japan",       # All-Japan Cup  (Emperor's Cup)
    102430:     "japan",       # Japanese League Cup  (cup)
    107255:     "japan",       # Japanese Super Cup  (cup)
    786418:     "japan",       # Japanese National Regional League  (promotion to the JFL)
    788824:     "japan",       # Hokkaido Soccer League  (regional)
    788825:     "japan",       # Tohoku Senior League  (regional)
    788826:     "japan",       # Kanto Soccer League  (regional)
    788827:     "japan",       # Hokushinetsu Football League  (regional)
    788828:     "japan",       # Tokai Senior League  (regional)
    788829:     "japan",       # Kansai Soccer League  (regional)
    788830:     "japan",       # Chugoku Soccer League  (regional)
    788831:     "japan",       # Shikoku Senior League  (regional)
    788832:     "japan",       # Kyushu Soccer League  (regional)
    788833:     "japan",       # Kanto Soccer League Division Two  (regional)
    788834:     "japan",       # Kansai Soccer League Division Two  (regional)
    788837:     "japan",       # Tokai Senior League Division Two  (regional)
    788839:     "japan",       # Tohoku League Division 2 North  (regional)
    45002926:   "japan",       # Tohoku Senior League Division 2 South  (regional)
    790071:     "japan",       # Hokushinetsu Football League Division Two  (regional)
    45003127:   "japan",       # Japanese All-Star Soccer
    45026056:   "japan",       # Japanese East Shakaijin Tournament  (cup)
    45026057:   "japan",       # Japanese West Shakaijin Tournament  (cup)
    45037720:   "japan",       # Japanese National Club Team Soccer Championship  (cup)
    45037719:   "japan",       # Japan University Championship  (cup)
    45037739:   "japan",       # Japan High School Soccer Tournament  (cup)
    45037740:   "japan",       # Japan Inter High School Championship  (cup)
    45037742:   "japan",       # Japan Club Youth Soccer Tournament  (cup)
    19095789:   "japan",       # Japan-South America Championship  (cup, from 2008; its champions only of later years)
    # Israel: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2027-01-02
    7860000:    "israel",      # Israeli Premier League  (level 1)
    7860001:    "israel",      # Israeli National League  (level 2)
    7861961:    "israel",      # Israeli State League  (level 3 in 2003, until 2009)
    42016165:   "israel",      # Israeli A League  (level 3, generic)
    42016163:   "israel",      # Israeli A League North Division  (level 3)
    42016164:   "israel",      # Israeli A League South Division  (level 3)
    7860002:    "israel",      # Israeli State Cup  (cup)
    7860003:    "israel",      # Israeli League Cup  (cup)
    7864595:    "israel",      # Israeli Premier League Cup  (cup)
    7864596:    "israel",      # Israeli National League Cup  (cup)
    42000527:   "israel",      # Israeli Super Cup - Champ of Champions  (cup)
    42021438:   "israel",      # Israeli B League  (level 4, generic)
    42021439:   "israel",      # Israeli B League South A Division  (level 4)
    42021440:   "israel",      # Israeli B League South B Division  (level 4)
    42021441:   "israel",      # Israeli B League North A Division  (level 4)
    42021442:   "israel",      # Israeli B League North B Division  (level 4)
    42021443:   "israel",      # Israeli C League  (level 5, generic)
    42021444:   "israel",      # Israeli C League Upper Galilee Division  (level 5)
    42021445:   "israel",      # Israeli C League Emek Yizre'el Division  (level 5)
    42021446:   "israel",      # Israeli C League Central Division  (level 5)
    42021447:   "israel",      # Israeli C League Samaria Division  (level 5)
    42021448:   "israel",      # Israeli C League Sharon Division  (level 5)
    42021449:   "israel",      # Israeli C League Tel-Aviv Division  (level 5)
    42021450:   "israel",      # Israeli C League South Division  (level 5)
    42033224:   "israel",      # Israel's Decade Cup  (cup)
    42033226:   "israel",      # Israel's Twentieth Independence Cup  (cup)
    42033228:   "israel",      # Israel's 25th Independence Cup  (cup)
    42033240:   "israel",      # Israeli State League Cup  (cup)
    42057767:   "israel",      # Israeli C League Lower Galilee Division  (level 5)
    42057768:   "israel",      # Israeli C League Central-South Division  (level 5)
    42085309:   "israel",      # Israeli B League South A Cup  (cup)
    42085314:   "israel",      # Israeli B League South B Cup  (cup)
    42085319:   "israel",      # Israeli B League North A Cup  (cup)
    42085476:   "israel",      # Israeli Youth Premier League  (youth)
    42085478:   "israel",      # Israeli Youth Cup Honoring Avi Ran Z'L  (youth)
    42085479:   "israel",      # Israeli Youth National League  (youth)
    42085480:   "israel",      # Israeli Youth National League North Division  (youth)
    42085481:   "israel",      # Israeli Youth National League South Division  (youth)
    42085482:   "israel",      # Israeli Youth State League  (youth)
    42085483:   "israel",      # Israeli Youth State League North Division  (youth)
    42085484:   "israel",      # Israeli Youth State League South Division  (youth)
    42085485:   "israel",      # Israeli Youth Central Division  (youth)
    42085486:   "israel",      # Israeli Youth Emek Yizre'el Division  (youth)
    42085487:   "israel",      # Israeli Youth North Division  (youth)
    42085488:   "israel",      # Israeli Youth North1 Division  (youth)
    42085489:   "israel",      # Israeli Youth Shfela Division  (youth)
    42085490:   "israel",      # Israeli Youth Sharon Division  (youth)
    42085491:   "israel",      # Israeli Youth Regional League  (youth)
    42085854:   "israel",      # Israeli B League North B Cup  (cup)
    42085855:   "israel",      # Israeli C League Upper Galilee Cup  (cup)
    42085856:   "israel",      # Israeli C League Emek Yizre'el Cup  (cup)
    42085857:   "israel",      # Israeli C League Central Cup  (cup)
    42085858:   "israel",      # Israeli C League Samaria Cup  (cup)
    42085859:   "israel",      # Israeli C League Sharon Cup  (cup)
    42085860:   "israel",      # Israeli C League Tel-Aviv Cup  (cup)
    42085861:   "israel",      # Israeli C League Lower Galilee Cup  (cup)
    42085862:   "israel",      # Israeli C League South Cup  (cup)
    42090196:   "israel",      # Israeli Youth Super Cup - Champ of Champions  (youth)
    2000033447: "israel",      # Israeli Regions' Cup  (cup)
    2000045308: "israel",      # Israeli Youth Gulf Division  (youth)
    # Turkey (IDs confirmed in the editor)
    130286: "turkey",     # Süper Lig                        (level 1)
    463479: "turkey",     # PTT 1. League                    (level 2)
    463481: "turkey",     # Spor Toto 2. League (generic)    (level 3)
    463485: "turkey",     # Spor Toto 2. League Group 1      (level 3)
    463486: "turkey",     # Spor Toto 2. League Group 2      (level 3)
    130284: "turkey",     # Ziraat Turkish Cup
    155007: "turkey",     # TFF Super Cup
    # name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2026-12-30
    70043162: "turkey",   # TFF 3. League Group 1           (level 4)
    70043163: "turkey",   # TFF 3. League Group 2           (level 4)
    70043164: "turkey",   # TFF 3. League Group 3           (level 4)
    70043165: "turkey",   # TFF 3. League Group 4           (level 4)
    # Russia: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2026-12-31
    130486: "russia",       # Russian Premier League          (level 1)
    130487: "russia",       # Russian First Division          (level 2)
    2000272297: "russia",   # Second Division A (generic)     (level 3)
    2000272298: "russia",   # Second Division A Gold          (level 3)
    2000272300: "russia",   # Second Division A Silver        (level 3)
    2000272301: "russia",   # Second Division B (generic)     (level 4)
    2000272302: "russia",   # Second Division B - Group 1     (level 4)
    2000272303: "russia",   # Second Division B - Group 2     (level 4)
    2000272305: "russia",   # Second Division B - Group 3     (level 4)
    2000272306: "russia",   # Second Division B - Group 4     (level 4)
    # the third level before FM24's: no club there now, but the port and the histories use them
    8051008: "russia",      # Second Division (generic)
    130488: "russia",       # Second Division - West
    130489: "russia",       # Second Division - Central
    130490: "russia",       # Second Division - South
    130491: "russia",       # Second Division - East
    130492: "russia",       # Second Division - Volga
    130493: "russia",       # Second Division - Ural
    2000023601: "russia",   # Second Division - Group 1
    2000023602: "russia",   # Second Division - Group 2
    2000023603: "russia",   # Second Division - Group 3
    2000023604: "russia",   # Second Division - Group 4
    130694: "russia",       # Russian Cup
    8053978: "russia",      # Russian Super Cup
    8053977: "russia",      # Russian Premier League Cup (played in 2003)
    # Norway: name, nation and clubs checked in FM24's installed database (retro2003.check_ids), 2026-12-31
    1300397: "norway",      # Norwegian Premier Division  (level 1)
    1300398: "norway",      # Norwegian First Division  (level 2)
    145428: "norway",       # Norwegian Second Division (generic)  (level 3)
    1300603: "norway",      # Second Division Group 1  (level 3)
    1300604: "norway",      # Second Division Group 2  (level 3)
    1301420: "norway",      # Norwegian Third Division (generic)  (level 4)
    53057341: "norway",     # Third Division Group 1  (level 4)
    53057342: "norway",     # Third Division Group 2  (level 4)
    53057343: "norway",     # Third Division Group 3  (level 4)
    53057344: "norway",     # Third Division Group 4  (level 4)
    53057345: "norway",     # Third Division Group 5  (level 4)
    53057346: "norway",     # Third Division Group 6  (level 4)
    # groups FM24 has no club in now: the season of 2003 and the histories use them
    1300605: "norway",      # Second Division Group 3
    1300606: "norway",      # Second Division Group 4
    1300607: "norway",      # Second Division Group 5
    1300608: "norway",      # Second Division Group 6
    1300609: "norway",      # Second Division Group 7
    1300610: "norway",      # Second Division Group 8
    53057347: "norway",     # Third Division Group 7
    53057348: "norway",     # Third Division Group 8
    53057349: "norway",     # Third Division Group 9
    53057350: "norway",     # Third Division Group 10
    53057351: "norway",     # Third Division Group 11
    53057352: "norway",     # Third Division Group 12
    53083513: "norway",     # Third Division Group 13
    53083514: "norway",     # Third Division Group 14
    53083515: "norway",     # Third Division Group 15
    53083516: "norway",     # Third Division Group 16
    53083517: "norway",     # Third Division Group 17
    53083518: "norway",     # Third Division Group 18
    53083519: "norway",     # Third Division Group 19
    53083520: "norway",     # Third Division Group 20
    53083521: "norway",     # Third Division Group 21
    53083522: "norway",     # Third Division Group 22
    53083523: "norway",     # Third Division Group 23
    53083524: "norway",     # Third Division Group 24
    1301419: "norway",      # Norwegian Cup
    53051837: "norway",     # Norwegian Super Cup
    # Denmark (IDs confirmed in the editor)
    6: "denmark",           # SAS Ligaen                      (level 1)
    7: "denmark",           # 1. Division                     (level 2)
    8: "denmark",           # 2. Division                     (level 3)
    2000016262: "denmark",  # 3rd Division                    (level 4)
    1301406: "denmark",     # DBU Pokalen
    920953: "denmark",      # Danish Super Cup (defunct in database — included for historical records)
    # Greece (IDs confirmed in the editor)
    129650: "greece",     # Super League Greece              (level 1)
    129651: "greece",     # Football League (2nd div)        (level 2)
    690094: "greece",     # Gamma Ethniki (generic)          (level 3)
    694365: "greece",     # Gamma Ethniki - South            (level 3)
    129649: "greece",     # Greek Cup
    # FM24's own divisions, confirmed in the FM24 editor (user, 2026-12-30)
    36086001: "greece",   # Super League 2 North             (level 2)
    36086002: "greece",   # Super League 2 South             (level 2)
    36087243: "greece",   # National C Division Group 1      (level 3)
    36087244: "greece",   # National C Division Group 2      (level 3)
    36087245: "greece",   # National C Division Group 3      (level 3)
    36087246: "greece",   # National C Division Group 4      (level 3)
    130930: "greece",     # Greek Super Cup (extinct in FM24)
    # Brazil (IDs confirmed in the editor)
    102423: "brazil",     # Brasileirão Série A              (level 1)
    107191: "brazil",     # Brasileirão Série B              (level 2)
    107192: "brazil",     # Brasileirão Série C              (level 3)
    19127222: "brazil",   # Brasileirão Série D              (level 4)
    102427: "brazil",     # Copa do Brasil
    19106793: "brazil",   # Supercopa do Brasil
    102426: "brazil",     # Campeonato Paulista
    102424: "brazil",     # Campeonato Carioca
    309682: "brazil",     # Campeonato Mineiro
    302205: "brazil",     # Campeonato Gaúcho
    309678: "brazil",     # Campeonato Baiano
    309688: "brazil",     # Campeonato Catarinense
    309697: "brazil",     # Copa do Nordeste
    # Uruguay (IDs confirmed in the editor)
    80: "uruguay",          # D1 (variant)             (level 1)
    81: "uruguay",          # D1 (variant)             (level 1)
    215831: "uruguay",      # D1 (variant)             (level 1)
    5512770: "uruguay",     # D1 (variant)             (level 1)
    5512771: "uruguay",     # D2                       (level 2)
    78102476: "uruguay",    # Copa Uruguay
    # Chile (IDs confirmed in the editor)
    83: "chile",            # D1 (variant)             (level 1)
    217965: "chile",        # D1 (variant)             (level 1)
    82: "chile",            # D1 (variant)             (level 1)
    5250792: "chile",       # D1 (generic)             (level 1)
    5250793: "chile",       # D2                       (level 2)
    5251645: "chile",       # Copa Chile
    # Colombia (IDs confirmed in the editor)
    77: "colombia",         # D1 (variant)             (level 1)
    76: "colombia",         # D1 (variant)             (level 1)
    5260948: "colombia",    # D1 (generic)             (level 1)
    79: "colombia",         # D2 (variant)             (level 2)
    5260950: "colombia",    # D2 (generic)             (level 2)
    157425: "colombia",     # Copa Colombia
    # Paraguay (IDs confirmed in the editor)
    79010950: "paraguay",   # D1                       (level 1)
    79010962: "paraguay",   # D2                       (level 2)
    79032895: "paraguay",   # Copa Paraguay
    # Peru (IDs confirmed in the editor)
    5290551: "peru",        # D1 (generic)             (level 1)
    215854: "peru",         # D1 (variant)             (level 1)
    215853: "peru",         # D1 (variant)             (level 1)
    215852: "peru",         # D1 (variant)             (level 1)
    5290553: "peru",        # D2                       (level 2)
    77062856: "peru",       # Copa Perú
    # Bolivia (IDs confirmed in the editor)
    86000000: "bolivia",    # D1                       (level 1)
    86009019: "bolivia",    # D2                       (level 2)
    86019125: "bolivia",    # Copa Bolivia
    # Ecuador (IDs confirmed in the editor)
    80000566: "ecuador",    # D1                       (level 1)
    80000567: "ecuador",    # D2                       (level 2)
    2000015109: "ecuador",  # Copa Ecuador
    # Venezuela (IDs confirmed in the editor)
    86000001: "venezuela",  # D1                       (level 1)
    86000002: "venezuela",  # D2                       (level 2)
    19166135: "venezuela",  # Copa Venezuela
    # Argentina (IDs confirmed in the editor)
    102421: "argentina",  # Primera División (generic)        (level 1)
    74: "argentina",      # Primera División - Apertura       (level 1)
    75: "argentina",      # Primera División - Clausura       (level 1)
    102422: "argentina",  # Segunda División                  (level 2)
    2000298336: "argentina",  # Second Division Group A       (level 2; read from FM24's data, confirmed in the editor 2026-12-28)
    2000298338: "argentina",  # Second Division Group B       (level 2; idem)
    108508: "argentina",  # Liga Metropolitana B              (level 3)
    108573: "argentina",  # Third Division (generic)          (level 3)
    108509: "argentina",  # Liga Interior A                   (level 3/4 regional)
    14037261: "argentina",# Liga Interior B                   (level 4 regional)
    14043892: "argentina",# Copa Argentina
    223470: "argentina",  # Copa de la Superliga
    216347: "argentina",  # Pre-Libertadores Argentina
    14063636: "argentina",# Supercopa Argentina
    # ── UNCONFIRMED IDs — commented out until validated in the editor ──────
    # Netherlands level 5+ discarded by default (semi-professional)
    # Switzerland:      50
}

# Nation IDs confirmed in the FM 2021 editor.
# NEVER guess — always confirm in the editor before adding.
NNAT_NATION = {
    764: "denmark",      # confirmed in the editor
    772: "greece",       # confirmed in the editor
    776: "italy",        # confirmed in the editor
    # confirmed in this session:
    119: "kazakhstan",
    752: "albania",
    753: "andorra",
    754: "armenia",
    755: "austria",
    756: "azerbaijan",
    757: "belgium",
    758: "belarus",
    759: "bosnia",
    760: "bulgaria",
    761: "croatia",
    762: "cyprus",
    763: "czech_republic",
    765: "england",
    766: "estonia",
    767: "faroe_islands",
    768: "finland",
    769: "france",           # confirmed in the editor
    770: "georgia",
    771: "germany",
    773: "hungary",
    774: "iceland",
    775: "israel",
    777: "latvia",
    778: "liechtenstein",
    779: "lithuania",
    780: "luxembourg",
    781: "macedonia",        # confirmed in the editor (was "ireland" — incorrect)
    782: "malta",
    783: "moldova",
    784: "netherlands",      # confirmed in the editor
    785: "northern_ireland", # confirmed in the editor (was "norway" — incorrect; Norway = 786)
    786: "norway",           # confirmed in the editor
    787: "poland",
    788: "portugal",         # confirmed in the editor
    789: "ireland",          # confirmed in the editor (was "scotland" — incorrect; Scotland = 793)
    790: "romania",
    791: "russia",
    792: "san_marino",
    793: "scotland",         # confirmed in the editor
    794: "slovakia",
    795: "slovenia",
    796: "spain",
    797: "sweden",
    798: "switzerland",
    799: "turkey",           # confirmed in the editor
    800: "ukraine",
    801: "wales",
    802: "serbia",
    62002127: "montenegro",
    214394: "gibraltar",
    215446: "crimea",
    217945: "kosovo",
    # Africa (IDs confirmed in the editor)
    5: "algeria",
    6: "angola",
    9: "burkina_faso",
    11: "cameroon",
    16: "egypt",
    21: "ghana",
    24: "ivory_coast",
    31: "mali",
    34: "morocco",
    38: "nigeria",
    41: "senegal",
    45: "south_africa",
    49: "congo",
    51: "tunisia",
    53: "dr_congo",
    54: "zambia",
    # Asia (IDs confirmed in the editor)
    106: "afghanistan",
    107: "bahrain",
    108: "bangladesh",
    109: "brunei",
    110: "china",
    111: "hong_kong",
    112: "india",
    113: "indonesia",
    114: "iran",
    115: "iraq",
    116: "japan",
    117: "jordan",
    118: "cambodia",
    120: "kuwait",
    121: "kyrgyzstan",
    123: "lebanon",
    124: "macau",
    125: "malaysia",
    126: "maldives",
    127: "myanmar",
    128: "nepal",
    129: "north_korea",
    130: "oman",
    131: "pakistan",
    132: "qatar",
    133: "saudi_arabia",
    134: "singapore",
    135: "south_korea",
    136: "sri_lanka",
    137: "syria",
    138: "chinese_taipei",
    139: "tajikistan",
    140: "thailand",
    141: "philippines",
    142: "turkmenistan",
    143: "uae",
    144: "uzbekistan",
    145: "vietnam",
    146: "yemen",
    1435: "australia",
    1662: "palestine",
    5626837: "timor_leste",
    129505: "mongolia",
    129508: "guam",
    131012: "bhutan",
    23008660: "northern_mariana_islands",
    156: "peru",            # confirmed in the editor
    1649: "argentina",      # confirmed in the editor
    1650: "bolivia",        # confirmed in the editor
    1651: "brazil",         # confirmed in the editor
    1652: "chile",          # confirmed in the editor
    1653: "colombia",       # confirmed in the editor
    1654: "ecuador",        # confirmed in the editor
    1655: "paraguay",       # confirmed in the editor (was "uruguay" — incorrect)
    1657: "uruguay",        # confirmed in the editor
    1658: "venezuela",      # confirmed in the editor
    364: "canada",          # confirmed in the editor
    366: "costa_rica",      # confirmed in the editor
    375: "haiti",           # confirmed in the editor
    376: "honduras",        # confirmed in the editor
    377: "jamaica",         # confirmed in the editor
    379: "mexico",          # confirmed in the editor
    382: "panama",          # confirmed in the editor
    389: "trinidad_tobago", # confirmed in the editor
    390: "usa",             # confirmed in the editor
}

# ── Regions ───────────────────────────────────────────────────────
# To add a new region: list nation names exactly as they appear in COMP_NATION / NNAT_NATION.
REGIONS = {
    "south_america": [
        "chile", "uruguay", "paraguay",
        "peru", "bolivia", "ecuador", "venezuela",
    ],
    "north_america": [
        "usa", "canada", "costa_rica",
        "honduras", "panama", "jamaica", "haiti", "trinidad_tobago",
    ],
    "africa": [
        "ivory_coast", "algeria", "ghana", "cameroon", "tunisia",
        "egypt", "nigeria", "morocco", "zambia",
        "senegal", "burkina_faso", "mali", "dr_congo", "congo", "angola",
    ],
    "asia": [
        "iran", "saudi_arabia",
        "syria", "uzbekistan", "uae", "kuwait",
        "iraq", "jordan", "oman", "north_korea",
        "bahrain", "lebanon", "turkmenistan", "kyrgyzstan",
        "philippines", "vietnam", "palestine", "yemen",
        "myanmar", "guam", "tajikistan",
        "maldives", "qatar", "afghanistan", "bangladesh",
        "chinese_taipei", "pakistan", "sri_lanka", "nepal", "mongolia",
        "cambodia", "timor_leste", "brunei", "macau", "bhutan",
        "northern_mariana_islands",
    ],
    # the countries of CM0304_COUNTRIES are in no region: each gets a file of its own
    "europe_other": [
        "wales",
        "iceland", "faroe_islands",
        "luxembourg", "liechtenstein",
        "belarus", "moldova",
        "romania", "bulgaria",
        "slovenia", "bosnia", "montenegro",
        "macedonia", "albania", "kosovo", "cyprus", "malta", "gibraltar",
        "georgia", "armenia", "azerbaijan", "kazakhstan",
        "estonia", "latvia", "lithuania",
        "andorra", "san_marino", "crimea",
    ],
}

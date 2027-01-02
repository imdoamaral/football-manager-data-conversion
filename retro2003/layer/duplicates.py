"""
duplicates.py
The same person twice in the file: the records move to the one that stays.
"""
import collections
import json
import re

from fmretro import db_profile as DB
from retro2003.layer.persons import ORPHAN_ABSENT, added_players, norm
from retro2003.layer.records import ADDR_ID, DELE_ID, MULT, PTYP_ID, UID_RE, prop_id


def merge_orphan_duplicates(country, out, stats):
    """Base persons absent from FM23 / FM24 (ORPHAN_ABSENT: FM19-era ids, no FM19 save name - Aldair
    2000066648, Cafu 2000066637) whose port re-creation (FM22 layer) has the same name and birth date: the
    base records apply to nobody in game, the re-creation is the player (editor: Aldair 2002043867, no history,
    no weight - user 2026-12-12). The base person's records of every property the re-creation lacks move to
    the re-creation (uid rewritten; row deletes dropped - they named FM19 rows); the rest is dropped."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    info, props, dele = collections.defaultdict(dict), collections.defaultdict(set), set()
    for r in out:
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        props[u].add(prop)
        if prop == "1145392197":
            dele.add(u)
        elif prop in ("1348890209", "1349742177", "1348693601"):
            v = re.search(r'<string id="new_value" value="([^"]*)"', r)
            if v:
                info[u][prop] = norm(v.group(1))
        elif prop == str(int.from_bytes(b"Pdob", "big")):
            v = re.search(r'<date id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', r)
            if v:
                info[u]["dob"] = v.groups()
    # absent orphans get their FM19-save names only later (absent_person_fill): read them here, or they never
    # match (Fernando Couto 1108 created next to the port's re-creation - user's game 2026-12-14)
    f19 = json.load(open(DB.src("fm19_save_persons.json"), encoding="utf-8"))
    for u in info:
        sp = f19.get(str(u // MULT)) if u % MULT == 0 and u // MULT in ORPHAN_ABSENT else None
        if sp and not str(sp.get("Pdob") or "1900").startswith("1900"):
            for prop, k in (("1348890209", "Pfna"), ("1349742177", "Psna"), ("1348693601", "Pcna")):
                if sp.get(k) and prop not in info[u]:
                    info[u][prop] = norm(sp[k])
    # 1st: first name, surname, birth date; 2nd: first name, common name, birth year (Cafu: base "Moraes"
    # 19/6, re-creation "Morais" 7/6)
    sigs = (lambda u: (info[u].get("1348890209"), info[u].get("1349742177"), info[u].get("dob")),
            lambda u: (info[u].get("1348890209"), info[u].get("1348693601"), info[u]["dob"][2])
            if info[u].get("1348693601") else None,
            # 3rd (user's list 2026-12-12): surname + birth year, one candidate only (Thuram 2000066836
            # "Lilian" / port's "Lillian"; Redondo 2000066583 6/7 / port's 6/6)
            lambda u: (norm(info[u]["1349742177"]), info[u]["dob"][2]) if info[u].get("1349742177") else None,
            # 4th: shown name (common name, else first + surname) + birth date (Fernando Couto: FM19 "Fernando"
            # "Couto" / port "Fernando Manuel" "Silva Couto", common name "Fernando Couto")
            lambda u: (info[u].get("1348693601") or f'{info[u].get("1348890209", "")} {info[u].get("1349742177", "")}'.strip(),
                       info[u]["dob"]) if (info[u].get("1348693601") or info[u].get("1349742177")) else None)
    # players added from CM 03/04 or FM13: already checked one by one (Andrea Natali is not Cesare Natali)
    cm_players = added_players(country)
    move = {}
    for sig in sigs:
        created = collections.defaultdict(list)
        for u in info:          # targets: port creations, or base persons present in FM24 (Pirlo 703963 for
            # the absent 1915386318 - the editor CREATES a person whose id it lacks: Buffon 11133, user 2026-12-12)
            if (u % MULT or u // MULT not in ORPHAN_ABSENT) and u not in dele and info[u].get("dob") and sig(u):
                created[sig(u)].append(u)
        for u in info:
            if (u % MULT == 0 and u // MULT in ORPHAN_ABSENT and info[u].get("dob") and u not in dele
                    and u not in move and u // MULT not in cm_players and sig(u)):
                c = [x for x in created.get(sig(u), []) if x != u]
                if len(c) == 1 and c[0] not in move.values():
                    move[u] = c[0]
    out = move_records(out, move, props, stats, "orphan duplicates")
    stats["orphan duplicates: persons merged into the re-creation"] = len(move)
    return out


# dropped copies whose personality is all 0: not moved to the kept person (Pere Marti, user 2026-12-23)
EMPTY_PERSONALITY = {912091656549211339}
PERSONALITY_IDS = {str(int.from_bytes(p, "big"))
                   for p in (b"Pada", b"Pamb", b"Pcvy", b"Ploy", b"Ppre", b"Ppro", b"Pspo", b"Ptem")}


def move_records(out, move, props, stats, label):
    """Records of each person u of move go to move[u]: properties the target lacks are moved (uid rewritten;
    row deletes and the creation record dropped), the rest dropped.
    Moved records go after the target's last record (its ADDR comes late in the file: records before it
    name a person that does not exist yet and FM24 skips them silently - user 2026-12-12, Aldair / Cafu).
    The type of a coach does not go to a player: FM24's coach Frantzeskos made the player of 2003 staff (Greece, 2026-12-30)."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    kept, moved = [], collections.defaultdict(list)
    for r in out:
        m = key.search(r[:400])
        if not m or int(m.group(1)) not in move:
            kept.append(r)
            continue
        u, prop = int(m.group(1)), m.group(2)
        if (prop in props[move[u]] or 'lsop" value="2"' in r or prop == "1094992978"
                or u in EMPTY_PERSONALITY and prop in PERSONALITY_IDS):
            stats[f"{label}: record dropped (the kept person has it)"] += 1
            continue
        if prop == PTYP_ID and 'id="new_value" value="1"' in r and prop_id("PCAB") in props[move[u]]:
            stats[f"{label}: type of a coach not given to a player"] += 1
            continue
        moved[move[u]].append(r.replace(f'<large id="db_unique_id" value="{u}"/>',
                                        f'<large id="db_unique_id" value="{move[u]}"/>', 1))
        stats[f"{label}: record moved to the kept person"] += 1
    last = {}
    for i, r in enumerate(kept):
        for t in re.findall(r'<large id="db_unique_id" value="(\d+)"', r):
            if int(t) in moved:
                last[int(t)] = i
    new = []
    for i, r in enumerate(kept):
        new.append(r)
        for t in [t for t, j in last.items() if j == i]:
            new.extend(moved[t])
    return new


# the same person twice at the same club, same birth date, that the name rules of merge_orphan_duplicates /
# merge_port_duplicates miss (Spain 2026-12-22): file key dropped → file key kept
SAME_PERSON = {
    2000066997: 3791969521755275232,      # Figo: absent orphan "Madeira Caeiro Figo", no name in the FM19 save
    1915386507: 11958,                    # Canizares: absent orphan, no name in the FM19 save
    1121: 3446904045239057814,            # Angel Cuellar: absent orphan "Cuellar" / re-creation "Cuellar Llanos"
    11993: 88559251146570895,             # Alberto Lopez: "Lopez" / "Lopez Fernandez", same CA / PA
    2110168175268503564: 3390287558707944648,   # Miguel de las Cuevas, created twice by the port (user 2026-12-22)
    3377796011315068225: 1423738882665121517,   # Jonatas Domingo(s), Flamengo: kept = the FM19 original (user 2026-12-23)
    912091656549211339: 7453257,          # Pere Marti Castello, Villarreal: kept = the one with a career history (user 2026-12-23)
    4238740390689799963: 1564610717597466168,   # Danilo Laranjeira / Larangeira, Paulista: one id in FM13 (these six: user 2026-12-24)
    2656817873018324810: 1029859311828500001,   # Lopes, Palmeiras copy → the Fluminense one (29 games there in 2003); one id in FM13
    4291441477657722578: 1608809577500540099,   # Flavio Kretzer, Sao Paulo copy → the Avai one (Sao Paulo from 2004); one id in FM13
    1724668656859004325: 3921061820381167220,   # Gabriel Limeira, Santo Andre copy → the Sao Caetano one (Santo Andre from 2004)
    1246697878384328076: 3936377446212091673,   # Antonio Barbosa → Antonio Barbosa Lima 'Juninho', Orizaba
    3590020846605467047: 3389299887943875727,   # Geraldo, Joinville copy → the America (RN) one; same birth date, CA and PA
    7985169: 3271151483813797090,         # Alessandro Servi: Perugia copy → the Pizzighettone one (2003/04 club; user 2026-12-23)
    1915386557: 106993,                   # Vladyslav Vashchuk "Vaschuk", Spartak Moscow (these four: one person each in FM13,
    1490530224112573532: 9350,            # FM 2008, CM 03/04 and on the web; user 2026-12-25). David Castedo "Castedo Escudero"
    3509308296552300171: 837276,          # Mohamed Sarr, Milan
    2178743169219984711: 1133734006501981550,   # Alan Possado, Caxias copy → Possato, Bahia
    # one person at one club with two birth years, found by silent_check (2026-12-26); kept = the year nearer to the real one,
    # which is also FM13's
    1915386395: 43947760935148658,        # David O'Leary, Aston Villa / Leeds
    1915386201: 2458294958444420474,      # Graeme Souness, Blackburn
    2020364: 1221647455773949380,         # Harry Redknapp, Portsmouth
    2020144: 36674938195984375,           # Joe Royle, Ipswich
    107966: 4222219373870628260,          # Marijo Osibov
    3330074745653329074: 168290079136709877,   # Miguel Ángel González, Ferro (2026-12-28)
    2005739: 1197632678798990637,         # Neil Tolson: the FM24 id has no name; same birth date
    950834: 2446893233319755853,          # Jose Pekerman, Leganes
    705176: 2753661804925844969,          # Aldo Spinelli, Livorno (birth date below)
    1232563810941435147: 146693025152016398,   # Bruno Saitor → Saltor, Espanyol; one id in FM13
    2806098206028897498: 486046,          # Dmitry Torbinsky → Torbinskiy, Spartak Moscow: the id of three later versions
    3289447181208304914: 1737415767606215680,  # Manuel Carou → Añon Carou: the one with a career; one person in CM 03/04
    2064844497705663606: 203066072850136215,   # Arnau Riera: Barcelona copy → Barcelona B, where FM13's career has him in 2003
    450315885489733564: 2000066672,       # Mario Jardel, Bolton: his names split in another way; kept = the one with a career
    # Spain's day-one save (user, 2026-12-27); kept = the one at the club CM 03/04 has him at
    6704094: 3293285670788177499,         # Angel Amarilla, Valencia: the FM24-less id has a first name only, no surname nor nation
    3305226109367786669: 2975032008653578422,   # Alex Monserrat, Calahorra copy → Villajoyosa
    3836849275706711209: 4135899816938348896,   # Jorge Fernandez, Calahorra copy → Corralejo; the career moves to the kept one
    # Germany, before its first import (2026-12-28): each one id in FM13 / CM 03/04; kept = the birth year of these, else the one with a career.
    # Lala, Heynckes and Bordon had a second copy too: base persons absent from the FM23 base, dropped as orphans (fm23_history)
    2000066469: 4166784222391222290,      # Samuel Kuffour, Bayern: absent orphan, its career moves
    1300053028739914836: 4089340266917707833,   # Franz Beckenbauer, Bayern
    1915386697: 3329880097820155096,      # Berti Vogts
    1157424968795332247: 8701229,         # Jan-Ingwer Callsen-Bracker, Leverkusen
    624831375986032180: 1031385017442680726,    # Tom Geißler → Geissler: 4 attributes against 40
    699768079875997272: 3601056,          # Dieter Hecker → Hecking, manager of Lübeck: same birth date
    # France, before its first import (2026-12-29): each one id in FM13. Sychev, Filipe Teixeira, Othon and Cuperly had a second copy too:
    # base persons absent from the FM23 base, dropped as orphans (fm23_history)
    2701563039963201341: 2236733744722787614,   # Julien Gibert, Martigues: 1978 in the file, 1976 in FM13, FM 2008 and CM 03/04
    798230815106834055: 8428641,          # Karim El-Mourabet, Nantes
    3632869617898782832: 3315676288700284361,   # Tagro Baleguhe → Baléguhé, Rouen: the spelling of FM13
    3218659600323214717: 792410150875217932,    # Ali Doumbouya: Sannois copy → Pontivy, his first club of 2003/04 in FM13
    1967700575302098274: 916481,          # Thibault Marchal: Clermont copy (from 2005) → Bordeaux, as in FM13 and CM 03/04
    # Portugal, before its first import (2026-12-29): each pair one birth date and one club; the first four one id in FM13 too. Kept = the one with
    # the attributes, but the base id where FM24 has the person (Marcos, Pontes)
    236229695325553064: 2393474465904631464,    # Bruno Pereirinha, Sporting
    38128709618071004: 2864917310703190015,     # Fábio Coentrão, Rio Ave
    236235828538853180: 96704661005058061,      # Nuno Coelho, Sporting da Covilhã; the career moves
    473069741753670753: 4100910,                # Vítor Pontes, coach of Leiria (birth year 1958 / 1959)
    140304467457646005: 3300732,                # Sebastião Marcos de Oliveira, Marítimo; the attributes move
    1123983709185556351: 522129293457014238,    # Artur Filipe Simões, Fátima
    523307505978866701: 2332721513552584103,    # Osmar Genovês Neto, Feirense
    4021084947210730523: 4170686268899114538,   # Zuela, Académica: 34 attributes against 42; the career moves
    # twice in the day-one save of Portugal (2026-12-29): one common name and birth date, the full name written in two ways. Kept: the one at
    # the club of CM 03/04 (Filipe Gonçalves, whom it lacks: of FM13, Braga); the career moves
    97876852069416253: 2589186749585063027,     # Hélder Sousa: Gondomar / Braga
    2804048553145966011: 1100210846072208600,   # Rómulo: União da Madeira / Nacional
    2209105615970016655: 828471263228116788,    # Hugo Santos: Estoril / Olivais e Moscavide
    2608182372114677691: 1235255698960728076,   # Filipe Gonçalves: Espinho / Braga
    3600959127667654395: 1570236231488683360,   # Paulo Gomes: Vizela / Lousada
    4060197706841881787: 2781125389269245334,   # Hamilton Júnior, Marítimo: 2 April and 4 February 1977 (birth date in overlay.py); the career moves
    # Sweden, before its first import (2026-12-29): one id each in CM 03/04 and FM 2008. The base id is in neither FM23's base nor FM24's and has no
    # name, so no rule by name sees the pair; its career rows only delete later seasons. Kept: the port's re-creation, with the name
    107: 294766420730101138,                    # Alexander Östlund, Hammarby
    120118: 482651483080539628,                 # Max von Schlebrügge, Hammarby
    15943: 3124039937575665107,                 # Mats Rubarth, AIK
    4302031: 1839035535643164463,               # Conny Johansson, Halmstad
    4300640: 3209855492978687790,               # Marcus Lindberg, Helsingborg
    6410832: 1518251935905783380,               # Markus Rosenberg, Malmö FF
    4300394: 3034649281458249203,               # Jon Jönsson, Malmö FF
    10510: 186853249999224252,                  # Magnus Samuelsson, Elfsborg
    1100279: 936152394055859912,                # Stefan Bärlin, Västerås SK
    7873: 2858774472382791086,                  # Magnus Johansson, Göteborg
    10503: 2924517541077630395,                 # Mikael Blomberg, Norrköping
    8100198: 1542299221574860754,               # Imad Chhadeh, Åtvidaberg
    1102510: 314562350199127754,                # Erland Hellström, Assyriska
    121155: 3395112842795850896,                # Chay Hews, Sylvia
    614260: 3087458124862635570,                # Viktor Rönneklev: Norrköping (from 2004) → Husqvarna, as in CM 03/04 and FM 2008
    797543323988705247: 614787,                 # Robert Karlsson, today Vilahamn: Boden → Göteborg, as in CM 03/04; kept = the base id FM24 has
    # Denmark, before its first import (2026-12-29; retro2003/pairs.py): one id each in FM13 and FM 2008. Kept: the birth year of these / the one with a career
    1100499: 4158126045063856209,               # Sören Åkeby, coach of AGF: born 1950 / 1952
    4289948061779008796: 459747668031487592,    # Peter Nymand / Nymann, B 93
    8226520926916344114: 92922551456931028,     # Morten Olsen, coach of the national team (601383): born 1947 / 1949, his real year
    1952079341161857103: 1100218,               # Tom Prahl, manager of Malmö FF: the base id has FM24's name and lists, CM 03/04's and FM13's id
    # Greece, before its first import (user, 2026-12-30): FM24's coach under the base id and the player the port created again; CM 03/04 has the
    # player under that same id, with the copy's birth date, club, CA and PA. Kept: the player
    114695: 2657651865472892084,                # Kostas Frantzeskos, Aris
    675282: 3010814927386755469,                # Anastasios "Soulis" Papadopoulos, Proodeftiki: no player in the port
    690217: 3583791615104565369,                # Miodrag Medan, Ilysiakos
    2008286: 3608590661782388853,               # Giorgos Georgiadis, Ilysiakos
    688108: 3700453823109299403,                # Andreas Drenova, Chalkidona: Endrit from FM 2008 on, the same id and birth date
    1979564344335828606: 2988890416334142779,   # Paraskevas Antzas: Panathinaikos → Olympiakos, as in CM 03/04 and in the dropped one's own career
    # Greece, found by the table of pairs (2026-12-30): one birth date and one id in the other games for the two copies
    675773: 796936625498407090,                 # Panagiotis Bartzokas, Panathinaikos: FM24's coach and the player, as the ones above
    520841408771950207: 3695546144368786548,    # Michalis Kapsis: Panathinaikos → AEK, as in CM 03/04 and in the dropped one's own career; it moves
    2471435861773417624: 2928537596106948829,   # Michalis Tzorbatzakis: Kallithea (from 2004) → Irodotos, his club of 2003 in FM13
    # Scotland (2026-12-30): one club and one id in the other games for the two copies
    3255906046340398282: 2468377827963477498,   # John Sutton, Raith: kept = the birth date of CM 03/04 and FM 2008 (26/12/1983, not 26/1)
    # Gavin Rae, Dundee: the copy with more records has the id of a deleted base person as its high half and would not be in the game (Rodolfo)
    176327324452160442: 2516064398879399445,
    2679863095570629529: 940373401928369050,    # Andrew Bagshaw, Aberdeen, twice (9 and 4/7/1988): kept = the birth date of FM13 and FM 2008, and more records
    1222850939970026607: 408167696290184358,    # "David Clark", Ayr = David Craig: same birth date, city and club; no game has a David Clark there
    # Turkey, before its first import (2026-12-30): Sweden's case. A base id without a name and the player the port created again: one club, one birth
    # date, and the base id is that player's in CM 03/04 (28 of the 30 in FM 2008 too). Kept: the port's re-creation, with the name
    8475396: 1918144555361402535,                 # Olcan Adın, Fenerbahçe
    470871: 2125309403865717973,                  # Tolga Zengin, Trabzonspor
    14629: 3269308745190636694,                   # Ali Lukunku, Galatasaray
    457031: 1493594322502991387,                  # Erman Özgür, Akçaabat Sebatspor
    8476240: 1749155145879821969,                 # Gürhan Gürsoy, Adanaspor
    142898: 3908988263671840263,                  # Lubomir Meszaros, Adanaspor
    8480814: 1147646311809851028,                 # Arif Çoban, Ankaragücü
    471046: 4138901788626828832,                  # Oğuzhan Bahadır, Ankaragücü
    8476606: 3647916932827758576,                 # Abdullah Çetin, Diyarbakırspor
    450665: 974349775897148908,                   # Cumhur Bozacı, Diyarbakırspor
    106669: 1384632861924310429,                  # Ramazan Tunç, Diyarbakırspor
    106671: 1839855255921409438,                  # Ali Akdeniz, Denizlispor
    464975: 477096247823867088,                   # Soner Şahin, Denizlispor
    451607: 3010751615273844205,                  # Bekir Gür, Elazığspor
    470778: 2291105311975849501,                  # Jean-Emmanuel Effa Owona, Elazığspor
    470833: 2691982720272481822,                  # Onur Okan, Gaziantepspor
    8480808: 1612714591915515539,                 # Selahattin Özkan, Gençlerbirliği: "Selcuk" in the port; no other game has a Selcuk Özkan born that day
    116355: 2922393267430923396,                  # Aleksandar Aleksandrov, İstanbulspor
    105594: 3897843845740936666,                  # Alioum Boukar, Konyaspor
    457928: 422852958361009692,                   # Sedat Yeşilkaya, Konyaspor
    450470: 3879942623912697029,                  # Serkan Özsoy, Malatyaspor
    470853: 1494366132421049887,                  # Sancak Kaplan, Malatyaspor
    450099: 2643290718900747479,                  # Göksel Gencer, Samsunspor
    8476310: 1894437461255569391,                 # Emre Aygün, Trabzonspor
    457068: 2144977704086576330,                  # Osman Kurtuldu, Trabzonspor
    470872: 2321538930542288086,                  # Hakan Arıkan, Kocaelispor
    456624: 2849850586903658010,                  # Koray Avcı, Rizespor
    142893: 2489240665965510150,                  # Pavol Sedlák, Rizespor
    451788: 4098278965739044334,                  # Sinan Yeşil, Antalyaspor
    453987: 2819776040486092271,                  # Candan Genç, Kayserispor
    2000067151: 2017723410860523499,              # Alpay Özalan, Incheon United: born 1974 / 1973, his year in CM 03/04 and FM 2008
    2000066536: 1769720394187849642,              # Riadh Bouazizi, Gaziantepspor: the same
    # Russia, before its first import (2026-12-31): one club and one id in the other games for the two copies. Kept: the one with more records
    3867159091758136809: 21836676591828388,       # Alexei Stepanov, Amkar
    1599992331764399595: 3620332423764819367,     # Sergei Volkov, Amkar
    1421080555606932991: 2958182972212428351,     # Ruslan Majidov = Medjidov, Kristall Smolensk: his club in CM 03/04
    # Norway, before its first import (2026-12-31): a base id without a name and the port's re-creation, one id each in the other games, as Sweden's
    9809: 680284398909037661,                   # Anders Rotevatn
    14342: 814555448928017514,                  # Arne Vidar Moen
    15322: 573183092963196367,                  # Ivar Rønningen
    117173: 3252663921642216586,                # Jørgen Tengesdal
    117251: 458801117368991459,                 # Harald Aabrekk
    751822: 943244896890043941,                 # Daniel Braaten
    754098: 488150230923386109,                 # Lars Martin Engedal
    756528: 2395544816236936743,                # Lars Ivar Moldskred
    800439: 2699297702412598824,                # Christian Berg
    1200922: 1454348586389389004,               # Paulo Dos Santos
    3401089: 3396666774850420407,               # Jukka Hakala
    4300466: 377317002124246829,                # Jakob Augustsson
    7350000: 3556773646587707322,               # Miika Koppinen
    1100225: 1336572276666318928,               # Reine Almqvist, coach of Bryne: born on 12 April 1948 / 14 December 1949
    556889155186621694: 213662569004843109,     # Jo Nymo Maitland = Matland, Tromsø: one id in the other games; kept = the right spelling
    939300089601096966: 2773454302802657383,    # Hans Norbye = Nordbye, Tromsø: the same; kept = the one with the attributes
    # Belgium, before its first import (2026-12-31): three base ids without a name and the port's re-creation, as Norway's; then one id in the
    # other games for the two copies
    528868: 20182203563146468,                  # Sambégou Bangoura, Standard
    6667: 1562987537873812904,                  # Didier Dheedene, Austria Wien
    3201358: 1305233347711385347,               # Jan Huygens, Roeselare
    572057510797278742: 3201512,                # Peter Ballette = Balette, coach of Heusden-Zolder
    2366516588275211770: 3219145326764653978,   # Daan Van Gyseghem = Van Gijsegem, Mouscron: kept = the birth date of the other games
    # Poland, before its first import (2026-12-31): base ids without a name and the port's re-creation, as Norway's
    710420: 898877442340732440,                 # Tomasz Dawidowski, Amica
    713407: 1395762848765099622,                # Dickson Choto, Legia
    713281: 3385023676854738163,                # Andrzej Niedzielan, Groclin
    711486: 2949407142845922845,                # Maciej Michniewicz, Polonia Warszawa
    711386: 129161909249556069,                 # Maciej Nuckowski, Polonia Warszawa
    6001651: 8035911582662475,                  # Dawid Banaczek, Widzew
    96025413: 3136323200444841890,              # Adam Piekutowski, Wisła Kraków
    2000040529: 4146739210588831652,            # Artur Januszewski, Wisła Płock
    711488: 1839790689678048798,                # Andrzej Szczypkowski, Zagłębie Lubin
    710136: 1004690305344388631,                # Olgierd Moskalewicz, Pogoń Szczecin
    714602: 578296002420981352,                 # Adrian Sikora, Górnik Zabrze
    710883: 4143286765552451099,                # Tomasz Prasnal, Górnik Łęczna
    711538: 3934407894469230111,                # Mariusz Mowlik, Lech
    713855: 3384056952732827168,                # Wojciech Szala, Legia
    710501: 2363126626425028673,                # Dariusz Kubicki, coach of Legia
    710962: 1127773897565191708,                # Edward Cecot, Ruch
    # Mexico, before its first import (2027-01-01): two base ids without a surname or nation and the port's re-creation, as Norway's; then one
    # birth date, birth city and id in the other games for the two copies
    5660838: 4009185486914092624,               # Johnny García, Guadalajara
    5660497: 2229061498611080752,               # Mariñho Ledesma, Pachuca
    3653280814404517601: 721869779717753024,    # Jesús Medina: Celaya → Querétaro, his club in CM 03/04
    # Ukraine, before its first import (2027-01-01): one id in the other games for the two copies
    1574582347550211868: 5311166,               # Kostyantyn = Kostiantyn Sakharov, Illichivets: kept = the one with the contract
    5311103: 1608747631273885386,               # Gennadiy Kozar, Nyva Vinnytsia: the base id has no name or creation left
    # Serbia, before its first import (2027-01-01): the base person FM24 no longer has and the port's re-creation, both at Crvena zvezda
    5750160: 1915386443,                        # Nikola Žigić: kept = the one with the creation, the career and the real dates
    # Finland, before its first import (2027-01-01): base person FM24 lacks (Inter, his club of 2006) and the port's re-creation
    519867: 1200282132456718191,                # Jermu Gustafsson: kept = the one at VG-62, his club of 2003 (CM 03/04, FM 2008)
    # Israel (2027-01-02): each one id in CM 03/04, FM 2008 and FM13; kept = the club of 2003/04 there
    2008547698563923719: 3538404157362060957,   # Moshe Glam, Acre copy → the Maccabi Nazareth one (FM 2008 and FM13; the birth date of CM 03/04)
    280870500718517324: 335379975078461067,     # Dundee Okongo, Maccabi Nazareth copy → Dandi, Hapoel Ra'anana (CM 03/04; he left in the season)
    2843665730918203055: 128350,                # Ehud Cahila: the copy, with another birth date, at Beitar Tel-Aviv's later id → CM 03/04's
    7861345: 1042688396408176438,               # Gal Fibach, Kfar Saba in the base → the one at Maccabi Kfar Kana; the 19 seasons move
    4264787876986387644: 7861518,               # Lior Refaelov, Maccabi Haifa: the copy is born in 1988, the real year is 1986
}


def merge_port_duplicates(out, stats):
    """Persons the port itself has twice (both alive in the port's FM23 game - merged Italy save 2026-12-15:
    Baiocco 705928 + 2946580882479807739, Masiello, Iori... 9 pairs): same first name, surname and birth date,
    neither deleted. User 2026-12-15: MERGE - the person with more records is kept, the other's records of
    properties the kept one lacks move to it, the rest is dropped (a created copy is then never created; a base
    copy is the Empty Database's delete, or FM24's own person when absent from that list - reported)."""
    key = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*'
                     r'<unsigned id="property" value="(\d+)"')
    info, props, dele, count = collections.defaultdict(dict), collections.defaultdict(set), set(), collections.Counter()
    for r in out:
        m = key.search(r[:400])
        if not m:
            continue
        u, prop = int(m.group(1)), m.group(2)
        props[u].add(prop)
        count[u] += 1
        if prop == DELE_ID:
            dele.add(u)
        elif prop in ("1348890209", "1349742177"):
            v = re.search(r'<string id="new_value" value="([^"]*)"', r)
            if v and v.group(1):
                info[u][prop] = norm(v.group(1))
        elif prop == "1348759394":
            v = re.search(r'<date id="new_value" day="(\d+)" month="(\d+)" year="(\d+)"', r)
            if v:
                info[u]["dob"] = v.groups()
    groups = collections.defaultdict(list)
    for u, d in info.items():
        if u not in dele and d.get("1349742177") and d.get("dob"):
            groups[(d.get("1348890209"), d["1349742177"], d["dob"])].append(u)
    gone = {int(x) for x in json.load(open(DB.src("empty_db_deleted.json")))}
    move = {}
    chosen = {d * MULT if d < 2 ** 32 else d: k * MULT if k < 2 ** 32 else k for d, k in SAME_PERSON.items()}
    for g in groups.values():
        if len(g) < 2:
            continue
        keep = max(g, key=lambda u: count[u])
        if chosen.get(keep) in g:                   # chosen by hand against the number of records (Gavin Rae)
            keep = chosen[keep]
        for u in g:
            if u != keep:
                move[u] = keep
                print(f"  port duplicate: {u // MULT if u % MULT == 0 else u} → {keep // MULT if keep % MULT == 0 else keep}"
                      f" ({info[u].get('1348890209')} {info[u]['1349742177']} {'-'.join(info[u]['dob'][::-1])})")
                if u % MULT == 0 and u // MULT not in gone:
                    print(f"  port duplicate: base person {u // MULT} dropped but not deleted by the Empty Database")
    for d, k in SAME_PERSON.items():
        d, k = (x * MULT if x < 2 ** 32 else x for x in (d, k))
        if d in props and k in props and d not in dele and k not in dele and d not in move:
            move[d] = k
            print(f"  port duplicate (SAME_PERSON): {d // MULT} → {k // MULT if k % MULT == 0 else k}")
    out = move_records(out, move, props, stats, "port duplicates")
    # the dropped copy's creation record goes; every other record naming it (history, club lists...) names
    # the kept person
    res = []
    for r in out:
        if f'value="{ADDR_ID}"' in r[:400] and int(UID_RE.findall(r)[-1]) in move:
            stats["port duplicates: creation record dropped"] += 1
            continue
        if any(f'value="{u}"' in r for u in move):
            for u, k in move.items():
                if f'value="{u}"' in r:
                    r = r.replace(f'value="{u}"', f'value="{k}"')
                    if u % MULT == 0:
                        r = re.sub(rf'(<integer id="DBID" value="){u // MULT}"', rf'\g<1>{k & 0xFFFFFFFF}"', r)
            stats["port duplicates: references to the dropped copy → kept person"] += 1
        res.append(r)
    out = res
    stats["port duplicates: persons merged"] = len(move)
    return out

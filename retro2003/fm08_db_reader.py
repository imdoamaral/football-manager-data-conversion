"""FM 2008 database reader: the second overlay source, after FM13 (user 2026-12-24; it replaced the 2007/08 retro XML,
a database another author built on this one - 90 % of the attributes, 91 % of the staff attributes equal).

The game's own databases, read from the install (container as FM13's: "\\x02\\x01tad." + 3 bytes + one zlib stream): patch
8.0.2, completed by the release database for players the patch retired (Stam, Romário: no attributes left):

    python -m retro2003.fm08_db_reader <country> [--db "<FM 2008 db folder>"]
    → output/2003/src/<country>_fm08.json          {file key: FM 2008 values} of every matched person
      output/2003/fm24/<country>_fm08_matches.md   pairs to check and the players whose attributes come from here

Reads the BUILT file output/2003/fm24/<country>_fm24_final.xml (its players) and <country>_fm13.json (pairs already known, who
has an anchor). layer.overlay.fm08_fill takes the field groups FM13 lacks (positions, feet, hidden attributes, preferred
moves, personality, staff attributes / CA / PA, height / weight), retro2003/attributes.py the attributes.

Players' CA / PA are of 2007/08 (many in decline): for information only, never copied.

The database is read by fmretro/readers/fm08.py. Layout: docs/formats/fm08_database.md. Attribute bytes found by comparing 6,383 players with the 2007/08 XML, which has the
same ids: 81-97 % of the values equal in one byte, at most 32 % (feet 58 %, positions 64 %) in any other.

Matching, one candidate each: the FM13 pair's id, else the file's own id (surname or birth date must agree), else
surname + birth date, else full or common name + birth date, else fm13_db_reader.loose_match (always reviewed). A pair found by
name needs both names to agree or a club in common until 2004 (fm13_db_reader.same_person).
Review list: mark a wrong row REJECTED in the last column and run the reader again (kept out, kept in the list).
"""
import collections
import json
import os
import sys

from fmretro import db_profile as DB
from fmretro import fm21_club_history as H
from retro2003 import attributes as A
from retro2003 import fm13_db_reader as X

from fmretro.readers.fm08 import DEFAULT_DB, OUTFIELD, both, careers

MULT = 2 ** 32 + 1
# pairs the rules miss (2026-12-24): Ricardo Oliveira's day / month differ
CONFIRMED = {3810701665134493203: 308379,
             # Israel (2027-01-02): the table of pairs read by hand; the port's spelling of a Hebrew name, or a day / month / year apart
             3413399048310660352: 116559,          # Jan Telesnikov, Ashdod: Talesnikov there, 1972-02-11; 1972-12-11 here
             3527361805033979743: 7862247,         # Itsik Levi, 1968-09-14: level 2, names and birth date in cm0304
             94239439971467153: 7862385,           # Yoel Ben-Naim, 1959-12-07: level 4, names; birth date near: 1959-06-07
             270307234814410308: 7861363,          # Assaf Azo, 1984-05-17: level 2, names and birth date in cm0304
             436686558395154315: 7862335,          # Oren Gabrieli, 1976-11-03: level 4, names; birth date near: 1976-05-03
             679106980871454394: 7862217,          # Johnny Tenenbaum, 1979-01-09: level 4, names; birth date near: 1979-09-01
             932704591877151942: 7860331,          # Lior Gennish, 1980-10-01: level 2, names and birth date in cm0304
             1138729981178191030: 7867963,         # Omri Kende, 1986-07-06: level 5, birth date and one name in fm08, fm13
             1159680926137359595: 7860359,         # Kobi Musa, 1982-04-18: level 2, names and birth date in cm0304
             1439908635755322437: 7860793,         # Abed Moed, 1977-10-16: level 2, names and birth date in cm0304
             1496289384414485594: 116572,          # Itzik Kornfein, 1971-09-24: level 2, names and birth date in cm0304, fm08, fm13
             1773706596284940055: 7867865,         # Micha Shoshan, 1976-09-26: level 4, names; birth date near: 1976-09-22
             2729658332304809245: 7861346,         # Ronen Feigenbaum, 1975-04-02: level 4, names; birth date near: 1975-02-04
             2904372065693244590: 7862306,         # Guy Koaz, 1984-04-26: level 2, names and birth date in cm0304
             2921458218606165190: 128391,          # Baruch Dego, 1982-03-28: level 4, names; birth date near: 1981-03-26
             3311484898922250059: 7861286,         # Eliezer Lavi, 1980-02-02: level 3, names and birth date in cm0304
             3329531625650569056: 7862243,         # Israel Lok, 1972-11-17: level 2, names and birth date in cm0304
             3538404157362060957: 2008543,         # Moshe Glam, 1968-12-28: level 2, names and birth date in cm0304
             3574574215855390515: 7860712,         # Haitam Awada, 1972-05-25: level 2, names and birth date in cm0304
             3584605481342385950: 7860334,         # Lior Landitzki, 1980-07-04: level 2, names and birth date in cm0304
             3613786129101536924: 7861254,         # Amit Jan, 1981-10-29: level 4, names; birth date near: 1981-11-29
             3687227630321712938: 7860753,         # Ronan Schwartsman, 1978-06-25: level 2, names and birth date in cm0304, fm08, fm13
             4001611436728303177: 7862474,         # Efi Itzhak, 1986-10-26: level 4, names; birth date near: 1986-03-26
             # Finland (2027-01-01): the table of pairs read by hand
             3168344131551674043: 516374,          # Markus Berg, Korsholm: 516375 is Magnus Berg, born the same day, at the same club
             2489024027815100369: 511476,          # Pasi Heinänen: his twin Petri is 511466
             4246961619603987802: 511466,          # Petri Heinänen
             451917757967286197: 513931,           # Peter Lundberg, Mariehamn
             2283372824654823350: 8504273,         # Tommy Lundberg, Mariehamn, born the same day as Peter
             2085376533114297659: 512649,          # Jarno Auremaa, TPS: 1978-05-22 here, 1978-09-22 there
             4050367385779477878: 519743,          # Jeferson Pires, AC Oulu: Jeferson Pires da Silva there, same birth date
             # Serbia (2027-01-01): the table of pairs read by hand; the same clubs in both, a date or a spelling differs
             1195588192763690741: 5774029,         # Dragan Krstic, Radnički: 1975-08-24 here, 1975-09-24 there
             3754607369319137201: 5758609,         # Zoran Skara, Srem (SM)
             1033962431611977411: 5762410,         # Aleksandar Jovanovic, OFK Niš
             1899423389918592261: 838292,          # Marko Zivkovic, Obilić
             726488823857725573: 5773884,          # Perica Marjanovic, Jedinstvo Ub: 1984-06-08 here, 1984-04-16 there
             1586132231868694507: 5751931,         # Gojko Vukoje, Novi Sad: 1984-12-17 here, 1984-12-18 there
             3179285749716795312: 5769779,         # Miroslav Resanovic, Srem (SM): 1986-11-15 here, 1986-06-15 there
             3033833542530006436: 5749018,         # Milan Vasiljevic, Hajduk Kula: 1958-07-01 here, 1958-07-03 there
             3494658055731461768: 5774577,         # Zivko Lukic, Javor: 1981-10-04 here, 1984-04-25 there
             3829889667752575115: 5744206,         # Dejan Rakic, Jedinstvo Ub: Nenad Rakic there; 1977-10-01 here, 1977-10-28 there
             1192444869408505836: 5746060,         # Goran Zivadinovic, Novi Sad: 1977-01-20 here, 1977-01-06 there
             1608813936892345515: 5754903,         # Ilija Mandic, Hajduk Kula: 1985-12-24 here, 1985-11-24 there
             1744341625709313779: 5767916,         # Jovan Grujic, Radnički: 1984-02-20 here, 1984-12-21 there
             1947382343450139988: 5742297,         # Budimir Djukic, Slavia Sofia: 1977-03-19 here, 1977-07-26 there
             2303920536609406903: 5744759,         # Dusan Vukojicic, Srem (SM): 1977-07-20 here, 1977-06-10 there
             2675344141521829516: 5746617,         # Obele Okeke, Javor: Obele Okeke Oneubuchi there
             3506449510485508231: 5773831,         # Branislav Mekic, Jedinstvo Ub: 1982-02-26 here, 1982-05-15 there
             4231425060743987328: 5774045,         # Nebojsa Ivanovic, Jedinstvo Ub: 1983-08-09 here, 1983-11-09 there
             # Ukraine (2027-01-01): the table of pairs read by hand
             70884408543198955: 5316026,          # Moses Andoh: his CM 03/04 id, same birth date
             3824634388718861896: 5316144,        # Kuprienko
             491314376195341469: 5311966,         # Vitaliy Kolesnichenko, Chornomorets: day and month swapped
             1108013809511595161: 5311566,        # Victor Dotsenko, Chornomorets: day and month swapped
             1400513228623363736: 485859,         # Mykola Zakotyuk, Mykolaiv: day and month swapped
             3371932375933680927: 5311591,        # Volodymyr Musolitin: day and month swapped
             3946305568059473653: 5318986,        # Luciano Xavier Cunha, Spartak Ivano-Frankivsk: a month apart
             # Mexico (2027-01-01): the table of pairs read by hand; one id in CM 03/04 and FM 2008
             968354461113433654: 6800487,         # Ricardo Munguía: his FM13 id, 51001687, is Luis Rodríguez in FM 2008
             503854950555224114: 5230011,         # Alexsandro Fernandes, Monterrey: three days apart
             3630524690309220585: 4202445,        # Marcelo Tejera, Tecos: two days apart, seven seasons in common
             1038982728689958594: 5663062,        # Miguel Ángel Manzi, Mexiquense: October / December
             1849004493952944290: 5666217,        # Emmanuel Juárez, Pachuca: another day of 1981
             4161679825558617635: 5626751,        # Leonardo Jara: June / July
             # Greece (2026-12-30): the id CM 03/04 has at the same club with the file's birth date; FM 2008 has another day or month
             2338586742368812690: 687090,         # Panagiotis Papadopoulos, Akratitos
             343436113955044678: 689474,          # Antonis Konstantoulakis, Ergotelis
             703260781727497595: 689556,          # Kostas Mantzios, Giannena
             1474499950171962938: 690415,         # Eugene Onuora = Onuora Gimbo, Panachaiki
             # Scotland (2026-12-30): not in FM13. The id CM 03/04 has with the file's birth date (Molloy, Emeka, Quitongo) or the club of 2003/04
             3200279: 3200279,                    # John Maisano, Morton: his own id; Marco, born the same day, was the other candidate
             343455510025378952: 684378,          # Emeka Obidile = Abou Obidile Emeka
             1232402255746596040: 6300224,        # Cristian Patiño, Raith
             1447112043150343300: 2015827,        # Ally Mitchell, Brechin
             1534428380470353432: 5206677,        # Stuart Abbot
             1540167874117016726: 5200756,        # Kenny Deuchar
             2055935468518407287: 5206340,        # Stuart McGrady, Ayr
             2631518479917038887: 5207963,        # Mark Malloy = Molloy
             3415815087673744542: 5204746,        # Craig Lumsden
             4230374017820171779: 2018734,        # José Quitongo
             # Turkey (2026-12-30): the table of pairs read by hand; FM 2008 has another day, a second given name less or another spelling
             1948905835523205: 453765,        # Mahmut Hoşgiz
             59847824354221263: 464971,       # Can Emre Yücel
             214609622178512684: 451874,      # Sedat Doyanç
             224735308226543017: 452160,      # Tugrul Doğan Balci
             228489466038880196: 457859,      # Rezmi Kızılşimşek
             357803758812708504: 463655,      # Bekir Ceyhan
             380688804768024517: 455577,      # Yunus Altun
             424041156768480709: 456475,      # Tayfun Ridvan Albayrak
             510219688360970210: 456860,      # Halit Güven Kocabal
             573960086906781651: 8325318,     # Redi Jupi
             1142624773488295430: 453590,     # Muharrem Güven
             1587919642638466767: 456227,     # Nebi Emre Dogru
             1844896916166721303: 8476192,    # Ahmet Görkem Görk
             1973574561556643272: 459149,     # Mehmet Uğur Uyanikoglu
             2017864504831164081: 454536,     # Zeynel Oktay
             2049833342279663130: 453081,     # Latif Gülen
             2131078841939691519: 456292,     # Sinan Erten
             2283275530760666535: 8480842,    # Adnan Kadioglu
             2312615375690955969: 3601116,    # Müslüm Can
             2547882014739695486: 451515,     # Murat Bölükbası
             2788914071944347114: 8480853,    # Hamdi Altiok
             3083103457434568199: 457861,     # João Batista Casemiro Marques
             3463507787509972697: 453441,     # Şafak Bayman
             3472986148885399485: 453997,     # Erhan Eren Kurnaz
             3480936309530607288: 455422,     # Ömer Faruk Bayar
             3514257919943425649: 470931,     # Hidayet Seker
             3562442337696521285: 454849,     # Habip Anapal
             3864518021878548464: 453881,     # Fazlı Ulosoy
             4004049943063338061: 458906,     # Bülent Özgür Çelik
             4064003675018018412: 450781,     # Emre Eren
             # Russia, read in the table of pairs (2026-12-31): the port's spelling and the game's of one name, or a day / month apart. Lobanov and
             # Martinez: another player of the same name had the match, these ids have the file's birth date and CM 03/04's club
             175971082684759168: 2014756,     # Artur Pagayev
             268441702797835490: 3300989,     # José Ivanildo de Souza
             596434654247681297: 307458,      # Vanderlei Silva de Oliveira
             653094180644093095: 885322,      # Alexei Uvarov
             694334052893359564: 5300478,     # Fernando Martinez
             961877989731507283: 477725,      # Valery Gazzaev
             1005575463744355950: 7480460,    # Sergey Lobanov
             1187134528807402873: 478741,     # Alexander Belozorov
             1264103521114177057: 476944,     # Zakhar Dubenskiy
             1614679114253647763: 477319,     # Alexandr Garin
             1614735696066149730: 482173,     # Rahmatullo Fuzailov
             1920680643355376780: 144276,     # Alexander Geynrikh
             2207746099822362132: 6000602,    # Olexandr Grebenozhko
             2472361233952177523: 478718,     # Dmitri Vasilyev
             2615042847843974259: 476559,     # Georgi Bazayev
             2685364660913995229: 478792,     # Alexei Katulsky
             2695895353788103967: 477987,     # Sergei Rashevsky
             2736809869466451585: 5314186,    # Sergei Vasilyev
             2958182972212428351: 8051183,    # Ruslan Medjidov
             3336144324716559890: 8072897,    # Viktor Fayzulin
             3421949761176632644: 477761,     # Dzhambulad Bazayev
             3538508975952270716: 478014,     # Jerry-Christian Tchuissé
             3669807728213785742: 8055601,    # Andrei Kiereyev
             3720971959919082949: 5310298,    # Volodymr Hapon
             3777927624310553906: 142806,     # Abdelkarim Kaissi
             3899920084471431021: 486326,     # Hazratali Berdov
             4066998598576536808: 8055578,    # Vitalie Bordian
             4122072002227125996: 8059205,    # Sergiy Ilchenko
             4174360076463275124: 476566,     # Valerian Bestayev
             4246123044334632341: 475093,     # Alexander Lukvich
             # Norway, read in the table of pairs (2026-12-31): one id in CM 03/04 and FM 2008, which has another day of birth or another spelling. Johannessen,
             # Norebø and Meyer: FM 2008 has them under two ids, this one has the career
             65887544720129582: 117269,       # Marius Johannessen
             150717280661323626: 800170,      # Stein Petter Eidal
             272121952899595662: 760921,      # Ragnar Vasshaug
             399451927833001906: 758804,      # Cato Flatner
             472265341625745397: 1886,        # Gunnar Norebø
             605123867095383955: 5000117,     # Ola Lyngvær
             618528734817451218: 762104,      # Alexander Breidvik
             704900454125567529: 760801,      # Sturla Mentzoni
             805628814671789998: 15311,       # Kenneth Nysæther
             927941576227078141: 762490,      # Tor Kristian Nilsen
             1017624135499825001: 117340,     # Ørjan Christensen
             1024203359677366144: 802086,     # Thomas Meyer Hansson
             1113144564558495279: 115718,     # Stig Kallestad
             1161765303746199133: 758463,     # Christoffer Eliassen
             1310407554942418753: 760125,     # Henrik Bjøberg
             1427245083598831633: 8310,       # Morten Hagh
             1639501950755323903: 510615,     # Juho Vahla
             1893986090257530731: 9818,       # Bjørn Tore Hansen
             1964028378179337867: 13115,      # Andre Bjerke
             2972767165026189183: 761461,     # Thierry Dje Dje Danon
             2987124265652485530: 751921,     # Espen Seheim
             3083544426108469056: 6500038,    # Magnus Amundsen
             3199302775512285187: 758919,     # Selvedin Botic
             3276457138520899646: 761301,     # Lars Erik Breidvold
             3379385621660990587: 801955,     # Christian Steen
             3563899796195688364: 117441,     # Ove Bjorøy
             3778089609002122396: 2070,       # Einar Braut
             3824773339500822395: 759396,     # Eivind Ree Hanson
             3842881080534548435: 759295,     # Bjørn Tore Søyland
             4207067858740084099: 496,        # Cato Nilsen
             4215892775287815532: 753977,     # Birger Madsen
             # the Netherlands (2026-12-31): the table of pairs read by hand; the same id in the other games, another day, year or spelling
             13263: 13263,      # Dennis de Nooijer, NAC: his own id; his twin Gérard is 13277
             13277: 13277,      # Gérard de Nooijer
             1128619490724453675: 850938,      # Ebi Smolarek, Feyenoord
             1494568734531681561: 15182,      # Evgeniy Levchenko
             2143913497005292797: 127629,      # Jeroen Bijl
             2193260721321183536: 601747,      # Gudelj
             2219766940189754972: 857027,      # Kruijs = Kruys
             2270722221822754494: 3700120,      # Henar
             2482171733825191063: 3200223,      # Ismael Ayaz
             2723344249258674481: 856371,      # Anouar Hamdi
             2854351111247792459: 528872,      # Kris Ottoy = Kris Vande Walle
             # Belgium (2026-12-31): the table of pairs read by hand; the same id in the other games, another day, year or spelling
             3201512: 3201512,                    # Peter Balette, Heusden-Zolder
             20182203563146468: 528868,           # Sambégou Bangoura, Standard
             70218551086710259: 2596,             # Sergei Omelianovitch = Omelianovych, Geel
             554310645800664330: 534528,          # Muhammet Yoldas, Genk
             773089515285413397: 533888,          # Marc Brijs = Brys, Beerschot
             1126627772655377480: 6600647,        # Mustafa Yildiz, Heusden-Zolder
             1305233347711385347: 3201358,        # Jan Huygens, Roeselare
             1330892779415838187: 8152200,        # Luc Espeel, Roeselare
             1562987537873812904: 6667,           # Didier Dheedene
             1861037493372747192: 116174,         # Mohammed Aliyu-Datti, Standard
             2007512375220411876: 529206,         # Mário Machado, Virton
             2369578358706699406: 621,            # Oleg Yaschuk = Iachtchouk, Anderlecht
             2726164075761802593: 3201728,        # Yve Thijs = Thys, FC Brussels
             3128440629699968493: 6601338,        # Marco Nijs = Nys, Denderleeuw
             3476891485338238117: 8152531,        # Sishuba Asanda, Antwerp
             3797326668736658703: 664,            # Emmanuel Godfroid
             4102157097867058609: 8159322,        # Sébastien Dutho = Duthoo, Eupen
             # Poland (2026-12-31): the table of pairs read by hand, as Belgium's
             739415816425226072: 710913,          # Marcin Klaczka, Podbeskidzie
             1283161738410508352: 721608,         # Przemyslaw Ludzinski, Amica
             1656675356011568240: 14944,          # Radoslaw Gilewicz, Austria Wien
             2172684465100603275: 711523,         # Krzysztof Smolinski, Radomsko
             2364755716110335973: 717418,         # Lukasz Piwowarczyk, Korona
             356073071674039433: 712359,          # Dondu Avaa, Wisła Płock: FM13 has the same career under another name and birth date
             802251127834189167: 714988}          # Bartlomiej Jamroz, Tłoki Gorzyce: the same day and month
FULL = 30                                         # of the 36 outfield attributes: a full record


def overlay(v):
    """The field groups of a person as layer.overlay.fm08_fill takes them: only what FM 2008 names (0 = no value; position 1 =
    none, written 0)."""
    g = {k: x for k, x in v.items() if k not in ("personality", "positions", "feet", "hidden", "staff", "moves", "Phes", "Pwes",
                                                  "nation_at", "team_at")}
    for k in ("personality", "feet", "hidden", "staff"):
        x = {f: y for f, y in (v.get(k) or {}).items() if 1 <= y <= (200 if f in ("Ncra", "Npta") else 20)}
        if x:
            g[k] = x
    pos = v.get("positions") or {}
    if any(y > 1 for y in pos.values()):
        g["positions"] = {f: y if y > 1 or f == "Pgoa" else 0 for f, y in pos.items()}
    if v.get("moves"):
        g["moves"] = v["moves"]
    g["body"] = {f: v[f] for f in ("Phes", "Pwes") if v.get(f)}
    return g


def compact(s):
    return X.norm(s).replace(" ", "")


def match(fps, p08, f13, rejected, clubs_of, career, cm):
    """({uid: (FM 2008 id, rule)}, {uid: candidates}) - see the module docstring."""
    by_day, by_fdm, by_fd, by_sdm = (collections.defaultdict(list) for _ in range(4))
    for i, v in p08.items():
        if v["dob"]:
            by_day[v["dob"]].append(i)
            by_fd[(X.norm(v["Pfna"]), v["dob"])].append(i)
            for s in {X.norm(v["Psna"]), X.norm(v["Pcna"])} - {""}:
                by_fdm[(X.norm(v["Pfna"]), s, v["dob"][5:])].append(i)
                by_sdm[(s, v["dob"][5:])].append(i)
    hit, several = {}, {}

    def proved(u, cand):          # as fm13_db_reader: the names agree, or a club in common until 2004
        return [i for i in cand if (u, i) not in rejected and (
            X.same_person(fps[u][:3], (p08[i]["Pfna"], p08[i]["Psna"], p08[i]["Pcna"]), fps[u][3].isoformat(), p08[i]["dob"])
            or clubs_of.get(u, set()) & {t for y, t in career.get(i, []) if y <= 2004})]
    for u, (f, s, c, dob) in fps.items():
        k, day = A.file_key(u), dob.isoformat() if dob else None
        mine = {compact(s), compact(c)} - {""}
        for how, i in (("FM13 pair", (f13.get(k) or {}).get("fm13_id")),
                       ("id", u // MULT if u % MULT == 0 else None)):
            v = p08.get(i)
            if not v or (u, i) in rejected:
                continue
            theirs = {compact(v["Psna"]), compact(v["Pcna"])} - {""}
            if how != "id" or mine & theirs or day and day == v["dob"] or any(X.similar(a, b) for a in mine for b in theirs):
                hit[u] = i, how
                break
        if u in hit or not day or not mine:
            continue
        same = by_day.get(day, [])
        cand = proved(u, [i for i in same if mine & {compact(p08[i]["Psna"]), compact(p08[i]["Pcna"])}])
        how = "surname + date"
        if len(cand) > 1:
            cand = [i for i in cand if X.norm(p08[i]["Pfna"]) == X.norm(f)] or cand
        if not cand:
            w = X.whole_names(f, s, c)
            cand = proved(u, [i for i in same if w & X.whole_names(p08[i]["Pfna"], p08[i]["Psna"], p08[i]["Pcna"])])
            how = "full name + date"
        if not cand:                                  # FM 2008 has most Turks with the surname first (Yilmaz Okan, 451272): 284 players (2026-12-30)
            w = sorted(X.norm(f"{f or ''} {s or ''}").split())
            cand = proved(u, [i for i in same if len(w) > 1 and w == sorted(X.norm(f"{p08[i]['Pfna'] or ''} {p08[i]['Psna'] or ''}").split())])
            how = "full name in another order + date"
        if not cand:
            cand, how = X.loose_match(f, s, c, dob, p08, by_fdm, by_fd, by_sdm)
            cand, how = proved(u, cand), f"loose: {how}"
        if len(cand) == 1:
            hit[u] = cand[0], how
        elif cand:
            several[u] = cand
    # another birth date in the file: the same person of CM 03/04, by full name, has FM 2008's id and date (Marques: 12 February in
    # the file, 12 March in both; user 2026-12-24)
    taken = {i for i, _ in hit.values()}
    by_name = collections.defaultdict(list)
    for i, v in cm.items():
        if v["birth"]:
            by_name[X.norm(" ".join(n for n in v["names"][:2] if n))].append(i)
    for u, (f, s, c, dob) in fps.items():
        if u in hit or u in several or not dob:
            continue
        cand = [i for i in by_name.get(X.norm(" ".join(n for n in (f, s) if n)), [])
                if abs(int(cm[i]["birth"][:4]) - dob.year) <= 1]
        i = cand[0] if len(cand) == 1 else None
        if i in p08 and i not in taken and (u, i) not in rejected and p08[i]["dob"] == cm[i]["birth"] \
                and X.names_agree((f, s, c), (p08[i]["Pfna"], p08[i]["Psna"], p08[i]["Pcna"])) \
                and X.same_person((f, s, c), cm[i]["names"], dob.isoformat(), cm[i]["birth"]):
            hit[u] = i, "CM 03/04 id, name and date"
    twice = {i for i, n in collections.Counter(i for i, _ in hit.values()).items() if n > 1}
    for u in [u for u, (i, _) in hit.items() if i in twice]:      # one FM 2008 person for two of the file: neither
        several[u] = [hit.pop(u)[0]]
    for k, i in CONFIRMED.items():
        u = k * MULT if k < 2 ** 32 else k
        if u in fps and i in p08:
            hit[u] = i, "confirmed"
            several.pop(u, None)
    return hit, several


def full_name(f, s, c):
    n = " ".join(x for x in (f, s) if x)
    return f"{n} ({c})" if n and c else n or c or "?"


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    db = sys.argv[sys.argv.index("--db") + 1] if "--db" in sys.argv else DEFAULT_DB
    p08 = both(db)
    f13 = json.load(open(DB.src(f"{country}_fm13.json"), encoding="utf-8"))
    from retro2003.layer.records import ADDR_ID, prop_id
    who = A.players(H.records(DB.out(f"{country}_fm24_final.xml")), prop_id, ADDR_ID)[0]
    source = A.anchors(country, only13=True)[2]
    path, rejected = DB.out(f"{country}_fm08_matches.md"), {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            c = [x.strip() for x in line.split("|")]
            if len(c) > 10 and "REJECTED" in c[-2] and c[1].isdigit() and c[5].isdigit():
                k = int(c[1])
                rejected[(k * MULT if k < 2 ** 32 else k, int(c[5]))] = c[-2]
    fps = X.file_persons(country)
    from retro2003 import cm0304_find
    cm = cm0304_find.cm_players()
    hit, several = match(fps, p08, f13, rejected, X.file_clubs(country), careers(db), cm)
    # the birth date of FM 2008 is written only where CM 03/04 has the same for that id and the full names agree
    # (layer.overlay.fm08_fill)
    sure = {u for u, (i, _) in hit.items() if p08[i]["dob"] and (cm.get(i) or {}).get("birth") == p08[i]["dob"]
            and X.same_name(fps[u][:3], (p08[i]["Pfna"], p08[i]["Psna"], p08[i]["Pcna"]))}
    json.dump({A.file_key(u): dict(overlay(p08[i]), fm08_id=i, match=how, dob_confirmed=u in sure) for u, (i, how) in hit.items()},
              open(DB.src(f"{country}_fm08.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    def row(u, i, how, note):
        v, (f, s, c, dob) = p08[i], fps.get(u) or (None,) * 4
        n = sum(a in (v.get("attributes") or {}) for a in OUTFIELD.values())
        return (f"| {A.file_key(u)} | {full_name(f, s, c)} | {dob or ''} | {(who.get(u) or {}).get('PCAB', '')} | {i} | "
                f"{full_name(v['Pfna'], v['Psna'], v['Pcna'])} | {v['dob'] or ''} | {v.get('CA', '')} | {n} | {how} | {note} |")

    check, sure, stat = [], [], collections.Counter()
    for u in sorted(fps, key=lambda u: -((who.get(u) or {}).get("PCAB") or 0)):
        for i in several.get(u, []):
            if p08[i].get("attributes"):
                check.append(row(u, i, "several candidates", "not used"))
        if u not in hit:
            stat["no match"] += 1
            continue
        i, how = hit[u]
        v = p08[i]
        f, s, c, dob = fps.get(u) or (None,) * 4
        a, b = {compact(s), compact(c)} - {""}, {compact(v["Psna"]), compact(v["Pcna"])} - {""}
        same = X.same_name((f, s, c), (v["Pfna"], v["Psna"], v["Pcna"])) and dob and dob.isoformat() == v["dob"]
        confirmed = how in ("confirmed", "FM13 pair", "CM 03/04 id, name and date")
        note = "" if same or confirmed else ", ".join(x for x, y in (
            ("loose rule", how.startswith("loose")), ("name differs", a and not a & b),
            ("first name differs", f and v["Pfna"] and not c and X.norm(f)[:3] != X.norm(v["Pfna"])[:3]),
            ("birth date differs", dob and v["dob"] and dob.isoformat() != v["dob"]), ("no name in the file", not a)) if y)
        stat["matched, to check" if note else "matched"] += 1
        alone = u in who and v.get("attributes") and not source(A.file_key(u))
        stat["players whose attributes come from FM 2008"] += bool(alone)
        if note:
            check.append(row(u, i, how, note))
        elif alone:
            sure.append(row(u, i, how, note))
    for (u, i), note in rejected.items():
        if u in fps and i in p08:
            check.append(row(u, i, "", note))
    head = ["| File key | Name in the file | Born | CA | FM 2008 id | Name in FM 2008 | Born | CA in 2008 | Attributes (of 36) | "
            "Rule | Note |", "|" + "---|" * 11]
    lines = [f"# {country.title()}: persons paired with FM 2008", "",
             "A wrong pair gives the person another one's values: write REJECTED in the last column of its row and run the reader again.",
             "", f"## To check ({len(check)})", "", *head, *check, "",
             f"## Players without FM13 attributes, same person by name and birth date or already confirmed ({len(sure)})", "", *head, *sure]
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"{country}: {len(fps):,} persons in the file, {len(hit):,} matched: {dict(stat)} → {path}")


if __name__ == "__main__":
    main()

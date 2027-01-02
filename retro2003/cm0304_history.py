"""
cm0304_history.py
Careers of the Championship Manager 03/04 original database for the players the port created: most have no history row there
(user, 2026-12-24: Marques, seen in a game of Brazil). layer.careers.cm0304_careers writes them only for the players whose history
is empty; a history that exists is never touched. The base persons the build creates with FM 2008's name (fm08_names.py) count as created
(Emerson Pereira 308073, 2026-12-28).

The pair player - CM 03/04 person needs a proof, one candidate on each side:
    - the id of his FM 2008 / FM13 pair (the ids are the same in the three databases) and names or birth date that agree
    - else the same full name and the same birth date
    - else the same first name and surname, and the same day or month in the same year or the next (fm13_db_reader.same_person)

Usage: python -m retro2003.cm0304_history <country>      (after fm08_db_reader; reads the BUILT file)
    → output/2003/src/<country>_cm0304_history.json  {uid: {cm_id, how, rows}} of every pair with a career
"""
import collections
import json
import os
import sys

from fmretro import db_profile as DB
from retro2003 import attributes as A
from retro2003 import cm0304_find as F
from retro2003 import cm0304_reader as P
from retro2003 import fm13_db_reader as X
from retro2003.layer.identity import fm08_names

MULT = 2 ** 32 + 1
# pairs read by hand, the full name written in another way than in CM 03/04 (Portugal, 2026-12-29): birth date, common name and club agree
CONFIRMED = {828471263228116788: 4101059,          # Hugo Filipe Ferreira dos Santos = Hugo Santos, Olivais e Moscavide
             # Israel (2027-01-02): the table of pairs read by hand; the port's spelling of a Hebrew name, or a day / month / year apart
             3413399048310660352: 116559,          # Jan Telesnikov, Ashdod: Talesnikov there, 1972-02-11; 1972-12-11 here
             1496289384414485594: 116572,          # Itzik Kornfein, 1971-09-24: level 2, names and birth date in cm0304, fm08, fm13
             2052034272498719954: 5686052,         # Ishmael Addo, 1978-07-30: level 4, names; birth date near: 1982-07-30
             2808020607620783356: 5370511,         # Emmanuel Pappoe, 1981-03-03: level 2, names and birth date in cm0304, fm08, fm13
             2921458218606165190: 128391,          # Baruch Dego, 1982-03-28: level 4, names; birth date near: 1981-03-26
             3538404157362060957: 2008543,         # Moshe Glam, 1968-12-28: level 2, names and birth date in cm0304
             # Japan (2027-01-01): the table of pairs read by hand; the same club or date, the Japanese name written in another way (Homma / Honma, Otsuka / Ohtsuka)
             13064055479238205: 775134,            # Isao Homma, Albirex Niigata: Isao Honma there
             242273145668140673: 776482,           # Kazuyuki Otsuka, Avispa Fukuoka: Kazuyuki Ohtsuka there
             276497270443769171: 3901027,          # Naohito Hirai, Kyoto Sanga F.C.: Naoto Hirai there
             408093273181560413: 7100120,          # Sang-Chul Yoo, Yokohama F･Marinos
             489768574515838458: 3900040,          # Kiyomitsu Kibari, Tokyo Verdy: Kiyomitsu Kobari there
             593357537813364401: 3901036,          # Kensaku Omori, Hokkaido Consadole Sapporo: Kensaku Ohmori there
             839392858169048457: 777268,           # Takamura Edamura, Shimizu S-Pulse: Takuma Edamura there
             1173982840730844536: 3900646,         # Harutaka Ono, Kashiwa Reysol: Harutaka Ohno there
             1223104046687747300: 778120,          # Koki Habata, Gamba Osaka: Kohki Habata there
             1753087635031227631: 778122,          # Toshihiro Matsuhita, Gamba Osaka: Toshihiro Matsushita there
             1793783790190624504: 3900306,         # Hideo Oshima, Montedio Yamagata: Hideo Ohshima there
             1802122082648751563: 3901005,         # Ichiei Murai, Urawa Reds: Ichiei Muroi there
             1880303582791236725: 778080,          # Tatsuya Ichikawa, Kashima Antlers: Tatsuya Ishikawa there
             2061214859498519725: 776462,          # Yoshito Okubo, Cerezo Osaka: Yoshito Ohkubo there
             2148978186865245980: 776474,          # Jungo Kono, Sanfrecce Hiroshima: Jungo Kohno there
             2223125879493131535: 3900337,         # Masayuki Omori, Nagoya Grampus: Masayuki Ohmori there
             2235154115794206306: 3901176,         # Shinji Otsuka, Omiya Ardija: Shinji Ohtsuka there
             2273825176693668990: 3900332,         # Go Oiwa, Kashima Antlers: Go Ohiwa there
             2388760451449781887: 3900612,         # Tomoaki Ogami, Avispa Fukuoka: Tomoaki Ohgami there
             2872810133361687848: 3900491,         # Katsutomo Oshiba, JEF United Chiba: Katsutomo Ohshiba there
             3006263232628948166: 3900637,         # Yoichi Doi, F.C. Tokyo: Yoh-ichi Doi there
             3008170030604647570: 3900829,         # Takanori Nunobe, Cerezo Osaka, 1973-09-23; 1975-09-23 here
             3052691399601979094: 3900564,         # Koji Homma, Mito Hollyhock: Koji Honma there
             3065006483883851387: 3902263,         # Yuji Myahara, Avispa Fukuoka: Yuji Miyahara there
             3391859044207197966: 3900873,         # Naoki Naruo, Sagan Tosu, 1974-10-05; 1976-10-05 here
             3437020925972348720: 3901219,         # Kazumasa Takigi, Sanfrecce Hiroshima: Kazumasa Takagi there
             3570587957837069716: 775040,          # Keisuke Ota, Shimizu S-Pulse: Keisuke Ohta there
             3596890616730648359: 3900387,         # Susumu Oki, Sanfrecce Hiroshima: Susumu Ohki there
             3677862582895148853: 777230,          # Marcus Tulio Tanaka, Sanfrecce Hiroshima: Marcus Tulio Murzani Tanaka there
             3751135356325100872: 778114,          # Yoshiaki Ota, Jubilo Iwata: Yoshiaki Ohta there
             3758429881535987449: 3900775,         # Masayuki Ota, Montedio Yamagata: Masayuki Ohta there
             3957393966645280156: 775043,          # Jumpei Takaki, Shimizu S-Pulse: Junpei Takaki there
             4024073621678489423: 7100012,         # Hideomi Yamamoto, Ventforet Kofu: Hidetomi Yamamoto there
             4049604840105876736: 781245,          # Edi Carlos Dias Marcal, Oita Trinita
             4213101007890710085: 7100032,         # Katsuyuki Miyazawa, Albirex Niigata, 1976-09-15; 1978-09-15 here
             4277984670809489119: 3901046,         # Tajiro Kurita, Mito Hollyhock: Taijiro Kurita there
             144794765486620100: 3300986,          # Márcio Émerson Passos (Emerson), Urawa Reds: born in 1981 there, in 1978 here; the same CA
             292320075991121310: 776448,           # Tatsuya Tsuruta, Shimizu S-Pulse: another birth date in the same year, the same CA
             2257745806979923672: 7100050,         # Keita Isozaki, at 107289 in both: born in 1980 there, in 1976 here; the same CA and PA
             # Finland (2027-01-01): the table of pairs read by hand
             3168344131551674043: 516374,          # Markus Berg, Korsholm: 516375 is Magnus Berg, born the same day, at the same club
             2489024027815100369: 511476,          # Pasi Heinänen: his twin Petri is 511466
             4246961619603987802: 511466,          # Petri Heinänen
             451917757967286197: 513931,           # Peter Lundberg, Mariehamn: Tommy Lundberg (8504273) was born the same day
             4050367385779477878: 519743,          # Jeferson Pires, AC Oulu: Jefferson da Silva there, same birth date
             3327794822480445156: 512471,          # Jukka-Pekka Kivimäki, GBK: Kivimäki-Wikman there, 1981-06-24
             234307519019007922: 107471,           # Tomi Leivo-Jokimäki, Musan Salama: 1973-08-23 there
             2423259213700841209: 611006,          # Tero Pilvi, Honka: 1976-02-21 there
             # Serbia (2027-01-01): the table of pairs read by hand; the same clubs in both, a date or a spelling differs
             1195588192763690741: 5774029,         # Dragan Krstic, Radnički: 1975-08-24 here, 1975-06-14 there
             3754607369319137201: 5758609,         # Zoran Skara, Srem (SM): 1984-01-16 here, 1981-03-12 there
             1033962431611977411: 5762410,         # Aleksandar Jovanovic, OFK Niš: 1985-12-17 here, 1984-07-12 there
             726488823857725573: 5773884,          # Perica Marjanovic, Jedinstvo Ub: 1984-06-08 here, 1980-06-10 there
             1586132231868694507: 5751931,         # Gojko Vukoje, Novi Sad: 1984-12-17 here, 1984-05-05 there
             3179285749716795312: 5769779,         # Miroslav Resanovic, Srem (SM): 1986-11-15 here, 1986-09-22 there
             1192444869408505836: 5746060,         # Goran Zivadinovic, Novi Sad: 1977-01-20 here, 1977-03-16 there
             2675344141521829516: 5746617,         # Obele Okeke, Javor: Oneubuchi Okeke Obelle there
             4231425060743987328: 5774045,         # Nebojsa Ivanovic, Jedinstvo Ub: 1983-08-09 here, 1983-07-17 there
             1282358890888506: 5773991,            # Jadranko Bogicevic, Crvena zvezda
             18877018923122648: 5746040,           # Zoran Galic, Novi Sad: 1977-10-24 here, 1975-04-13 there
             227493222604766544: 5740329,          # Marko Popovic, Leotar: 1982-08-25 here, 1984-07-24 there
             289190483733037107: 5759423,          # Ahmet Mujdragic, Novi Pazar: Almes Mojdragic there; 1986-05-13 here, 1986-09-13 there
             318432175862365867: 5746149,          # Adnan Nuradinovic, Novi Pazar: 1985-07-13 here, 1983-02-21 there
             346432880054533514: 5753154,          # Dejan Vukadinovic, Vojvodina: 1980-09-03 here, 1982-09-03 there
             468634281697770811: 132801,           # Radosav Bulic, Crvena zvezda: 1977-01-02 here, 1972-01-02 there
             746467336681472018: 5760072,          # Dusan Bogdanovic, Bačinci: 1979-07-15 here, 1982-07-15 there
             845288899165339560: 5759493,          # Milan Maslic, Srem (SM): 1983-10-26 here, 1980-12-14 there
             847573774522171532: 5764891,          # Srdjan Ristic, Jedinstvo Ub: 1979-06-25 here, 1981-07-25 there
             1042795534367375011: 5751784,         # Sead Kolasinac, Novi Pazar: 1970-10-18 here, 1967-07-20 there
             1091089662767054849: 5761799,         # Darko Tosic, Proleter (Z): 1973-06-10 here, 1983-06-10 there
             1190876824093376526: 5743151,         # Marko Boskovic, BSK Borča: 1982-04-15 here, 1985-03-11 there
             1341922272613809886: 5744323,         # Nemanja Ilic, Bežanija: 1988-02-15 here, 1984-03-18 there
             1495630682462142497: 5749664,         # Edin Ferizovic, Novi Pazar: 1977-10-12 here, 1979-11-13 there
             1503995612307439369: 132758,          # Martin Trajkovic, Radnički: 1978-08-14 here, 1976-08-14 there
             1689218817136574544: 5764481,         # Sasa Stamenkovic, Dubočica: 1985-01-05 here, 1983-01-01 there
             1787408319348260918: 5747231,         # Bojan Misic, Mladi radnik: 1978-09-29 here, 1980-02-22 there
             1884699537739923539: 5768078,         # Aleksandar Simcevic, OFK Beograd: 1987-02-15 here, 1982-07-20 there
             2313654019128868919: 5767687,         # Milan Milutinovic, Mačva: 1983-04-20 here, 1979-12-13 there
             2629541502175723590: 5749220,         # Miroslav Pavlovic, BSK Borča: 1976-08-27 here, 1974-01-27 there
             2692338515363282574: 5744463,         # Aleksandar Petakovic, Javor: 1975-04-29 here, 1977-04-21 there
             3020363936765886419: 5749181,         # Sasa Bogunovic, Novi Sad: 1982-12-16 here, 1979-03-09 there
             3185733363211485263: 5756314,         # Lazar Stanisic, Mačva: 1984-07-05 here, 1980-12-15 there
             3191029135196864428: 5759516,         # Aleksandar Naglic, Srem (SM): 1984-01-14 here, 1982-12-10 there
             3647571449953435319: 5759310,         # Edzevit Todic, Novi Pazar: 1976-01-01 here, 1979-09-12 there
             3737918895933406868: 5765493,         # Mike Temwanjera, Javor: Michael Temwanjera there; 1982-05-21 here, 1980-02-19 there
             3752778958791556986: 5746027,         # Milutin Trnavac, Mladost APA: 1979-05-13 here, 1974-01-12 there
             3852228870695862369: 5749792,         # Miroslav Zdrnja, Mladost (L): 1975-09-16 here, 1977-09-17 there
             3888222479047769917: 5753770,         # Ivan Todorovic, Hajduk Lion: 1983-07-29 here, 1976-06-20 there
             4018050037506687139: 5747235,         # Milos Stjepovic, Mladi radnik: 1979-04-12 here, 1983-06-15 there
             4105585843275873931: 5747686,         # Nikola Novitovic, Javor: 1977-03-25 here, 1982-05-14 there
             # Ukraine (2027-01-01): the table of pairs read by hand; the same club in both, a date or a spelling differs
             160036333196459355: 7480445,          # Oleksandr Pyschchur, Dnepr-Transmash: three days apart
             426801819925773633: 127722,           # Ilham Yadullayev, Tavriya: another birth date, same club and Abadan before
             811923157963554720: 5312308,          # Igor Pavlyk, Zirka: born 1971 there, same day, month and club
             1395518529463811205: 5315119,         # Andriy Derkach, Borysfen
             1467981087464799616: 5314144,         # Ruslan Galiguzov, Dinamo Minsk: another birth date, Torpedo Zaporizhzhya before in both
             1608747631273885386: 5311103,         # Gennadiy Kozar, Nyva Vinnytsya: two days apart
             1684836477320871710: 5311576,         # Sergiy Onopko, Vorskla: 1973 there, same day, month and club
             1726871223462576054: 478701,          # Marcel Resitca = Marchel Reshitka, Metalurh Zaporizhzhia
             2212690908555148427: 5313280,         # Dmytro Pinchuk, Borysfen: no birth date there
             2676865457592778626: 5316837,         # Oleksandr Zabara, Chornomorets: day and month swapped
             2773382503747714203: 7900337,         # Alexandr Khvostunov, Chornomorets: 1979 there, same day, month and club
             2779735567919005558: 5315110,         # Mykhaylo Bardachenko, Borysfen
             2841243755910315795: 891686,          # Andriy Sapon = Andrej Sapon, Sumy
             2881014289696193704: 5314914,         # Oleksandr Zgura, Chornomorets
             2921072633708855169: 5316836,         # Dmytro Yevstafiev, Chornomorets
             2964437999373565789: 5313351,         # Guwançmuhammet Öwekow = Guvanchmuhamed Ovekov, Arsenal Kyiv
             3039502800663133990: 5314500,         # Andriy Komaritskiy, Stal Alchevsk: Anatoliy there, same birth date and club
             3097600423844167465: 478106,          # Florinel Mirea = Florian Mirea, Stal Alchevsk
             3240923061604892436: 5314849,         # Igor Shevchenko, Sumy: no birth date there
             3378263449872416054: 5314149,         # Eugene Arbuzov, Dinamo Brest: no birth date there, Tytan Armyansk before in both
             3783824399659597039: 5314917,         # Yuriy Pankiv, Karpaty
             70884408543198955: 5316026,           # Moses Andoh, Spartak Ivano-Frankivsk
             1570236231488683360: 3503397,         # Carlos Paulo Cardoso Gomes = Carlos Paulo Gomes, Lousada
             # Poland (2026-12-31): name, day and month and club agree, the year or a letter does not
             192048184740453611: 711117,           # Grzegorz Mielcarski, Amica
             356073071674039433: 712359,           # Dondu Avaa, Wisła Płock
             527840715197431681: 710589,           # Andrzej Dziuba, Radomsko: born in 1984 there, with a career from 2000 on
             1611293477433556864: 710587,          # Rafal Dopierala, Radomsko
             1821957779306627066: 711145,          # Dawid Skrzypek, Zagłębie Sosnowiec
             1885665600436870209: 3601550,         # Aaran Lines, Ruch
             1906558851100351696: 711327,          # Waldemar Grzanska = Grzanka, Pogoń
             2722225461902351726: 711463,          # Sebastian Gorzad, Górnik Polkowice
             2858037967095906224: 714177,          # Miroslaw Stasiak, Stasiak Opoczno
             3857705465097395504: 710402,          # Piotr Soczewka, Górnik Łęczna
             # Mexico (2027-01-01): the id he has in FM 2008 and FM13 too; the birth date or a second given name differs here
             781840206208335580: 3300852,          # Váldson, Querétaro
             956443292735946384: 5664781,          # Jorge (Luis) Pérez, Coatzacoalcos
             2051222497825293983: 116927,          # Manuel Sol, Guadalajara: five seasons in common
             2672477263736651215: 116914,          # Omar Gómez, Dorados: five seasons at Monterrey
             4133627959629364739: 5666477}         # Roberto Nurse, Zacatepec


def pairs(persons, cm, known, base=frozenset()):
    """{uid: (CM 03/04 id, rule)}. persons: {uid: (first, surname, common, birth date)}, known: {uid: ids of other databases},
    base: the base persons (uids) the build creates."""
    by_name, by_words = collections.defaultdict(list), collections.defaultdict(list)
    for i, v in cm.items():
        if v["birth"]:
            name = X.norm(" ".join(n for n in v["names"][:2] if n))
            by_name[name].append(i)
            by_words[tuple(sorted(name.split()))].append(i)
    hit = {}
    for u, (f, s, c, dob) in persons.items():
        if u % MULT == 0 and u not in base or not dob:
            continue
        day = dob.isoformat()
        for i in known.get(u, ()):
            v = cm.get(i)
            if v and v["birth"] and (CONFIRMED.get(u) == i or X.names_agree((f, s, c), v["names"]) and abs(int(v["birth"][:4]) - dob.year) <= 1
                                     or v["birth"] == day and X.words(f, s, c) & X.words(*v["names"])):
                hit[u] = i, "id of the FM 2008 / FM13 pair"
                break
        if u in hit:
            continue
        name = X.norm(" ".join(n for n in (f, s) if n))
        same, turned = by_name.get(name, []), by_words[tuple(sorted(name.split()))]      # Turks: the surname first in CM 03/04 (2026-12-30)
        for rule, cand in (("full name and birth date", [i for i in same if cm[i]["birth"] == day]),
                           ("full name, birth date near", [i for i in same if abs(int(cm[i]["birth"][:4]) - dob.year) <= 1
                                                           and X.same_person((f, s, c), cm[i]["names"], day, cm[i]["birth"])]),
                           ("full name in another order and birth date", [i for i in turned if " " in name and cm[i]["birth"] == day])):
            if len(cand) == 1:
                hit[u] = cand[0], rule
            if cand:
                break
    claimed = collections.Counter(i for i, _ in hit.values())
    return {u: (i, how) for u, (i, how) in hit.items() if claimed[i] == 1 and (i * MULT not in persons or i * MULT == u)}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    country = sys.argv[1].lower()
    persons, known = X.file_persons(country), collections.defaultdict(list)
    for name, field in (("fm08", "fm08_id"), ("fm13", "fm13_id")):
        path = DB.src(f"{country}_{name}.json")
        for k, v in (json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}).items():
            if v.get(field):
                known[int(k) * MULT if int(k) < 2 ** 32 else int(k)].append(v[field])
    for u, i in CONFIRMED.items():
        known[u].insert(0, i)
    base = {int(k) * MULT for k in fm08_names(country)}
    hit, career = pairs(persons, F.cm_players(), known, base), P.careers()
    clubs = set(json.load(open(DB.src("fm24_club_ids.json"), encoding="utf-8")))
    clubs, ids = {int(c) for c in clubs}, P.fm24_club_ids(country)
    out, stats, absent = {}, collections.Counter(), collections.Counter()
    for u, (i, how) in hit.items():
        rows = P.in_fm24_ids(career(i), ids)
        for r in rows:
            absent[r["Ttea"]] += r["Ttea"] not in clubs
        rows = [r for r in rows if r["Ttea"] in clubs]         # a club FM24 lacks: the editor refuses the row
        stats[how] += 1
        stats["with a career"] += bool(rows)
        if rows:
            out[str(u)] = {"cm_id": i, "how": how, "rows": rows}
    with open(DB.src(f"{country}_cm0304_history.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=0)
    print(country, dict(stats), "| rows left out, club not in FM24:", sum(absent.values()), "of", sum(1 for c in absent if absent[c]), "clubs")


if __name__ == "__main__":
    main()

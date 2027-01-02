"""
created_ids.py
Persons of the source whose id must change before anything reads it.

The merge of FM24 keeps the high half of a created person's uid and gives a new low half; of two created persons with the same high half only
one is in the game (Spain's and England's day-one saves, 2026-12-27). The one that was lost gets a high half of his own, drawn once and
not in use in the source, in the four built files, in Spain's save or among FM24's ids. The low half stays, and with it every DBID.
The same is done when the high half is the id of a base person whom the Empty Database deletes and the file does not write again: Rodolfo was an empty
record in Brazil's day-one save (2026-12-28; that the deletion takes him along is the likely cause, not proven).
Files keyed by the source's uids need the new ones too (retro2003/fm19_match.py). retro2003/silent_check.py finds new pairs, inside a file and between the files of two countries.
"""
import re

OWN_HIGH_HALF = {
    3558242564055669964: 5597521580549119180,        # Verza (José Antonio García Rabasco), Villarreal; the other: Roberto Canella
    1869900313006865843: 3695715224346328499,        # Chris Smith; the other: Peter Cavanagh
    192493534194361874: 8437085787496310290,         # Daryl Allen; the other: Steve Daly
    1564610717597477925: 2269134715924163621,        # Paul Scally, chairman of Gillingham; the other: Danilo Larangeira, in Brazil's file
    120715568212507962: 9183221864148401466,         # Rodolfo Bispo Dantas, Fluminense; the other: base person 28106283, deleted
    # Argentina, before its first import (silent_check, 2026-12-28); the other: a base person the Empty Database deletes
    83286367126592994: 1289354415529434594,          # Franco Peppino, Belgrano; 19391618
    2792327658241196: 3075262788477287596,           # Gerardo Cardone, Ferro; 650139
    348023602796985378: 8972196205201882146,         # Nicolás Demaldé, Atlético de Rafaela; 81030559
    36213899224587838: 8195083540215799358,          # Oscar López (born 1936), Ferro; 8431705
    4068210432275715760: 4894836524011820720,        # Sebastian Boenisch, Schalke; the other: 4068210432273719294, in Spain's file (2026-12-28)
    # France, before its first import (silent_check, 2026-12-29)
    4171022148226572548: 4511563602545926404,        # Ahmed Kantari, PSG; the other: 4171022148139908257, in Spain's file
    64787311624502680: 2992129096639888792,          # Rodolphe Guimard, club 914574; 15084471, deleted
    3632869617898782940: 3008573370983416028,        # Frédéric Sebag; the other: Tagro Baleguhe, Rouen
    253407298713861714: 2859502795756977746,        # Artur Major, Dragões Sandinenses; 59000984, deleted (Portugal, 2026-12-29)
    365295620590976682: 8759334748470689450,         # Tony Wessberg, club 4300774; 85052014, deleted (Sweden, 2026-12-29)
    301122525651582543: 3932217169090494031,         # Bo Thomsen, Holstebro; 70110551, deleted (Denmark, 2026-12-29)
    # the Netherlands, before its first import (silent_check, 2026-12-31)
    1221472246964745133: 5575044251459580845,        # Gianni Zuiverloon; the other: 1221472246878076064, in Sweden's file
    339169398953946905: 1568804680234250009,         # Maceo Rigters; the other: 339169398951943394, in Denmark's file
    176352127974948575: 6201218532954652383,         # Francisco Bolaños, Celaya; 41060179, deleted (Mexico, 2027-01-01)
    249157102070310487: 7345761973619566167,         # Maya Yoshida, Nagoya; the other: Daisuke Matsuda (Japan, 2027-01-01)
}
_UID_RE = re.compile(r'(?<=")(?:%s)(?=")' % "|".join(map(str, OWN_HIGH_HALF)))


def with_own_ids(text: str) -> str:
    """The text (records, or a json keyed by uid) with the new uids, wherever one stands alone between quotes."""
    return _UID_RE.sub(lambda m: str(OWN_HIGH_HALF[int(m[0])]), text)

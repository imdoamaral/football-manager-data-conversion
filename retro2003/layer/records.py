"""
records.py
The form of an FM24 record: ids of the properties, references, dates, the records written most, and the port's older forms rewritten in it
(docs/formats/editor_xml.md).
"""
import re

from fmretro.record_ids import new_record_id

MULT = 2 ** 32 + 1
FM24_VERSION = "3569"

REF_FIELDS = ("Ttea", "Nnat", "competition", "city", "Cclu", "Pers")

# header / footer of files saved by the user's FM24 editor (as the 2001/02 converter)
HEADER = "<record>\n\t<list id=\"verf\"/>\n\t<list id=\"db_changes\">\n"
FOOTER = ("\t</list>\n\t<integer id=\"EDvb\" value=\"1\"/>\n\t<string id=\"EDfb\" value=\"\"/>\n"
          f"\t<integer id=\"version\" value=\"{FM24_VERSION}\"/>\n\t<integer id=\"rule_group_version\" value=\"1536\"/>\n"
          "\t<boolean id=\"beta\" value=\"false\"/>\n\t<string id=\"orvs\" value=\"2430\"/>\n"
          "\t<string id=\"svvs\" value=\"2430\"/>\n\t<list id=\"files\"/>\n\t<string id=\"description\" value=\"\"/>\n"
          "\t<string id=\"author\" value=\"\"/>\n</record>\n")


def fourcc(n):
    return int(n).to_bytes(4, "big").decode("latin1")


def prop_id(name):
    return str(int.from_bytes(name.encode("latin1"), "big"))


def new_random(rec):
    return re.sub(r'(db_random_id" value=")\d+', lambda m: m.group(1) + str(new_record_id()), rec)


def set_uid(rec, uid):
    return re.sub(r'(\t\t\t<large id="db_unique_id" value=")\d+', lambda m: m.group(1) + str(uid), rec, count=1)


def shift_new_value_date(rec, years):
    """+years on the new value's date (top-level <date id="new_value">); odvl and 1900 untouched."""
    def f(m):
        y = int(m.group(2))
        return m.group(0) if y == 1900 else f"{m.group(1)}{y + years}{m.group(3)}"
    return re.sub(r'(<date id="new_value" day="\d+" month="\d+" year=")(\d+)(")', f, rec)


def from_template(tpl, uid, value):
    """A record of the same property (FM23 file) with another person's uid and value; odvl neutralised."""
    rec = set_uid(new_random(tpl), uid)
    if isinstance(value, list):                                   # date ["date", y, m, d]
        _, y, mo, d = value
        rec = re.sub(r'<date id="new_value"[^>]*/>', f'<date id="new_value" day="{d}" month="{mo}" year="{y}" time="0"/>', rec)
    else:
        rec = re.sub(r'(<(?:integer|string|unsigned) id="new_value" value=")[^"]*', lambda m: m.group(1) + str(value), rec)
    rec = re.sub(r'(<(?:integer|unsigned) id="odvl" value=")[^"]*', r"\g<1>0", rec)
    rec = re.sub(r'<date id="odvl"[^>]*/>', '<date id="odvl" day="1" month="1" year="1900" time="0"/>', rec)
    return rec


def to_fm24(rec):
    """Person record (person_builder output, or a port layer's record) → FM24 form: version, entity refs
    (<large> + DBID in the new value, <large> alone inside olvl / odvl), history olvl in the FM24 row form."""
    out, inside_old = [], 0
    hist = 'id="onln"' in rec
    for line in rec.split("\n"):
        s = line.strip()
        if s in ('<record id="olvl">', '<record id="odvl">'):
            inside_old = 1
        elif inside_old and s.startswith("<record"):
            inside_old += 1
        elif inside_old and s == "</record>":
            inside_old -= 1
            if inside_old == 0 and hist and not any('id="join"' in x for x in out[-16:]):
                ind = re.match(r"(\t*)", line).group(1) + "\t"
                out.append(f'{ind}<date id="join" day="1" month="1" year="1900" time="0"/>')
                out.append(f'{ind}<date id="leaving" day="1" month="1" year="1900" time="0"/>')
        if inside_old and s.startswith('<unsigned id="id"'):
            continue                     # FM23-editor column ids inside the old value: not in the FM24 form
        if inside_old and s.startswith('<string id="hsfl"'):
            line = re.match(r"(\t*)", line).group(1) + '<integer id="hsfl" value="0"/>'
        m = re.match(r'(\t*)<integer id="(' + "|".join(REF_FIELDS) + r')" value="(\d+)"/>$', line)
        if m:
            ind, field, v = m.group(1), m.group(2), int(m.group(3))
            out.append(f'{ind}<large id="{field}" value="{v * MULT}"/>')
            if not inside_old:
                out.append(f'{ind}<integer id="DBID" value="{v}"/>')
            continue
        out.append(line)
        if inside_old and s.startswith('<boolean id="onln"') and 'id="trib"' not in rec:
            out.append(re.match(r"(\t*)", line).group(1) + '<boolean id="trib" value="false"/>')
    return re.sub(r'(<integer id="version" value=")\d+', r"\g<1>" + FM24_VERSION, "\n".join(out))


PLHS_ID, CLHS_ID, PACL_ID = "1349281907", "1131178099", "1348559724"


def port_history_to_fm24(rec):
    """A port history record (Plhs, FM19-FM23 layers) → the FM24 row form. The FM24 row has columns the old
    layers lack (FM19: no trib / join / leaving; FM20-FM23: no trib, hsfl a string), so an old olvl names no
    row and the set fails (Emerson 2002042204, Roma test 2026-12-06: every "Entrada editada" Não, rows left at
    1900). Rebuilt in the form verified in the 2001/02 imports (to_fm24)."""
    m = re.search(r'<unsigned id="property" value="(\d+)"/>', rec)
    if not m or m.group(1) not in (PLHS_ID, CLHS_ID, PACL_ID):
        return rec
    if m.group(1) != PLHS_ID:
        # FM24 club league history / achievements: year <integer> (FM19-FM23 <unsigned>, rule of the
        # 2001/02 imports); achievement place <integer> (FM24 editor samples; FM19 wrote a string)
        rec = re.sub(r'<unsigned id="year" value="', '<integer id="year" value="', rec)
        rec = re.sub(r'<string id="plac" value="(\d+)"/>', r'<integer id="plac" value="\1"/>', rec)
    return to_fm24(rec)


PNRS_ID, NATI_COL, NTIN_COL = "1347310195", "1851880553", "1853122926"
NO_NATION_RE = re.compile(rf'<unsigned id="id" value="{NATI_COL}"/>\s*<null id="value"/>')
PNRS_BLANK_RE = re.compile(r'<integer id="info" value="0"/>(\s*)<null id="nation"/>')


def port_pnrs_to_fm24(rec, stats):
    """Second nations (PNRs) of the FM21 / FM22 port layers → FM24 (rule of the 2001/02 converter,
    the 2001/02 converter): the column "info" is "ntin" in FM24 and a blank FM24 row starts at ntin 80 ("Elegível
    para país"; FM21 blank = 0). A set on a blank row is preceded by a set ntin 80 → 0, so the port's set then
    names the row. Without it the add worked and the set failed: Lassissi (3776994877757627585, FM21 port)
    kept an empty second-nation row instead of France - no EU passport (Roma test 2026-12-07)."""
    if 'id="info"' not in rec:
        return rec
    if 'lsop" value="1"' in rec and PNRS_BLANK_RE.search(rec) and NO_NATION_RE.search(rec):
        # "no nation" set on a blank row changes nothing, but our set ntin 80 → 0 would come twice and the second one fails (Martin Przondziono,
        # Paderborn: one failed change; user, 2026-12-28)
        stats["port second nations: empty nation on a blank row dropped"] += 1
        return None
    if 'lsop" value="2"' in rec and PNRS_BLANK_RE.search(rec):
        # the blank row the port added and deletes again still has ntin 80 (Kofi Mensah, ADO Den Haag: one failed change and an empty second
        # nation; user, 2026-12-31)
        stats["port second nations: blank row deleted by ntin 80"] += 1
        return PNRS_BLANK_RE.sub(r'<integer id="ntin" value="80"/>\1<null id="nation"/>', rec)
    extra = ""
    if 'lsop" value="1"' in rec and PNRS_BLANK_RE.search(rec):
        head, tail = rec.split('\t\t\t\t<integer id="lsop"', 1)
        head = head[:head.index('<record id="new_value">') + len('<record id="new_value">')]
        ntin = (head + f'\n\t\t\t\t<unsigned id="id" value="{NTIN_COL}"/>\n\t\t\t\t<integer id="value" value="0"/>\n'
                '\t\t\t\t<integer id="lsop"' + tail)
        ntin = PNRS_BLANK_RE.sub(r'<integer id="ntin" value="80"/>\1<null id="nation"/>', ntin, count=1)
        extra = new_random(ntin) + '\n'
        stats["port second nations: ntin 80 → 0 set added"] += 1
    stats["port second nations: info → ntin"] += 1
    return extra + rec.replace('<integer id="info"', '<integer id="ntin"')


RID_RE = re.compile(r'db_random_id" value="(\d+)"')
# a person's record: (uid, property)
KEY = re.compile(r'"database_table_type" value="1"/>\s*<large id="db_unique_id" value="(\d+)"/>\s*<unsigned id="property" value="(\d+)"')
UID_RE = re.compile(r'<large id="db_unique_id" value="(\d+)"')
PROP_RE = re.compile(r'<unsigned id="property" value="(\d+)"')
OLVL_END = "\n\t\t\t\t</record>"


def olvl_block(rec):
    i = rec.index('<record id="olvl">')
    return rec[i:rec.index(OLVL_END, i) + len(OLVL_END)]


DELE_ID, ADDR_ID, PBNL_ID, COPY_ID = "1145392197", "1094992978", "1348628076", "1129271385"


def dele_record(uid):
    """Person delete in the FM24 editor's form (fm24_apagar_pessoa.xml)."""
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                      f'\t\t\t<large id="db_unique_id" value="{uid}"/>', f'\t\t\t<unsigned id="property" value="{DELE_ID}"/>',
                      '\t\t\t<boolean id="new_value" value="true"/>', f'\t\t\t<integer id="version" value="{FM24_VERSION}"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>',
                      '\t\t\t<boolean id="is_client_field" value="true"/>', "\t\t</record>"])


PTYP_ID = "1349810544"

PWES_ID = str(int.from_bytes(b"Pwes", "big"))   # weight
PCTI_ID = "1348695145"


def clear_record(uid, prop):
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="1"/>',
                      f'\t\t\t<large id="db_unique_id" value="{uid}"/>', f'\t\t\t<unsigned id="property" value="{prop}"/>',
                      '\t\t\t<record id="new_value">', '\t\t\t\t<integer id="lsop" value="3"/>', "\t\t\t</record>",
                      f'\t\t\t<integer id="version" value="{FM24_VERSION}"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])


def null_record(uid, prop):
    """Scalar set to null without an odvl (user's Roma test 2026-12-12: Tvcp and CHRp accepted)."""
    return "\n".join(["\t\t<record>", '\t\t\t<integer id="database_table_type" value="3"/>',
                      f'\t\t\t<large id="db_unique_id" value="{uid}"/>', f'\t\t\t<unsigned id="property" value="{prop}"/>',
                      '\t\t\t<null id="new_value"/>', '\t\t\t<integer id="version" value="3569"/>',
                      f'\t\t\t<integer id="db_random_id" value="{new_record_id()}"/>', "\t\t</record>"])


def deleted_persons(out):
    """uids the file deletes."""
    return {int(UID_RE.search(r).group(1)) for r in out
            if f'"property" value="{DELE_ID}"' in r[:400] and 'database_table_type" value="1"' in r[:120]}

"""Reading of the follow-up sheets of the historical archive of Congress (www2).

The sheet gives the proposer, the legislature and the date of each step of a
bill. The old registers print the number without its suffix, and the minutes
sometimes cite it wrongly: the 02949 of 2001 is a bill of the Executive.
"""

import re

# Each proposer that the sheets print, with the suffix of the number of its bills.
SUFFIXES = {
    "congreso": "CR",
    "congreso de la republica": "CR",
    "poder ejecutivo": "PE",
    "corte suprema de justicia": "PJ",
    "gobiernos locales": "GL",
    "municipalidades": "GL",
    "colegios profesionales": "CP",
}

UNID = re.compile(r'<viewentry [^>]*\bunid="(\w+)"')
# The entry of a bill also prints its summary, which can cite the number of a law.
LISTED = re.compile(r"(?:>|&gt;)(\d{5})(?=[/<])")
FIELD = re.compile(r"(Proponente|Legislatura)\s*:[\s.]*([^:]+?)\s*(?=$|\w+\s*:)")
GROUPED = re.compile(r"^Iniciativas? Agrupadas?\s*:(.*)$")
STEP = re.compile(r"^(?:Seguimiento\s*:[\s.]*)?(\d\d)/(\d\d)/(\d{4})\s+(.+)$")

APPROVALS = (
    (re.compile(r"^Aprobad[oa]\b.*insistencia", re.IGNORECASE), "APROBADA LA INSISTENCIA"),
    (re.compile(r"^Aprobado\b\W*Com\w*\.?\s*Permanente", re.IGNORECASE), "APROBADO EN LA COMISIÓN PERMANENTE"),
    (re.compile(r"^Aprobado\b.*\b1ra\b", re.IGNORECASE), "APROBADO EN PRIMERA VOTACIÓN"),
    (re.compile(r"^Aprobado\b.*\b2da\b", re.IGNORECASE), "APROBADO EN SEGUNDA VOTACIÓN"),
    (re.compile(r"^Aprobado\b\W*Pleno\b", re.IGNORECASE), "APROBADO EN EL PLENO"),
    (re.compile(r"^Aprobado(?=$|\s+-)", re.IGNORECASE), "APROBADO"),
    (re.compile(r"^(?:Dispensado|Exonerado)\b.*\b2da\b", re.IGNORECASE), "EXONERADO DE SEGUNDA VOTACIÓN"),
)


def locate(view, number, request):
    """The address of the sheet, or None if the register does not have the number."""
    response = request(f"{view}?ReadViewEntries&StartKey={number:05d}&Count=1").decode("utf-8")
    found, printed = UNID.search(response), LISTED.search(response)
    if not found or not printed or int(printed[1]) != number:
        return None
    return f"{view}/{found[1]}"


def read(rows):
    fields, grouped, approvals = {}, [], []
    for row in rows:
        for field, value in FIELD.findall(row):
            fields.setdefault(field, value)
        if found := GROUPED.match(row):
            grouped.extend(int(number) for number in re.findall(r"\d+", found[1]))
        if found := STEP.match(row):
            day, month, year, step = found.groups()
            state = next((state for form, state in APPROVALS if form.search(step)), None)
            if state:
                approvals.append({"date": f"{year}-{month}-{day}", "state": state, "printed": step})

    year = re.search(r"\b\d{4}\b", fields.get("Legislatura", ""))
    return {
        "suffix": SUFFIXES.get(fields.get("Proponente", "").casefold()),
        "year": int(year[0]) if year else None,
        "grouped": grouped,
        "approvals": approvals,
    }

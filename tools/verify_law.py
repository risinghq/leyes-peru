"""Compare a law with the publication of each act that gave it text, and mark it as verified if nothing is undecided.

The list of publications comes from the acts that the law cites, plus those of
`otras_publicaciones`. If one is not archived the command writes nothing, and
`tools.gather_publications` archives it. What is undecided is printed with its
unit.
"""

import argparse

from laws import comparison, compilation, law_folder, publications

FIRST_FIELDS = ("titulo", "estado", "desde", "contraste")


def reference_of(key):
    """The publications that answer for the text of the law, in the order of the acts."""
    without_publication = comparison.acts_without_publication(key)
    archived = {act: publications.archived(act) for act in publications.paragraphs_by_act(key)}
    if missing := [act for act, capture in archived.items() if not capture and act not in without_publication]:
        raise ValueError(f"{key}: not archived yet: {', '.join(missing)}")

    corrections = filter(None, (publications.archived(f"fe-de-erratas-{act}") for act in archived))
    others = compilation.instrument(key).get("contraste", {}).get("otras_publicaciones", [])
    reference = {"publicaciones": [*filter(None, archived.values()), *corrections, *others]}
    if others:
        reference["otras_publicaciones"] = others
    if without_publication:
        reference["sin_publicacion"] = without_publication
    return reference


def undecided(key):
    decided = comparison.decisions(key)
    for difference, decision in zip(comparison.differences(key), decided):
        if not decision:
            yield difference
    for issue in compilation.reading(key).to_review:
        yield issue.unit, f"{issue.reason}: {issue.annotation}"


def verify(key):
    """Write the record with its reference and return what is still undecided."""
    record = compilation.instrument(key)
    # The comparison reads the same record, so the reference must be in it before the differences are asked.
    record["contraste"] = reference_of(key)
    pending = list(undecided(key))

    record["estado"] = "en revisión" if pending else "verificado"
    fields = (*FIRST_FIELDS, *(field for field in record if field not in FIRST_FIELDS))
    law_folder.save_record(key, {field: record[field] for field in fields if field in record})
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="+", metavar="KEY")

    for key in parser.parse_args().keys:
        pending = verify(key)
        print(f"{key}: {f'{len(pending)} undecided' if pending else 'verified'}")
        for unit, text in pending:
            print(f"  {unit} | {text}")


if __name__ == "__main__":
    main()

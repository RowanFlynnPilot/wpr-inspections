"""The community named in a county address (pure).

The county writes addresses two ways:

    1821 GRAND AV, SCHOFIELD WI 54476
    668 MARATECH AV, MARATHON, WI 54448

`place_of` returns the part between the street and the state: "Schofield",
"Marathon". This is the mailing-address community, which is not always the
municipality a restaurant sits in. The embed labels it that way.

An address that fits neither shape returns None. That facility is still
published and still found by search; it is only absent from the community
filter, and `build.check` lists it.
"""

import re

_ADDRESS = re.compile(
    r"^.+?,\s*(?P<place>[A-Za-z][A-Za-z .'-]*?)(?:,?\s+WI(?:\s+\d{5}(?:-\d{4})?)?)?\s*$")


def place_of(address):
    match = _ADDRESS.match(address.strip())
    if not match:
        return None
    return " ".join(word.capitalize() for word in match.group("place").split())

"""Phase 8 : liste des mots interdits (vocabulaire des formes) et masquage.

Construite a partir des 25 classes retenues (`shape_dataset`), plus les
deux classes fusionnees en phase 3 (`round` -> circle, `changed` ->
changing) puisque ce sont les memes mots vus par un temoin ou un employe
different, plus variantes d'ecriture / formes adjectivales et pluriels.
"""
import re

FORBIDDEN_TERMS = {
    "light": ["light", "lights"],
    "triangle": ["triangle", "triangles", "triangular"],
    "circle": ["circle", "circles", "circular", "round", "rounded"],
    "fireball": ["fireball", "fireballs", "fire ball", "fire balls"],
    "disk": ["disk", "disks", "disc", "discs"],
    "sphere": ["sphere", "spheres", "spherical"],
    "oval": ["oval", "ovals"],
    "formation": ["formation", "formations"],
    "cigar": ["cigar", "cigars", "cigar shaped", "cigar-shaped"],
    "changing": ["changing", "changed", "changes", "change"],
    "flash": ["flash", "flashes", "flashing"],
    "rectangle": ["rectangle", "rectangles", "rectangular"],
    "cylinder": ["cylinder", "cylinders", "cylindrical"],
    "diamond": ["diamond", "diamonds"],
    "chevron": ["chevron", "chevrons"],
    "egg": ["egg", "eggs", "egg shaped", "egg-shaped"],
    "teardrop": ["teardrop", "teardrops", "tear drop", "tear-drop"],
    "cone": ["cone", "cones", "conical"],
    "cross": ["cross", "crosses", "cross shaped", "cross-shaped"],
    "delta": ["delta", "deltas"],
    "crescent": ["crescent", "crescents"],
    "pyramid": ["pyramid", "pyramids", "pyramidal"],
    "flare": ["flare", "flares"],
    "hexagon": ["hexagon", "hexagons", "hexagonal"],
    "dome": ["dome", "domes", "dome shaped", "dome-shaped"],
}

ALL_TERMS = sorted({t for terms in FORBIDDEN_TERMS.values() for t in terms}, key=len, reverse=True)

_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(t) for t in ALL_TERMS) + r")\b",
    re.IGNORECASE,
)


def mask_text(text):
    if not isinstance(text, str):
        return text
    return _PATTERN.sub(" ", text)


def count_forbidden(texts):
    """Compte, apres masquage, combien de relevés contiennent encore un mot interdit."""
    return sum(1 for t in texts if _PATTERN.search(mask_text(t)))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{len(ALL_TERMS)} termes interdits (formes + variantes + pluriels).")
    sample = "A cigar-shaped UFO with flashing lights, round and triangular, changed color."
    print("avant:", sample)
    print("après:", mask_text(sample))

"""Input safeguards added to this release after independent review of candidate a53b8ed. They only refuse invalid input:
no estimate, seed or random draw depends on them. They are NOT part of the code that was run on SWAN."""
from __future__ import annotations

import numpy as np
import pandas as pd


def require_one_encoding(ids, what: str) -> str:
    """The single kind of a column of identifiers: 'integer', 'float' or 'text'. Mixtures (7 and "7") are refused: they may
    be one person or two, and pandas would group and join them apart. Looked at before any conversion to an array."""
    if isinstance(getattr(ids, "dtype", None), pd.CategoricalDtype):
        raise ValueError(f"{what}: categorical identifiers are refused; supply integers or text")
    kinds = set()
    for x in (ids if isinstance(ids, (list, tuple)) else np.asarray(ids, dtype=object).ravel()):
        kinds.add("other" if isinstance(x, (bool, np.bool_)) else "integer" if isinstance(x, (int, np.integer))
                  else "float" if isinstance(x, (float, np.floating)) else "text" if isinstance(x, str) else "other")
    if "other" in kinds:
        raise ValueError(f"{what}: missing identifier or unsupported type")
    if len(kinds) > 1:
        raise ValueError(f"{what}: inconsistent identifier encodings ({', '.join(sorted(kinds))})")
    return kinds.pop() if kinds else "integer"


def canonical_ids(ids, what: str = "person_id") -> np.ndarray:
    """Identifiers as integers, for comparison between frames. One encoding per column, and only encodings that map one to
    one onto integers: integers, integral floats up to 2**53, or text in plain decimal form ("7", not "07" or " 7")."""
    kind, out = require_one_encoding(ids, what), []
    for x in np.asarray(ids, dtype=object).ravel():
        try:
            i = int(x)
            same = str(i) == x if kind == "text" else i == x and (kind == "integer" or abs(i) <= 2 ** 53)
        except (TypeError, ValueError, OverflowError):
            same = False
        if not same:
            raise ValueError(f"{what}: missing, non-integer or ambiguous identifier")
        out.append(i)
    return np.array(out, dtype=object)


def require_unique_visits(rows: pd.DataFrame, what: str) -> None:
    """One row per person and visit. Checked before history is built or adjacent visits are joined. Visits are numbers."""
    key = pd.DataFrame({"person": canonical_ids(rows["person_id"], f"{what}: person_id"),
                        "visit": canonical_ids(rows["visit"], f"{what}: visit")})
    if require_one_encoding(rows["visit"], f"{what}: visit") == "text":
        raise ValueError(f"{what}: visit numbers must be numeric")
    if key.duplicated().any():
        raise ValueError(f"{what}: duplicated person-visit keys")


def require_disjoint(learned_from, rows: pd.DataFrame, what: str) -> None:
    """No person of `rows` may belong to `learned_from`, the people the procedure was learned from."""
    if set(learned_from) & set(canonical_ids(rows["person_id"], f"{what}: person_id")):
        raise ValueError(f"{what}: people used for learning were supplied as unseen people")


def require_aligned(what: str, **vectors) -> None:
    """Labelled vectors (pandas Series) must carry the same unique labels, simple or composite, in the same order.
    Unlabelled vectors are matched by POSITION, which is the caller's responsibility. A mixture of both is refused."""
    labelled = {k: v for k, v in vectors.items() if isinstance(v, pd.Series)}
    if not labelled:
        return
    if len(labelled) < len(vectors):
        raise ValueError(f"{what}: labelled and unlabelled vectors cannot be mixed ({', '.join(vectors)})")
    for k, v in labelled.items():
        missing = any(v.index.get_level_values(n).isna().any() for n in range(v.index.nlevels))     # MultiIndex included
        if missing or not v.index.is_unique:
            raise ValueError(f"{what}: duplicated or missing index labels in {k}")
    first = next(iter(labelled.values())).index
    for k, v in labelled.items():
        if not v.index.equals(first):
            raise ValueError(f"{what}: the index of {k} differs from that of {next(iter(labelled))}")

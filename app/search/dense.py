"""Dense channel (§6.2): scores = V @ q; maximum per family or per occupation. numpy only."""
from __future__ import annotations

import numpy as np


def family_dense(V: np.ndarray, row_family: np.ndarray, q: np.ndarray,
                 row_mask: np.ndarray | None = None) -> np.ndarray:
    """V: (rows, d) unit vectors. row_family: (rows,) family index. q: (d,) unit vector.
    row_mask: optional bool array; False rows are ignored (used to hide Hindi rows for E1)."""
    sims = V @ q
    if row_mask is not None:
        sims = np.where(row_mask, sims, -1.0)
    fam = np.full(int(row_family.max()) + 1, -1.0, dtype=np.float32)
    np.maximum.at(fam, row_family, sims)
    return fam


def occupation_dense(V: np.ndarray, row_occ: np.ndarray, q: np.ndarray, n_occ: int,
                     row_mask: np.ndarray | None = None) -> np.ndarray:
    """Maximum similarity per occupation. Rows with row_occ == -1 (family rows) are ignored;
    occupations with no row score -1."""
    row_occ = np.asarray(row_occ)
    keep = row_occ >= 0
    if row_mask is not None:
        keep &= np.asarray(row_mask, dtype=bool)
    occ = np.full(int(n_occ), -1.0, dtype=np.float32)
    if keep.any():
        sims = V[keep] @ q
        np.maximum.at(occ, row_occ[keep], sims.astype(np.float32))
    return occ

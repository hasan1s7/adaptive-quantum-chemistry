"""Decision certificates for an explicitly supplied finite real-symmetric matrix.

Every binary64 input is interpreted as its exact dyadic rational value.  This
certifies that finite matrix, not its integral-generation error, basis error,
spin restriction, or an experimental molecular energy.  Float eigenvalues and
residual norms are never accepted as proof of a ground-state lower bound.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from time import perf_counter
from typing import Sequence


def rational(value) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (int, str)):
        return Fraction(value)
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("A finite scalar is required")
    return Fraction.from_float(value)


def exact_symmetric_matrix(values: Sequence[Sequence]) -> list[list[Fraction]]:
    n = len(values)
    if not n or any(len(row) != n for row in values):
        raise ValueError("A nonempty square matrix is required")
    matrix = [[rational(x) for x in row] for row in values]
    if any(matrix[i][j] != matrix[j][i] for i in range(n) for j in range(i)):
        raise ValueError("Input must be exactly symmetric; do not silently repair it")
    return matrix


def gershgorin_lower(matrix: Sequence[Sequence[Fraction]]) -> Fraction:
    return min(row[i] - sum((abs(x) for j, x in enumerate(row) if i != j), Fraction())
               for i, row in enumerate(matrix))


def variational_upper(matrix: Sequence[Sequence[Fraction]], vector: Sequence) -> Fraction:
    """Exact Rayleigh quotient of any nonzero vector; no normalization needed."""
    v = [rational(x) for x in vector]
    if len(v) != len(matrix):
        raise ValueError("Dimension mismatch")
    norm = sum((x*x for x in v), Fraction())
    if norm == 0:
        raise ValueError("A nonzero variational vector is required")
    numerator = sum((v[i] * matrix[i][j] * v[j]
                     for i in range(len(v)) for j in range(len(v))), Fraction())
    return numerator / norm


@dataclass
class PositiveDefinitenessCertificate:
    threshold: Fraction
    certified: bool
    method: str
    elapsed_seconds: float
    dimension: int
    lower_bound: Fraction | None = None
    l: list[list[Fraction]] | None = None
    d: list[Fraction] | None = None
    first_nonpositive_pivot: int | None = None


def certify_above(matrix: Sequence[Sequence[Fraction]], threshold,
                  *, allow_ldl: bool = True) -> PositiveDefinitenessCertificate:
    """Prove lambda_min(H)>threshold or return inconclusive.

    Gershgorin costs O(n^2).  The fallback exact-rational LDL has O(n^3)
    arithmetic operations and potentially severe coefficient growth.
    """
    started = perf_counter()
    t = rational(threshold)
    n = len(matrix)
    lower = gershgorin_lower(matrix)
    if lower > t:
        return PositiveDefinitenessCertificate(t, True, "exact_gershgorin",
                    perf_counter()-started, n, lower_bound=lower)
    if not allow_ldl:
        return PositiveDefinitenessCertificate(t, False, "gershgorin_inconclusive",
                    perf_counter()-started, n, lower_bound=lower)
    l = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    d: list[Fraction] = []
    for j in range(n):
        pivot = matrix[j][j] - t - sum((l[j][k]**2*d[k] for k in range(j)), Fraction())
        if pivot <= 0:
            return PositiveDefinitenessCertificate(t, False, "ldl_not_positive",
                    perf_counter()-started, n, lower_bound=lower,
                    first_nonpositive_pivot=j)
        d.append(pivot)
        for i in range(j+1, n):
            l[i][j] = (matrix[i][j] - sum((l[i][k]*l[j][k]*d[k]
                                          for k in range(j)), Fraction())) / pivot
    return PositiveDefinitenessCertificate(t, True, "exact_rational_ldl",
                perf_counter()-started, n, lower_bound=lower, l=l, d=d)


def verify_certificate(matrix: Sequence[Sequence[Fraction]],
                       certificate: PositiveDefinitenessCertificate) -> bool:
    """Reconstruct all matrix entries exactly; independent of LDL recurrence."""
    c = certificate
    n = len(matrix)
    if not c.certified or n != c.dimension:
        return False
    if c.method == "exact_gershgorin":
        return gershgorin_lower(matrix) > c.threshold
    if c.method != "exact_rational_ldl" or c.l is None or c.d is None:
        return False
    if len(c.d) != n or any(x <= 0 for x in c.d):
        return False
    if any(c.l[i][i] != 1 or any(c.l[i][j] != 0 for j in range(i+1,n)) for i in range(n)):
        return False
    for i in range(n):
        for j in range(i+1):
            reconstructed = sum((c.l[i][k]*c.d[k]*c.l[j][k]
                                  for k in range(min(i,j)+1)), Fraction())
            if reconstructed != matrix[i][j] - (c.threshold if i == j else 0):
                return False
    return True


def screen(matrices, variational_vectors, delta, *, allow_ldl=True):
    """Retain every delta-competitive minimum of the explicitly supplied matrices.

    Upper bounds come from feasible vectors for the same target Hilbert space.
    A matrix is discarded only when its certified minimum exceeds min(U)+delta.
    All comparisons are exact.  Unresolved candidates are retained.
    """
    if len(matrices) != len(variational_vectors) or not matrices:
        raise ValueError("One nonzero variational vector per candidate is required")
    tolerance = rational(delta)
    if tolerance < 0:
        raise ValueError("Tolerance cannot be negative")
    upper = [variational_upper(h, v) for h, v in zip(matrices, variational_vectors)]
    threshold = min(upper) + tolerance
    certificates = [certify_above(h, threshold, allow_ldl=allow_ldl) for h in matrices]
    return {"threshold": threshold, "upper": upper,
            "retained": [i for i,c in enumerate(certificates) if not c.certified],
            "certificates": certificates}

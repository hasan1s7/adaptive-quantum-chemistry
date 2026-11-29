"""Exact-integer congruence witnesses for positive definiteness.

The numerical inverse-Cholesky factor is an UNTRUSTED witness proposal. Only
strict Gershgorin margins of the exact integer congruence certify a decision.
"""
from fractions import Fraction
import hashlib
import json
import math
from time import perf_counter
import numpy as np

from exact_spectral_screen import rational, gershgorin_lower


def clear_denominators(matrix):
    scale=1
    for row in matrix:
        for value in row: scale=math.lcm(scale,value.denominator)
    return [[value.numerator*(scale//value.denominator) for value in row] for row in matrix],scale


def shifted_integers(matrix,threshold):
    n=len(matrix);t=rational(threshold)
    return clear_denominators([[matrix[i][j]-(t if i==j else 0) for j in range(n)] for i in range(n)])


def int_hash(matrix):
    return hashlib.sha256(json.dumps([[str(x) for x in row] for row in matrix],separators=(',',':')).encode()).hexdigest()


def margins(matrix):
    return [row[i]-sum(abs(x) for j,x in enumerate(row) if j!=i) for i,row in enumerate(matrix)]


def certify(matrix,threshold):
    start=perf_counter();n=len(matrix);t=rational(threshold)
    lower=gershgorin_lower(matrix)
    result=dict(certified=False,method='unresolved',dimension=n,
        threshold_numerator=str(t.numerator),threshold_denominator=str(t.denominator),
        gershgorin_lower_numerator=str(lower.numerator),gershgorin_lower_denominator=str(lower.denominator))
    if lower>t:
        result.update(certified=True,method='exact_gershgorin',seconds=perf_counter()-start)
        return result
    numerical_start=perf_counter()
    try:
        approximate=np.asarray([[float(matrix[i][j]-(t if i==j else 0)) for j in range(n)] for i in range(n)])
        lower_factor=np.linalg.cholesky(approximate)
        q=np.linalg.solve(lower_factor,np.eye(n))
        if not np.isfinite(q).all():raise ValueError('Nonfinite numerical witness')
    except (np.linalg.LinAlgError,ValueError,OverflowError):
        result.update(method='numerical_witness_unavailable',seconds=perf_counter()-start,
                      numerical_witness_seconds=perf_counter()-numerical_start)
        return result
    numerical_seconds=perf_counter()-numerical_start
    exact_start=perf_counter()
    a_int,a_scale=shifted_integers(matrix,t)
    q_exact=[[Fraction.from_float(float(x)) for x in row] for row in q]
    q_int,q_scale=clear_denominators(q_exact)
    qa=np.asarray(q_int,dtype=object)@np.asarray(a_int,dtype=object)
    b=(qa@np.asarray(q_int,dtype=object).T).tolist()
    if any(b[i][j]!=b[j][i] for i in range(n) for j in range(i)):
        raise ArithmeticError('Exact congruence symmetry failed')
    row_margins=margins(b)
    if not all(x>0 for x in row_margins):
        result.update(method='exact_congruence_inconclusive',seconds=perf_counter()-start,
                      numerical_witness_seconds=numerical_seconds,exact_congruence_seconds=perf_counter()-exact_start)
        return result
    result.update(certified=True,method='exact_integer_congruence',
        a_denominator_scale=str(a_scale),q_denominator_scale=str(q_scale),
        q_integer=[[str(x) for x in row] for row in q_int],strict_row_margins=[str(x) for x in row_margins],
        a_integer_sha256=int_hash(a_int),b_integer_sha256=int_hash(b),q_integer_sha256=int_hash(q_int),
        min_scaled_margin=float(Fraction(min(row_margins),a_scale*q_scale*q_scale)),
        largest_integer_bits=max(abs(x).bit_length() for row in b for x in row),
        numerical_witness_seconds=numerical_seconds,exact_congruence_seconds=perf_counter()-exact_start,
        seconds=perf_counter()-start)
    return result


def verify(matrix,proof):
    """Independent Python-integer association A*(Q^T), then Q*(A*Q^T).

    Does not use Cholesky, inverse accuracy, NumPy matrix multiplication, or the
    proposed congruence's stored diagonal-dominance margins as assumptions.
    """
    if not proof.get('certified'):return False
    n=len(matrix)
    if proof.get('dimension')!=n:return False
    t=Fraction(int(proof['threshold_numerator']),int(proof['threshold_denominator']))
    if proof['method']=='exact_gershgorin':return gershgorin_lower(matrix)>t
    if proof['method']!='exact_integer_congruence':return False
    try:
        q=[[int(x) for x in row] for row in proof['q_integer']]
        if len(q)!=n or any(len(row)!=n for row in q):return False
        q_scale=int(proof['q_denominator_scale'])
        if q_scale<=0:return False
        a,a_scale=shifted_integers(matrix,t)
        if str(a_scale)!=proof['a_denominator_scale'] or int_hash(a)!=proof['a_integer_sha256']:return False
        if int_hash(q)!=proof['q_integer_sha256']:return False
        aq=[[sum(a[i][k]*q[j][k] for k in range(n)) for j in range(n)] for i in range(n)]
        b=[[sum(q[i][k]*aq[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
        if int_hash(b)!=proof['b_integer_sha256']:return False
        actual=margins(b)
        return all(x>0 for x in actual) and [str(x) for x in actual]==proof['strict_row_margins']
    except (KeyError,ValueError,TypeError,ZeroDivisionError):
        return False

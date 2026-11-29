"""Independent LP feasibility and invariant checks for the graph certificate."""
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
from scipy.optimize import linprog

from relative_energy_certificate import DifferenceBounds, InconsistentBounds, unique_reference_calls_if_verify


def lp_possible(graph, candidate, delta):
    # Independent formulation: direct linear inequalities, not path closure.
    inequalities, upper = [], []
    for u, v, w in graph.edges:
        row = np.zeros(graph.node_count)
        row[v] += 1
        row[u] -= 1
        inequalities.append(row)
        upper.append(w)
    for j in graph.candidate_nodes:
        row = np.zeros(graph.node_count)
        row[candidate] += 1
        row[j] -= 1
        inequalities.append(row)
        upper.append(delta)
    gauge = np.zeros((1, graph.node_count))
    gauge[0, graph.anchor_node if graph.anchor_node is not None else 0] = 1
    result = linprog(np.zeros(graph.node_count), A_ub=np.array(inequalities),
                     b_ub=np.array(upper), A_eq=gauge, b_eq=np.zeros(1),
                     bounds=[(None, None)] * graph.node_count, method='highs')
    if result.status not in [0, 2]:
        raise AssertionError(f'Unexpected LP solver status {result.status}: {result.message}')
    return result.success


def run():
    rng = random.Random(20261129)
    comparisons = 0
    witness_checks = 0
    for repetition in range(160):
        n = rng.randrange(2, 9)
        truth = [rng.uniform(-2, 2) for _ in range(n)]
        edges = []
        for i in range(n):
            for j in range(n):
                if i != j and rng.random() < .43:
                    edges.append((i, j, truth[j] - truth[i] + rng.uniform(0, .8)))
        graph = DifferenceBounds.create(n, edges)
        delta = rng.choice([0.0, .02, .2, .5])
        base = graph.retention_certificate(delta)
        # One absolute observation only fixes a previously free global energy zero.
        one = graph.with_absolute_observation(0, truth[0])
        assert one.retention_certificate(delta)['retained_nodes'] == base['retained_nodes']
        # Shift every subsequently observed absolute reference by the same constant.
        shifted = graph.with_absolute_observation(0, truth[0] + 123.45)
        order = list(range(1, n))
        rng.shuffle(order)
        for i in order:
            one = one.with_absolute_observation(i, truth[i])
            shifted = shifted.with_absolute_observation(i, truth[i] + 123.45)
            actual = one.retention_certificate(delta)
            assert actual['retained_nodes'] == shifted.retention_certificate(delta)['retained_nodes']
            assert set(actual['retained_nodes']) <= set(base['retained_nodes'])
            true_near = {j for j in range(n) if truth[j] <= min(truth) + delta + 1e-10}
            assert true_near <= set(actual['retained_nodes'])
        assert set(one.retention_certificate(delta)['retained_nodes']) == true_near
        for i in range(n):
            retained = i in base['retained_nodes']
            assert retained == lp_possible(graph, i, delta), (repetition, i)
            comparisons += 1
            if retained:
                witness = graph.competitiveness_witness(i, delta)
                assert all(witness[v] - witness[u] <= w + 1e-9 for u, v, w in edges)
                assert witness[i] <= min(witness[j] for j in range(n)) + delta + 1e-9
                witness_checks += 1
    # Explicit rejection of conflicting cycles, rather than vacuous certification.
    bad = DifferenceBounds.create(2, [(0, 1, -1), (1, 0, -1)])
    try:
        bad.retention_certificate(.02)
    except InconsistentBounds:
        pass
    else:
        raise AssertionError('Negative cycle accepted')
    # An anchor at energy zero is not a competing molecular candidate.
    low = DifferenceBounds.create(2, []).with_absolute_observation(0, -100).with_absolute_observation(1, -99)
    high = DifferenceBounds.create(2, []).with_absolute_observation(0, 100).with_absolute_observation(1, 101)
    assert low.retention_certificate(.02)['retained_nodes'] == [0]
    assert high.retention_certificate(.02)['retained_nodes'] == [0]
    # Boundary-inclusive retention and accounting for queries outside a shortlist.
    boundary = DifferenceBounds.create(2, []).with_absolute_observation(0, 0).with_absolute_observation(1, .02)
    assert boundary.retention_certificate(.02)['retained_nodes'] == [0, 1]
    assert unique_reference_calls_if_verify([0, 2], [0, 1]) == dict(queries_already_purchased=2, unqueried_retained=1, total_unique_reference_calls=3)
    return dict(status='passed',seed=20261129,random_feasible_graphs=160,
                independent_LP_candidate_feasibility_comparisons=comparisons,
                explicit_possible_energy_witnesses_checked=witness_checks,
                additional_checks=['first-query gauge invariance','global energy-origin shift invariance','adaptive query retention safety conditional on initial bounds','full-query exact set','negative-cycle rejection','auxiliary anchor exclusion','inclusive tolerance boundary','unique-query accounting'],
                interpretation='Numerical validation of an implementation of standard difference-constraint theory, not new chemistry or empirical uncertainty calibration')


if __name__ == '__main__':
    result = run()
    Path(__file__).with_name('theory_verification.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))

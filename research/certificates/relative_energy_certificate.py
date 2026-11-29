"""Conditional certificates for finite-pool relative-energy screening.

This is an application of standard difference-constraint/shortest-path methods,
not a new shortest-path algorithm or a learned uncertainty calibration method.
An edge (u, v, w) asserts E[v] - E[u] <= w. The caller is responsible for
justifying simultaneous validity of the supplied bounds. This module never
reads hidden reference energies.
"""
from dataclasses import dataclass
import math
from typing import Optional


class InconsistentBounds(ValueError):
    """The asserted energy bounds have a negative cycle."""


@dataclass(frozen=True)
class DifferenceBounds:
    node_count: int
    edges: tuple
    candidate_nodes: tuple
    anchor_node: Optional[int] = None

    @classmethod
    def create(cls, node_count, edges, candidate_nodes=None):
        candidates = tuple(range(node_count)) if candidate_nodes is None else tuple(candidate_nodes)
        return cls(node_count, tuple(tuple(e) for e in edges), candidates)

    def _validate(self):
        if self.node_count < 1 or not self.candidate_nodes:
            raise ValueError('At least one node and candidate are required')
        if len(set(self.candidate_nodes)) != len(self.candidate_nodes):
            raise ValueError('Candidate nodes must be unique')
        if any(not isinstance(i, int) or not 0 <= i < self.node_count for i in self.candidate_nodes):
            raise ValueError('Candidate node outside graph')
        if self.anchor_node in self.candidate_nodes:
            raise ValueError('The auxiliary energy-zero anchor is not a candidate')
        for u, v, w in self.edges:
            if not isinstance(u, int) or not isinstance(v, int) or not 0 <= u < self.node_count or not 0 <= v < self.node_count or not math.isfinite(w):
                raise ValueError('Edges require valid node indices and finite weights')

    def closure(self, numerical_tolerance=1e-10):
        # NaN makes both the feasibility and retention comparisons false; without
        # this check even a feasible one-candidate graph can exclude its only
        # candidate. Numerical uncertainty must never silently become a proof.
        if not math.isfinite(numerical_tolerance) or numerical_tolerance < 0:
            raise ValueError('Numerical tolerance must be finite and nonnegative')
        self._validate()
        n = self.node_count
        distances = [[math.inf] * n for _ in range(n)]
        next_hop = [[None] * n for _ in range(n)]
        for i in range(n):
            distances[i][i] = 0.0
            next_hop[i][i] = i
        for u, v, upper in self.edges:
            if upper < distances[u][v]:
                distances[u][v] = float(upper)
                next_hop[u][v] = v
        for k in range(n):
            for i in range(n):
                if not math.isfinite(distances[i][k]):
                    continue
                for j in range(n):
                    through = distances[i][k] + distances[k][j]
                    # Avoid turning roundoff in exact zero-sum reference cycles
                    # into self-looping predecessor paths after an energy shift.
                    if through < distances[i][j] - numerical_tolerance:
                        distances[i][j] = through
                        next_hop[i][j] = next_hop[i][k]
        if any(distances[i][i] < -numerical_tolerance for i in range(n)):
            raise InconsistentBounds('Negative cycle: no energy vector satisfies all asserted bounds')
        return distances, next_hop

    def with_absolute_observation(self, candidate, energy, halfwidth=0.0):
        if candidate not in self.candidate_nodes:
            raise ValueError('Only candidate energies may be observed')
        if not math.isfinite(energy) or not math.isfinite(halfwidth) or halfwidth < 0:
            raise ValueError('Observation and nonnegative uncertainty must be finite')
        anchor = self.node_count if self.anchor_node is None else self.anchor_node
        n = self.node_count + (self.anchor_node is None)
        added = ((anchor, candidate, energy + halfwidth),
                 (candidate, anchor, -energy + halfwidth))
        return DifferenceBounds(n, self.edges + added, self.candidate_nodes, anchor)

    def retention_certificate(self, delta, numerical_tolerance=1e-10):
        if not math.isfinite(delta) or delta < 0:
            raise ValueError('Competitiveness tolerance must be finite and nonnegative')
        distances, next_hop = self.closure(numerical_tolerance)
        retained, excluded = [], []
        for i in self.candidate_nodes:
            competitor = min(self.candidate_nodes, key=lambda j: distances[i][j])
            shortest = distances[i][competitor]
            if shortest >= -delta - numerical_tolerance:
                retained.append(i)
                continue
            path = [i]
            cursor = i
            while cursor != competitor:
                cursor = next_hop[cursor][competitor]
                if cursor is None or len(path) > self.node_count:
                    raise InconsistentBounds('Could not reconstruct a finite exclusion certificate')
                path.append(cursor)
            excluded.append(dict(candidate=i, competitor=competitor,
                                 lower_relative_gap=-shortest, path=path,
                                 bound=shortest))
        return dict(retained_nodes=retained, exclusions=excluded, delta=delta,
                    validity='Conditional on simultaneous validity of all supplied bounds',
                    auxiliary_anchor_is_candidate=False)

    def competitiveness_witness(self, candidate, delta, numerical_tolerance=1e-10):
        """Return an admissible energy vector making a retained node delta-optimal.

        The witness is a logically possible vector, not a prediction or an
        unqueried reference measurement. A rejected candidate raises
        InconsistentBounds through the augmented negative-cycle check.
        """
        if candidate not in self.candidate_nodes or delta < 0 or not math.isfinite(delta):
            raise ValueError('Invalid candidate or tolerance')
        extra = tuple((j, candidate, delta) for j in self.candidate_nodes)
        augmented = DifferenceBounds(self.node_count, self.edges + extra,
                                     self.candidate_nodes, self.anchor_node)
        distances, _ = augmented.closure(numerical_tolerance)
        # Shortest distances from a virtual source with a zero edge to every node.
        energy = [min(distances[u][v] for u in range(self.node_count))
                  for v in range(self.node_count)]
        zero = energy[self.anchor_node] if self.anchor_node is not None else energy[self.candidate_nodes[0]]
        return [x - zero for x in energy]


def unique_reference_calls_if_verify(queried, retained):
    """Unit-cost successful lookups: already queried union retained candidates.

    Does not include failed attempts, retries, unequal job times, or policy cost.
    """
    q, r = set(queried), set(retained)
    return dict(queries_already_purchased=len(q),
                unqueried_retained=len(r - q),
                total_unique_reference_calls=len(q | r))

"""Adversarial replay of frozen energy screens; no electronic calculations.

The central falsification is exact policy equivalence: complete ensemble-max
difference bounds obey the triangle inequality, so graph closure adds no
information before extra observations. Compare against unanimous dominance.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'certificates'))
from relative_energy_certificate import DifferenceBounds

EXPECTED_OXIDE = {
    'pools.json': '5df42bcf47136e06760ef778b44fe23f0f4758588e118acfad8ba74b8216984d',
    'references_private.json': '2be30b72c817e90f1c17456983aa99c7e4db6fdbf7d80cf9f334f4dc614f4e19',
    'split_assignments.json': 'f1a8c2a986ee9d9fdf9786a14005ef921439c8c6b34b00ff7c34fc9395297093',
    'preregistered_protocol.json': '87131d320f5ac184a30a73170ca7a8160c35b236df30550e11e387e23c42b273',
}
EXPECTED_QUANTUM = '3779bf115393f317370136b7faca8ef12a7a2b6979a0c8a50d94fafab19fe5cd'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def screen(ids, predictions, model_names, delta, eps):
    """Reference-free policy boundary. predictions is candidate by model."""
    if (not ids or len(set(ids)) != len(ids) or len(predictions) != len(ids)
            or not model_names or len(set(model_names)) != len(model_names)
            or not math.isfinite(delta) or delta < 0
            or not math.isfinite(eps) or eps < 0):
        raise ValueError('Invalid screen specification')
    if any(len(p) != len(model_names) or not all(math.isfinite(x) for x in p)
           for p in predictions):
        raise ValueError('Invalid prediction matrix')
    n, m = len(ids), len(model_names)
    columns = [[predictions[i][k] for i in range(n)] for k in range(m)]
    keep = {}
    window_sets = []
    for k, name in enumerate(model_names):
        col = columns[k]
        rank = sorted(range(n), key=lambda i: (col[i], ids[i]))
        keep[f'{name}_top1'] = set(rank[:1])
        keep[f'{name}_top2'] = set(rank[:2])
        window = {i for i in range(n) if col[i] <= min(col) + delta + eps}
        keep[f'{name}_window'] = window
        window_sets.append(window)
    mean = [statistics.mean(p) for p in predictions]
    centered = [[predictions[i][k] - min(columns[k]) for k in range(m)] for i in range(n)]
    median = [statistics.median(p) for p in centered]
    keep['mean_window'] = {i for i in range(n) if mean[i] <= min(mean) + delta + eps}
    keep['median_centered_window'] = {i for i in range(n) if median[i] <= min(median) + delta + eps}
    keep['union_window'] = set.union(*window_sets)
    keep['unanimous_dominance'] = {
        i for i in range(n)
        if not any(all(predictions[i][k] - predictions[j][k] > delta + eps
                       for k in range(m)) for j in range(n))
    }
    weights = [[max(predictions[v][k] - predictions[u][k] for k in range(m))
                for v in range(n)] for u in range(n)]
    graph = DifferenceBounds.create(n, [(u, v, weights[u][v])
                                       for u in range(n) for v in range(n) if u != v])
    closure, _ = graph.closure(eps)
    cert = graph.retention_certificate(delta, eps)
    keep['difference_graph'] = set(cert['retained_nodes'])
    keep['full'] = set(range(n))
    assert keep['difference_graph'] == keep['unanimous_dominance']
    assert keep['union_window'] <= keep['difference_graph']
    return keep, {
        'closure_max_change': max(abs(weights[u][v] - closure[u][v])
                                  for u in range(n) for v in range(n)),
        'graph_equals_unanimous_dominance': True,
        'union_subset_graph': True,
        'graph_additions_beyond_union': [ids[i] for i in sorted(keep['difference_graph'] - keep['union_window'])],
        'certificate': cert,
    }


def evaluate(pool, delta, eps):
    ids, predictions, ref = pool['ids'], pool['predictions'], pool['reference']
    sets, diag = screen(ids, predictions, pool['models'], delta, eps)
    if len(ref) != len(ids) or not all(math.isfinite(y) for y in ref):
        raise ValueError('Reference roster invalid')
    competitive = {i for i, y in enumerate(ref) if y <= min(ref) + delta + eps}
    exact = {i for i, y in enumerate(ref) if y <= min(ref) + eps}
    rows = []
    for name, retained in sets.items():
        rows.append({
            'pool': pool['pool'], 'group': pool['group'], 'split': pool['split'],
            'delta': delta, 'unit': pool['unit'], 'policy': name,
            'n': len(ids), 'retained': len(retained), 'competitive': len(competitive),
            'competitive_retained': len(retained & competitive),
            'any_success': bool(retained & competitive),
            'exact_minimum_retained': bool(retained & exact),
            'complete_retention': competitive <= retained,
            'retained_ids': [ids[i] for i in sorted(retained)],
            'missed_competitive_ids': [ids[i] for i in sorted(competitive - retained)],
        })
    return rows, dict(pool=pool['pool'], delta=delta, **diag)


def aggregate(rows):
    out = {}
    for policy in dict.fromkeys(r['policy'] for r in rows):
        rs = [r for r in rows if r['policy'] == policy]
        out[policy] = {
            'pools': len(rs), 'candidates': sum(r['n'] for r in rs),
            'retained': sum(r['retained'] for r in rs),
            'competitive': sum(r['competitive'] for r in rs),
            'competitive_retained': sum(r['competitive_retained'] for r in rs),
            'any_success_pools': sum(r['any_success'] for r in rs),
            'exact_minimum_pools': sum(r['exact_minimum_retained'] for r in rs),
            'complete_retention_pools': sum(r['complete_retention'] for r in rs),
            'groups_with_miss': len({r['group'] for r in rs if not r['complete_retention']}),
        }
    return out


def load_oxide(root):
    root = Path(root)
    seal = json.loads((root / 'preparation_seal.json').read_text())
    for name, expected in EXPECTED_OXIDE.items():
        if digest(root / name) != expected or seal[name] != expected:
            raise ValueError(f'Frozen input hash mismatch: {name}')
    pools = json.loads((root / 'pools.json').read_text())
    labels = json.loads((root / 'references_private.json').read_text())
    groups = json.loads((root / 'split_assignments.json').read_text())
    protocol = json.loads((root / 'preregistered_protocol.json').read_text())
    if (labels['unit'] != 'eV/atom' or labels['protocol_id'] != protocol['protocol_id']
            or protocol['tolerance_eV_atom'] != 0.020):
        raise ValueError('Changed units, protocol or operating point')
    normalized = []
    for p in pools:
        cs = p['candidates']
        if len(cs) != p['candidate_count'] or groups[p['group_id']] != p['split']:
            raise ValueError('Changed cohort or partition')
        normalized.append(dict(pool=p['pool_id'], group=p['group_id'], split=p['split'],
                               unit='eV/atom', models=['MACE', 'CHGNet', 'M3GNet'],
                               ids=[c['candidate_id'] for c in cs],
                               predictions=[c['predictions_eV_atom'] for c in cs],
                               reference=[labels['labels'][c['candidate_id']] for c in cs]))
    ids = [i for p in normalized for i in p['ids']]
    assert len(set(ids)) == len(ids) == 367 and len(normalized) == 103
    assert set(ids) == set(labels['labels']) and len({p['group'] for p in normalized}) == 93
    return normalized


def load_quantum(path):
    if digest(path) != EXPECTED_QUANTUM:
        raise ValueError('Frozen quantum input hash mismatch')
    study = json.loads(Path(path).read_text())
    rows = {(r['geometry_id'], r['method']): r for r in study['records']}
    assert len(rows) == 215 and all(r['converged'] for r in rows.values())
    normalized = []
    models = ['PBE', 'PBE0', 'B3LYP']
    for panel in study['curves']:
        ids = [p['geometry_id'] for p in panel['points']]
        # Model-specific shifts are removed only for numerical conditioning.
        # None of the screen functions sees any FCI reference energy or anchor.
        anchors = [rows[(ids[0], m)]['energy_hartree'] for m in models]
        normalized.append(dict(pool=panel['panel_id'], group=panel['system'],
                               split='exposed_development', unit='Hartree', models=models,
                               ids=ids, predictions=[[rows[(i, m)]['energy_hartree'] - anchors[k]
                                                     for k, m in enumerate(models)] for i in ids],
                               reference=[rows[(i, 'FCI')]['energy_hartree'] for i in ids]))
    return normalized, study['execution_accounting']


def run(oxide_root, quantum_path):
    oxide = load_oxide(oxide_root)
    quantum, cost = load_quantum(quantum_path)
    oxrows, qrows, diags = [], [], []
    for p in oxide:
        rs, diag = evaluate(p, 0.020, 1e-12)
        oxrows.extend(rs); diags.append(diag)
    for delta in (0.0, 0.001, 0.005):
        for p in quantum:
            rs, diag = evaluate(p, delta, 1e-10)
            qrows.extend(rs); diags.append(diag)
    dft_seconds = sum(cost['primary_original_method_workflow_seconds'][m] for m in ('PBE', 'PBE0', 'B3LYP'))
    ref_seconds = cost['primary_and_retry_reference_rhf_fci_work_seconds']
    return {
        'analysis_id': 'erkidu-competitive-referee-v1', 'evidence_kind': 'diagnostic',
        'fresh_dft_jobs': 0, 'fresh_force_jobs': 0, 'new_mlip_inferences': 0,
        'source_sha256': digest(__file__), 'protocol_sha256': digest(Path(__file__).with_name('analysis_protocol.json')),
        'inputs': dict(oxide=EXPECTED_OXIDE, quantum=digest(quantum_path)),
        'oxide': {
            'summary': {s: aggregate([r for r in oxrows if s == 'all' or r['split'] == s])
                        for s in ['all', 'train', 'calibration', 'test', 'shift_li']},
            'rows': oxrows,
        },
        'quantum': {
            'summary': {str(delta): aggregate([r for r in qrows if r['delta'] == delta])
                        for delta in (0.0, 0.001, 0.005)},
            'rows': qrows,
        },
        'equivalence': {'pool_operating_points': len(diags),
                        'all_graph_equal_unanimous': all(d['graph_equals_unanimous_dominance'] for d in diags),
                        'max_closure_change': max(d['closure_max_change'] for d in diags),
                        'traces': diags},
        'recorded_cost_diagnostic': {
            'three_dft_workflow_seconds': dft_seconds,
            'complete_rhf_fci_reference_workflow_seconds_including_retries_and_diagnostics': ref_seconds,
            'ratio': dft_seconds/ref_seconds,
            'interpretation': 'Archived measured components, not new timing or a universal scaling claim. Surrogate workflows alone exceed full reference workflows on these tiny panels.'
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--oxide-root', type=Path, required=True)
    p.add_argument('--quantum-study', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    report = run(a.oxide_root, a.quantum_study)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x') as f:
        json.dump(report, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps({'oxide': report['oxide']['summary']['all'],
                      'quantum': report['quantum']['summary'],
                      'equivalence_checks': report['equivalence']['pool_operating_points'],
                      'cost': report['recorded_cost_diagnostic']}, indent=2))


if __name__ == '__main__':
    main()

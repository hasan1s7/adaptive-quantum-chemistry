#!/usr/bin/env python3
"""Exposed-cohort screening audit and bounded synthetic acquisition experiment.

Standard-library only. This is retrospective analysis plus simulation, not DFT.
Policy code receives bounds/predictions and previously purchased labels only.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import mean, pstdev

MODELS = ("mace", "chgnet", "m3gnet")
POLICIES = ("boundary", "widest", "cheap_top", "random")
BUDGETS = (0, 1, 2, 4, 8)
TOL = 1e-12

@dataclass
class PolicyState:
    centers: list[float]
    lower: list[float]
    upper: list[float]
    queried: set[int]
    delta: float
    observed_coverage_breach: bool = False

def retained(state: PolicyState) -> list[int]:
    """Conservative set. An observed bound violation triggers retain-all fallback."""
    if state.observed_coverage_breach:
        return list(range(len(state.lower)))
    cutoff = min(state.upper) + state.delta
    return [i for i, lo in enumerate(state.lower) if lo <= cutoff + TOL]

def hypothetical_survivors(state: PolicyState, i: int) -> float:
    """Expected survivor count under a HYPOTHETICAL uniform label in [Li,Ui].

    A policy scoring assumption, not empirical expected value of information.
    Integrates the exact count after one interval collapse. No hidden label enters.
    """
    lo, hi = state.lower[i], state.upper[i]
    width = hi-lo
    other_upper = min((u for j,u in enumerate(state.upper) if j != i), default=math.inf)
    if width <= TOL:
        tmp = PolicyState(state.centers, state.lower.copy(), state.upper.copy(), set(state.queried), state.delta)
        tmp.lower[i] = tmp.upper[i] = lo
        return float(len(retained(tmp)))
    # Queried candidate survives iff y <= min(U_other)+delta.
    total = min(1.0, max(0.0, (other_upper + state.delta - lo)/width))
    for j, lower in enumerate(state.lower):
        if j == i:
            continue
        threshold = lower - state.delta
        if other_upper + TOL < threshold:
            continue
        # Other candidate survives iff y >= L_j-delta.
        total += min(1.0, max(0.0, (hi-threshold)/width))
    return total

def choose_query(state: PolicyState, policy: str, rng: random.Random) -> int:
    """The only acquisition entry point. It has no reference-data parameter."""
    available = [i for i in range(len(state.centers)) if i not in state.queried]
    if not available:
        raise ValueError("No unqueried candidates")
    if policy == "boundary":
        return min(available, key=lambda i: (round(hypothetical_survivors(state, i),12), state.centers[i], i))
    if policy == "widest":
        return min(available, key=lambda i: (-round(state.upper[i]-state.lower[i],12), state.centers[i], i))
    if policy == "cheap_top":
        return min(available, key=lambda i: (state.centers[i], i))
    if policy == "random":
        return rng.choice(available)
    raise ValueError(policy)

class ExactOracle:
    """Evaluator-only oracle. Budgeted lookups return energies in the SAME frame."""
    def __init__(self, labels: list[float], budget: int):
        self._labels = tuple(labels)
        self.budget = budget
        self.calls = []
    def query(self, index: int) -> float:
        if len(self.calls) >= self.budget:
            raise RuntimeError("Query budget exhausted")
        if index in self.calls:
            raise RuntimeError("Duplicate query")
        self.calls.append(index)
        return self._labels[index]

def update(state: PolicyState, i: int, y: float) -> None:
    if not state.lower[i]-TOL <= y <= state.upper[i]+TOL:
        state.observed_coverage_breach = True
    state.lower[i] = state.upper[i] = y
    state.queried.add(i)

def score_retention(labels: list[float], keep: list[int], delta: float) -> dict:
    best = min(labels)
    competitive = {i for i,y in enumerate(labels) if y <= best+delta+TOL}
    chosen = set(keep)
    return {
        "retained": len(chosen),
        "competitive": len(competitive),
        "retained_competitive": len(chosen & competitive),
        "full_retention": competitive <= chosen,
        "acceptable_candidate_presence": bool(competitive & chosen),
        "winner_retention": any(labels[i] <= best+TOL for i in chosen),
        "missed_ids": sorted(competitive-chosen),
    }

def aggregate_observed(records: list[dict]) -> dict:
    n = len(records)
    candidates = sum(r["candidates"] for r in records)
    kept = sum(r["retained"] for r in records)
    comp = sum(r["competitive"] for r in records)
    hit = sum(r["retained_competitive"] for r in records)
    full = sum(r["full_retention"] for r in records)
    winner = sum(r["winner_retention"] for r in records)
    acceptable = sum(r["acceptable_candidate_presence"] for r in records)
    return {"pools":n,"candidates":candidates,"retained":kept,
        "retained_fraction":kept/candidates,"full_retention_pools":full,
        "full_retention_rate":full/n,"winner_retention_pools":winner,
        "winner_retention_rate":winner/n,"competitive_candidates":comp,
        "acceptable_candidate_presence_pools":acceptable,"acceptable_candidate_presence_rate":acceptable/n,
        "retained_competitive_candidates":hit,"competitive_recall":hit/comp,
        "excluded_competitive_candidates":comp-hit}

def observed_frontiers(pools: list[dict], labels: dict, delta: float) -> dict:
    prepared = []
    for p in pools:
        cs = p["candidates"]
        pred = [[float(c["predictions_eV_atom"][m]) for c in cs] for m in range(3)]
        gaps = [[y-min(v) for y in v] for v in pred]
        prepared.append({"pool":p,"labels":[labels[c["candidate_id"]] for c in cs],"gaps":gaps})
    configs = [("retain_all",None,None,None)]
    max_k = max(len(p["candidates"]) for p in pools)
    for m in range(3):
        configs += [("top_k",m,k,None) for k in range(1,max_k+1)]
        events = sorted({0.0} | {x for p in prepared for x in p["gaps"][m]})
        configs += [("model_window",m,None,w) for w in events]
    events = sorted({0.0} | {min(p["gaps"][m][i] for m in range(3)) for p in prepared for i in range(len(p["labels"]))})
    configs += [("union_window",None,None,w) for w in events]
    rows = []
    for family,m,k,w in configs:
        records = []
        for p in prepared:
            n = len(p["labels"])
            if family == "retain_all":
                keep = list(range(n))
            elif family == "top_k":
                keep = sorted(range(n), key=lambda i: (p["gaps"][m][i],p["pool"]["candidates"][i]["candidate_id"]))[:k]
            elif family == "model_window":
                keep = [i for i in range(n) if p["gaps"][m][i] <= w+TOL]
            else:
                keep = [i for i in range(n) if min(p["gaps"][j][i] for j in range(3)) <= w+TOL]
            records.append(dict(score_retention(p["labels"], keep, delta), candidates=n, split=p["pool"]["split"]))
        name = family if family == "retain_all" else f"{family}:{MODELS[m] if m is not None else 'all'}:{k if k is not None else format(w,'.12g')}"
        splits = {"all":aggregate_observed(records)}
        for split in sorted({x["split"] for x in records}):
            splits[split] = aggregate_observed([r for r in records if r["split"]==split])
        rows.append({"policy":name,"family":family,"model":MODELS[m] if m is not None else None,"k":k,"window_eV_atom":w,"by_split":splits})
    pairs = {(r["by_split"]["all"]["retained"],r["by_split"]["all"]["full_retention_pools"]) for r in rows}
    frontier = {p for p in pairs if not any(c<=p[0] and s>=p[1] and (c<p[0] or s>p[1]) for c,s in pairs)}
    for row in rows:
        row["pareto"] = (row["by_split"]["all"]["retained"],row["by_split"]["all"]["full_retention_pools"]) in frontier
    cases = []
    for p in prepared:
        i = min(range(len(p["labels"])),key=lambda i:p["gaps"][2][i])
        s = score_retention(p["labels"],[i],delta)
        if s["winner_retention"] and not s["full_retention"]:
            cases.append({"pool_id":p["pool"]["pool_id"],"split":p["pool"]["split"],"candidates":len(p["labels"]),"competitive":s["competitive"],"model":"m3gnet","selected_candidate":p["pool"]["candidates"][i]["candidate_id"],"missed_candidate_ids":[p["pool"]["candidates"][j]["candidate_id"] for j in s["missed_ids"]]})
    return {"cohort":{"pools":len(pools),"candidates":sum(len(p["candidates"]) for p in pools),"chemical_systems":len({p['group_id'] for p in pools}),"delta_eV_atom":delta,"configurations":len(rows),"pool_policy_evaluations":len(rows)*len(pools),"max_pool_size":max_k},"frontiers":rows,"illustrative_cases":cases,"interpretation":"Every attainable common model-gap threshold and top-k cutoff is enumerated from predictions, then scored on exposed references. Frontier selection is retrospective development analysis; no threshold is validated or promoted. Retained counts are shortlist workload, not measured DFT savings. Existing split names are provenance labels, not fresh holdouts."}

def generate_case(rng: random.Random, mechanism: str, n: int = 16) -> dict:
    base = [0.0,0.010,0.020]+[rng.uniform(0.03,0.25) for _ in range(n-3)]
    rng.shuffle(base)
    true_energy, centers, radii, spreads, force_errors, curvature_errors = [],[],[],[],[],[]
    for base_energy in base:
        q = rng.uniform(0.2,0.9)
        k = 0.15
        noise_bound = 0.002
        noise = [rng.uniform(-noise_bound,noise_bound) for _ in range(3)]
        if mechanism == "offset":
            bound = rng.choice([0.015,0.040,0.090])
            shared_error = rng.uniform(-bound,bound)
            truth = base_energy
            predictions = [truth+shared_error+e for e in noise]
            force_error = curvature_error = 0.0
        else:
            relative_bound = rng.choice([0.2,0.5,0.9])
            eta = rng.uniform(-relative_bound,relative_bound)
            truth = base_energy + 0.5*k*q*q
            predictions = [base_energy+0.5*k*(1+eta)*q*q+e for e in noise]
            bound = 0.5*k*relative_bound*q*q
            force_error = abs(k*eta*q)
            curvature_error = abs(k*eta)
        true_energy.append(truth)
        centers.append(mean(predictions))
        radii.append(bound+noise_bound)
        spreads.append(pstdev(predictions))
        force_errors.append(force_error)
        curvature_errors.append(curvature_error)
    return {"labels":true_energy,"centers":centers,"radii":radii,"spreads":spreads,"force_errors":force_errors,"curvature_errors":curvature_errors}

def simulate_case(case: dict, policy: str, delta: float, seed: int, misspecified: bool = False, trace: bool = False) -> tuple[list[dict],list[dict]]:
    r = [2*s+0.002 for s in case["spreads"]] if misspecified else case["radii"]
    state = PolicyState(case["centers"].copy(),[c-d for c,d in zip(case["centers"],r)],[c+d for c,d in zip(case["centers"],r)],set(),delta)
    labels = case["labels"]
    oracle = ExactOracle(labels,max(BUDGETS))
    coverage = all(lo-TOL<=y<=hi+TOL for lo,y,hi in zip(state.lower,labels,state.upper))
    records,traces = [],[]
    rng = random.Random(seed)
    for budget in range(max(BUDGETS)+1):
        if budget:
            i = choose_query(state,policy,rng)
            y = oracle.query(i)
            update(state,i,y)
        keep = retained(state)
        score = score_retention(labels,keep,delta)
        if budget in BUDGETS:
            unqueried_retained = len(set(keep)-state.queried)
            records.append(dict(score,policy=policy,budget=budget,pool_coverage=coverage,reference_queries=len(oracle.calls),unqueried_retained=unqueried_retained,total_queries_if_verify_shortlist=len(oracle.calls)+unqueried_retained,observed_breach=state.observed_coverage_breach,candidates=len(labels)))
        if trace:
            traces.append({"step":budget,"query_index":i if budget else None,"query_energy":y if budget else None,"retained_indices":keep,"lower":state.lower.copy(),"upper":state.upper.copy(),"observed_breach":state.observed_coverage_breach,"full_retention":score["full_retention"],"reference_queries":len(oracle.calls)})
    return records,traces

def synthetic_suite(count: int, seed: int, delta: float) -> dict:
    offset_rng,curve_rng = random.Random(seed),random.Random(seed+1)
    offset = [generate_case(offset_rng,"offset") for _ in range(count)]
    curve = [generate_case(curve_rng,"curvature") for _ in range(count)]
    scenarios=[]
    for scenario,title,cases,misspecified in [
        ("bounded_offset","Shared basin offsets; valid bounds",offset,False),
        ("bounded_curvature","Shared curvature bias; valid bounds",curve,False),
        ("misspecified_offset","Shared basin offsets; disagreement-only bounds",offset,True)]:
        records=[]
        traces=[]
        for idx,case in enumerate(cases):
            for pi,policy in enumerate(POLICIES):
                rows,path=simulate_case(case,policy,delta,seed+idx*1009+pi,misspecified,trace=idx==0)
                records.extend(rows)
                if path:
                    traces.append({"pool_id":f"{scenario}-0000","policy":policy,"centers":case["centers"],"reference_energies_evaluation_only":case["labels"],"steps":path})
        aggregate=[]
        for policy in POLICIES:
            for budget in BUDGETS:
                rr=[r for r in records if r["policy"]==policy and r["budget"]==budget]
                aggregate.append({"policy":policy,"budget":budget,"pools":count,
                    "full_retention_rate":mean(r["full_retention"] for r in rr),
                    "winner_retention_rate":mean(r["winner_retention"] for r in rr),
                    "mean_retained_fraction":mean(r["retained"]/r["candidates"] for r in rr),
                    "mean_retained_candidates":mean(r["retained"] for r in rr),
                    "coverage_rate":mean(r["pool_coverage"] for r in rr),
                    "mean_reference_queries":mean(r["reference_queries"] for r in rr),
                    "mean_unqueried_retained_candidates":mean(r["unqueried_retained"] for r in rr),
                    "mean_total_queries_if_verify_shortlist":mean(r["total_queries_if_verify_shortlist"] for r in rr),
                    "observed_breach_rate":mean(r["observed_breach"] for r in rr),
                    "silent_exclusion_rate":mean((not r["full_retention"]) and not r["observed_breach"] for r in rr)})
        aggregate.append({"policy":"retain_all","budget":0,"pools":count,"full_retention_rate":1.0,"winner_retention_rate":1.0,"mean_retained_fraction":1.0,"mean_retained_candidates":16.0,"mean_unqueried_retained_candidates":16.0,"mean_total_queries_if_verify_shortlist":16.0,"coverage_rate":None,"mean_reference_queries":0.0,"observed_breach_rate":0.0,"silent_exclusion_rate":0.0})
        scenarios.append({"name":scenario,"title":title,"calibration_assumption":"Simultaneous bounds hold deterministically by the generator's known error support." if not misspecified else "Assumed bounds use only ensemble spread and intentionally omit shared bias. Coverage is not guaranteed; observed violations trigger retain-all fallback. Hidden violations can remain undetected.","rows":aggregate,"traces":traces,
            "mechanism_diagnostics_evaluator_only":{"mean_absolute_energy_error":mean(abs(c-y) for case in cases for c,y in zip(case["centers"],case["labels"])),"mean_ensemble_spread":mean(s for case in cases for s in case["spreads"]),"mean_absolute_force_error":mean(s for case in cases for s in case["force_errors"]),"mean_absolute_curvature_error":mean(s for case in cases for s in case["curvature_errors"])}})
    return {"protocol":{"seed":seed,"delta_eV_atom":delta,"distinct_generated_pools":count*2,"scenario_pools":count*3,"candidates_per_pool":16,"scenarios":3,"policy_paths":count*3*len(POLICIES),"budget_checkpoints":count*3*len(POLICIES)*len(BUDGETS),"synthetic_oracle_queries":count*3*len(POLICIES)*max(BUDGETS),"budgets":list(BUDGETS),"policy_names":{"boundary":"Hypothetical uniform interval-boundary score","widest":"Widest remaining interval","cheap_top":"Lowest predicted energy first","random":"Seeded random","retain_all":"Keep all, zero queries"},"cost_units":"Exact synthetic oracle lookups; not DFT time, money, or physical calculations.","boundary_score_assumption":"Uniform hypothetical reference value within each current interval, integrated analytically. This is a scoring model, not a calibrated conditional posterior or measured value of information.","misspecification_fallback":"Every policy uses the same fixed budget. If a purchased reference violates its original bound, all candidates are retained and the invalid calibration is flagged. Continuing scheduled queries provides an equal-budget comparison, not a recommended production workflow."},"scenarios":scenarios}

def source_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main() -> None:
    ap=argparse.ArgumentParser()
    ap.add_argument("--evidence",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--synthetic-pools",type=int,default=256)
    ap.add_argument("--seed",type=int,default=20261128)
    ap.add_argument("--delta",type=float,default=0.020)
    ap.add_argument("--protocol",type=Path,default=Path(__file__).with_name("protocol.json"))
    args=ap.parse_args()
    if args.synthetic_pools < 1 or args.delta < 0:
        raise ValueError("Positive pool count and nonnegative delta required")
    protocol=json.loads(args.protocol.read_text())
    for key,actual in [("seed",args.seed),("synthetic_pools_per_scenario",args.synthetic_pools),("delta_eV_atom",args.delta),("code_sha256",source_digest(Path(__file__)))]:
        if protocol[key] != actual:
            raise ValueError(f"Frozen protocol mismatch: {key}")
    pools=json.loads((args.evidence/"pools.json").read_text())
    refs=json.loads((args.evidence/"references_private.json").read_text())
    seals=json.loads((args.evidence/"preparation_seal.json").read_text())
    hashes={f:source_digest(args.evidence/f) for f in ["pools.json","references_private.json","cohort_summary.json"]}
    for name,digest in hashes.items():
        if seals.get(name)!=digest:
            raise ValueError(f"Source seal mismatch: {name}")
    observed=observed_frontiers(pools,refs["labels"],args.delta)
    synthetic=synthetic_suite(args.synthetic_pools,args.seed,args.delta)
    all_full=[r for r in observed["frontiers"] if r["by_split"]["all"]["full_retention_pools"]==len(pools)]
    smallest=min(all_full,key=lambda r:r["by_split"]["all"]["retained"])
    m3top1=next(r for r in observed["frontiers"] if r["policy"]=="top_k:m3gnet:1")
    findings=[f"Enumerated {observed['cohort']['configurations']} distinct policy settings across 103 exposed oxide pools. No new validation or DFT execution.",
        f"M3GNet top-1 retains a reference minimum in {m3top1['by_split']['all']['winner_retention_pools']}/103 pools, but retains every {1000*args.delta:g}-meV/atom competitor in only {m3top1['by_split']['all']['full_retention_pools']}/103. At least one within-window candidate is retained in {m3top1['by_split']['all']['acceptable_candidate_presence_pools']}/103.",
        f"The smallest retrospectively observed complete-retention shortlist among enumerated settings contains {smallest['by_split']['all']['retained']}/367 candidates ({smallest['policy']}); its threshold is selected after evaluation and is not a validated deployment policy.",
        "With valid constructed bounds, all tested query policies preserve every competitive candidate at every reported checkpoint; querying trades oracle cost for a smaller unresolved shortlist.",
        "The shared-offset toy has exactly correct local forces and curvatures but inaccurate relative basin energies. Disagreement-only intervals can silently exclude competitive candidates; observed-bound-violation fallback does not detect every hidden failure."]
    result={"metadata":{"schema_version":"1.0","evidence_kind":"exposed-cohort retrospective analysis plus constructed simulation","protocol_sha256":source_digest(args.protocol),"source_hashes":hashes,"reference_protocol_id":refs["protocol_id"],"model_order":list(MODELS),"limitations":["No fresh DFT, matched-geometry validation, independent holdout, physical detector, commercial saving, or scientific novelty is established.","Existing train/calibration/test/shift labels are preserved for provenance; every pool is already exposed.","Observed frontiers compare published model-relative energies with archived reference energies; they are screening replays, not matched-geometry force validation.","Synthetic bounds use known generator support; no chemistry calibration is inferred.","Retained candidate workload is distinct from charged reference queries; retain-all has perfect retention with zero queries."]},"observed":observed,"synthetic":synthetic,"summary":{"findings":findings,"smallest_retrospective_complete_setting":smallest["policy"]}}
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"dashboard_results.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    (args.out/"research-summary.js").write_text("window.ERKIDU_RESEARCH="+json.dumps(result,separators=(",",":"),sort_keys=True)+";\n")
    (args.out/"run_summary.json").write_text(json.dumps({"observed":observed["cohort"],"synthetic":synthetic["protocol"],"findings":findings},indent=2,sort_keys=True)+"\n")
    print(json.dumps({"output":str(args.out/"dashboard_results.json"),"observed":observed["cohort"],"synthetic_paths":synthetic["protocol"]["policy_paths"],"findings":findings},indent=2))

if __name__=="__main__":
    main()

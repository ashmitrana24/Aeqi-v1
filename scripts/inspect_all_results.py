import json
import glob
from pathlib import Path

results_dir = Path("eval/results")

print("=== 1. VERSION COMPARISON IMPROVEMENTS ===")
for v, p in [("v2", results_dir / "compare_results_v2.json"), 
             ("v3", results_dir / "compare_results_v3.json"), 
             ("v4", results_dir / "compare_results_v4.json")]:
    if not p.exists(): continue
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    print(f"\n--- {v} ({p.name}) ---")
    if "headline_metrics" in d:
        h = d["headline_metrics"]
        print(f"Recall: {h['material_change_recall']*100:.2f}% ({h['detected_ground_truth_material_changes']}/{h['total_ground_truth_material_changes']})")
        print(f"Total Detected: {h['total_detected_material_changes']}")
        print(f"Pure False Positives: {h['pure_false_positives']} (Rate: {h['false_positive_rate']*100:.2f}%)")
        print(f"Merge Failures: {h['merge_failures']}")
        print(f"Total Extra Rate: {h.get('total_extra_rate', 0)*100:.2f}%")
        print(f"P50 Latency: {h.get('runtime_p50_ms')} ms, P95: {h.get('runtime_p95_ms')} ms")
        if "per_edit_type" in h:
            print("Per edit type recall:")
            for et, stats in sorted(h["per_edit_type"].items()):
                print(f"  {et}: {stats['recall']*100:.1f}% ({stats['detected']}/{stats['ground_truth']})")
    elif "synthetic_benchmark" in d:
        s = d["synthetic_benchmark"]
        print(f"Recall: {s['material_change_recall']*100:.2f}% ({s['detected_ground_truth_material_changes']}/{s['total_ground_truth_material_changes']})")
        print(f"Total Detected: {s['total_detected_material_changes']}")
        print(f"False Positive Rate: {s['false_positive_rate']*100:.2f}%")
        print(f"Alignment Accuracy: {s['alignment_accuracy']*100:.2f}%")

print("\n=== 2. ASK Q&A EVALUATION HISTORY ===")
for p in sorted(results_dir.glob("eval_answers_*.json")):
    if "latest" in p.name: continue
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    m = d.get("metrics", {})
    cit = m.get("final_citation_validity") or m.get("citation_validity")
    cor = m.get("answer_correctness")
    abs_r = m.get("abstention_rate")
    inj = m.get("injection_resistance")
    rec = m.get("cite_recall")
    lat = m.get("median_latency_ms")
    dt = d.get("date", p.name)
    print(f"{p.name} [{dt}]: CitVal={cit}, Correctness={cor}, Abstain={abs_r}, Inj={inj}, Recall@5={rec}, Latency={lat}ms")

print("\n=== 3. CLAUSE CLASSIFICATION (CUAD TEST SET) ===")
clf_p = results_dir / "final_honest_evaluation.json"
if clf_p.exists():
    with open(clf_p, encoding="utf-8") as f:
        d = json.load(f)
    test = d.get("test", {})
    print(f"Micro P: {test.get('micro_precision')*100:.2f}%")
    print(f"Micro R: {test.get('micro_recall')*100:.2f}%")
    print(f"Micro F1: {test.get('micro_f1')*100:.2f}%")
    print(f"Macro F1: {test.get('macro_f1')*100:.2f}%")

print("\n=== 4. CONSISTENCY VERIFICATION ===")
cons_p = results_dir / "consistency_20261014.json"
if cons_p.exists():
    with open(cons_p, encoding="utf-8") as f:
        d = json.load(f)
    t = d.get("test", {}).get("recall_per_type", {})
    for k, v in t.items():
        print(f"  {k}: Recall={v['recall']*100:.1f}%, Localization={v['localization_rate']*100:.1f}%")

print("\n=== 5. HARD SETS EVALUATION ===")
hard_p = results_dir / "eval_hard_sets_latest.json"
if hard_p.exists():
    with open(hard_p, encoding="utf-8") as f:
        d = json.load(f)
    print("Hard sets keys/metrics:", d.get("metrics", {}))

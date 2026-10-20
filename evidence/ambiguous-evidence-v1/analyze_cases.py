"""Post-run wins/losses for research follow-up; does not change any score."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--consumer", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
here = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_text())
p = read(here / "plan/packet.json")["payload"]
score = read(here / "score.json")
refs = read(here / "plan/references.json")
details = {r["case_id"]: r for r in score["per_case"]}
obs = args.consumer / "evidence/ambiguous-evidence-v1/observations"
cases, confusion = [], Counter()
for case in p["inputs"]:
    row = read(obs / (case["case_id"] + ".json"))
    result = details[case["case_id"]]
    model = row["model"]
    proposed = model.get("intent", model["status"])
    expected = refs[case["case_id"]]["intent"]
    confusion[(expected, proposed)] += 1
    cases.append({"case_id": case["case_id"], "text": case["text"],
                  "classifier_uncertainty_margin": row["original_svc_margin"],
                  "original_reference_intent": expected, "model_status": model["status"],
                  "model_intent": model.get("intent"), "model_correct": result["model_correct"],
                  "baseline_intents": {n: r["intent"] for n, r in row["baselines"].items()},
                  "model_only_wins_against": [n for n, correct in result["baselines"].items() if result["model_correct"] and not correct],
                  "model_losses_against": [n for n, correct in result["baselines"].items() if not result["model_correct"] and correct]})
out = {"schema_version": "ambiguity-posthoc-case-analysis/v1", "recorded_at": datetime.now(timezone.utc).isoformat(),
       "scope": "Descriptive, post-hoc case analysis against unchanged upstream annotations. Individual wins do not establish aggregate value or human-adjudicated ambiguity; no tuning, reference correction or fresh inference.",
       "score_sha256": hashlib.sha256((here / "score.json").read_bytes()).hexdigest(),
       "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
       "confusions": [{"expected": a, "proposed": b, "count": n} for (a, b), n in sorted(confusion.items())],
       "cases": cases, "inference_calls": 0, "workload_actions": 0}
with args.output.open("x") as handle:
    json.dump(out, handle, indent=2)
    handle.write("\n")
print({"analyzed_cases": len(cases), "new_inference_calls": 0})

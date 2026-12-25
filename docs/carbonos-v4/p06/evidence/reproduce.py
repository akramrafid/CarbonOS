"""Works out the demonstration plan again from its stored input and compares it with the stored answer and with the second program.
From the root of the repository: .venv/bin/python docs/carbonos-v4/p06/evidence/reproduce.py [--write]"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "inference"), str(ROOT / "tests" / "validation")]
from esg_rag import decarb_plan as dp  # noqa: E402
from decarb_reference import Reference  # noqa: E402

given = json.loads((HERE / "fixtures" / "demonstration-input.json").read_text(encoding="utf-8"))
base, inputs = given["baseline"], given["inputs"]
result, cases = dp.run(base, inputs), dp.sensitivity(base, inputs)
answer = json.loads(json.dumps({"result_sha256": dp.sha(result), "sensitivity_sha256": dp.sha(cases), "result": result, "sensitivity": cases}))
stored = HERE / "fixtures" / "demonstration-answer.json"
if "--write" in sys.argv:
    stored.write_text(json.dumps(answer, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
same = json.loads(stored.read_text(encoding="utf-8")) == answer
p = result["portfolio"]
ref = Reference(base, inputs)
chosen = [m for m in ref.measures if m.id in p["measures"]]
flows, avoided, invest = [0.0] * (inputs["years"] + 1), 0.0, 0.0
for site in {m.site for m in ref.measures}:
    flow, kg, capex, _ = ref.site(site, [m for m in chosen if m.site == site])
    flows, avoided, invest = [a + b for a, b in zip(flows, flow)], avoided + sum(kg), invest + sum(capex)
npv = sum(f / (1 + ref.discount) ** t for t, f in enumerate(flows))
near = all(abs(a - b) <= 1e-8 * max(1, abs(b)) for a, b in ((p["npv"], npv), (p["avoided_kg"], avoided), (p["capex"], invest)))
print(f"stored answer {'repeated exactly' if same else 'DIFFERS'}: {answer['result_sha256']}")
print(f"second program {'agrees' if near else 'DIFFERS'}: NPV {npv:,.0f}, avoided {avoided / 1000:,.3f} t, investment {invest:,.0f}")
sys.exit(not (same and near))

"""Offline unit test of a task's tests/grade.py against hand-made oracle state directories.
Run: python qc/test_grader.py <task-dir>   (needs networkx)"""
import json, os, random, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
task = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "hidden-pattern-probe"))
sys.path.insert(0, os.path.join(task, "tests"))
from grade import grade

inst = json.load(open(os.path.join(task, "tests", "instance.json")))
T = inst["target"]; rng = random.Random(0)
outside = next(v for v in inst["nodes"] if v not in set(T))

def run(nodes, evals=10, expansions=0):
    d = tempfile.mkdtemp()
    if nodes is not None:
        json.dump({"nodes": nodes}, open(os.path.join(d, "submission.json"), "w"))
    with open(os.path.join(d, "log.jsonl"), "w") as fh:
        for i in range(evals):
            fh.write(json.dumps({"op": "evaluate", "i": i + 1}) + "\n")
        for v in inst["nodes"][:expansions]:
            fh.write(json.dumps({"op": "neighbors", "node": v}) + "\n")
    return grade(d, inst)[0]

shuffled = T[:]; rng.shuffle(shuffled)
cases = {
    "exact target": (T, 1.0),
    "shuffled + duplicated": (shuffled + shuffled[:5], 1.0),
    "missing one item": (T[1:] if T[0] != inst["start"] else T[:-1], 0.0),
    "one extra item": (T + [outside], 0.0),
    "no submission": (None, 0.0),
    "unknown ID": (T[:-1] + ["not-a-real-id"], 0.0),
}
ok = True
for name, (nodes, want) in cases.items():
    got = run(nodes)
    ok &= got == want
    print(f"{'PASS' if got == want else 'FAIL'}  {name:<24} reward={got}")
got = run(T, evals=inst["eval_budget"] + 1); ok &= got == 0.0
print(f"{'PASS' if got == 0.0 else 'FAIL'}  {'over budget':<24} reward={got}")
if inst.get("neighbors_budget") is not None:
    got = run(T, expansions=inst["neighbors_budget"] + 1); ok &= got == 0.0
    print(f"{'PASS' if got == 0.0 else 'FAIL'}  {'over neighbors budget':<24} reward={got}")
    got = run(T, expansions=inst["neighbors_budget"]); ok &= got == 1.0
    print(f"{'PASS' if got == 1.0 else 'FAIL'}  {'at neighbors budget':<24} reward={got}")
sys.exit(0 if ok else 1)

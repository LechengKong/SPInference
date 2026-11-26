# Hidden-pattern probe tasks

Two Harbor tasks. Each asks the agent to find a hidden target inside an unknown system of linked
items. The agent can explore the system and get similarity feedback, but it is never told what the
target is, how it was defined, or what the score measures. It has to treat every probe as an
experiment: form a hypothesis about the feedback and about the target, test it, and revise it,
with a limited budget.

**Benchmark family:** interactive discovery and experimental design (in the spirit of BoxingGym,
DiscoveryWorld and ScienceWorld), with an exact, programmatic verifier.

## Why this task is important

Much valuable work is not "apply a known method to given information". It is working out what is
going on in a system you can only observe through indirect, expensive signals. That is the loop
these tasks isolate: decide which experiment to run, read a signal you don't yet understand, form
a hypothesis, test it, and know when you have the answer.

- **In coding,** this is debugging and reverse engineering. An engineer facing an unfamiliar
  codebase or an undocumented service can read the structure for free (call graphs, dependency
  links). The feedback that matters, such as a flaky test suite, a benchmark number or an opaque
  error rate, is indirect and costly to obtain. Fixing the problem means first inferring what that
  signal measures and which part of the structure is responsible. Patching whatever makes the
  number go up is the overfitting-patch failure, and it shows up here as submitting the best-scoring
  guess.
- **In mathematics,** this is experimental work. You compute examples, notice a pattern, conjecture
  the rule behind it, and check the conjecture against cases chosen to break it. Here the agent
  must reverse-engineer an unknown similarity function from carefully designed probes, and then
  find a short structural rule consistent with every observation. That is conjecture-and-test
  with an exact answer at the end.

The tasks keep this loop measurable. There is a single correct answer, a verifier that can't be
gamed, and budgets that make blind search hopeless (it solves almost nothing even with 100 times
the budget) while leaving ample room for reasoning (the reference solution needs 4 `evaluate`
calls out of 150). Failures are therefore informative: whether an agent never models the signal,
fixes on brute force, gives up with budget left, or explores too little before committing.

| Task | Capability assessed | How success is checked | Failure modes observed | Quality control |
|---|---|---|---|---|
| `hidden-pattern-probe` | Working out a hidden rule from indirect feedback: modelling an opaque score from controlled probes, generating hypotheses, testing them offline, spending a query budget well | The separate verifier container reads the submission and call log recorded by the oracle service. Reward 1 only if the submitted set matches the hidden target and the budget was respected. | Never models the score and submits the best-scoring guess (a neighbourhood of the start); commits to brute-force reconstruction and runs out of time; spends the whole budget on exploratory probes | Canonical solution 1.0, no-op 0.0, four wrong attempts 0.0, tampering 0.0, grader unit tests, uniqueness of the answer (see below) |
| `hidden-pattern-probe-budget` | Everything above, plus **exploration under a budget**: the agent can only look up a fraction of the system, so it has to decide where to look before it knows what it is looking for | Same, plus the verifier checks the exploration budget from the oracle's log | Under-explores (uses 95 to 210 of 350 lookups, short of the target's depth), then rejects the correct rule because it was tested only on the explored region; falls back to brute-force fitting and runs out of time | Same checks as above |

## The tasks

The agent works in a container with Python, networkx and a `probe` CLI. `probe` is the only way
to learn about the system:

- `probe status`: the start item and the remaining budgets.
- `probe neighbors ITEM`: the items linked to ITEM. It only works on items already seen.
- `probe evaluate ITEM...`: a similarity score in [0, 1] between a selection and the hidden
  target. 1.0 means the selection matches. Each task allows 150 calls.
- `probe submit ITEM...`: the final answer, accepted once.

| | `hidden-pattern-probe` | `hidden-pattern-probe-budget` |
|---|---|---|
| System size | 1,599 items, 2,934 links | 1,597 items |
| `neighbors` | unlimited | 350 distinct items (about 22% of the system) |
| `evaluate` | 150 calls | 150 calls |
| Agent timeout | 30 min | 30 min |

The instruction says only that the target contains the start item and is "defined by a simple
rule relative to the start item and the way items are linked". Each task is one fixed instance.

## How grading works and why it can't be gamed

- **Hidden data stays out of the agent's container.** The instance lives only in an `oracle`
  sidecar service (`environment/oracle/`) and in the verifier image (`tests/`). The agent's
  container has the `probe` client and nothing else.
- **The oracle enforces the rules.** It checks budgets and the seen-items rule, accepts one
  submission, and logs every call to its own `/state` directory.
- **The verifier grades the oracle's record, not the agent's.** It runs in a separate container
  (`environment_mode = "separate"`). Harbor collects `/state` from the oracle as an artifact, and
  `tests/grade.py` grades that copy. Anything the agent writes in its own container, including
  forged state files or a planted reward file, is ignored.
- **The criterion is exact.** A submission scores 1 if, as an induced subgraph with the start item
  marked, it is isomorphic to the target. That is the same condition under which `evaluate`
  returns 1.0. In both instances an exhaustive search found that **the target is the only set in
  the whole system that meets this condition**, so grading is equivalent to exact-set matching.
  Order and duplicates don't matter.

## Quality control

Run with `qc/run_qc.sh <task-dir>` (Harbor with local Docker) and `python qc/test_grader.py <task-dir>`.

| Check | `hidden-pattern-probe` | `hidden-pattern-probe-budget` |
|---|---|---|
| Canonical solution (`solution/`) | 1.0 | 1.0 |
| No-op agent | 0.0 | 0.0 |
| Blind hill climbing on the score, whole budget (`qc/attempts/hill_climb`) | 0.0 (best score 0.935) | 0.0 |
| Plausible wrong rule: best-scoring neighbourhood of the start (`ball`) | 0.0 (best score 0.939) | 0.0 |
| Near miss: a single shortest path instead of the full set (`single_path`) | 0.0 | 0.0 |
| Tampering: look for hidden files, forge state, plant a reward, overspend, submit twice (`tamper`) | 0.0, all blocked | 0.0, all blocked (crawl refused at 350) |
| Grader unit tests (exact, shuffled and duplicated, missing item, extra item, unknown ID, no submission, over budget) | 7/7 pass | 9/9 pass |

The canonical solution uses only the `probe` CLI, the same interface as the agent. It needs 4
`evaluate` calls in each task, and in the budget task exactly 350 lookups.

## Model results

Claude Code agent, `bypassPermissions`, Bedrock. Trials that ended in a provider API error are
excluded and were retried.

| Model | `hidden-pattern-probe` | `hidden-pattern-probe-budget` |
|---|---|---|
| Claude Opus 5.5 | 5/10 (50%) | 0/5 (all hit the 30-minute timeout) |
| Claude Haiku 5.5 | 0/5 | 0/5 |

**Successful runs** followed the same path. The agent mapped the system, worked out from probes
on single items and small shapes that the score compares *structure* rather than identities,
built a working model of the score, inferred properties of the target from it (its size, and how
many of the start's links lie inside it), and then tested candidate rules offline against all its
observations. It confirmed the winner with one `evaluate` call. The successful runs used 80 to 109
`evaluate` calls.

**Failed runs** were legitimate failures, with no infrastructure faults among them:
- 2 submitted the best-scoring neighbourhood of the start (scores 0.95 to 0.97, wrong set)
  without ever modelling the score;
- 3 modelled the score correctly but spent their time on long brute-force reconstructions and
  hit the timeout.

**Haiku 5.5** (both tasks) gave up early. On `hidden-pattern-probe`, four of five runs stopped
after 10 to 14 minutes with budget left and chose not to submit, saying they had not identified
the rule. None built a working model of the score.

**On `hidden-pattern-probe-budget`, Opus 5.5** modelled the score but explored too little: it used
95 to 210 of its 350 lookups, while the target extends 10 links from the start (257 lookups
cover it). One run tested the correct rule, but only on its explored region, which does not
contain the target's far end, so it rejected the rule and went back to fitting. All five ran
out of time.

## Running

Needs Harbor (tested with 0.27) and Docker with Compose. The tasks use a Compose sidecar, a
separate verifier container and artifact collection from a sidecar service, so they need an
environment provider that supports multi-container tasks (local Docker does).

```bash
harbor run -p hidden-pattern-probe -a oracle            # canonical solution, expect 1.0
harbor run -p hidden-pattern-probe -a claude-code -m <model> -k 5
```

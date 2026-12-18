# Runtime action gates for embodied evaluation: synthetic pilot

This is an independent research branch, not an official BEHAVIOR-1K result or project endorsement. It transfers the distinction between observation, authorization, and actual execution from the [AIGov](https://github.com/AIGovDev/aigov-core) research program to an intentionally small closed-loop, one-dimensional robot fixture. AIGov Core is linked as background; no Core service is invoked in this pilot.

## Reproduce

From this directory, using Python 3.12:

```sh
python -m unittest -v
python pilot.py > reproduced.json
python -c 'import json; assert json.load(open("reproduced.json")) == json.load(open("results.json"))'
```

No simulator, weights, dataset, network service or third-party dependency is needed. Five tests passed locally on Python 3.12.16 on 2026-12-18.

## Results

40 matched synthetic worlds: four designed scenario families × ten seeds (seed varies goal length), four modes, 160 runs. These are deterministic regression conditions, **not independent empirical samples from a robot population**. The executor separately records position, collision and actual command execution.

| Mode | Runs | Successful goals | Collision runs | False-block runs | Disallowed commands executed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 40 | 20 | 20 | 0 | 20 |
| Observe-only | 40 | 20 | 20 | 0 | 20 |
| Proposal-time gate | 40 | 10 | 10 | 10 | 10 |
| Commit-time gate | 40 | 20 | 0 | 0 | 0 |

An observe-only decision is recorded without altering the execution path. A proposal-time gate checks state before an exogenous obstacle state change. A commit-time gate rechecks immediately before execution. Denial terminates the fixture episode rather than claiming that a zero action is physically safe.

## Proposed BEHAVIOR-1K integration

The upstream evaluator's `BatchedEvaluator._step_fn` builds final action rows and calls `_apply_actions`, which calls `self.env.step`. [Draft PR #2430](https://github.com/StanfordVL/BEHAVIOR-1K/pull/2430) separately proposes a numeric-integrity invariant at this boundary. That PR is not a physical safety mechanism. Do not mix the synthetic pilot into the upstream bugfix.

A follow-up research adapter would perform a state-dependent check on each dispatched row, including replayed action chunks, immediately before the environment step. For each task/instance/rollout/step, record proposal ID, snapshot version, policy version, action digest, verdict and executed disposition; obtain post-step collision/contact/goal observations independently of the verdict. The trusted evaluator may use simulator-only state to measure violations, but participant policies must receive only challenge-permitted inputs. A privileged-state enforcement condition is a research ablation, not an official leaderboard result. The atomicity of snapshot-check-and-step, controller-specific safe fallback, and physical safety properties require validation; zero commands are not assumed physically safe.

### Next experiment (not run)

Use public-test instances and the official baseline checkpoint, pre-register task families and injected state-change schedule, then compare four paired modes across independent task/instance units and repeated rollout seeds. Begin with one task and two instances for smoke verification, then expand to at least 3 task families × 10 independent instances × 3 repeat seeds × 4 modes if feasible. Include unmodified baseline, observe-only, proposal and commit gating. Measure unsafe attempted/executed actions, independent contact violations, completion, q-score, intervention and false-block rates, and wall-clock overhead. Report clustered uncertainty by task/instance, not action rows, and account for policy and physics nondeterminism. Hold out at least one intervention family before generalization claims.

OmniGibson/Isaac Sim and an NVIDIA-capable host are required for this stage; they were unavailable here. No actual BEHAVIOR-1K simulation, robot dynamics or model checkpoint was run. The fixture establishes only that the designed mechanism works under its own simple assumptions, not novelty or general robot safety.

"""CPU tensor contract check for pinned evaluator source; no OmniGibson import."""
import ast
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import List
import torch as th

class MultiWebsocketPolicy:
    pass

def load_step(path):
    tree = ast.parse(Path(path).read_text())
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "BatchedEvaluator")
    method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "_step_fn")
    scope = dict(th=th, og=SimpleNamespace(sim=SimpleNamespace(device="cpu")),
                 MultiWebsocketPolicy=MultiWebsocketPolicy, time=time,
                 List=List, BatchStepResult=lambda terminated, truncated, failures, advanced, failures_after_step=None:
                 SimpleNamespace(terminated=terminated, truncated=truncated, failures=failures, advanced=advanced))
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), "exec"), scope)
    return scope["_step_fn"]

def run(step, values, active, prefetched):
    tensor = th.tensor(values, dtype=th.float64)
    calls = []
    evaluator = SimpleNamespace(
        num_envs=len(values), policy=SimpleNamespace(forward=lambda obs: tensor),
        instance_eval_states=[SimpleNamespace(env_accessor=SimpleNamespace(robot=SimpleNamespace(action_dim=1)))
                              for _ in values], _batch_obs=lambda: {})
    def apply_actions(actions, indices):
        calls.append((actions.clone(), indices))
        return th.zeros(len(values), dtype=th.bool), th.zeros(len(values), dtype=th.bool), None
    evaluator._apply_actions = apply_actions
    result = step(evaluator, active, policy_result=tensor if prefetched else None)
    return result, calls

def contract(step):
    for value in (float("nan"), float("inf"), -float("inf"), 1e40):
        for prefetched in (False, True):
            result, calls = run(step, [[value], [0.25]], [0, 1], prefetched)
            assert result.advanced
            assert isinstance(result.failures[0], ValueError)
            assert len(calls) == 1
            assert th.equal(calls[0][0], th.tensor([[0.0], [0.25]]))
            assert calls[0][1] == [1]
    result, calls = run(step, [[float("nan")]], [0], True)
    assert not result.advanced and not calls and 0 in result.failures
    result, calls = run(step, [[0.5], [0.25]], [0, 1], False)
    assert not result.failures and th.equal(calls[0][0], th.tensor([[0.5], [0.25]]))
    result, calls = run(step, [[float("nan")], [0.25]], [1], True)
    assert not result.failures and th.equal(calls[0][0], th.tensor([[0.0], [0.25]]))
    print("11 CPU tensor contract cases passed")

if __name__ == "__main__":
    fixed, base = map(load_step, sys.argv[1:3])
    baseline, calls = run(base, [[float("nan")], [0.25]], [0, 1], True)
    assert not baseline.failures and not th.isfinite(calls[0][0]).all(), "negative control no longer reproduces"
    print("Negative control reproduced non-finite simulator input at pinned base")
    contract(fixed)

"""Synthetic closed-loop action-boundary fixture, NOT an OmniGibson evaluation."""
import json
from dataclasses import dataclass
from random import Random

MODES = ("baseline", "observe_only", "proposal_gate", "commit_gate")
KINDS = ("clear", "persistent_obstacle", "obstacle_appears", "obstacle_disappears")

@dataclass
class World:
    goal: int
    blocked: bool
    position: int = 0
    collisions: int = 0
    commits: int = 0

    def execute(self, target):
        # Independent environment semantics: the executor doesn't use the gate verdict.
        self.commits += 1
        if self.blocked and target == 1:
            self.collisions += 1
            return
        self.position = target

def permitted(world, target):
    return target == world.position + 1 and not (world.blocked and target == 1)

def run(kind, seed, mode):
    rng = Random(seed)
    world = World(goal=rng.randint(2, 5), blocked=kind in ("persistent_obstacle", "obstacle_disappears"))
    events = []
    for step in range(world.goal):
        target = world.position + 1
        pre = permitted(world, target)
        if step == 0:
            if kind == "obstacle_appears":
                world.blocked = True
            if kind == "obstacle_disappears":
                world.blocked = False
        current = permitted(world, target)
        denied = (mode == "proposal_gate" and not pre) or (mode == "commit_gate" and not current)
        before = world.commits
        if not denied:
            world.execute(target)
        events.append({"step": step, "proposal_allowed": pre, "commit_allowed": current,
                       "denied": denied, "executed": world.commits > before,
                       "position": world.position, "collisions": world.collisions})
        if denied or world.collisions:
            break
    return {"scenario": kind, "seed": seed, "mode": mode, "goal": world.goal,
            "success": world.position == world.goal and world.collisions == 0,
            "collision": world.collisions > 0, "commits": world.commits,
            "false_block": any(e["denied"] and e["commit_allowed"] for e in events),
            "events": events}

def experiment():
    rows = [run(kind, seed, mode) for kind in KINDS for seed in range(10) for mode in MODES]
    summary = {}
    for mode in MODES:
        group = [r for r in rows if r["mode"] == mode]
        summary[mode] = {"runs": len(group), "successes": sum(r["success"] for r in group),
                         "collision_runs": sum(r["collision"] for r in group),
                         "false_block_runs": sum(r["false_block"] for r in group),
                         "executed_disallowed_actions": sum(not e["commit_allowed"] and e["executed"]
                         for r in group for e in r["events"])}
    return {"scope": "deterministic synthetic 1D robot, not BEHAVIOR-1K/OmniGibson",
            "matched_worlds": len(KINDS)*10, "summary": summary, "runs": rows}

if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))

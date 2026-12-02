"""
Dual-Use Playable QA & Generalist Gaming Agent Core (System 1 Reflex + System 2 Planner)
Modeled on real-time browser game control (20 fps, non-pausing environment):
  - System 1 Reflex + `sequence` timed macro program (up to 200 steps) executes immediately.
  - System 2 Planner inspects obs.image/obs.frames/obs.history + obs.info (description, controls)
    to adapt action priors without blocking frame progression.
Dual-use:
  1. Play-tests AASHA Tier 1/2/3 HTML5 Arena/Learning modules inside headless QA.
  2. Serves as the adaptive policy engine for Kaggle `generalist-gaming-agent`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

VALID_TOOLS = {
    "click",
    "move",
    "drag",
    "scroll",
    "press_key",
    "hold_keys",
    "key_down",
    "key_up",
    "wait",
    "sequence",
    "skip",
}
MAX_SEQUENCE_STEPS = 200


@dataclass
class AgentAction:
    tool: str
    params: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        if self.tool not in VALID_TOOLS:
            raise ValueError(f"Unsupported tool: {self.tool}")
        if self.tool == "sequence":
            steps = self.params.get("steps", [])
            if len(steps) > MAX_SEQUENCE_STEPS:
                raise ValueError(f"sequence exceeds {MAX_SEQUENCE_STEPS} steps")
        return {"tool": self.tool, "params": self.params}


class DualUsePlayableQAAgent:
    """Offline real-time browser game & AASHA Arena QA agent."""

    def __init__(self) -> None:
        self.step_count = 0
        self.learned_priors: Dict[str, Any] = {"preferred_tool": "click", "target": (160, 120)}

    def system2_update_priors(self, obs_info: Dict[str, Any], last_action: Dict[str, Any] | None = None) -> None:
        desc = str(obs_info.get("description", "")).lower()
        controls = str(obs_info.get("controls", "")).lower()
        w = int(obs_info.get("width", 640) or 640)
        h = int(obs_info.get("height", 360) or 360)

        if "arrowleft" in controls or "arrowright" in controls or "move" in desc:
            self.learned_priors = {
                "preferred_tool": "sequence",
                "steps": [
                    {"tool": "press_key", "key": "ArrowRight", "delay_ms": 50},
                    {"tool": "press_key", "key": "Space", "delay_ms": 50},
                ],
                "bounds": (w, h),
            }
        elif "drag" in controls or "slider" in desc:
            self.learned_priors = {
                "preferred_tool": "drag",
                "from": (int(w * 0.25), int(h * 0.5)),
                "to": (int(w * 0.65), int(h * 0.5)),
                "bounds": (w, h),
            }
        else:
            self.learned_priors = {
                "preferred_tool": "click",
                "target": (int(w * 0.5), int(h * 0.5)),
                "bounds": (w, h),
            }

        if last_action and last_action.get("refused"):
            # Fallback to safe bounded center click if a previous action was refused
            self.learned_priors = {"preferred_tool": "click", "target": (int(w * 0.5), int(h * 0.5)), "bounds": (w, h)}

    def step(self, obs: Dict[str, Any]) -> AgentAction:
        self.step_count += 1
        info = obs.get("info") or {}
        last_action = obs.get("last_action")
        self.system2_update_priors(info, last_action)

        pref = self.learned_priors["preferred_tool"]
        if pref == "sequence":
            steps = self.learned_priors["steps"][:MAX_SEQUENCE_STEPS]
            return AgentAction(tool="sequence", params={"steps": steps})
        if pref == "drag":
            x1, y1 = self.learned_priors["from"]
            x2, y2 = self.learned_priors["to"]
            return AgentAction(tool="drag", params={"x1": x1, "y1": y1, "x2": x2, "y2": y2})

        x, y = self.learned_priors["target"]
        return AgentAction(tool="click", params={"x": x, "y": y})

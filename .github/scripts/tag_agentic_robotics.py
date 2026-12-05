#!/usr/bin/env python3
"""Tag Agentic Robotics from titles; abstracts are not stored in papers.json.

Preview: python3 .github/scripts/tag_agentic_robotics.py
Apply:   python3 .github/scripts/tag_agentic_robotics.py --write

Other topic tags and all non-topic paper fields are preserved. Rules favor
precision: a language model, VLA, or multi-agent system alone is insufficient.
"""

import argparse
import json
from collections import Counter
from pathlib import Path
import re
import unicodedata


TOPIC = "Agentic Robotics"
DATA = Path(__file__).resolve().parents[2] / "papers.json"


def pattern(expression):
    return re.compile(expression, re.IGNORECASE)


PHYSICAL = pattern(
    r"robot|embodi|manipulat|navigation|humanoid|locomotion|loco.manipulation|"
    r"dexter|grasp|quadruped|\buavs?\b|\buas\b|drone|aerial|air.ground|"
    r"\bdriving\b|autonomous vehicles?|self.driving|\bvlas?\b|"
    r"vision.language.action|physical|world.action|tactile|"
    r"automated laborator|laboratory (?:automation|protocol)|whole.body"
)
UNRELATED = pattern(
    r"\bminecraft\b|\bgameplay\b|\bpubg\b|\bgames?\b|"
    r"\bvirtual (?:agents?|worlds?)\b|conversational agents?|psychotherap|"
    r"wireless|\b6g\b|mobile networks|mobile embodied ai network|"
    r"computing power networks|beam prediction|channel map|\bisac\b"
)
CLASSICAL_MULTI_AGENT = pattern(
    r"multi.?agent (?:deep )?(?:reinforcement learning|rl|drl|path.finding)|"
    r"multiagent reinforcement learning|multi.agent (?:collision|trajectory)|"
    r"multi.agent (?:ppo|diffusion)|distributed control|agent.based|car.following"
)
LANGUAGE = pattern(r"\b(?:m?llms?|vlms?)\b|language.models?|language.guided|language.enabled|vision.language(?![ -]action)")
AGENT = pattern(r"\bagents?\b|agentic")
ROBOT_AGENT = pattern(
    r"(?:robot(?:ic)?|robot.use|robo.use|robot.code|robot.coding|"
    r"embodied(?: ai| llm| vlm| multimodal| task| world| coding)?|"
    r"physical(?:.world)?|manipulation|navigation|uav|humanoid) agents?\b|"
    r"\bagents?\b.{0,60}\b(?:robots?|robotic|robotics|manipulation|navigation)\b"
)
AGENT_BEHAVIOR = pattern(
    r"plann|reasoning|tool|skills?|harness|self.improv|self.evol|memory|"
    r"reflection|reflective|long.horizon|task.execution|robot.control|"
    r"code|coding|orchestrat|autonomy|autonomous.exploration|decision"
)
LANGUAGE_BEHAVIOR = pattern(
    r"task.plann|task.decompos|replann|\bplanner|\bplanning\b|"
    r"tool.call|tool.use|code.generation|program.generation|robot.programming|"
    r"decision.making|orchestrat|"
    r"policy.code|code.design|task.execution|skill.compos|"
    r"behavior.tree|instruction.following|llm.controlled|"
    r"language.models?.{0,30}polic|llm.as.policy"
)
CODE_POLICY = pattern(r"code.as.polic|programmatic polic|policy.code|coding.agents?|\bharness(?:es)?\b")
LLM_CONTROL = pattern(r"\b(?:m?llms?)\b|large.language.models?")
MULTI_AGENT = pattern(r"\b(?:multi|dual)[ -]?agents?\b")
DELIBERATIVE = pattern(r"code|harness|memory|reflection|self.evol|long.horizon|reasoning|tool|task.plann|task.execution")

# Reviewed titles whose robotics context is conveyed by a specific term/name
# rather than the general context keywords above. Keep reasons auditable.
INCLUDE = {
    "2607.19190": "Agentic Real2Sim: physics-based world modeling with language agents.",
    "2610.41844": "Agentic geometric reasoning for precision insertion.",
    "2611.36418": "RoboExpand: agentic Real2Sim2Real data generation.",
    "2611.41502": "Agentic simulation data scaling for sim-to-real policy learning.",
}
EXCLUDE = {
    "2601.17454": "Tabular centralized learning study, no agentic architecture stated.",
    "2602.23205": "Human-scene reconstruction for downstream agents.",
    "2603.25420": "Video transfer for downstream agents.",
    "2604.19839": "Environment perception model, no agentic execution stated.",
    "2609.23407": "Audio-visual perception for downstream agents.",
    "2609.32803": "Nutrition lookup assistant, no robot task execution stated.",
    "2603.05522": "Differentiable scene generation, no agentic generation stated.",
    "2604.13733": "Reinforcement learning initialization, no agentic architecture stated.",
    "2611.08390": "Communication mechanism, no planning or agentic execution stated.",
    "2603.13966": "Evaluation harness, without an agentic execution claim.",
    "2608.25417": "Visual drawing tools; title does not establish robot control.",
    "2603.19464": "Proofs of path-planning algorithms, not an executing robot agent.",
    "2604.17810": "Power allocation for question answering, not robot task execution.",
    "2611.39423": "World-model planning in multi-agent soccer, no agentic architecture stated.",
}


def reason(paper):
    if paper["i"] in EXCLUDE:
        return None
    if paper["i"] in INCLUDE:
        return "reviewed robotics context"
    title = unicodedata.normalize("NFKC", paper["t"]).translate(
        str.maketrans({"–": "-", "—": "-", "‑": "-"})
    )
    if not PHYSICAL.search(title) or UNRELATED.search(title):
        return None
    if CLASSICAL_MULTI_AGENT.search(title):
        return None
    if "agentic" in title.lower():
        return "explicit agentic robotics"
    if MULTI_AGENT.search(title) and not (LANGUAGE.search(title) or DELIBERATIVE.search(title)):
        return None
    if ROBOT_AGENT.search(title):
        return "robot or embodied agents"
    if AGENT.search(title) and AGENT_BEHAVIOR.search(title):
        return "agents with planning, skills, or feedback"
    if CODE_POLICY.search(title):
        return "robot code policies or agent harnesses"
    if LANGUAGE.search(title) and LANGUAGE_BEHAVIOR.search(title):
        return "language-driven robot planning or execution"
    if LLM_CONTROL.search(title) and re.search(r"\bcontrol(?:led|ler)?\b|closed.loop", title, re.IGNORECASE):
        return "language-driven robot planning or execution"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="apply tags to papers.json")
    args = parser.parse_args()
    data = json.loads(DATA.read_text())
    counts = Counter()
    for paper in data["papers"]:
        match = reason(paper)
        paper["g"] = [tag for tag in paper.get("g", []) if tag != TOPIC]
        if match:
            paper["g"].append(TOPIC)
            counts[match] += 1
            if not args.write:
                print(f'{paper["i"]}\t{match}\t{paper["t"]}')
    if args.write:
        # Match the existing one-paper-per-line format for reviewable diffs.
        records = ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in data["papers"])
        DATA.write_text('{"meta":' + json.dumps(data["meta"], ensure_ascii=False) + ',\n"papers":[\n' + records + '\n]}\n')
    print(f"{sum(counts.values())} matching papers; {dict(counts)}")


if __name__ == "__main__":
    main()

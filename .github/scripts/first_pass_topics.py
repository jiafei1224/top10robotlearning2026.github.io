"""First-pass topic keywords for papers added after the first snapshot.

The script that tagged the first 10,308 papers is not in this repository. These phrases were rebuilt from the
tags those papers carry: for each topic, the phrases whose presence went with the tag. Measured against those
tags (title match, or at least two mentions in the abstract), every topic agrees to 0.9 or better on both
precision and recall, most to 0.95 or better. Papers already listed keep the tags they have; this is only
used for new ones. tag_agentic_robotics.py and tag_second_pass.py add the rest.
"""
import re

TOPICS = {
    "Manipulation": r"manipulat\w*|grasp\w*|pick and place|\bassembly\b|in hand|deformable",
    "World models": r"world models?|world modell?ing|world action models?",
    "Navigation": r"navigat\w*|\bvln\b",
    "3D & scenes": r"\b3d\b|point clouds?|gaussian splat\w*|\bnerfs?\b|scene (?:understanding|graphs?|reconstruction|representations?)",
    "Safety": r"\bsafe\b|safety|control barrier|\bcbfs?\b|collision avoidance",
    "Autonomous driving": r"autonomous driving|self driving|autonomous vehicles?|\bdriving\b|\btraffic\b",
    "Humanoids": r"humanoids?|bipedal?",
    "Locomotion": r"locomotion|quadrupeds?|quadrupedal|legged|\bgaits?\b|walking|parkour",
    "Learning from video": r"human videos?|egocentric|from videos?|video demonstrations?|internet videos?|video pre ?training|ego4d|video (?:generation|prediction|diffusion|models?)",
    "Dexterous hands": r"dexterous|dexterity|multi fingered|robot(?:ic)? hands?|in hand",
    "Aerial robots": r"\buavs?\b|drones?|quadrotors?|quadcopters?|aerial|multirotors?|\bflight\b",
    "Multi-robot": r"multi robot|multi agent|swarms?|multi uav|robot teams?|multiple robots",
    "Tactile sensing": r"tactile|\btouch\b|haptics?|visuo tactile|visuotactile",
    "Sim-to-real": r"sim to real|sim2real|real to sim|real2sim|domain randomi[sz]ation",
    "Mobile manipulation": r"mobile manipulat\w*|mobile manipulators?|loco manipulation",
    "Bimanual": r"bimanual|dual arm|two arm|bi manual",
    "Medical & surgical": r"surgical|surgery|medical|clinical|surgeons?|exoskeletons?|rehabilitation|endoscop\w+",
    "Human-robot interaction": r"human robot (?:interaction|collaboration)|\bhri\b|social robots?",
    "Underwater": r"underwater|\bauvs?\b|marine",
    "Soft robotics": r"soft robots?|soft robotics?|soft (?:grippers?|actuators?|manipulators?)|continuum robots?",
}
TOPICS = {name: re.compile(expression, re.IGNORECASE) for name, expression in TOPICS.items()}


def norm(text):
    return " ".join(text.lower().replace("-", " ").split())


def topics(title, abstract):
    """The topics whose phrases are in the title, or mentioned at least twice in the abstract."""
    t, a = norm(title), norm(abstract)
    return [name for name, pattern in TOPICS.items() if pattern.search(t) or len(pattern.findall(a)) >= 2]

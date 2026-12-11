"""Which arXiv papers the leaderboard lists.

The list is of robot-learning papers: robot learning, robotics foundation models, agentic robotics, and
datasets and benchmarks. The first 10,308 papers were chosen by keyword matching with a script that is not
in this repository. The phrases below were rebuilt from that choice: among the 16,335 cs.RO papers of
1 January to 3 December 2026, these are the phrases that went with a paper being listed. The rebuilt rule
selects 90% of the papers that were listed and 5% of those that were not, so it is close to the first
choice without being identical. It decides only about papers that are not listed yet; nothing is removed.

The list is of robotics papers. is_robotics() says what that means for a paper arXiv does not file under cs.RO
first; papers that fail it were removed on 11 December 2026 (.github/data/removed.json) and are not listed again.

ADDED_PHRASES are phrases the first choice did not have and should have had. The update asks arXiv for the
whole year's papers that carry them, so papers missed for that reason are brought in.
"""
import re

# in the title or in the abstract
ANYWHERE = r"""reinforcement learning|\brl\b|imitation learning|behaviou?r(?:al)? cloning
|(?:learning from|human|expert|teleoperated|robot|few|video) demonstrations?
|vision language action|\bvlas?\b|vision and language navigation|vision language navigation|\bvln\b|\bvlms\b
|world models?|world modell?ing|world action models?
|sim to real|sim2real|real to sim|real2sim|sim and real|domain randomi[sz]ation|reality gap
|polic(?:y|ies) (?:learning|optimi[sz]ation|gradients?|improvement|distillation|adaptation|training)|learn(?:ing|ed|s)? (?:a |the )?polic(?:y|ies)
|diffusion polic(?:y|ies)|flow matching|flow polic(?:y|ies)|generative polic(?:y|ies)|visuomotor polic(?:y|ies)|action chunk(?:s|ing)?|action expert
|robot learning|skill learning|skill acquisition|post training|cross embodiment|generalist robot|robot(?:ic|ics)? foundation|embodied foundation
|actor critic|proximal policy|\bppo\b|off policy|q learning|reward shaping|reward models?|learned dynamics|human videos|chain of thought
|end to end (?:autonomous )?driving"""
# in the title only: in an abstract these words are too common to mean anything
TITLE = r"""benchmark(?:s|ing)?|datasets?|agentic|\bllms?\b|\bvlms?\b|large language models?|vision language models?|foundation models?
|simulators?|simulation (?:framework|platform|benchmark)|data generation|testbed|\bgpt\b|embodied (?:ai|intelligence|agents?)|self improvement
|learning from|fine tuning|pre ?training"""
ANYWHERE = re.compile(ANYWHERE.replace("\n", ""), re.IGNORECASE)
TITLE = re.compile(TITLE.replace("\n", ""), re.IGNORECASE)

# Words by which a paper shows it is about robots. A paper whose primary arXiv category is cs.RO is taken at its word;
# any other paper must say so itself (see is_robotics).
ROBOT_WORDS = re.compile(r"robot|embodi|humanoid|manipulat|autonomous (?:driving|vehicles?)|self driving|\bdriving\b|vehicle|drone|\buavs?\b|quadrup|legged|locomotion"
                         r"|\bvlas?\b|vision language action|world action|dexter|grasp|teleoperat|navigat|physical (?:ai|intelligence)|sim to real|sim2real|exoskeleton"
                         r"|surgical|actuator|gripper|\bslam\b|aerial|underwater|tactile|end effector|motion planning|bimanual")

# phrases added to the selection after the first snapshot (4 December 2026)
ADDED_PHRASES = ["world action model"]


def norm(text):
    return " ".join(text.lower().replace("-", " ").split())


def is_robotics(title, abstract, primary, categories):
    """Is this a robotics paper? Yes if arXiv files it under cs.RO first, or its title names robots, or its abstract
    speaks of them: at least twice when the authors cross-listed it to cs.RO, at least three times otherwise."""
    if primary == "cs.RO" or ROBOT_WORDS.search(norm(title)):
        return True
    mentions = len(ROBOT_WORDS.findall(norm(abstract)))
    return mentions >= (2 if "cs.RO" in categories else 3)


def selected(title, abstract):
    t, a = norm(title), norm(abstract)
    return bool(ANYWHERE.search(t) or ANYWHERE.search(a) or TITLE.search(t))

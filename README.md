# Top 10 in Robot Learning 2026

A leaderboard of 2026 arXiv robot-learning papers, with a top 10 for each of 24 robotics topics: manipulation, policy learning, vision-language-action (VLA) models, world models (including world action models), benchmarks and datasets, navigation, safety, 3D and scene understanding, autonomous driving, humanoids, Agentic Robotics, locomotion, learning from video, dexterous hands, aerial robots, multi-robot systems, tactile sensing, sim-to-real, mobile manipulation, medical and surgical robotics, bimanual manipulation, human-robot interaction, underwater robotics, and soft robotics. Papers are ranked by **total citations** by default. You can switch to **citation rate** instead: total citations divided by the number of days since the paper first appeared on arXiv, which favors newer papers. Or rank by **GitHub stars** on the repository the paper links as its code, or by **votes**: readers vote for their top paper of 2026.

Each topic opens with its top 10, followed by a picture of the year (every paper drawn as a dot, by arXiv date and by the ranking measure) and the full searchable leaderboard, which sorts by citations, citation rate, GitHub stars, votes or date. Clicking a column head sorts by it, and each row unfolds to show the paper's details. Below the leaderboard, a statistics section charts papers per month, the top countries and regions and the top organizations (by papers, citation rate or GitHub stars), the topics (or, inside a topic, the other topics its papers carry), and the citation distribution. One filter bar above the leaderboard (search, country or region, month) scopes both the leaderboard and every chart. Clicking a month, a country or region, or an organization filters by it, and clicking a topic opens it. Every chart also has a table view. The address holds the view: `#manipulation` opens a topic, and the search, filters, sort and page follow a `?` (`#manipulation?sort=stars&country=US`), so any view can be shared as a link. The site has dark and light modes.

## Data

| | |
|---|---|
| Papers | 10,291 arXiv papers first submitted 1 Jan – 11 Dec 2026, from cs.RO plus robotics papers in other arXiv categories, selected by keyword matching for robot learning, robotics foundation models, agentic robotics, and datasets & benchmarks. Papers since withdrawn from arXiv are left out |
| Topics | The original 20 topics use keyword matching on title and abstract: a paper gets a topic when the topic's keywords appear in its title or at least twice in its abstract. A second pass then adds what that match leaves out, including the VLA models topic (see below). Agentic Robotics uses title-based rules with reviewed exceptions (see below). A paper can carry several topics; 859 papers (8%) fit none of the 24 and appear only under All topics |
| Citations | The higher of the Semantic Scholar and OpenAlex counts, retrieved 12 Dec 2026 (Google Scholar has no public API) |
| Citation rate | Citations ÷ days since the first arXiv version, counted to 12 Dec 2026 (minimum 1 day) |
| GitHub stars | Stars on the repository each paper links as its code, counted 12 Dec 2026. The repository comes from the paper's arXiv abstract or comments, then from Hugging Face Papers, then from the "Code" button on its project page. A repository created more than a year before the paper counts only if the paper is named after it (LeRobot, Cosmos 3), and a repository linked by several papers stays with the papers named after it, so a framework a paper merely uses is not credited to it. 2,367 papers (23%) link one; the others are left out of the stars ranking. The organization and country charts count each repository once |
| Organization / country or region | The **last author's** first listed affiliation. The place is the one the organization sits in, shown under the name the site uses for it: the list is of countries and regions, and Hong Kong, Macao and Taiwan appear as "Hong Kong, China", "Macao, China" and "Taiwan, China". For 668 highly ranked papers, including every paper in a top 10 on the site whose author block names an affiliation, it was read from the paper's own author block on arXiv. A highly ranked paper that lists no author affiliations but names the organization behind it on its first page (a team byline, or that organization's own website and code links) is credited to that organization. For the rest it comes from OpenAlex, which is less reliable |
| Votes | Readers' votes for their top paper of 2026, one per GitHub account (see below) |

## Automatic updates

Once a day the [Update data](.github/workflows/update-data.yml) workflow runs `update_data.py` on GitHub's servers. Nothing runs on anyone's own machine.

- **New papers.** It asks arXiv for the cs.RO papers, and the robotics papers in neighbouring categories, submitted since the list last reached, and lists the ones `selection.py` selects. `first_pass_topics.py`, `tag_agentic_robotics.py` and `tag_second_pass.py` give each new paper its topics. A paper already listed is never removed or re-tagged.
- **Figures.** It refreshes every paper's citations (OpenAlex and Semantic Scholar, the higher of the two) and the stars of its repository, and fills in the organization of a paper that had none once OpenAlex knows it.
- **Words.** It moves the dates and counts in this README and in the note under the page.
- **Robotics only.** A paper whose primary arXiv category is cs.RO is taken at its word. Any other paper is listed only if it speaks of robots itself: in its title, or in its abstract at least twice when it is cross-listed to cs.RO and three times otherwise (`selection.is_robotics`). On 11 December 2026 the 702 listed papers that failed this test were removed (a survey of language-model reasoning, a text-to-CAD benchmark, game world models); they are recorded in `.github/data/removed.json` and are not listed again. `remove_non_robotics.py` is the tool that did it.
- **Selection.** The first 10,308 papers were chosen on 4 December 2026 by keyword matching with a script that is not in this repository. `selection.py` holds the phrases rebuilt from that choice (it agrees with it on 90% of the papers that were listed and selects 5% of those that were not), plus "world action model", which the first choice lacked: the papers of the year that carry it were added on the first automatic run.
- **End.** The leaderboard covers papers first submitted in 2026. arXiv announces the last of them in the first days of January, so the last run is on 5 January 2027; after that the script does nothing and the data stays as it is.
- **Keys.** The workflow reads two repository secrets: `OPENALEX_API_KEY` (free, from openalex.org; needed, because OpenAlex gives a hosted runner no allowance without one) and `S2_API_KEY` (free, from Semantic Scholar; optional: without it the lookup is tried anonymously, which Semantic Scholar usually refuses, and papers it does not answer for keep their last known Semantic Scholar count).
- **Safety.** If a source returns far less than it should, or the totals fall sharply, the run writes nothing.

To try it without committing: `python3 .github/scripts/update_data.py --dry-run`.

## Second pass over the topics

The keyword match looks at each topic on its own words, which leaves three kinds of gap. `tag_second_pass.py` closes them. It only adds tags, never removes one, and prints every tag it adds with the rule behind it.

- **VLA models** (`#vla-models`): vision-language-action papers rarely say which other topic they belong to, so they have a topic of their own. A paper is tagged when its title names a VLA (the phrase, the abbreviation, or a model named after the family such as StarVLA), or when its abstract mentions VLAs at least twice. A paper whose title names a world action model is not tagged from its abstract alone, because such abstracts mention VLAs to set themselves apart from them.
- **Phrases that name a topic** but were not among its keywords, in the title or at least twice in the abstract: "sim-and-real" and "real-to-sim" (sim-to-real), "world simulator" (world models), "failure detection", "adversarial attack" and "jailbreak" (safety), "ultrasound" and "catheter" (medical and surgical), "whole-body manipulation" and "loco-manipulation" (mobile manipulation). The list is kept narrow: a broad word such as "exploration" tags the wrong papers.
- **Two topics for papers that fit no robot or task.** *Policy learning* (`#policy-learning`): imitation and reinforcement learning, diffusion and flow policies, action chunking, reward models; in the title, or at least twice in the abstract. *Benchmarks & datasets* (`#benchmarks-datasets`): a benchmark, dataset, simulator, library or toolkit in the title, or announced in the first third of the abstract ("we introduce ..., a benchmark"); a data set mentioned later is a side product and does not count. Before these, papers such as LeRobot and RoboCasa365 had no topic.
- **Wider phrases for two topics.** A title that names a robot foundation model or a generalist policy counts for VLA models (π0.7 is one and does not say VLA); video self-supervision, video pretraining and video models count for Learning from video (V-JEPA 2.1).
- **Topics that are kinds of another topic**: a paper tagged Bimanual, Dexterous hands or Mobile manipulation is also tagged Manipulation.

`papers.json` stores no abstracts, so the script reads them from a local cache that `--fetch` fills from the arXiv API (about ten minutes):

```sh
python3 .github/scripts/tag_second_pass.py --abstracts abstracts.json --fetch
python3 .github/scripts/tag_second_pass.py --abstracts abstracts.json --write
```

## Agentic Robotics

The **Agentic Robotics** tab (`#agentic-robotics`) contains the papers identified from the titles in `papers.json`, which does not store abstracts. It covers explicitly agentic robot systems; robot and embodied agents; language-driven robot planning, execution, and tool use; code policies and agent harnesses; and explicitly agentic robotics benchmarks, simulation, and training systems.

Generic multi-agent reinforcement learning, ordinary VLA models, and perception-only work do not qualify on those terms alone. Non-robotics software agents, game agents, conversational avatars, and telecommunications applications are excluded. The rules are conservative title-based heuristics with documented inclusion and exclusion exceptions, so some borderline matches and omissions remain. Existing topic tags are preserved.

Preview each match and its reason, or regenerate the tags:

```sh
python3 .github/scripts/tag_agentic_robotics.py
python3 .github/scripts/tag_agentic_robotics.py --write
```

## Voting

Each paper has a **Vote** button. It opens a prefilled issue on this repository ([form](.github/ISSUE_TEMPLATE/vote.yml)); submitting the issue casts the vote. The [Tally votes](.github/workflows/tally-votes.yml) workflow then recounts every vote issue, writes the result to `votes.json`, replies to the new issue and closes it.

- Each GitHub account has one vote: its latest. Voting again moves the vote to the new paper.
- To strike a vote (for example, from an account made only to vote), add the `invalid` label to its issue, or delete the issue. The workflow recounts without it.
- The recount reads only the arXiv ID from each issue, so a vote for a paper not on the leaderboard is refused with a reply.
- To close voting, disable the workflow and delete the vote form.

## Files

- `index.html`: the site (a single page, no build step)
- `papers.json`: the data, one record per paper
- `votes.json`: the vote tally, written by the workflow (do not edit by hand)

The topic tags are keyword-based, so expect some borderline inclusions and misses.

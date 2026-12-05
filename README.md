# Top 10 in Robot Learning 2026

A leaderboard of 2026 arXiv robot-learning papers, with a top 10 for each of 20 robotics topics: manipulation, world models (including world action models), navigation, 3D and scene understanding, safety, autonomous driving, humanoids, locomotion, learning from video, dexterous hands, aerial robots, multi-robot systems, tactile sensing, sim-to-real, mobile manipulation, bimanual manipulation, medical and surgical robotics, human-robot interaction, underwater robotics, and soft robotics. Papers are ranked by **total citations** by default. You can switch to **citation rate** instead: total citations divided by the number of days since the paper first appeared on arXiv, which favors newer papers. Or rank by **GitHub stars** on the repository the paper links as its code.

Each topic tab opens with its top 10. Below that, a statistics section charts papers per month, the top countries and organizations (by papers, citation rate or GitHub stars), the topics (or, inside a topic, the other topics its papers carry), and the citation distribution, followed by the full searchable leaderboard, which sorts by citations, citation rate, GitHub stars or date. One filter bar (search, country, month) scopes every chart and the leaderboard. Clicking a month, country or organization filters by it, and clicking a topic opens it. Every chart also has a table view. The site has dark and light modes.

## Data

| | |
|---|---|
| Papers | 10,308 arXiv papers first submitted 1 Jan – 4 Dec 2026, from cs.RO plus robotics papers in other arXiv categories, selected by keyword matching for robot learning, robotics foundation models, agentic robotics, and datasets & benchmarks. Papers since withdrawn from arXiv are left out |
| Topics | Keyword matching on title and abstract: a paper gets a topic when the topic's keywords appear in its title or at least twice in its abstract. A paper can carry several topics; 3,054 papers (30%) fit none of the 20 and appear only under All topics |
| Citations | The higher of the Semantic Scholar and OpenAlex counts, retrieved 4 Dec 2026 (Google Scholar has no public API) |
| Citation rate | Citations ÷ days since the first arXiv version, counted to 4 Dec 2026 (minimum 1 day) |
| GitHub stars | Stars on the repository each paper links as its code, counted 4 Dec 2026. The repository comes from the paper's arXiv abstract or comments, then from Hugging Face Papers, then from the "Code" button on its project page. A repository created more than a year before the paper counts only if the paper is named after it (LeRobot, Cosmos 3), and a repository linked by several papers stays with the papers named after it, so a framework a paper merely uses is not credited to it. 2,483 papers (24%) link one; the others are left out of the stars ranking. The organization and country charts count each repository once |
| Organization / country | The **last author's** first listed affiliation. For 668 highly ranked papers, including every paper in a top 10 on the site whose author block names an affiliation, it was read from the paper's own author block on arXiv. A highly ranked paper that lists no author affiliations but names the organization behind it on its first page (a team byline, or that organization's own website and code links) is credited to that organization. For the rest it comes from OpenAlex, which is less reliable |

## Files

- `index.html`: the site (a single page, no build step)
- `papers.json`: the data, one record per paper

The topic tags are keyword-based, so expect some borderline inclusions and misses.

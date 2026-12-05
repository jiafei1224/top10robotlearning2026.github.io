# Top 10 in Robot Learning 2026

A leaderboard of 2026 arXiv papers on **robot learning**, **robotics foundation models**, **agentic robotics**, and **datasets & benchmarks**. Papers are ranked by **total citations** by default. You can switch to **citation rate** instead: total citations divided by the number of days since the paper first appeared on arXiv, which favors newer papers.

Each theme tab opens with its top 10. Below that, a statistics section charts papers per month, theme overlap, the top countries, organizations and topics, and the citation distribution, followed by the full searchable leaderboard. In the all-themes view, each bar is split by the main theme of its papers. One filter bar (search, topic, country, month) scopes every chart and the leaderboard, and clicking a bar filters by it. Every chart also has a table view. The site has dark and light modes.

## Data

| | |
|---|---|
| Papers | 10,321 arXiv papers first submitted 1 Jan – 4 Dec 2026 (all of cs.RO, plus robotics papers from other arXiv categories) |
| Themes | Keyword classification of title and abstract; a paper can belong to several themes, and its highest-scoring theme is its main theme |
| Citations | The higher of the Semantic Scholar and OpenAlex counts, retrieved 4 Dec 2026 (Google Scholar has no public API) |
| Citation rate | Citations ÷ days since the first arXiv version, counted to 4 Dec 2026 (minimum 1 day) |
| Organization / country | The **last author's** first listed affiliation. For the 505 top-ranked papers it was read from the paper's own author block on arXiv; for the rest it comes from OpenAlex, which is less reliable |

## Files

- `index.html`: the site (a single page, no build step)
- `papers.json`: the data, one record per paper

The theme classification is keyword-based, so expect some borderline inclusions and misses.

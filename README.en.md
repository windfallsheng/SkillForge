# SkillForge · Skill Smithy

[中文](README.md)

> A workshop that gathers "AI craft" in one place — forging day-in, day-out repetitive labor into handy tools summonable by a single sentence. Every skill in the forge is a set of crafting instructions written for AI: one natural-language phrase calls it up, and it produces standardized output following a fixed procedure. The craft is host-agnostic — swap a thin frontmatter envelope and the same skill travels from one AI assistant to another.

Every skill enters through SKILL.md — the frontmatter, the generation flow, and the config pointer (user-editable config lives in user-config.md, read before every run) stay at the entry, while heavy content is split into resources/ by generation stage (or flat helper files such as design-system.md and scripts/). The AI reads each part only when it reaches that stage, keeping the resident context footprint small.

## Output Gallery

All of the following are real screenshots of actual output produced by these skills.

<table>
<tr>
<td align="center" width="50%">
  <img src="docs/images/daily-report.png" alt="Daily report output page" width="100%"/><br/>
  <sub>Daily report output page (task progress / tomorrow's plan / risks & blockers, three-section cards)</sub>
</td>
<td align="center" width="50%">
  <img src="docs/images/meeting-minutes.png" alt="Meeting minutes output page" width="100%"/><br/>
  <sub>Meeting minutes output page (meeting info / conclusions / agenda / action items, five-section cards)</sub>
</td>
</tr>
<tr>
<td align="center" width="50%">
  <img src="docs/images/article-to-html.png" alt="Article mounting output page" width="100%"/><br/>
  <sub>Article mounting output page (dark cover + componentized body, charts redrawn as vectors)</sub>
</td>
<td align="center" width="50%">
  <img src="docs/images/magic-deck.png" alt="Magic slide deck cover" width="100%"/><br/>
  <sub>Magic slide deck cover (default layout look: 16:9 stage + playback + templates + themes; further customization supported)</sub>
</td>
</tr>
<tr>
<td align="center" width="50%">
  <img src="docs/images/deck-stage.png" alt="Deck-stage PPTX cover page" width="100%"/><br/>
  <sub>Deck-stage PPTX cover page (lossless HTML capture, natively editable pages)</sub>
</td>
<td align="center" width="50%">
  <img src="docs/images/prompt-pouch.png" alt="Prompt pouch management console" width="100%"/><br/>
  <sub>Prompt pouch management console (groups / search / favorites / tags / import & export)</sub>
</td>
<td align="center" width="50%">
  <img src="docs/images/prompt-coach.png" alt="Prompt coach dashboard" width="100%"/><br/>
  <sub>Prompt coach dashboard (learning progress / template library / profile / case library, shared with preflight)</sub>
</td>
</tr>
</table>

## Skill Categories

Skills are grouped by "what they ultimately produce" — one skill belongs to exactly one category. Categories exist only for repository organization and navigation; installation always copies skills flat into the target AI assistant's skill directory, regardless of category.

| Category | Description | Skills |
|:---|:---|:---|
| Report showcase | Multi-source data assembly (a paragraph, descriptions in files, images & materials, verbal additions — anything becomes copy) into periodic reports (daily / weekly / monthly / quarterly / annual) and a team daily-report collector | daily-report, weekly-report, monthly-report, quarterly-report, annual-report, team-report-collector |
| Document mounting | Document conversion & beautification: Word / Markdown / plain text → polished HTML + per-chapter screenshots; Chinese ↔ English twin documents; one-page posters | article-to-html, twin-docs, one-pager |
| Engineering efficiency | Pandoc-based document ⇄ Markdown conversion (docs → structured Markdown / Markdown → Word·PDF): mechanical Pandoc conversion + AI proofreading against errors; release notes & CHANGELOG generation | doc2md, md2doc, release-notes |
| Presentation showcase | From content to presentation: HTML-form magic slides (playback + templates + themes) and .pptx stage decks (natively editable pages + cover captures) | magic-deck, deck-stage |
| Data preparation | Excel / CSV / JSON cleaning into structured data (transparent cleaning steps, full audit trail, overview report), git commit heatmaps, and a universal data collector (git/file/remote channels → standard JSON, the unified data source for all five report skills) | data-prepper, commit-heatmap, report-collector |
| Communication & collaboration | Meeting minutes (action items with owners and deadlines, the source of the reporting chain), prompt management (prompt-pouch local console), prompt coaching & preflight (learning + optimization), decision logs and session handoff snapshots (memory-recap) | meeting-minutes, prompt-pouch, prompt-coach, prompt-prep, decision-log, memory-recap |
| Investing assistance | Personal investment compass dashboard: single-file HTML (seven-theme skin dock + nine data blocks: quotes / signals / portfolio / grid ladder / factor scoring / watchlist + AI chat drawer) + seven local JSON data contracts + one-click Python refresh chain + anchored grid backtest report + cloud deployment package deploy/ | mentor |
| Skill crafting | The meta skill that forges skills themselves (create skills / plugins) and skill health checks | meta-forge, skill-doctor |
| Local workspace | A personal AI workspace (guided creation of multiple isolated workspaces, module-market tabs) and StarPort — a zero-dependency local-service unified entry that opens every skill page from one dashboard | workdock, launchpad |

## Skill List

| Skill | Category | Directory | Description |
|:---|:---|:---|:---|
| daily-report | Report showcase | [daily-report/](daily-report/) | Multi-source daily reports (today's task progress / tomorrow's plan / risks & blockers): a paragraph, descriptions in files, images, or verbal additions all work; natural-language dates (today / yesterday / last Wednesday / Oct 20); consecutive multi-day batch; custom templates; 12-industry dictionary |
| weekly-report | Report showcase | [weekly-report/](weekly-report/) | Multi-source weekly reports (this week's conclusion + task progress / next week's plan / risks & blockers + weekly overview card); configurable week end (default Friday); natural-language week targeting (this week / last week / 2nd week of October / holiday-anchored) |
| monthly-report | Report showcase | [monthly-report/](monthly-report/) | Multi-source monthly reports (four sections: monthly overview / key achievements / problems & improvements / next month's plan); developer users can aggregate the month's git commits; 12-industry dictionary, custom templates, natural-language month targeting |
| quarterly-report | Report showcase | [quarterly-report/](quarterly-report/) | Multi-source quarterly summaries (four sections: quarter overview / key achievements / problems & improvements / next quarter's plan): core data cards with QoQ (vs last quarter) and YoY (vs last year) dual baselines, overview includes a Q1–Q4 trend chart; achievements in an M1/M2/M3 monthly timeline; 12-industry dictionary, custom templates |
| annual-report | Report showcase | [annual-report/](annual-report/) | Multi-source annual summaries (five sections: year overview / core achievements / experience & growth / shortcomings & reflection / new-year plan); developer users can aggregate the year's git commits; 12-industry dictionary, custom templates, natural-language year targeting |
| team-report-collector | Report showcase | [team-report-collector/](team-report-collector/) | Team daily-report collector: three intake paths (verbal / file batch / page export) into reports.json as the single source of truth + a single-file offline collection HTML (form filling + localStorage draft + JSON export/import + five-theme skinning) + a date-grouped summary md |
| article-to-html | Document mounting | [article-to-html/](article-to-html/) | Word / Markdown / plain text → polished standalone HTML (Source Han Sans SC + Roboto, both free for commercial use; charts redrawn with HTML/CSS), per-chapter screenshots (Retina 2x); a ready-made HTML file can be captured directly or beautified first |
| twin-docs | Document mounting | [twin-docs/](twin-docs/) | Chinese documents translated & synced into English versions (or reverse): glossary consistency, title hierarchy / tables / code blocks / links matched item by item, two-way sync checks for drift |
| one-pager | Document mounting | [one-pager/](one-pager/) | A theme or one-line idea → one-page HTML poster (big title + quote + key-point blocks, one-screen vertical, print-friendly) + optional PNG capture; 32 layout templates (seven stylistic schools: modernism / editorial / data-business / art schools / Chinese-style / avant-garde / scenario-specific) × 25 color themes switchable on the fly (800 combos) |
| doc2md | Engineering efficiency | [doc2md/](doc2md/) | Word / PDF / Markdown docs → structured Markdown (optional requirement packing) (thin entry + resources volumes); auto-detects Pandoc and guides cross-platform installation when missing |
| md2doc | Engineering efficiency | [md2doc/](md2doc/) | Markdown docs → Word / PDF deliverables; auto-detects Pandoc and guides cross-platform installation when missing; dual PDF paths (xelatex / Chrome print fallback) |
| release-notes | Engineering efficiency | [release-notes/](release-notes/) | git commits between two version tags → bilingual release notes + CHANGELOG entry (categorized summary + user-perspective rewrite + commit stats) + pre-publish npm self-check list |
| magic-deck | Presentation showcase | [magic-deck/](magic-deck/) | Content → single-file HTML slide deck (16:9 stage + playback engine + 61 layout templates + 17 themes + 25 domain template packs + nine chart animations + animation library + fullscreen pure-playback mode): autoplay/loop/interval, keyboard hotkeys, in-page links, per-page PNG captures and body copying |
| deck-stage | Presentation showcase | [deck-stage/](deck-stage/) | Reports / materials → professional .pptx stage decks: three-question interaction (materials → page skeleton table → build method), regular pages natively editable (data cards / timelines / bar charts / pie charts / line charts), cover & closing pages captured losslessly from HTML, speaker notes per page; visuals share the same source as the report family (tech/biz/mono/light/warm five themes) |
| data-prepper | Data preparation | [data-prepper/](data-prepper/) | Excel / CSV / JSON raw data cleaned into structured data: format detection → cleaning (transparent cleaning steps, full audit trail, no guessing) → JSON/CSV output → data overview report (field profiles / distributions / outliers / cleaning log) |
| commit-heatmap | Data preparation | [commit-heatmap/](commit-heatmap/) | git commits from the past year → GitHub-style commit heatmap HTML (53 weeks × 7 days cells, five intensity levels + stat cards for total commits / longest streak / active-day ratio / most active day), offline with zero dependencies, three themes |
| report-collector | Data preparation | [report-collector/](report-collector/) | A universal data collector: git (commit aggregation / additions-deletions / daily-weekly-monthly distributions / milestones, built-in generated-file exclusion list) / file (key-point extraction) / remote (web fetch) channels → standard JSON + report-state.json incremental caching + collection summary; the single source of truth (DATA_SOURCES) for the daily/weekly/monthly/quarterly/annual report skills |
| meta-forge | Skill crafting | [meta-forge/](meta-forge/) | The meta skill: forges complete skill packages from requirements (thin entry + resources split + user-config), auto-embeds the eight mechanisms (CONFIG_VERSION key / user-config extraction / reference dual-track / doc-sync self-check discipline / preserve list / multi-file isolation / infringement-free, desensitized & offline / output reforge upgrades, page-family reference — HTML outputs default to a page family), auto-registers in the README category table, cli.js CATEGORIES and package.json files on repo entry (no skill missing from the npm package) |
| skill-doctor | Skill crafting | [skill-doctor/](skill-doctor/) | Skill health check: static checks on a skill directory (frontmatter matches directory name / resource references reachable / config version / placeholder residue / HTML-skill font desensitization, multi-file isolation & version stamps), three-section report with file-and-line-level locations |
| meeting-minutes | Communication & collaboration | [meeting-minutes/](meeting-minutes/) | Multi-source meeting minutes (five sections: meeting info / conclusions / agenda discussion / resolutions & action items / next meeting): action items with owners and deadlines (source of the reporting chain, citable by daily/weekly/monthly/quarterly reports); built-in 12 meeting-type dictionaries, custom templates |
| prompt-pouch | Communication & collaboration | [prompt-pouch/](prompt-pouch/) | Prompt management console: generates and maintains a local HTML management page (group sidebar / search / drag & button sorting / favorites / {variable} interpolation / one-click copy / full tag interactions / JSON import & export / group emoji quick panel), data stored in data/prompts.json with rolling backups in backup/, page and data separated, dual-hand collaboration (direct page edits + AI writing) |
| prompt-coach | Communication & collaboration | [prompt-coach/](prompt-coach/) | Prompt coach: a 7-concept learning path (goal / context / constraints / format / examples / decomposition / iteration) with the user's own real inputs as teaching material (rewrite demos + micro-drills), Socratic questioning, mastery gates, progress persisted for resume-anytime learning; ships with a coach dashboard HTML page (path progress / template library / profile / case library, local serve.py, pre-write backups; scroll-hide header — slides out on scroll-down, reveals on scroll-up, force-shows at top) |
| prompt-prep | Communication & collaboration | [prompt-prep/](prompt-prep/) | Prompt preflight, manual-only (/prompt-prep): turns colloquial or vague input into structured prompts — four-dimension assessment (goal / context / constraints / format) → restrained clarifying questions (≤3 per round, multiple-choice, default assumptions) → three-part rewrite (optimized prompt / change log / assumptions) → execute or save as a reusable template; configurable execution (ask after preview / run directly + temporary --go/--ask override), sharing profile & templates with prompt-coach; since v7 every preflight silently saves to the prep-history console (lazy-init HTML artifact, auto session grouping, time/content filtering, edit/delete, one-click save to pouch, SAVE_HISTORY can be disabled) + template management entry (edit/delete/set-default via AI writing the shared data dir, works without prompt-coach installed) |
| decision-log | Communication & collaboration | [decision-log/](decision-log/) | Important decisions logged as quadruples (conclusion / trade-offs / rejected alternatives / applicable & expiry conditions): aggregated by topic, INDEX index, searchable & reviewable anytime |
| memory-recap | Communication & collaboration | [memory-recap/](memory-recap/) | Session handoff snapshots: at session close/open, distills main ideas / intents / reusable prompts / next steps into HANDOFF.md; reusable prompts dispatched to prompt-pouch, key decisions to decision-log |
| mentor | Investing assistance | [mentor/](mentor/) | Personal investment compass dashboard: single-file HTML (seven-theme skin dock + nine data blocks incl. A/HK/US indices & gold-silver quotes, PE/PB factor scorecard, watchlist workbench, risk-control center, scenario calculator + AI chat drawer with multi-model SSE streaming) + seven local JSON contracts (config/holdings/presets/watchlist/simulations/ai/risk-presets) + one-click Python refresh chain + anchored grid backtest HTML report + cloud deployment package deploy/ (auth shell + compute chain + deployed pages) |
| workdock | Local workspace | [workdock/](workdock/) | Personal AI workspace: guided creation of multiple isolated local workspaces (career template presets, theme/layout options), module-market tab install/uninstall, per-workspace data isolation (UUID keys); say "build me an XX" to generate a new module from the scenario library (sample data pre-filled, see it first then refine); pre-write auto-backup + package export-import + LAN sharing (DOCK_TOKEN auth) |
| launchpad | Local workspace | [launchpad/](launchpad/) | StarPort: a zero-dependency local-service unified entry — one dashboard opens every skill page (prompt-pouch direct mount / workdock & mentor one-click delegation / artifacts auto-collected), a ~/forge-pages drop-in HTML shelf, custom directories; double-click desktop launcher (works without AI), auto-backup on PUT writes, DOCK_TOKEN auth |

## Quick Start

```bash
npm i -g skill-forge-hub        # global install
skill-forge ls                  # list all skills (read-only)
skill-forge init                # interactive skill picker, auto-detects & installs to your AI assistant's skill directory
npm install -g skill-forge-hub@latest   # upgrade the CLI itself (recommended: force latest, predictable)
skill-forge update              # upgrade installed skills (config-version aware, local config protected)
```

After installation, just say "write a daily report", "write a weekly report", "write a monthly report", "write a quarterly report", "write an annual report", "take meeting minutes", or hand it a document to trigger a skill; asking "how do I use daily-report / meeting-minutes / deck-stage" prints the usage guide.

## Documentation

| Document | Content |
|:---|:---|
| [docs/install.en.md](docs/install.en.md) | Installation & upgrade in depth: both install methods, command reference, upgrade & config-protection mechanics, maintainer conventions (CONFIG_VERSION bump rules). Chinese version [docs/install.md](docs/install.md) |
| [docs/architecture.en.md](docs/architecture.en.md) | Architecture & conventions: directory layout, skill anatomy (thin entry + resources), the eight mechanisms, splitting conventions, general principles. Chinese version [docs/architecture.md](docs/architecture.md) |
| [docs/usage-examples.en.md](docs/usage-examples.en.md) | Skill usage scenario examples: daily-report / prompt-pouch / both PPT forms / meeting-minutes, full chain from install to reforge. Chinese version [docs/usage-examples.md](docs/usage-examples.md) |
| [skillforge-guide](https://windfallsheng.github.io/SkillForge/) | Built-in usage guide (txt + html in every skill's resources/): ask the AI 'how to use skillforge' and it reads the guide and opens the styled page; live hosted guide at the GitHub Pages public URL (permanent) |
| [llms.txt](llms.txt) | AI retrieval entry (llmstxt.org standard): a bilingual structured site map of this repository that AI crawlers and search engines can parse to grasp the full scope and all 28 skill entry points; also published via GitHub Pages |
| [SKILLS_CATALOG.md](SKILLS_CATALOG.md) | Per-skill bilingual catalog: a standalone citable profile for each of the 28 skills, ready to excerpt for skills.sh / awesome-claude-skills directory submissions and article citations |
| [docs/articles/](docs/articles/) | Hands-on articles (8): overview / prompt-pouch / memory-recap / magic-deck / meeting-minutes / mentor / workdock / launchpad; [docs/directory-submission.md](docs/directory-submission.md) directory submission kit (awesome-claude-skills PR material & steps / skills.sh publishing guide / gh login guide) |
| [CHANGELOG.en.md](CHANGELOG.en.md) | Version changelog. Chinese version [CHANGELOG.md](CHANGELOG.md) |

## License

[MIT](LICENSE)

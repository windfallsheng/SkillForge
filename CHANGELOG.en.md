# CHANGELOG

[中文](CHANGELOG.md)

Version history of the SkillForge npm package `skill-forge-hub` (command name `skill-forge`).

## 1.3.97 (2026-12-29)

**Mentor deploy@1.75.5→1.75.6 + prompt-prep v7 + launchpad semantic version 1.0.0**

- **Mentor deploy@1.75.5**: captcha triple fix (rotation removed / slot icon brightened / trajectory heuristic relaxed / loadSeq anti-race) + admin share QR code (SVG endpoint + QR column + copy/download) + presets AppleDouble guard + optional HTTPS (MENTOR_SSL_CERT/KEY)
- **Mentor deploy@1.75.6**: share-link UI polish — action buttons in .qr-ops compact container (fixes giant gold-gradient buttons), 🔍 view-large + "click to zoom" hint, 🗑 delete with "delete & revoke" confirm modal, share section moved to Access & Security tab (badge follows)
- **prompt-prep v7**: prep-history console (lazy-init HTML artifact + session grouping + filtering + one-click save to pouch) + template management (edit/delete/set-default via AI writing shared dir) + reference.html committed + history save toggles (--no-history/--history)
- **launchpad**: external semantic versioning (launchpad.py VERSION 1.0.0 shown in footer "星港 vX.Y.Z", internal upgrade detection still page-stamp) + serve-spec update + 3 new skill entry card images (deck-stage/memory-recap/prompt-coach) + magic-deck card update

## 1.3.96 (2026-12-28)

> Backfill: 1.3.84~1.3.95 npm publishes blocked by registry staged-state 409; 1.3.96 actually shipped.

**Mentor deploy@1.73.62→1.73.65**

- Slider follow/smoothness polish; QR SVG clipping fix (drop mm units, align viewBox); holdings entry guest read-only view (pos renamed to holdings form); QR action-column consolidation
- docs: cloud TLS rollout (self-signed cert + Nginx 8443 reverse proxy)

## 1.3.82 (2026-12-25)

> Backfill: 1.3.83 blocked by 409, skipped.

**Mentor deploy@1.73.58→1.73.61**

- Permission group modal + 17-module list + dual-tab identity rework; dual-tab active-state invisible fix (drop color-mix, hand-written vars for 7 themes); mobile slider missing shape fix (star bare path data + WebView fill defect, SVG flattened); guest QR popup-on-issue + larger modal + scroll lock; --tx/--acc alias rename

## 1.3.80 (2026-12-25)

> Backfill: 1.3.79 blocked by registry staged-state 409, re-shipped as 1.3.80 (no content change).

## 1.3.79 (2026-12-28)

**Mentor deploy@1.75.3→1.75.4 (push docs + perm-modal empty badge fix)**

- Push docs: usage-guide adds "Push alerts (3 channels)" section (none/Telegram/SMTP setup steps + privacy note); data-contract adds 4.11 push field contract (channel/alert_pct/requiet_hours + tg/sm credentials + 3 behavior notes)
- Deploy perm-group modal: pm-tag badge renders an empty pill when creating/editing custom groups — `#pm-tag:empty { display:none; }`; preset-group label unaffected
- Huawei Cloud synced live (serve.py single-file upgrade + service restart + re-refresh to backfill version field)

## 1.3.78 (2026-12-24)

**Mentor @137 + @138 double release (deploy@1.73.30 → 1.73.31)**

- @137 polish: tech-blue theme warning badge switched from cyan to amber (cyan diverged from the universal "yellow/amber = warning" intuition; all three color tokens now align with night-gold warning semantics)
- @138 fix: History Center dialog content flush against edges — body had overridden padding to 4px 2px, making section cards nearly touch the dialog border; now inherits default dialog-body padding (16px 20px desktop / 14px 14px mobile). Audited all other dialogs: no similar issue
- Deploy package deploy@1.73.30 → 1.73.31, synced to the Huawei Cloud instance

## 1.3.77 (2026-12-24)

**Mentor @109→@136 full catch-up + deploy package moved out of skill with dual-source remote pull (deploy@1.73.28)**

- Chat management overhaul: @130 multi-chat pinning, @133 title-bar pin button for current chat, @134 toasts for pin/rename/delete, @135 SVG pin dual-state icon (tilted hollow grey ↔ upright solid gold + rotation), @129 recent-activity ordering, @132 card title-bar button wrap fix
- Interaction & deploy fixes: @109-@113 (admin entry / close button / slider CAPTCHA / model config / model dropdown width / watchlist-holdings grouping), @114 read-only guest mode, @127 data health card
- @131 three-line consistency audit: byte-level alignment of standalone/deploy pages with source of truth
- **@136 architecture: deploy project moved out of the skill** — deploy/ (~23MB) migrated to Pyxis repo mentor-deploy/, replaced by dual-source remote pull (GitHub public package repo mentor-all-packages primary + Huawei Cloud /dl public endpoint backup, anonymous curl without git/account); new deploy-version file as upgrade-check anchor; npm package size greatly reduced
- Deploy pull flow hardening: curl timeouts + tar integrity check + explicit failover order

## 1.3.76 (2026-12-23)

**Mentor @105→@108 four-in-a-row + deploy@1.66.0→1.72.0 + docs & guide sync + three-side alignment**

- mentor@105→@108: share overhaul (multi-message selection + three expiry tiers + history management), guest codes stored in plaintext + open-folder entry on admin page, theme sync across all pages (global key mentor-theme), history center enhancements
- deploy@1.66.0→1.72.0: slider CAPTCHA with 7 random shapes + rotation (auto-enter homepage after verification + double-response fix), admin bottom action bar as floating card (no divider / top shadow / rounded corners / damping bounce), width aligned to content box (1232px) + bottom-hit pulse bounce
- Docs sync: README / SKILLS_CATALOG / mentor-intro descriptions updated (nine data blocks + seven JSON contracts + AI chat + deploy package); skillforge-guide communication row now includes prompt-coach / prompt-prep, all 28 copies synced via sync-guide
- Pyxis repo alignment: pyxis/ compute core 12 files synced with source of truth (local repo had fallen behind the cloud, verified file-by-file md5)

## 1.3.75 (2026-12-21)

**Custom dialogs/confirms/dropdowns across all skill pages (zero native controls)**

- mentor@104 / launchpad@150 / prompt-pouch@76 / prompt-coach@21 / dock@46 (incl. modules books/budget/design) / magic-deck@17 / memory-recap@3: all native select dropdowns, confirm dialogs and prompt inputs replaced with custom implementations (sel-custom wrapped dropdown + Promise-style confirm + custom input modal), modal z-index layering above ambient layers
- Unified component trio: dropdown shell (display:none data source + button + fixed list + MutationObserver for dynamic rows + no-op write for unchanged values), confirm (mask layer + configurable okText/cancelText + resolve true/false), input modal (Enter confirm / Escape cancel / mask click cancel)
- Reforge: .qoder-cn/skills copies and ~/MyWork/prompt-pouch instance synced to latest version stamps (pouch-id kept, user data untouched)

## 1.3.74 (2026-12-21)

**Skill rename: spec-doc2spec → doc2md, spec-spec2doc → md2doc (aligned with SpecCore CLI command names)**

- Directory rename (git mv) + SKILL.md frontmatter name field and trigger words synced ("doc2md 使用指南" / "md2doc 使用指南")
- Repo-wide registrations synced: README catalog, cli.js CATEGORIES, package.json files, llms.txt, SKILLS_CATALOG, docs/architecture, meta-forge skillforge-guide dual versions + all skill snapshots
- History archives keep old names: CHANGELOG history entries, docs/designs design docs, docs/articles history articles (facts recorded at the time)



**Skill rename: spec-doc2spec → doc2md, spec-spec2doc → md2doc (aligned with SpecCore CLI command names)**

- Directory rename (git mv) + SKILL.md frontmatter name field and trigger words synced ("doc2md 使用指南" / "md2doc 使用指南")
- Repo-wide registrations synced: README catalog, cli.js CATEGORIES, package.json files, llms.txt, SKILLS_CATALOG, docs/architecture, meta-forge skillforge-guide dual versions + all skill snapshots
- Historical archives keep old names: CHANGELOG history entries, docs/designs design docs, docs/articles articles (records of the facts at the time)

## 1.3.73 (2026-12-18)

**Mentor @93→@97 mobile touch-chain fixes + cloud deploy package deploy@1.55.0 + key discipline**

- **@93/@94 AI fab undraggable/unopenable on real phones (two rounds)**: 5px follow threshold too sensitive swallowing clicks → dual thresholds (10px follow + 12px total displacement); iOS Safari setPointerCapture throws → try/catch + touch fallback; real-phone PointerEvent implementations diverge (iOS Safari / WeChat XWeb / Harmony ArkWeb — simulators can't catch) → touch devices use a touch-event main chain (touchstart without preventDefault keeps click synthesis, <12px displacement never takes over, pointer chain handles mouse only)
- **@95 full-width AI drawer on phones + resizer touch chain**: drawer opens full-width on phones by default, narrowing is session-temporary; resizer rebuilt on the touch chain like @94 (hot zone 10→26px, width floor clamped to viewport); double-click toggle desktop-only
- **@96 dual fix (startup freeze + resizer can't reach full width)**: aiLoad deferred to idle (requestIdleCallback first, 800ms fallback); edge-snap-to-full in resMove (finger within 24px of the screen edge in the widening direction snaps to innerWidth)
- **@97 root fix (startup freeze + handle flush to inner edge)**: real culprit = event-binding window (fab rendered seconds before the script-tail bindings + mermaid defer delaying DOMContentLoaded) → fab drag/click fully switched to document capture-phase delegation, moved to the top of the main script (§0.5); 10 blocks render in setTimeout(0) shards after signals.json arrives (longtask hundreds of ms → ~140ms); full-width resizer handle flush against the drawer inner edge (reverts the @96 17px inset compromise) + widening-direction detection in resMove
- **deploy@1.55.0 key discipline**: added .env.example (empty template) + .gitignore (.env/.auth/logs never committed or packaged); API keys read from environment variables only (api_key_env), never written into config.yaml; serve.py serves all HTML responses with no-store to defeat phone caching
- Regressions: touch 14/14 + desktop 6/6 + 6x CPU throttling slow-machine simulation (drag responsive at 875ms within the binding window, fully smooth)

## 1.3.72 (2026-12-18)

**fix**: deploy packaging discipline — web/.mentor-id no longer distributed with the package (auto-generated on first server run), gitignore updated

## 1.3.71 (2026-12-18)

**Mentor @90→@92 two UX fixes + cloud deploy package deploy@1.48.0→1.50.0**

- **@91 AI zone hint no longer truncated**: folded-card hints were single-line nowrap + ellipsis, cutting the AI zone's long hint down to "点模型解读让已配…" — switched to -webkit-line-clamp 3 lines so the full text shows (long hints fully visible, short-hint cards unaffected); footer version stamp also bumped from the previously missed @88→@91
- **@92 search button text color follows theme**: the search button's text color was hard-coded #0b1120 (designed for the night-gold theme), clashing with dark-accent themes (paper blue / mint / bull-red) — now var(--px-btn-fg), unified with the @84 .btn system (white text on dark accents, dark text on bright accents)
- Four-site propagation (reference.html template / local instance / launchpad instance / deploy/web) + browser verification

## 1.3.70 (2026-12-18)

**Mentor skill @44→@90 fully synced into repo + cloud deploy package deploy@1.48.0 + prompt-coach @18→@19 + prompt-prep v4→v6**

- **mentor @44→@90**: skill edition aligned with the repo (repo was stuck at @43) — AI isolation zone (CB dual-low + model interpretation + share links), signal color chips / card system / position progress bars / donut chart / responsive layout, in-chat message search + session history dialog (name/date dual search), robot icon four-part animation, standalone history dialog, @90 search bar interaction rework (magnifier as pure visibility toggle + slide animation + dedicated search button) — all landed at once
- **mentor cloud deploy package deploy/** (deploy@1.48.0): auth shell + page server + AI chat API (serve.py) + compute chain (core/ ten modules: market fetch / signal calc / grid engine / backtest / AI review / risk gate etc.) + deploy-edition page web/mentor.html (server-injected CLOUD branch) + AI rendering vendor bundle (marked/DOMPurify/mermaid/highlight.js/KaTeX + fonts) + refresh chain scripts/refresh.py + plan presets presets/ + holdings example & IP geo database; packaging discipline hard gate (no runtime data / secrets / sessions in the package); deploy@1.47.0→1.48.0 search bar interaction rework
- **prompt-coach @18→@19**: consumes preflight sedimentation signals during diagnosis (edited/bad-heavy or forgotten templates → targeted drill topics inserted into the teaching order); my-templates merge gains a degradation path (preflight not installed → silent skip); feedbackLog supports the `edited` verdict (written by preflight v5+, excluded from 👍/👎); demos prefer anchoring on the user's own templates
- **prompt-prep v4→v6**: tiered clarity gate CLARITY_GATE (relaxed/balanced/strict + deterministic pre-screening at both ends + explainable statements + polite-probe pragmatics first); explicit scene routing (upgrades the old template cross-check); heavy-edit signal verdict:"edited" feedback (preflight writes → coach consumes teaching loop); corrupted template JSON fallback (.corrupt rename, flow never blocked); coach nudge now quotes session data; CONFIG_VERSION 4→5 (CLARITY_GATE field); everything adapted to the dual-file layout (templates.preset.json + templates.user.json)
- **repo hygiene**: .gitignore narrows mentor runtime artifacts (.installed-manifest / .tmp-docs / deploy data runtime JSON); holdings example & IP db stay as shipped artifacts

## 1.3.69 (2026-12-14)

**Two new prompt skills: coach (prompt-coach) + preflight (prompt-prep); coach dashboard pouch-style 5 themes & back-to-top; coach dashboard @3 featured templates / pouch handoff / free resources / round progression / whistle logo animation; coach dashboard @4 collapsible sections & data-driven resources; coach dashboard @5 pouch entry via Starport launchpad; workdock dock@17 boat animation realism overhaul & null-safety guards; dock@18 boat shape & track fixes**; workdock dock@19 boat track & theme-aware colors & sail refinements; workdock dock@20 sample-level nose-dive fix & sheet line / mast flag shaping; workdock dock@21 boat depth-turning (foreshortening); coach dashboard prompt-coach@6 scroll-hide header; meta-forge page-family design system; workdock dock@22 boat water-level U-turn & classic nautical colors; workdock dock@23 chunky-line root-cause fix & bigger sails; workdock dock@24 random-wander beam & wave redesign; workdock dock@25 popup anchor positioning fix; workdock dock@26 sail redesign & pouch-style ambiance; workdock dock@27 mast rake correction; workdock dock@28 extended start dwell; workdock dock@29 mainsail direction fix & speed rebalance; workdock dock@30 post-lap dwell fix; workdock dock@31 jib sheet & beam-through-sail fix; workdock dock@32 moon breathing halo; workdock dock@33 dock turn-around fix

- **prompt-coach**: a 7-concept learning path (goal → context → constraints → format → examples → decomposition → iteration) with the user's own real inputs as teaching material (before/after rewrite demos + micro-drills with instant feedback), Socratic questioning, per-concept mastery gates, progress persisted for resume-anytime learning; ships with a coach dashboard HTML page (learning progress / template library / profile / case library, serve.py with rolling pre-write backups ×3; page wears the same four-layer tech ambience as prompt-pouch — grid / stars / scanlines / moving scan band, card backgrounds switch with 5 themes (warm brown gold default / deep blue tech / IDEA dark / IDEA light / mint green, bottom-right theme dock click-to-switch with localStorage memory and a 650ms cross-fade), plus a back-to-top button that fades in after scrolling past one screen; @3 adds a coach-whistle logo animation (whistle sway / sound-wave ripple / halo breathing, auto-off under prefers-reduced-motion) — the template library gains 8 one-click featured templates (dedupe on name), a prompt-pouch banner linking straight to the pouch dashboard, and 8 curated free resources (Anthropic/OpenAI/Google official guides, Learn Prompting, promptingguide.ai, Awesome ChatGPT Prompts, Claude prompt library, Alibaba Cloud Bailian); the learning path supports round progression after mastering all 7 concepts (round 1 beginner → round 2 intermediate → round 3+ advanced, history in roundHistory)
- **prompt-prep**: manual-trigger only (disable-model-invocation — never intervenes in daily conversations) — four-dimension assessment (goal / context / constraints / format) → restrained clarifying questions (≤3 per round, multiple-choice, default assumptions) → three-part rewrite (optimized prompt / change log / assumptions to confirm) → execute or save as a reusable template; configurable EXEC_MODE (ask/go) + temporary --go/--ask override; shares profile & template library with prompt-coach (~/forge-pages/prompt-coach/data/)
- **coach dashboard prompt-coach@6**: scroll-hide/reveal header (same as launchpad) — the sticky header slides out of view (translateY(-100%), .28s easing) when scrolling down past the threshold (>80px), reveals immediately on scroll-up, force-shows at top; rAF-throttled passive scroll listener, transition auto-off under prefers-reduced-motion; anchor nav & back-to-top keep working
- **meta-forge page-family design system**: new HTML-producing skills default to a "page family" for page look & feel (report-card family / workbench family / long-form layout family / poster family / data-dashboard family); in-family visual style, layout skeleton and interaction components apply by default (scroll-hide header, back-to-top, theme dock, four-layer tech ambience, anchor nav — five shared components with spec code), so users no longer need to re-describe the page effect every time; page-family selection is mandatory in the clarification list when HTML output is involved
- **coach dashboard prompt-coach@5**: pouch entry now opens via Starport launchpad — the "Open Pouch" button no longer hard-codes the localhost:8933 direct link: same-origin direct jump to the pouch entry when hosted by Starport, port probing (8765 onward) to the launchpad home when opened standalone, install guidance toast when Starport is not detected ("install Starport"); banner hint text changed from "ask AI to start the service" to install/usage guidance
- **coach dashboard prompt-coach@4**: ① collapsible sections — all 6 section headers (learning path / templates / featured templates / free resources / profile / examples) are click-to-fold with a rotating caret arrow, fold state remembered per coach-id across reloads, controls inside headers unaffected; ② data-driven free resources — the 8 external links now render from data/resources.json (built-in seed fallback), add/remove/edit via AI-edited JSON, refresh to see, no page code changes
- **workdock dock@33**: dock turn-around fix (critical bug) — after a lap the boat should dwell at the start point facing right (departure pose), but measured rotateY was stuck at 179.6° (facing away from the viewer, also departing facing away next lap); root cause: the dwell righting trigger reset flip.at every frame during the dwell, so the 0.45s righting animation never advanced; added a lastUv state to fire it only on the first dwell frame. Measured: 178.9°→0 righting done in 0.44s, stable dwell at (28,8) tilt=0 facing right, next lap departs facing right; header + lightbox regression passed
- **workdock dock@32**: moon breathing halo — the crescent moon's outer halo now breathes on a 3.8s cycle (scale 1→1.3 + soft glow .65→.95, offset from the lighthouse 3.4s and stars 4.5s), moon body untouched; header + lightbox copies synced, disabled under prefers-reduced-motion; also re-verified the boat loop semantics: start at (28,8) → one lap → dwell 3s at the start point → next lap (departure = dwell position, pixel-identical). Data files untouched on upgrade
- **workdock dock@31**: jib sheet + beam-through-sail fix — real jibs carry a sheet line from the clew to the deck, but only the mainsail had one (asymmetric); added a matching sheet from the jib foot (17.5,34.4) down to the deck (16.5,38.6), same .3 dark-brown stroke as the mainsail sheet. The sweeping beam also bled a faint white line through the 90%-opaque jib; jib fill-opacity is now 1 so the beam is fully occluded. Header + lightbox copies synced, 0 page errors
- **workdock dock@30**: post-lap dwell fix — the final turn (bow left→right) straddled the loop boundary, so the 1600ms flip kept playing after the boat docked at the start (true rest only ~1.4s); the dwell segment now fast-forwards any unfinished flip to 450ms (crisp docking turn), while sailing flips stay at 1600ms. Measured: 450ms righting + ≥2.5s full rest, 0 page errors
- **workdock dock@29**: mainsail direction fix + orbit speed rebalance — ① **mainsail mirrored aft**: audit confirmed the bow points right (raised bow + bowsprit on the right) and the mast rake is correct, but the mainsail billowed right (toward the bow) — wrong side, since a real mainsail hangs abaft the mast (luff on the spar, leech swept aft); the mainsail / belly arcs / sheet line / gradient are now mirrored to the left of the mast, and the masthead pennant now streams aft; ② **speed rebalance**: upper half 53%→57% (slower), lower half 45%→43% (faster), measured speed ratio 1.91→2.22. Measured: 0 page errors
- **workdock dock@28**: extended start dwell — loop 14s→15s, the boat now rests 3 seconds at the start before casting off (the old 2s was too brief to notice); the 12s sailing segment and track control points are unchanged, the slower-upper/faster-lower rhythm unaffected (measured ratio still 1.91). Measured: 0 page errors
- **workdock dock@27**: mast rake correction — real sailboat mainmasts lean 2~4° aft (rake: stabilizes the sail shape when beating to windward), the mast was perfectly vertical before; now the foot stays put and the masthead shifts 1.5 units aft (~3° lean, measured 3.04°), with the mainsail luff / three belly arcs / jib luff / masthead pennant / sail gradients all recomputed against the parameterized mast line x(y)=8.8-1.5·(38.8-y)/28.2, header & lightbox copies synced. Measured: 0 page errors
- **workdock dock@26**: sail redesign + slower-upper/faster-lower orbit + slower turnaround + pouch-style ambiance — ① **sail redesign**: main sail top raised near masthead, belly centered slightly low, foot stretched; jib top raised to match; gradient shading (main left-bright/right-dark, jib slightly darker for depth); ② **orbit speed**: control-point time reallocation — upper half slower, lower half faster (screen speed ~1.9x); ③ **slower turnaround**: flip.dur 1100→1600ms; ④ **pouch-style ambiance**: module pages get grid/stars/scanlines/light-band four-layer atmosphere (half-intensity for tools), .card fine texture. Measured: 0 page errors
- **workdock dock@25**: popup anchor positioning fix — ① **root cause**: theme/layout/data popups used fixed offsets (top:calc(64px+8/64/120px)), leaving the layout popup floating ~60px away from the button row; ② **anchoring**: new anchorPop() aligns the popup's bottom-right corner with the trigger button's bottom-right corner, popping out 8px below the button; ③ **narrow-screen fallback**: ≤640px clears inline styles and falls back to the media-query full-width panel; popups auto-close on window resize. Measured: 0 page errors
- **workdock dock@24**: random-wander beam + wave redesign + lighthouse shift + slower turnaround — ① **random-wander beam**: no more mechanical 25~80° sine sweep; now "pick a random target angle (~20% chance near either end) → easeInOut sweep → random 0.4~1.8s pause → pick the next target", still covering both range ends with random mid targets, like a real searchlight; ② **lightbox cursor**: `.brand .logo-box` cursor:zoom-in, the modal backdrop and `.logo-big` cursor:zoom-out, clicking the big logo closes it (mirroring launchpad zoom-in/zoom-out); ③ **lighthouse shifted right by 2** (tower/red stripes/lantern/gradient foci/pool all x+2, header and lightbox string copies both synced), boat path PAGE_PTS/BIG_PTS all x+2 (start 26→28); ④ **wave redesign**: 7→6 waves (lower density), re-sorted near→far by y (near waves painted on top, clearer layering), only the nearest 2 are representative bold waves (sw 1.05~1.45) spanning full width, the other 4 are thin lines (0.3~0.77) — 2 medium (26~40) and 2 short (12~20) staggered left/right; ⑤ **slower turnaround**: flip.dur 650→1100ms. Measured: 0 page errors, beam 32~79° observed (25~80° beyond clamp), flip ~840ms, 6 waves = 2 bold + 4 thin. Upgrade = overwrite the shell + module pages, `<DIR>/data/` untouched
- **workdock dock@23**: chunky-line root-cause fix + bigger sails + thicker hull — ① the "chunky line" true root cause: the lightbox (JS-string copy) bowsprit missed the recolor — dock@22 only recolored the header copy, the lightbox copy still used var(--dock-text) (deep green #1f332b on mint), showing a dark green diagonal bar from the hull when the big preview opens; both copies now use wood brown #8a5a33 (the red-boxed spot is gone); ② bigger sails: mainsail +18% (top 20.2→17.6, billow edge out to 19.4, clew 13.6→14.8), jib +15%, bowsprit lengthened (tip 24.2→25.6), mast raised (15.2→10.6) with the pennant moving up, sail seams 2→3 — fuller, clearer sail shapes; ③ thicker hull: top edge raised 0.8, bottom edge lowered 1.0 (thickness ~+70%), gunwale/sheet line adjusted — a sturdier, bigger-looking boat; ④ measured tilt -44.83°~42.26° (within clamp), rotateY full 0~180 turn, zero page errors. Upgrade = overwrite the shell + module pages, `<DIR>/data/` untouched
- **workdock dock@22**: boat water-level U-turn + classic nautical colors — ① nose-dive eradicated by a water-level U-turn: the vertical flip is gone — at each corner (where the tangent crosses ±90°) the whole boat swings 180° around its vertical axis via rotateY (a real boat turning on the water, the hull staying level and showing a thin bow-on sliver mid-turn), while tilt smoothly tracks the tangent clamped to ±45° (measured max 44.78° over a full lap — the old 83-89° vertical nose-down window is now mechanically impossible); ② the "chunky line" is gone: it was the dark hull stretching straight down at the nose-down instant, and it disappears together with the U-turn fix; ③ classic nautical fixed palette: sails switched from var(--dock-accent) (which camouflaged them against the accent gradient tile) to a fixed cream mainsail #f6efdc / jib #eadfc4, deep-navy hull #1d3a5f with gold outline #d9a45b, wood mast #8a5a33 and gold gunwale #e9b75e — clearly visible on any theme tile. Upgrade = overwrite the shell + module pages, `<DIR>/data/` untouched
- **workdock dock@21**: boat depth-turning (foreshortening) — ① 5th control-point dimension: yaw added (0 = broadside full width → 1 = bow pointed into the scene), Catmull-Rom smooths depth and yaw together; ② turn-then-sail rhythm: on the outward leg yaw completes before depth (the boat narrows as it turns away, then shrinks as it sails off), on the return leg yaw recovers before depth (it turns back broadside, then grows as it nears) — shrinking now reads as "turning into the depth" instead of a dry uniform zoom-out; ③ width compressed by cosθ: transform changed from scale(d) to scale(d×(1-0.5·yaw), d×(1-0.15·yaw)) — full width when broadside up close, a thin bow-on sliver at the far end (width down to 59%); ④ nose-dive metrics unchanged (measured ≤20.6° below horizontal on the large-scale leg, identical to dock@20). Upgrade = overwrite the shell + module pages, `<DIR>/data/` untouched
- **workdock dock@20**: sample-level nose-dive eradication + sheet line & mast flag shaping — ① nose-dive finally fixed from the root: replaced control-point-line checks with sampled-tangent verification (per-sample Catmull-Rom statistics), redesigned both tracks so the turnaround arc (the bow-down moment) stays entirely in the farthest small-scale stretch (depth≤0.72; measured vertical nose-down only at scale 0.60-0.72), the large-scale leg (depth≥0.85) stays ≤26° below horizontal with a near-level bottom run and a small-scale left climb — zero violations across a full measured lap; ② mainsail bottom-right corner flattened + sheet line: corner pulled in (14.6,32.4 → 13.6,30.6) and a thin line (stroke .3) now runs from the clew to the deck, replacing the chunky block look; ③ mast extended & flag raised: mast top 19.8→15.2, the pennant now sits on the masthead with ~5 units of clearance above the mainsail. Upgrade = overwrite the shell + module pages, `<DIR>/data/` untouched
- **workdock dock@19**: boat track & theme-aware colors & sail refinements — ① start point moved further right and down (14,4)→(26,8), the boat rests mid-right of the icon half-sunk in the water (was floating above the wave tops); ② nose-dive finally rooted out: the downward turn (bow-down moment) is pushed to the farthest, smallest-scale stretch (scale≤0.88 beyond the icon top-right), the large-scale leg is a smooth diagonal glide ≤27° below horizontal, the bottom run is near-level and the left climb only steepens at small scale; ③ theme-aware palette: hull follows var(--dock-text) and outline/gunwale/sails follow var(--dock-accent) (auto-adapts across all 19 themes — hull turns light on dark themes, dark on light ones), wake/bowsprit/mast/sail seams follow the text color; ④ mainsail bottom-right corner rounded in further (no more dangling chunk), mast slimmed 1.6→0.9 into a thin spar (no longer a chunky bar). Upgrade = overwrite the shell + module pages, `<DIR>/data/` untouched
- **workdock dock@18**: boat shape & track fixes — ① start point moved right and down (8,0)→(14,4), no longer hugging the icon top-left corner; ② right-side descent reworked into a diagonal glide (56°→121° arc, zigzag return on the left), bow never points straight down/up; ③ hull white → deep blue #16324a with gold outline (visible on white/blue/dark backgrounds), gunwale/bowsprit/mast recolored to match; ④ mainsail bottom-right bulge fixed: windward edge pulled in, bottom edge raised for a rounded clean corner
- **workdock dock@17**: boat animation realism overhaul — ① 2s dwell at the start (14s loop = 2s dwell + 12s sailing, beam/waves keep animating); ② depth scaling: control points carry a 4th depth dimension, the boat continuously recedes and approaches along the track (far & dim at the top scale 0.60 → near & bright at the bottom scale 1.16, opacity dims with distance); ③ track redrawn: flat departure (no abrupt climb), level top-right leg, smooth rounded arc at the right edge (no vertical nose-dive); ④ waves random-length + depth-layered: long waves span edge-to-edge (min 0.4 margin), short waves float mid-frame; near waves thick/bright/tall, far waves thin/dim/flat; ⑤ lighthouse halo breathes in both size and brightness (scale 1→1.5 with opacity .55→1, 3.4s cycle); ⑥ sail shape tweaks (narrower jib, fuller mainsail); null-safety guards on theme/new-workbench buttons while config is still loading
- **Repo registration**: README (CN/EN) category & skill tables, SKILLS_CATALOG bilingual entries, llms.txt skill list, guide page (26→28), cli.js CATEGORIES, package.json files, two design docs under docs/designs, coach dashboard screenshot in the README gallery

## 1.3.68 (2026-12-14)

**Upgrade dialog "Don't ask again": remembers the choice per version, re-prompts on the next release**

- **Three-button dialog (Don't ask again / Later / Upgrade now)**: "Don't ask again" writes a `.launch-skip-ver` marker next to the page (content = the skipped version number) — both the launch dialog and the in-page banner stay silent for that version
- **Remembered per version, never forever**: when the template ships a newer version, `latest` changes, the marker no longer matches, and both prompts naturally resume; the marker is cleared automatically once the page is upgraded
- **macOS osascript three buttons / Windows MessageBox YesNoCancel (Yes upgrade / No later / Cancel don't ask)**, dialog text now explains the "Don't ask again" button

## 1.3.67 (2026-12-14)

**Page upgrade detection & confirmation: in-use banner + launch-time dialog (key chain: deployed launch.html follows template updates)**

- **In-page upgrade detection banner**: on every page load, GET `/api/page-upgrade` checks the deployed page vs the skill-pack template — untouched old pages self-heal silently to the new version; modified old pages show a top banner (⚡ Upgrade now / 📋 Copy prompt "升级星港页面" / ✕ Later). "Upgrade now" swaps in the new version and auto-refreshes (old page backed up); "Later" stays quiet for this session
- **Launch-time upgrade confirmation dialog**: the launcher starts the service with LP_LAUNCHED=1, which triggers a server-side check — if the page is outdated and user-modified, an osascript (macOS) / MessageBox (Windows) dialog asks whether to upgrade and lists what's new (PAGE_CHANGELOG per-version log, latest 3 shown); confirming backs up and swaps. AI-launched services omit the variable and never pop dialogs
- **launchpad.py adds `/api/page-upgrade` (GET check / POST upgrade) and `PAGE_CHANGELOG`**: version change notes maintained in one place, shared by the banner and the launch dialog
- **--sync-page now supports --force**: when the AI receives "升级星港页面" it runs `--sync-page <page> --force` to upgrade even user-modified pages (old page backed up)

## 1.3.66 (2026-12-14)

**Page template stamp sync: deployed pages auto-upgrade after skill updates/reinstalls (rocket logo animation fixes always reach users)**

- **Page template stamp sync (`.launch-template.sha256`)**: the deployed page is compared against the skill-pack template via a stamp file — untouched pages auto-upgrade to the new template (old page backed up as `.bak-<timestamp>` first), user-modified pages are kept; legacy deployments without a stamp fall back to the page version meta (`launchpad@N`, old < new → treated as official old version and upgraded with backup). Works on both paths: installers (install.command / install.bat section 1.5) and every service start (`_dashboard` self-heal) — upgrade the skill and re-run the installer, or just double-click the desktop icon, and the page switches to the new version
- **New `--sync-page` subcommand in launchpad.py**: page deploy + stamp sync (called by installers; same semantics as the `.launchpad-template.sha256` stamp sync for launchpad.py)
- **Windows page deploy chain completed**: install.bat previously had no launch.html deploy section at all (HTML_DIR was configured but unused); section 1.5 added. Page resolution now has four fallback levels (env var LAUNCHPAD_HTML → user-config.md HTML_DIR → skill-pack template) — on Windows, where the desktop launcher passes no env var, the service now reads the config itself
- **Recommended screenshots deployed with the installer**: the 13 recommended-card screenshots are copied to the deploy dir's docs/images (idempotent), making the deploy dir self-contained — screenshots no longer 404 even if the skill-pack path becomes unreachable (all local file serving, unrelated to intranet; the historical 404 root cause was older npm installs missing the screenshot dir — upgrade and re-run the installer to restore)

## 1.3.65 (2026-12-14)

**Starport install chain fix pack: Windows delayed expansion / macOS dialog garbage values / delegate dir crash / shortcut idempotency**

- **install.bat first-install block delayed expansion fix**: variables set inside the block were referenced with `%VAR%` (expanded at parse time, yielding empty values) — all three config lines were written back empty and SERVER_DIR was wiped, breaking mkdir/deploy afterwards (the other half of the "always re-enters first-install dialog" root cause); all references switched to `!VAR!` delayed expansion
- **install.bat follows configured dirs**: PAGES_DIR/HTML_DIR from user-config.md are parsed outside the block (drive-letter and `~` compatible) as first-install defaults — both `--yes` and interactive defaults follow them, so values entered by 自助初始化.bat are not clobbered
- **自助初始化.bat aligned with installer**: chcp 65001 added (no mojibake on GBK consoles); user-config writes now use [IO.File] UTF-8 without BOM (old Get-Content|Set-Content defaults to ANSI and corrupts Chinese comments) + pre-write rolling backup (keep 3); ends with `call install.bat --yes` — the installer no longer re-asks the 3 dialogs right after the user just filled them
- **Windows shortcut idempotent reuse**: on reinstall, existing 星港发射台*.lnk shortcuts are probed via TargetPath — same target is rebuilt in place instead of piling up 星港发射台-2/-3/… numbered copies (different targets still get numbered copies for multi-instance)
- **install.command first-install dialog garbage fix**: `display dialog` output carries a `button returned:…, text returned:…` prefix; the old code wrote that whole garbage string into user-config (nested garbage in HTML_DIR) and deployed to a wrong path; now uses `set ans to … / return text returned of ans` to capture plain text + empty-value fallbacks
- **install.command --yes support**: skips the three first-install dialogs and uses user-config.md values directly (for the self-init closure); the final tip now shows the actual PAGES_DIR instead of hardcoding ~/forge-pages
- **自助初始化.command closure**: pre-write rolling backup (keep 3); ends with `exec install.command --yes` so dialogs are not asked twice; the launcher's "re-initialize" dialog now points to it
- **cmd_init_local delegate dir crash fix**: when dock/mentor are not installed, _pick_dir returns None and falls back to the built-in default string (e.g. `~/dock`) — the old `d.resolve()` crashed on str, so first installs always failed for users without delegate skills; now expanded to Path first
- **Generated desktop Launchpad.bat gets chcp 65001** (Chinese prompts no longer mojibake on GBK consoles)

## 1.3.64 (2026-12-14)

**Starport Windows install fix pack: desktop icon / path joining / dialog scrolling / recommended screenshots / motion fallback**

- **Windows desktop icon (--desktop-icon)**: new pure-stdlib icon generation — a hand-drawn 64x64 rocket pixel icon (PNG/ICO encoding, no PIL dependency); Windows writes `starport.ico` + a desktop "星港发射台.lnk" shortcut (WScript.Shell, real Desktop path via GetFolderPath, OneDrive-redirect safe, numbered copies for multi-instance); Linux writes `~/.local/share/icons/starport.png` + an app-menu/desktop `.desktop` entry (terminal mode); macOS keeps install.command's "星港发射台.app". install.bat invokes it automatically — a real double-clickable icon on the desktop
- **install.bat path-join fix**: when user-config.md SERVER_DIR is a drive-absolute path (e.g. `D:\starport`) it is used as-is instead of being mangled into `C:\Users\xxx\D:\starport` (root cause of the "always re-enters first-install dialog" bug)
- **install.bat Python probing**: adds `python3`; excludes the Microsoft Store stub under WindowsApps (opens the Store instead of running); PYCMD keeps the full path quoted (spaces in Program Files no longer break it) with the py launcher's `-3` in a separate PYARGS var; the launcher .bat is written to the real Desktop path
- **install.bat --yes one-shot install**: skips the three Read-Host prompts (CI / auto-provisioning); the shelf dir follows the user's choice (previously hard-coded `%USERPROFILE%\forge-pages`)
- **View-all dialog scrolls as one content area**: removed the per-group 320px inner scroll (multiple nested scrollbars felt disjointed); cards flow naturally inside the dialog body with a single scrollbar and never get squeezed
- **Recommended screenshots ship with the package**: 13 screenshots copied into `launchpad/docs/images/` and added to package.json files — recommended cards no longer 404 in npm-install setups (the screenshot candidate chain already covered that dir)
- **PAGES_DIR dead config activated**: shelf dir resolves in three tiers (LAUNCHPAD_PAGES env > local.pages_dir > user-config.md PAGES_DIR > ~/forge-pages), so the user-config setting actually takes effect
- **Windows self-check popup fixed**: the missing `[` before `MessageBox]` syntax error plus the missing Add-Type (PowerShell previously errored out without showing the dialog); self-check advice is now platform-aware (Windows→自助初始化.bat / macOS→.command / Linux→install script)
- **init-local emoji GBK fix**: printing ✅/⬜ on a Chinese Windows console (cp936) crashed with UnicodeEncodeError; output-encoding detection now degrades to `[OK]`/`[--]`
- **reduce-motion keeps the breathing glow**: with "reduce motion" enabled the rocket stays still but the title-bar logo glow switches to a pure box-shadow slow breathing (logo-breathe, no movement); launch.html version stamp @139

## 1.3.63 (2026-12-14)

**Starport evaluation fix pack: backup completeness / concurrent-write safety / config consistency / launcher robustness**

- **Full backup no longer truncates silently**: when backup-all exceeds the 4000-file cap, the zip now includes a `_INCOMPLETE_BACKUP.txt` note plus an `X-Truncated: 1` response header, and the page shows an "incomplete backup" toast after download (previously files were skipped silently with no UI hint); marker write moved inside the zip context (fixes the `archive already closed` crash introduced during the fix)
- **Script-sync fallback**: legacy data dirs without a sync record (created before 1.3.62) are backed up as `.bak-<timestamp>` before overwrite (user-edited scripts were previously overwritten silently)
- **Backup-rolling sort fix**: three sites (config pool / PUT write-back / backup/list) now sort by filename timestamp — `copy2` preserves the original mtime, so `st_mtime` sorting was unreliable (rolling deletion could drop the newest backup)
- **Concurrent-write safety**: 7 read-modify-write endpoints (items / items-remove / items-restore / card-browsers / backup-restore / ext-entry / pages-dir) are now wrapped in the shared `CONFIG_LOCK` (`_mutate_local` helper), closing the lost-update window on double-click / multi-tab races; items-add key increments under lock, no more key collisions
- **Service version fingerprint**: `/api/services` returns `code_fp` (first 8 chars of the service-code sha256) and the `Server` header now reads `Launchpad/{VERSION}`, making it verifiable whether the deployed code actually updated after an upgrade
- **Endpoint semantics**: api/start failure 404 → 500 (startup failure ≠ resource missing); do_OPTIONS half-baked CORS replaced with 405 (same-origin design needs no preflight); _recent_save now writes atomically via temp file + `os.replace`
- **Installer & launcher**: install.command consistently uses the probed `$PY_OK` (no more bare `python3`); launcher log rotates at 1MB keeping a `.old` copy
- **Docs synced**: SKILL.md / usage-guide "rolling keep 3" → "keep 10"; serve-spec's scan-root / rolling-sort / truncation / status-code descriptions aligned with the implementation; launch.html version stamp @138

## 1.3.62 (2026-12-14)

**CodeReview fix pack: instance backup restore / starport dir separation / installer encoding & backup / host allowlist / comment-truncation guard**

- **Workdock instance backup restore**: `backup/_instance/dock.json.<ts>` was previously restored into `data/workbenches/_instance/`; now restored to the `data/` root, with a regression test added
- **Starport delegate dir separation**: dock/mentor now resolve the data dir (serve.py's ROOT, home of pages and data/) and the script dir through three tiers each — data dir: pinned config → user-config.md DIR → default dir (must contain the entry page); script dir: inside data dir → the skill package containing service.json → installed skill dir. service.json gains a `dir` declaration for the default data dir; manifest scanning now covers installed skill dirs. dock no longer 404s and data no longer splits into two places
- **Installer pre-write backup**: install.command / install.bat back up `user-config.md` before rewriting (rolling, keep 3); install.bat now reads/writes UTF-8 without BOM (PowerShell's default ANSI previously corrupted Chinese text)
- **Local-address host allowlist**: Host validation now covers all local IPv4s (multi-segment UDP probing; VPN / multi-NIC no longer get false 403s) and the 403 message hints at the port; applied to both workdock and starport
- **Comment-truncation guard**: cli.js / check-skills.js no longer treat values starting with `#` (e.g. `THEME: #2e2e2e`) as trailing comments when parsing `key: value` configs
- **Docs aligned**: workdock SKILL.md / template-spec.md default-dir examples unified to `~/dock` (matching user-config.md / service.json)
- **Script ships with the data dir**: workdock / mentor initialization now copies `scripts/serve.py` into the data dir (self-contained: page + data + script, runnable by double-click or via starport card); before launching, starport compares against the skill-package version — auto-sync when unmodified, keep when user-edited (`scripts/.serve-sync.json` records the source hash), so the two copies never drift apart; export-all description updated accordingly
- **Packaging guard**: the `!**/__pycache__` exclusion in package.json files moved to the end (npm is order-sensitive; mentor/workdock pyc files previously slipped into the tarball); check-skills now honors exclusion entries that cover runtime paths

## 1.3.61 (2026-12-13)

**Workdock content header + data menu (export / import / backup & restore); CLI install-arg fixes**

- **Content header**: the main area now has a header with the module name, workbench name, and five actions (New / Market / Theme / Layout / Data); on mobile it collapses into an app bar (hamburger + title + icon buttons)
- **Data menu (new)**: export current workbench (`/export?workbench=<key>`), export everything (`/export-all`), import a zip (`/import?conflict=replace|new`, auto backup before import), and backup & restore (new `GET /backups` list + `POST /restore` single-file rollback, backing up the current version first)
- **Mobile**: drawer narrowed from 78vw/260px to 64vw/216px, compact rows (~36px), close "✕" in the drawer, background scroll locked, safe-area padding
- **Empty states**: module 404/blank, no modules, `file://` open or config load failure now show actionable hints (bad iframe hidden — no more blank page or raw JSON)
- **CLI**: `skill-forge install <skill>` positional argument now works (was ignored); nonexistent skills in `--skills` are reported; upgrade no longer falsely reports "local config retained" for unchanged `user-config.md`
- **Docs**: 6 standalone skill articles + overview added under `docs/articles/` (images excluded from the npm package)

## 1.3.60 (2026-12-13)

**Workdock multi-round checks: layout / themes / mobile / data isolation**

- **Tolerance**: a registry entry missing `url` (bad hand edit) used to throw inside `switchTo()` and blank the whole shell; invalid entries are now skipped at render time with a "missing url" toast when selected, leaving other modules usable (verified by injecting a broken entry: no errors, Todo still loads)
- **Esc to close**: the theme panel and the mobile drawer now close on Esc (previously only mask click or re-click)
- **Docs corrected**: SKILL.md now describes the real UI — top bar has "🎨 主题" (19 presets + custom themes) and "▤ 布局", plus "＋ 新建" and "🛍 市场"; no settings dropdown, panel closes via mask or Esc
- **Contract warning**: `data-contract.md` now states that wrong field names do not error, they just render empty (e.g. `done` instead of `state`, `name` instead of `text`); consult the table before hand-writing data
- Measured: per-workbench isolation (3 workbenches, no cross-talk), dark/light theme switching (night contrast 16:1 body, 7.5:1 secondary), layout switch (top ⇄ side, no overlap, no horizontal scroll), Todo/Habits/Notes read-write with persistence, and graceful degradation with a broken registry — all pass

## 1.3.59 (2026-12-13)

**Workdock: outstanding issues cleared (migration, module versions, limits, data layer, tests)**

- **Migration chain fixed**: `export-all` now embeds `scripts/serve.py` from the skill package at export time instead of leaving a second copy in `<DIR>` — unzip and run, with no risk of two drifting service copies after upgrades; docs updated
- **Unified shell/module version**: all 12 module pages now carry an `sf-template` stamp, all at `dock@7`; version self-check and the rebuild flow cover modules too (deep upgrade replaces the whole `modules/` set)
- **Limits**: import capped at 200MB / 5000 entries / 1024MB uncompressed (env-tunable), oversized bodies are drained and answered with 413; PUT capped at 5MB with a top-level object/array requirement (existing data unaffected)
- **Instance backups relocated**: write-through backups of `dock.json` / `registry.json` / `custom-themes.json` moved from `backup/` root to `backup/_instance/`, no longer mixed with per-workbench `backup/<key>/`
- **Streaming exports**: all three export endpoints write to a temp file and stream out instead of buffering in `BytesIO`
- **Shared data layer**: new `assets/store.js` (`SFStore.get/put`); 10 modules now route 10 reads and 9 writes through it, and new modules must not hand-roll fetch+PUT
- **Docs corrected**: the settings dropdown no longer claims backup/export/import entries, matching the "no page entry yet" reality
- **Regression script**: new `scripts/test_serve.py` (stdlib unittest, 14 cases); 14/14 pass this round, plus browser checks that the Todo and Notes modules read → write → persist across refresh

## 1.3.58 (2026-12-13)

**Re-check fix: workdock PUT could escape `data/` via an encoded `..`**

- Issue: `PUT /data/%2e%2e/data2.json` passed the "starts with `data/`, ends with `.json`" prefix check and, after `resolve()`, landed at `ROOT/data2.json` with a 200 — not an escape from ROOT (that is still blocked with 403), but a violation of the "only write `data/*.json`" contract
- Fixed: reject any `..` path segment before resolving (`403 out-of-bounds path`); verified encoded traversal → 403, normal write → 200, nothing written outside `data/`
- Full re-check this round (Starport + Workdock): 40+ assertions pass, no other regressions

## 1.3.57 (2026-12-13)

**Per-skill icons on recommended cards**

- Every recommended card used to show the same 🌟: `/api/recommended` now returns an `icon` field using the same emoji as the skill shelf (🎬 Magic Deck, 📝 Meeting Minutes, 🧭 Mentor, ⚓ Workdock, 🖋 Article to HTML, 📌 Decision Log…), falling back to 🌟 when unset
- Page `@137`: both the card and the detail dialog title use that icon; verified in a browser that all 12 cards show distinct icons and the dialog matches the card

## 1.3.56 (2026-12-13)

**Recommended-card copy button now appears on hover**

- Every recommended card carries that button, so showing it permanently made the command row feel crowded: it is now transparent and non-clickable by default and fades in when the card is hovered (or the button is keyboard-focused); touch devices (`hover: none`) still show it permanently so it stays usable on phones
- Page `@136`; verified in a browser: hidden when not hovered (command text stays visible), appears on hover, copies on click without opening the detail dialog

## 1.3.55 (2026-12-13)

**Fix: recommended cards lost "click for details" and "copy command"**

- Root cause: once screenshots started rendering again, the image (`.rec-shot`) covered the card top and called `stopPropagation`, so clicking it only opened the zoom preview and never the detail dialog — it looked like clicks did nothing. The copy action had always lived only inside the dialog, not on the card
- Fixed (page `@135`): clicking the image now opens the detail dialog (zoom stays available inside it); the card's command row gained a "📋 复制" button that copies in one click without opening anything; `Esc` now closes the generic dialog (previously only clicking the backdrop worked)
- Hardened copying: falls back to `execCommand` when `navigator.clipboard` is unavailable over plain-http LAN; remembers the original label in `dataset` so repeated clicks never restore "✅ 已复制" as the label
- Verified in a real browser: card → detail dialog (name/screenshot/command/copy) ✓; copy inside dialog → "✅ 已复制" ✓; card button copies and restores after 2s ✓; Esc closes ✓

## 1.3.54 (2026-12-13)

**Fix: all skill screenshots in the recommended section were blank**

- Two root causes: (1) the screenshot route only looked at `<SKILL_DIR>/docs/images`, but `docs/images` lives at the **package root** (one level above `SKILL_DIR`), so it 404ed even when running from the repo; (2) the npm package has excluded `docs/images` since 1.3.46, so installed copies had no images at all
- The route now tries, in order: deploy dir `docs/images` → `SKILL_DIR.parent/docs/images` (standard layout) → `SKILL_DIR/docs/images` (legacy) → `skill_dir` recorded in `local.json`; also validates the filename (rejects `/` and `..`)
- `package.json` includes `docs/images` again (19 files, 5.3MB; package 10.0MB → 15.1MB) — screenshots are a product feature, not something to trade away for a smaller tarball
- Verified: `magic-deck / daily-report / workdock / mentor` all return 200, `/screenshot/nope.png` 404, traversal rejected

## 1.3.53 (2026-12-13)

**Starport: full regression pass + docs alignment**

- Fix: unknown `/api/*` GET requests used to fall through to static mount resolution and falsely report "this skill isn't installed"; they now return "unknown endpoint or unsupported method" instead
- Documented 6 previously unlisted endpoints: `/api/backup-all`, `/api/delegate-log/<key>` (used by the page, marked as a compatibility route), `/api/card-browsers`, `/api/recommended`, `/api/recent-del`, `/screenshot/<file>`
- Usage guide corrected: automatic config backups keep the latest **10** copies (matching `BK_KEEP=10`, previously said 3); added two troubleshooting entries — "double-clicking only opens one window" and "how to read logs when a delegate fails to start"
- Regression coverage: basics/static, write guard, card & directory APIs, backup/restore and pages-dir switch, delegate start/stop/logs/port fallback, all four auth channels, and the single-instance guard — 40+ assertions passing; page checks (render, search filter, theme switch, shelf) verified in a real browser

## 1.3.52 (2026-12-13)

**Starport: declarative delegates, single-instance guard, traceable failures**

- **Delegates are now declarative**: a skill drops `service.json` (`{key,name,script,port,entry,desc,icon}`) in its root and Starport picks it up by scanning `DEPLOY_DIR.parent/*/service.json`, validating key / port / that the script really exists; invalid declarations are skipped silently. Manifests override the built-in list, and skills without one behave exactly as before — adding a delegate no longer requires editing Starport's source. Added manifests for `workdock` and `mentor`
- **Single-instance guard**: on startup, if a running instance shares both `pages_dir` and `DEPLOY_DIR`, it prints that instance's URL and exits 0 (opening it when `--open` is passed); `--force` or `LP_ALLOW_MULTI=1` forces another instance. Sharing only the pages directory (different skill copies) just logs one line and starts normally, preserving the multi-copy workflow
- **Traceable failures**: failure reasons persist to `.lp-failed.json`, so `/api/services` keeps `failed_at` / `last_error` across restarts instead of degrading to "not started"; they clear on a successful start or manual stop
- New `GET /api/logs?key=<key>&tail=<N>`: returns the delegate's log tail (40 lines by default, capped at 200) plus the 5 most recent archives — no more digging through directories
- State entries gained a `deploy_dir` field (falling back to `skill_dir` for old entries) for the single-instance check and ownership display

## 1.3.51 (2026-12-13)

**Workdock: server hardening + static caching; subdirectory mode = one instance per directory**

- Added a write guard: `PUT` / `POST` now require `Content-Type: application/json` and a `Host` / `Origin` hostname that is loopback or this machine's LAN IP, blocking blind cross-site form posts and DNS rebinding; `/import` is exempt from the Content-Type check (curl's `--data-binary` sends urlencoded by default, and enforcing it would break imports)
- All file writes are atomic (temp file + `os.replace`): PUT, single/full imports, `dock.json` index updates and custom-theme merges — a corrupted `dock.json` means losing every workbench index
- Token cookie is now parsed and compared exactly (it was a substring match, so `dock_auth=abc` matched `abcd`)
- Static whitelist: `backup/`, `scripts/`, hidden files and `*.bak-*` return 404 (previously, with no token on a LAN, historical data inside backups could be downloaded)
- Static assets now carry a weak `ETag` + `Last-Modified` and answer `304`, with `HEAD` support — switching modules no longer re-downloads everything
- Deploy modes settled: aggregate = one instance with many workbenches; **subdirectory / standalone = one instance per workbench directory, each with its own copy of the shell** (the shell is not data; multiple copies never affect the `<key>` unit). Init flow and the rules summary updated accordingly
- Docs corrected: "backup management UI (must-have)" downgraded to "run by the assistant or curl; the page has no entry yet" (the shell page truly has no such UI); config-version history now only lists `CONFIG_VERSION`, and the `dock@6` logo change moved to a new "page template versions" section

## 1.3.50 (2026-12-13)

**Starport: fixed the false success on the "no browser" path**

- `_open_url` ignored the return value of `webbrowser.open()`. On a machine with no usable browser it returns `False` silently instead of raising, so the endpoint still reported `ok:true` (the click did nothing, and the old Playwright fallback was unreachable). Success is now decided by that return value
- The page now reflects the real clipboard outcome: "link copied" only after a resolved write, otherwise "please copy manually" with the link shown (no promise about a copy that never happened)
- Page stamp `@133 → @134`

## 1.3.49 (2026-12-13)

**Workdock: data handled per workbench unit, decoupled from deploy mode**

- Defined the minimal data unit: one workbench = `data/workbenches/<key>.json` (meta) + `data/workbenches/<key>/` (module data). Backup, export and import all operate per `<key>`, so aggregate / subdirectory / standalone modes behave identically and multiple directories never mix data
- Pre-write backups are now per workbench: `backup/<key>/<name>.<ms timestamp>`, rolling 3 per file (previously all workbenches shared `backup/`, second-resolution stamps collided, and nothing was ever pruned)
- Single-workbench export: `GET /export?workbench=<key>` bundles that unit's meta, data directory and the custom theme it uses (`_theme.json`); without the parameter it still exports the whole `data/`
- Import accepts single-unit packs: an existing key returns **409** with no writes and requires an explicit `?conflict=replace` (moves the old unit to `backup/<key>/preimport.*`, keeps 3) or `?conflict=new` (new UUID, stored as a new workbench)
- Import only updates that key's row in `dock.json` and never touches `active_workbench`; merges missing custom themes (existing ones are skipped) and returns `missing` for modules not installed in the target instance
- Legacy whole-`data/` import kept unchanged as a compatibility branch
- Docs: the three deploy modes are redefined as instance boundaries with a hard rule that the data unit is mode-independent; data-flow.md gained a "data unit" section

## 1.3.48 (2026-12-13)

**Starport: dropped the bundled-browser fallback; port-conflict retry**

- Removed the third layer of "open URL" (lazy Playwright Chromium install). When neither the browser table nor the system default works, the endpoint now returns `{ok:false, url}` and the page **copies the link to the clipboard** with a paste hint — no background `pip install playwright` and no hundreds-of-MB download. Normal paths are unchanged; the `pending` field and its install state machine are gone (page @132→@133)
- Delegate startup now detects port conflicts (`Address already in use` / `Errno 48/98`) in the service log and retries on the next free port, up to 3 attempts; only then does it fail with the log tail — the race between probe and child bind is no longer reported as "missing dependency"
- If a started child never becomes ready but is still running, it is now terminated instead of lingering and holding the port
- serve-spec updated for both changes

## 1.3.47 (2026-12-13)

**Starport (launchpad) security and performance hardening + packaging fix**

- Added a write guard: `POST` / `PUT` now require `Content-Type: application/json` and a `Host` / `Origin` whose hostname is loopback or this machine's LAN IP — blocking blind cross-site form posts and DNS rebinding (previously, with no token set, any web page could call `/api/shutdown` or `/api/dirs`)
- Token check now parses the cookie and compares exactly, fixing the substring bug where `dock_auth=abc` matched `dock_auth=abcd`
- Static files now send `ETag` / `Last-Modified` and answer `304` instead of re-transferring the whole file every time
- `_scan_html` and artifact scanning are cached for 2 seconds, so a page with dozens of assets no longer re-walks directories per request
- Config read-modify-write is now serialized by `CONFIG_LOCK`, and `_save_local` writes atomically (temp file + `os.replace`), so rapid renames or reordering no longer clobber each other
- The delegate watchdog now probes outside the lock and no longer blocks start/stop requests
- Delegate logs rotate before each start (latest 5 kept), and a failed start appends the log tail to the error so "port conflict" and "missing dependency" can be told apart
- `/api/services` now exposes `server_version` and `page_stamp` for troubleshooting
- **Packaging fix**: launchpad switched from a whole-directory `files` entry to explicit subdirectories plus `!launchpad/scripts/__pycache__` — `launchpad.local.json` (containing local absolute paths) and `backup/` used to ship inside the npm package, pre-seeding other machines with nonexistent directories
- Self-check now guards packaging: a whole-directory `files` entry whose folder contains runtime files (`*.local.json`, `backup/`, `logs/`, `__pycache__`, `*.upstream.md`, …) is an error; this surfaced and removed a stale `article-to-html/user-config.upstream.md`, now gitignored
- SKILL.md slimmed: the logo animation and spaceport ambience iteration history moved to `resources/page-history.md`, leaving only functional constraints in the entry point

## 1.3.46 (2026-12-13)

**Hard rules for memory-recap + new CLI maintenance command**

- Project derivation is now fixed instead of guessed: git root directory name first, otherwise the last segment of the working directory, lowercased to kebab-case, falling back to `workspace`; a workspace keeps its project name forever (`handoff-schema.md` + `SKILL.md`)
- Staleness check degrades gracefully without git: compare artifact mtimes only; when even mtimes are unavailable, say "cannot determine, please confirm" instead of guessing or ticking items off
- HANDOFF.html gained `<meta name="md-hash">` (first 12 hex chars of the HANDOFF.md sha256): checked before opening or re-forging the page, and a mismatch asks for a regeneration instead of silently showing a stale page
- Re-forge now has an operational shallow/deep criterion: compare the DOM skeleton layer by layer (number and order of top-level layers, section count per layer); any difference requires a deep upgrade, and pages without `md-hash` are treated as hand-edited
- INDEX gained a format self-check table: 4-column header, per-row column count, version count matching the on-disk `vN`, two-part latest-snapshot cell, `（archived）` marker, and section-to-directory match; anything off gets rebuilt from a directory scan
- Distribution failures are no longer silent: missing prompt-pouch / decision-log keeps a pointer plus the install command, a write failure reports the original error and degrades to a pointer, duplicates are skipped, and the wrap-up always prints a three-line report
- Self-check now validates user-config value ranges: `LAYER1_MAX` / `BUCKET_MAX` positive integers, `EXPIRE_DAYS` / `KEEP_VERSIONS` non-negative integers, `GEN_HTML` / `REDACT` / `INDEX` booleans, `AUTO_DISTRIBUTE ∈ ask/never/always`, and `CONFIRM` accepting both boolean and never/text/always semantics
- New `skill-forge sync-guide` command: distributes the single source `resources/skillforge-guide.txt` (plus its HTML version) to every skill's `resources/`, idempotent and only writing differences; `--check` reports drift and exits 1
- The install manifest now records `# version:`; after upgrading, `user-config.bak-*` rolls to the latest 3 copies; when the official CONFIG_VERSION is lower than the local one the CLI reports it and keeps the local config instead of downgrading
- The npm package no longer ships `docs/images` (about 5MB) and keeps `docs/*.md` plus the articles / designs / mentor-intro / prompt-pouch-intro folders, cutting the tarball from 14.8MB to 10.0MB

## 1.3.45 (2026-12-13)

**memory-recap directory model fixed + triggers tightened**

- Fixed a hard contradiction: "cross-day resets the version" clashed with "same task increments vN". Layout is now `DIR/<project>/<slug>-vN/`; **dates live only in frontmatter and INDEX, never in the directory name**, so vN accumulates across days
- Added a project level so identical slugs in different projects no longer share version numbers; legacy flat `<slug>-<date>-vN/` remains readable, never migrated
- Triggers tightened to three conditions (message starts with the prefix + a whitelisted verb after the colon + it is a directive), with an explicit negative list (meta-discussion, quotes, pure questions, no prefix, artifact collection) and "ask once" on ambiguity
- Timing rules: write only on explicit command or true session end; read only in the first two turns or on an explicit "continue from last time", once per snapshot; never auto-scan directories or list snapshots unprompted
- `usage-guide.md` gained a copy-paste "command card" with trigger phrases, non-triggering phrasings and the trigger criteria
- HANDOFF.html filter bar gained empty states and a match counter: modules with no hits show "no matching entries", empty buckets hide automatically, and the counter reads "N matches"; verified in a real browser (module / kind / keyword filtering, clearing restores everything, zero JS errors)
- Self-contained directories: all files from one run live inside that version directory (screenshots in `assets/`, exports in `data/`), no cross-directory references; versions are independent and a directory can be moved or archived on its own (the HTML has no external links)
- Self-check now asserts "declared version stamp == actual template stamp"; fixed magic-deck `@15 → @16` and added an artifact-upgrade section to deck-stage (`@1`)
- HANDOFF.html edit button lost its duplicate pen SVG (keeps the「✏️ 编辑」label)
- Prompt extraction now quote-first: extract original-utterance anchors (Q1, Q2…) before merging, with three card types (task / rule / form — tasks may never be abstracted into principles), three fidelity rules, and a mandatory "utterance → card" comparison table; fixes the over-merging that turned user tasks into engineering principles

## 1.3.44 (2026-12-13)

**memory-recap reframed from session log to task checkpoint**

- slug is now the task key: continuing a task reuses the slug with `vN+1` instead of opening a new one; the index aggregates by slug and increments the version count
- Multi-task sessions now ask "split into N snapshots or one?" before writing anything
- Layer 1 gained two lines: "can it continue right now" and "what you need to provide"; H1 naming rules clarified (AI-extracted / user-specified / default)
- Todo state marks `[ ]` / `[-]` / `[x]`, with a staleness self-check against git log and file mtimes on read (suggests only, never edits)
- Snapshots end with "ignored N items" (low signal / duplicate / pleasantries) so the write-time filtering is auditable
- HANDOFF.html template `@1 → @2`: sticky filter bar (module + kind + keyword + count), collapsible ignored list, in-progress todo style; `recap-id` is now a placeholder with per-path self-healing

## 1.3.43 (2026-12-13)

**memory-recap made configurable (CONFIG_VERSION 3) + index and sample**

- user-config grows from 1 key to 11: `INDEX` / `LAYER1_MAX` / `BUCKET_MAX` / `GEN_HTML` / `EXPIRE_DAYS` / `KEEP_VERSIONS` / `CONFIRM` / `AUTO_DISTRIBUTE` / `REDACT`; v2 → v3 only adds fields whose defaults equal the previous hardcoded behaviour
- New `DIR/INDEX.md` index (project → topic → timeline, updated incrementally after each write; directories are the source of truth, the index is just a view)
- New `resources/handoff-sample.md`: a fully filled sample snapshot and the structural reference
- Distribution policy with de-duplication (skip same-title / same-conclusion entries) and an explicit boundary against host-side memory
- Low `recap-version` handling documented in the schema (back up → fill structure → keep body and `recap-id` untouched)

## 1.3.42 (2026-12-13)

**memory-recap split + backfilled changelog**

- memory-recap: SKILL.md 445 → 115 lines, split by stage into `resources/handoff-schema.md` (snapshot structure / layers / distillation rules), `switching.md` (triggers / reading / multi-snapshot selection / composition) and `distribution.md` (preferences and cross-skill handoff)
- Two internal contradictions removed: the `history/` archival rule is now single-sourced; the prompt spec lives only in `prompt-distill.md` (the old "four polishing steps" merged in)
- `recap-id` changed from the fixed value `handoff` to a per-snapshot UUID v4, consistent with the multi-file isolation mechanism
- Maintainer-only section "upgrading skill-forge-hub" moved out of the skill
- Backfilled the missing 1.3.32–1.3.40 changelog entries

## 1.3.41 (2026-12-13)

**Unified config versions + artifact-template contract + repo self-check CI**

- fix: `parseUserConfigYaml` only accepted `---` frontmatter while every real config uses a fenced yaml block or bare `KEY: value` lines — the "config diff + AI merge prompt" flow had never fired; now supports all three forms and strips trailing comments
- fix: upgrade merge policy changed from a 12-key whitelist to "keep every local value except CONFIG_VERSION" — unlisted keys are no longer suggested to be overwritten with official defaults
- Config version declarations unified as "current config version is `N`"; launchpad / memory-recap gained the config-version section; template declaration aligned to 2
- Artifact template contract: template resolved via frontmatter `artifact-template` (falling back to `resources/reference.html`), historical aliases must be declared; deck-stage gained an `sf-template` stamp, workdock registered its `dock` stamp prefix
- `.preserve` gained a three-question criterion; skill-doctor added a "semi-custom asset" check (forward and reverse)
- Added `scripts/check-skills.js` and GitHub Actions asserting frontmatter/required files/config-version parity/template contract/guide-copy identity/line budget
- memory-recap: new `resources/prompt-distill.md` (merge → rewrite → self-check), added the missing `resources/usage-guide.md`, SKILL.md 531 → 445 lines
- Synced report-collector's stale usage-guide copy; removed 4 leftover backup dirs at repo root

## 1.3.40 (2026-12-13) — workdock layout: left menu, rounded logo frame, bright-blue night accent
## 1.3.39 (2026-12-13) — meta-forge upgrade loop synced into forge-rules and SKILL.md flow nodes
## 1.3.38 (2026-12-13) — config upgrade loop fixed as detect → confirm → apply → diff → clean up
## 1.3.37 (2026-12-13) — "handoff snapshot" renamed to "memory recap" across the repo
## 1.3.36 (2026-12-13) — merge-prompt rules reworded: version field, added, removed and conflict cases clarified
## 1.3.35 (2026-12-13) — merge-prompt now protects user-defined fields via a whitelist (replaced by "protect everything except CONFIG_VERSION" in 1.3.41)
## 1.3.34 (2026-12-13) — fixed two upgradeSkill defects in the backup / copy / prune flow
## 1.3.33 (2026-12-13) — workdock logo upgraded to a JS-driven lighthouse animation
## 1.3.32 (2026-12-12) — workdock template stamp bumped alongside the logo upgrade

## 1.3.23（2026-12-11）

**Prompt-pouch save-chain completion (@65→@67) + StarPort large-preview orbital track redesign (@123→@132)**

- Prompt-pouch save-chain completion (@67): idbSet added at all three write-success points (save / restore / import keep the IDB cache in sync); boot fallback chain now prefers mirror over lastData — file:// shows the freshest mirror instead of a stale IDB cache (previously writes only syncMirror'd without idbSet, and reads preferred lastData, so a saved page reverted to old data after refresh); all four copies fixed (SkillForge template / user skills dir / StarPort deploy page / data backups)
- StarPort (launchpad) large-preview orbital track redesign (@123→@132): removed @130 phase sync — the cloned tree replays from 0% so the big and small animations each run on their own; pad resting position centered at x=0 (ship no longer sits off-center); the orbital loop keeps the page-version shape with x compressed to 0.25× but now clearly overflows the rounded overlay (right +82 / top -31 / bottom +33 / left -18 user units, staying inside the viewport); 8 lp- prefixed translation animations drop the @121 ×7.11 inflated values and return to page-version originals (inside SVG, CSS px = user units; the overlay only enlarges display, inner translation is not magnified)
- StarPort big-view star streaks thinned: 9 streaks reduced to 3 staggered ones (at most 1 visible at a time), the rest hidden; fixed the trap where the `!important` animation shorthand locks animation-delay to 0s (delays now explicitly carry `!important`), eliminating the 9 simultaneous parallel streaks; smoke-2 / space-star delays fixed for the same root cause
- Template sync: prompt-pouch SKILL.md / designs doc stamp @67; StarPort deploy page ~/starport @132; Playwright verification green for both skills (pouch HTTP save-refresh + file:// fallback assertions ALL OK; launchpad decoupling / centering / overflow / in-viewport / zero-error all green)


## 1.3.22（2026-12-11）

**Seven reporting skills upgraded to six-dimension profile (role × position × industry × company type × company size × team size + company name) + quarterly half-year mode + upgrade-prompt wording standardization**

- Seven reporting skills six-dimension profiles: daily/weekly/monthly/quarterly/annual-report (CONFIG_VERSION 6→7), meeting-minutes (4→5), team-report-collector (1→2) upgrade the profile from a single ROLE to six dimensions — ROLE (what to write) + POSITION (at what altitude) + INDUSTRY (how to phrase) + COMPANY_TYPE (what tone) + COMPANY_SIZE overall company size (what context) + TEAM_SIZE team size (how to collaborate), plus COMPANY_NAME (optional signature). Company size and team size are distinguished on two layers: company size = organizational context (one-person-many-roles flat decisions → cross-department processes), team size = management actions (hands-on → delegation → process)
- Profile effect dual guarantee: step 0 assembles a profile summary injected into the generation context (input side) + step 4 six-table overlay glossary lookup (output side); the dictionary adds five new tables — industry (10 industries × 4 variables) / position (6 levels) / company type (5 types) / company size (3 tiers) / team size (3 tiers); on conflicts role metrics lead, industry phrasing refines; precedence chain "ad-hoc declaration > user-config six fields > glossary tables > on-the-spot fallback"
- Spoken profile update triggers: "I am a XX manager / I work in XX industry / we are a state-owned enterprise / our company has XX people / our company is called XX" permanently update the corresponding field (old config auto-backed up before migration)
- quarterly-report adds half-year mode: "H1 summary / first-half summary" → Q1+Q2 aggregated view (2026-H1), date parsing and trigger words synced
- meeting-minutes meeting-type inference upgraded to six-dimension profile; team-report-collector adds company-size and company-name fields (collector title supports "{COMPANY_NAME}{TEAM} daily report collector")
- Docs synced: README / SKILLS_CATALOG (CN+EN) / docs (architecture, designs×7, promo article) profile descriptions updated to six dimensions; usage-guide "built-in 12 industry entries" corrected to "built-in 12 role entries" (the list is roles)
- Upgrade-prompt wording standardized (multiple skills): snapshot-type product reforge prompts unified with standard copy + copyable trigger in a code block ("upgrade all my old XX to the new style", whole dir by default, per-dir supported); tool-type product version self-check closing hints unified as "upgrade the XX page / upgrade all old XX pages / upgrade <dir> XX page" — article-to-html, mentor, workdock, prompt-pouch synced; meta-forge spec fixes the two copy templates; one-pager usage guide adds "prompt cheat sheet (copy & use)"
- prompt-pouch logo animation & zoom preview (@43→@65): click the logo to open an enlarged lightbox preview (page-center, ESC/✕/backdrop close); animation randomization (swing amplitude & period randomized, ground shadow horizontal compensation); word cards fly in from outside the tile fully visible; rhythm rework — normally upright left-right swing, rotates 120° toward the prompt area on inhale/exhaust, word cards near-small far-large gradient (max scale 2.2), far-card enlargement (visible 1.28→2.05)
- launchpad rocket orbit & dialog trail (@105→@123): the rocket exits the tile top and orbits around the title fully visible (clockwise + larger wave amplitude + slow landing gantry); the dialog mini-icon uses the same horizontal figure-8 trail (large-left small-right)

## 1.3.21（2026-12-09）

**prompt-pouch ribbon-inhale animation redesign (longer ribbons + pulled-straight entry → slight bend mid-flight → straightened exit + text printed along the ribbon) + entry position aligned to the pouch mouth; prompt-pouch time-placeholder & manual-sort fixes; launchpad artifact-time placeholder & ESC-close fixes; skill template sync-back**

- prompt-pouch ribbon-inhale animation redesigned (@44): ribbons lengthened toward the tail (a 20→26 / b 34→44 / c 44→54px, head anchors untouched) + inhale start points pulled farther out — the animation changes from "already bent, drifting in" to "sucked straight into the pouch → slight bend mid-flight (about 1/3 of the previous amplitude: a arch 4px / b wave 6 / c wave 7) → straightened and shrunk into the mouth"; six morph keyframe sets switched to straight → slight bend → straight; text printed along the ribbon (textPath bound to the ribbon path) shifts position and angle with the bend (verified with real-playback sampling)
- prompt-pouch entry/exhaust position aligned to the pouch mouth (@44): the paper appears and disappears at the mouth's horizontal center, slightly below the mouth by ~6.5px (main variant deviation 0.15-0.22px, alt variant 0.23-0.28px)
- prompt-pouch missing-time placeholders removed (@44): the card time row and the detail timeline no longer render a placeholder row when createdAt is absent (aligned with launchpad)
- prompt-pouch manual-sort ▲▼ adjacent-card fix (@44): moveItem used to switch to manual sort before picking the adjacent card, which reordered visiblePrompts into manual order, shifted idx and misjudged adjacent moves as cross-group — now the adjacent card is picked in the current view order first, then manual mode is switched
- launchpad artifact-card time placeholder removed + ESC closes dialogs (@104→@105): the right-side added-time badge is hidden when no record exists; the global keydown handler now closes all dialogs on Escape
- template sync: prompt-pouch reference rewritten to the latest (all improvements, pouch-id restored to the REF-POUCH-0000 placeholder); launchpad skill template rewritten from the deployed page (so upgrade-remelt / fresh install never hands out stale versions); both skills smoke-verified

## 1.3.20（2026-12-09）

**prompt-pouch vertical drawstring-pouch logo redraw; launchpad "即开机" copy corrected repo-wide to "启动服务"; magic-deck four-way expansion (layouts/charts/animations/domain packs)**

- prompt-pouch logo reshaped to match the user's lucky-bag prototype + fangsheng pattern (@40→@43): @41 vertical drawstring pouch (narrow neck → widest shoulder → full belly → rounded bottom, aspect 1.52:1); @42 round lucky-bag shape (short neck → rounded shoulder → full belly → rounded bottom arc) + two prompt scrolls sticking out of the mouth (dark-brown shafts + golden tie threads, tilted slightly outward, static; the paper fly-in animation dives behind the scrolls into the mouth) + knot ties replaced by left/right drooping ropes with golden end beads + bottom tassel removed + diamond embroidery upgraded to the fangsheng pattern (double overlapping diamonds + center bead + corner beads, traditional Chinese auspicious brocade); @42 round shape still off the prototype — @43 mouth changed to two upturned corners + a center pinch notch (C-curve with a tie platform), body changed to a narrow-top/wide-bottom cloth-bag silhouette (shoulders flare, sides nearly straight, bottom rounded arc, no longer elliptical), fangsheng pattern moved up to the new belly center, folds/knot/ropes/ground-shadow adjusted to the new contour; pendulum/shadow-compensation/paper-inhale/mouth-open-close/stars/starlight animations untouched; version stamp @40→@43
- launchpad "即开机" could be misread as powering on a machine — copy unified to "启动服务" across the repo (launch.html subtitles/banner, SKILL.md, usage-guide.md, README, SKILLS_CATALOG, CHANGELOG, install.command/install.bat, user-config.md, designs/launchpad.md); version stamp @99→@100
- magic-deck four-way expansion (@12→@14): chart animations 5→9 (new radar sweep / funnel expand / gantt grow / heatmap light-up); element entrance 12→16 (new draw stroke / path-slide / flip-num / chars) and emphasis 8→10 (new tilt 3D float / marquee ticker); layouts grown to 61 (new swot matrix / roadmap / pricing / org-chart / iceberg / cycle / comparison / agenda business layouts; deck-spec now also documents the mesh/grain/cyberpunk/neumorphism/brutalism/y2k/memphis atmosphere templates); domain packs 22→25 (new parent-meeting / retrospective / book-share, reusing the radar chart and new layouts)
- launchpad layout refinements (@100→@102): skills-dock grid fixed to 3 columns (was auto-fill landing 4 on wide screens; 2 below 1100px, 1 below 640px); shelf file-row "preview/open" moved to a hover slide-out drawer (hidden by default, slides in from the right over the file name on row hover, gradient tail mask, focus-within keeps it visible, always visible on touch); ready-skill cards get a "👁 preview" inline-dialog entry, path moved to a left single-line truncation, "preview/open" group uses the same hover slide-out; title-row button group right-alignment fix (act/fold double auto-margin split the space and centered the group — fold right after act no longer grabs auto)
- launchpad page-group grid 4→3 columns + smaller skill-card buttons (@103): page-group grids in the dialog/shelf/custom-dir switch from auto-fill minmax(250px) (4 columns on wide screens) to fixed 3 columns + gap 8→11px (2 below 1100px, 1 below 640px); artifact cards inside the preview keep single column; skill-card "打开 ↗" button shrunk (padding 8×18→4×12, font 13→12px, no permanent shadow, 25px tall to match the preview mini button); global .btn.primary (top bar/delegation cards/dialog save) untouched
- launchpad preview dialog enlarged (@104): inline preview dialog 1000px×84vh → 1400px×92vh (narrow screens auto-narrow to 97vw); must override the generic .modal-panel max-width:94vw / max-height:86vh caps, otherwise width/height get clamped back to the old size
- magic-deck hot-spot annotation fix & motion enhancement (@15): hs-card floating-card positioning fix (--hx/--hy variables only inherit along ancestors, the card couldn't read the sibling dot's inline variables → left/top failed and the card landed at the container's top-left corner over the title; now dot and card are written as pairs with the same inline variables) + pulse dot motion enhanced (double ripple staggered 1.2s/1.8s + hover glow) + floating card pops in from above the dot (scale bounce cubic-bezier(.34,1.56,.64,1) + downward pointer arrow); deck-spec synced with the paired-writing notes
- magic-deck three template entrance animations (@15→@16): radial/travel/profile templates get built-in entrance animations (class-name triggered, not data-anim, auto-play when the slide turns active) — radial dashed ring sweep-in then 46s slow rotation + center disc elastic pop + six nodes staggered pop by --ni order + hover border highlight/index zoom; travel full-bleed image fade-in + mountain layers rising + sun halo breathing + title/subtitle/description line-by-line float-up; profile left image slide-in + avatar breathing float + right-column copy line-by-line float-up + tag pop; selectors hung on .slide[data-template=...] (the attribute lives on the slide itself, descendant selectors never match) + .slide.active gating (play on activation, replay on leaving); deck[data-anim="off"] master switch stops all three, prefers-reduced-motion static fallback; keyframes keep translate(-50%,-50%) to avoid clashing with the centering transforms; deck-spec synced
- magic-deck design-borrowing guide: new resources/design-borrowing.md — six narrative frameworks (pyramid/SCQA/STAR/golden-circle/hero's-journey/timeline, each with use cases and landing approach) + eight industry PPT style banks (McKinsey/Apple keynote/Huawei keynote/TED talk/academic defense/investment BP/gov & party building/magazine, each with content·layout·color·animation borrowing points + template/theme/transition/entrance landing combos) + eight layout & UI borrowings (Swiss grid/Dieter Rams ten principles/Apple HIG motion/Material hierarchy/Tufte data-ink ratio/IBCS chart rules/Bento modular/glassmorphism) + six interaction & animation rhythm rules + theme→plan decision table + borrowing discipline (borrow≠copy / restraint first / one style at a time / ask when unsure); mounted at SKILL.md generation step 1
- deck-stage design-borrowing guide (.pptx context): resources/design-borrowing.md shares the philosophy with magic-deck but lands on static editable PPTX — no animation, so the borrowing focus shifts to structural narrative/information design/layout rhythm/cover temperament/speech scripts; the eight style banks land as theme+section-color+page-type+cover+script combos; Tufte/IBCS land on native chart discipline (charts drop grid keep baseline / pie ≤5 categories / same metric same section color); motion borrowing translated to layout rhythm (three-level font contrast / whitespace as rhythm / section-color narrative / page-count rhythm); speech scripts follow the TED structure (15s opening hook / three-sentence data readout / transitions / call-to-action close); new discipline: cover screenshot data-theme must match data.json theme, static-editable preferred (expressible in native shapes means no screenshot); mounted at SKILL.md generation step 2

## 1.3.19（2026-12-08）

**Cross-platform local-directory config unified: single-field DIR (nine skills)**

- Config semantic change: output-root configs unified from "DIR: auto + DIR_MAC/DIR_WIN dual fields" to "single DIR field + cross-platform comment" (macOS/Linux write ~/xxx ($HOME also OK), Windows write %USERPROFILE%\xxx (~ also OK), absolute paths allowed; ~ expanded by the AI at execution time per the current OS). Nine skills involved: article-to-html (CONFIG_VERSION 2→3), prompt-pouch (4→5), daily/weekly/annual/monthly/quarterly-report (5→6), meeting-minutes (3→4), deck-stage (2→3) — each SKILL.md version-mechanism section now carries migration rules (backup → move DIR_MAC value into DIR → remove dual fields → bump version), so user-side configs migrate automatically with a notice on next run
- meta-forge forging rules updated: forge-rules.md mechanism #2 adds a "local-directory config standard" — new skills must use single-field + cross-platform comment for local path configs and state who expands ~ (script name for script expansion, AI expansion for pure-AI flows); auto + dual-field form banned; distinct from DATA_SOURCES mac/win keys (per-machine paths for one data source, different semantics)
- docs/designs/article-to-html.md config description synced to CONFIG_VERSION=3

## 1.3.18（2026-12-07）

**New skills launchpad (StarPort) + memory-recap; workdock workspace upgrade; magic-deck ambience templates & layout expansion**

- New skill launchpad (StarPort): zero-dependency local-service unified entry — one dashboard opens every skill page (prompt-pouch direct mount / workdock & mentor one-click delegation / artifacts auto-collected), ~/forge-pages drop-in HTML shelf, custom directories, double-click desktop launcher (works without AI), auto-backup on PUT writes, DOCK_TOKEN auth
- New skill memory-recap: session open/close distillations into HANDOFF.md handoff snapshots (main ideas / intents / reusable prompts / next steps); reusable prompts dispatched to prompt-pouch, key decisions to decision-log
- workdock workspace upgrade: guided creation of multiple isolated local workspaces (career template presets, theme/layout options), module-market tab install/uninstall, per-workspace data isolation (UUID keys), pre-write auto-backup + package/whole-directory export-import + LAN sharing (DOCK_TOKEN auth)
- magic-deck ambience templates & layouts: neon/aurora/paper/mesh/grain/cyberpunk/neumorphism/brutalism/y2k/memphis templates, parallax/magnetic/particles ambience effects, typewriter/whiteout/svg-stroke title animations, split/immersive/quote/chapter/asym/dashboard layouts, profile/travel/gallery/feature image-text layouts, card-flip + image-bleed sample pages
- docs/designs/: 24 per-skill design docs (positioning, design philosophy, architecture, workflows, key files & sources of truth, upgrade protection, roadmap)
- Misc: .decisions/ repo decision log; routine SKILL.md & resources sync across skills (mentor/meta-forge/prompt-pouch/one-pager/article-to-html/report skills, etc.)

## 1.3.17（2026-11-17）

**Mentor: skill-level changelog added + page backfill & today's upgrades (@4 → @18)**

- New CHANGELOG.md inside the mentor skill: per-version history @1→@18 (the repo CHANGELOG previously only covered up to @3); SKILL.md version-bump rule now mandates a CHANGELOG entry for every upgrade
- Backfill @4→@9: three hard fixes (dead pct_change column / A-share red-up-green-down colors / default theme swap), hero rebranding (bronze astrolabe logo + slogan, unified across editions), modal mask z-index + sticky header, grid-ladder card redesign (ECharts removed), dock icons + text labels, market indices section (8 indices, US-style color inversion)
- Backfill @10→@13: async refresh button with 409 polling, backtest button + /api/backtest (auto-opens report; popup-block and button-reuse fixes), SVG price-ladder chart + holding-ratio stacked bar, modal footer consistency
- Backfill @14→@17: 375px mobile adaptation (five overflow classes fixed, dvh viewport, chip ellipsis), per-card header stat badges (6 cards), zebra table striping (incl. /admin tables), precious-metals quotes section (London/NY gold & silver, reference-only) + Hua'an Gold ETF added to the grid pool
- Today's two upgrades (@18): ① header "Plan" pill → dropdown — native select embedded in the pill (appearance:none + SVG arrow, native scroller on mobile), fed from the same data/presets.json as the preset drawer; change = instant switch (applyPreset extracted for reuse: PUT config.json → active update → PUT presets.json → toast, failure rollback re-syncs the dropdown); ② backtest report opens in a new tab — on click a blank tab pre-opens with a "backtest running" wait page (async-callback window.open gets popup-blocked), then points at the report when done; falls back to a same-page redirect if the popup is blocked — the main page stays put

## 1.3.16 (2026-11-17)

**New skill report-collector: a universal data collector unifying all five report skills**

- New report-collector skill (Data preparation): a zero-dependency Python collection script with three channels — git (commit aggregation, additions/deletions, daily/weekly/monthly distributions, tag/merge milestones, built-in generated-file exclusion list against graph.json noise), file (key-point extraction from files and directories) and remote (web fetch, silent skip on failure) — producing a standard JSON contract (schema_version 1), incremental caching via report-state.json, and a collection summary; falls back to dictation mode when all channels fail
- Five report skills wired in: daily/weekly/monthly/quarterly/annual SKILL.md step 2 and the DATA_SOURCES intent routing now read "run report-collector first (fall back to the manual path in data-collection.md if not installed)"; the single source of truth for DATA_SOURCES converges on report-collector's user-config.md (shared by all five reports), while each report's own DATA_SOURCES becomes a per-skill supplement; all five data-collection.md files rewritten into four sections — run the universal collector (preferred) → manual collection (fallback) → session dictation → merge & dedupe — with per-period window parameters and MoM/YoY re-run instructions

- Four report skills (weekly/monthly/quarterly/annual) echarts localization: each skill bundles assets/echarts.min.js (5.5.0) that lands next to the generated HTML and is referenced by a relative path (works offline on intranet), with automatic CDN 5.5.0 fallback when the local copy is missing; reference.html version stamps bumped (weekly@5/monthly@5/quarterly@5/annual@6) with SKILL.md and disk-and-html.md synced (copy-library step added to the landing checklist); data-off fallback text unified to 「图表组件未加载，图表不显示」
- Mentor preset drawer ships four built-in strategies: default (fallback) plus novice-conservative / balanced-growth / aggressive-positive (complete per-stage & per-market parameter snapshots, one-click switching for ordinary investors; the capital-placeholder and empty-targets caveats documented in the contract and guide); SKILL.md version self-check reworded to be dynamic (fixes the @1/@2 drift) with step ①, the preset drawer and the rules digest synced, plus a new "restore built-in presets" entry (skips same-named user presets); usage-guide gains a "how to pick a preset" selection table; reference.html fallback embeds the same four built-in preset seeds (drawer stays populated if presets.json is missing/corrupt) + template stamp @3
- Five report skills first-use onboarding: SKILL.md step 2 gains a "first-use onboarding" action and all five data-collection.md files append section 5 — when there is no data at all (empty sources and no dictation), the skill first explains the three data channels (dictation / paste text-file-image / configure git sources for auto aggregation) before generating; with git data but no dictation it hints that business results can be added; with any data it generates directly without interruption

- report-collector install guidance: the fallback line in the five data-collection.md files now adds a light end-of-report hint ("install report-collector for auto aggregation") when the collector is missing, and all five usage-guides gain an "auto data collection (optional: install report-collector)" section (3 steps: install the collector → add data sources → auto aggregation; without it, falls back to dictation only)
## 1.3.14 (2026-11-13)

**Custom-template upgrade protection + backup rolling cap: edits never lost, snapshots never pile up**

- Six report skills (daily/weekly/monthly/quarterly/annual/meeting-minutes) now name the "📝 custom templates" section as an upgrade-protected zone in SKILL.md: edits there are never overwritten by upgrades, and official built-in template updates land as a separate user-config.upstream.md for comparison; the config-version section gains a template-preservation statement (migration touches only the yaml block, user content section kept verbatim); usage guides fixed and annotated accordingly
- prompt-pouch backup rolling cap: AI write-back backups, repair-overwrite backups and reforge-upgrade backups all roll to keep only the latest 3 .bak files and delete older ones — dense operations no longer pile up backups (the page's own backup/ double-snapshot mechanism is unchanged)
- meta-forge sync: mechanism 2 gains "user content section announcement" + static gate #16; mechanism 8 gains the "backup rolling cap" rule + gate #17; template/SKILL.md reforge section synced
- docs sync: architecture (zh/en) mechanism tables and usage-examples (zh/en) reforge flows annotated with the rolling cap

## 1.3.13 (2026-11-13)

**one-pager template dock slimmer, no auto-close on pick, × close button (@15); version self-check for prompt-pouch & meta-forge**

- one-pager template dock: width tightened from 720px to 480px (fits the content instead of spanning 80% of the screen); picking a template no longer auto-folds the panel (users may click through to compare), close via the new × round button, handle reopens; stamp one-pager@14 → @15
- prompt-pouch version self-check at all touchpoints: every invocation (generate / init / maintain / retrieve / open) silently compares the page stamp against the current template (two meta lines, zero network, no data touched); the result only affects prompting, never execution — open asks proactively (with an update-point list, rebuild keeps the original pouch-id, prompts.json untouched), maintain/retrieve ends with a one-line nudge, declined once means silent for the session
- meta-forge mechanism #8 gains "tool-type product version self-check": the clarification list adds a product-type question (tool-type vs snapshot), forging tool-type skills (fixed page reopened often, accumulating data) automatically embeds the all-touchpoint self-check + per-scenario prompting; the static gate adds a matching check, and the template's rebuild section syncs the tool-type branch

## 1.3.12 (2026-11-13)

**one-pager privilege templates get "mood response": six signature palettes now track the theme's light/dark mood (@14)**

- Fix: acid / glitch / vaporwave / inkwash / palace / landscape previously hardcoded their signature hues, so theme switching only changed the page chrome (docks / container) while the poster body stayed frozen — the reported "only the browser shell changes"
- Mood-response approach: every signature hue now uses CSS color-mix() against theme tokens — backgrounds mix var(--bg) at 22%, accents mix var(--accent) at 20%, ink text mixes var(--text) at 20%, muted text mixes var(--muted) at 25%; the signature look dominates (character preserved) while brightness/warmth subtly follow the theme (the switch is felt), covering all 25 themes with zero lookup tables
- Fade compatibility: the transient transition list across all 34 interactive-skin HTML files now also includes background — solid backgrounds (paper base, mountain layers) fade smoothly on theme switch, gradient backgrounds switch discretely per browser standard; existing color / border / shadow fades unaffected
- Template stamp one-pager@13 → @14

## 1.3.11 (2026-11-13)

**Theme-fade full coverage: 22 install guide pages get the transition, 12 templates upgrade to Material easing**

- Gap audit: skillforge-guide.html install pages (repo root + 21 identical copies under skill resources) previously switched instantly — all now carry the transient .theming fade, matching the 12 product templates
- Easing upgrade: transition curve changed from default ease to the Material Design standard cubic-bezier(.4,0,.2,1) — quick start, soft landing, crisper feel; duration stays 0.45s
- All 12 template stamps bumped again: daily/weekly/monthly/quarterly @3→4, annual/meeting-minutes @4→5, prompt-pouch @16→17, one-pager @12→13, article-to-html @3→4, commit-heatmap/team-report-collector @2→3, magic-deck @3→4
- Notes: the deck-stage cover template sets its theme statically at generation time (no interactive switching), so no transition is needed; View Transitions API deliberately not adopted — full-page snapshot crossfade suits route changes, while color transitions look cleaner for theme switching without double animation

## 1.3.10 (2026-11-13)

**one-pager theme panel stays open on color pick, closes via a new × button (@12)**

- Picking a color from the 25-swatch panel no longer auto-folds it — keep trying themes side by side; a floating circular × button sits on the panel's top-right corner to close it, and the bottom 主题 bar reopens it anytime
- Template dock keeps its original behavior (auto-close on pick, no ×): theme picking is exploratory, template picking is decisive
- Template stamp one-pager@11 → @12 (panel interaction change)

## 1.3.9 (2026-11-13)

**Theme-switch fade across twelve templates: 0.45s color transition instead of a hard flip**

- Skin mechanism upgrade: clicking the theme dock / theme panel briefly adds a transient .theming class to <html> (auto-removed after 650ms), during which background/text/border/shadow/SVG fill-stroke colors transition smoothly at 0.45s — the switch now dissolves like ink; outside that window the class is absent, so existing element animations and hover effects stay untouched
- Three guards: restoring a remembered theme on page load triggers no animation (no first-paint flicker); rapid consecutive theme clicks are debounced via timer reset; prefers-reduced-motion users get an instant switch (accessibility)
- All template stamps bumped: daily/weekly/monthly/quarterly @2→3, annual/meeting-minutes @3→4, prompt-pouch @15→16, article-to-html @2→3, commit-heatmap/team-report-collector @1→2, one-pager @10→11, magic-deck @2→3 (say "upgrade my old pages" to remelt existing artifacts)

## 1.3.8 (2026-11-13)

**Data-collection config consolidation across seven report skills (five-suite v4 / meeting-minutes v3)**

- Data source config (DATA_SOURCES / REPO) now lives only in user-config.md (upgrade-protected, never overwritten); mechanism docs (data-collection.md / content-rules.md / collect.md) get a "not a config zone" header, inline YAML examples removed, keeping only collection rules (type behaviors / git command templates / line-count filters / merge-dedup)
- daily/weekly/monthly/quarterly/annual-report CONFIG_VERSION 3→4: first run after upgrade auto-prompts "data-collection config consolidated"; existing sources preserved as-is; sources mistakenly written in mechanism docs prompt manual relocation to user-config.md
- meeting-minutes CONFIG_VERSION 2→3: source-material section gets placement note; DATA_SOURCES comments corrected to the actually supported type (file)
- commit-heatmap / release-notes: placement note added atop collect.md (no config change, version untouched)
- prompt-pouch-intro.md upgraded to illustrated edition: 10 pouch feature screenshots with ▲ interaction captions (images under docs/prompt-pouch-intro/, rendered directly on repo pages)

## 1.3.7 (2026-11-13)

**prompt-pouch fixes theme dock covering fullscreen modal buttons (@15)**

- Theme dock z-index 1001 → 40: back to page layer (below modal 50 / confirm 300 / toast 400) — fullscreen modal's bottom-right cancel/copy buttons are no longer hidden behind the color dots
- Template stamp prompt-pouch@14 → @15 (stacking-order fix)

## 1.3.6 (2026-11-13)

**prompt-pouch fullscreen fill-panel variable area shrinks, space goes to previews (@14)**

- In fullscreen the variable input area changes from flex equal-split to content-sized (flex:0 1 auto): no more mid-panel blank gap when there are few variables — the freed space is split by the top template preview and the bottom live result; with many variables it caps at 45vh with scrolling fallback
- Add-edit modal fullscreen keeps its flexible content textarea (fp-fields explicitly flex:1, unaffected by the base rule)
- Template stamp prompt-pouch@13 → @14 (fullscreen layout change)
- Note: 1.3.5 was mistakenly published due to an npm staged conflict and deprecated on the registry (content duplicated 1.3.4); version number skips to 1.3.6

## 1.3.4 (2026-11-13)

**prompt-pouch fullscreen modals + taller fill-panel previews (@13)**

- All three modals (detail / variable fill / add-edit) gain a ⛶ fullscreen button at the far right of the header: one click expands to 96vw × 96vh, click again (⤡) or close the modal to restore; detail content, fill-panel top preview and bottom live result split the remaining height via flex — both areas grow when there are few variables, shrink automatically with scrolling fallback when there are many
- Fill panel regular-size previews taller: top preview cap 110px → 220px, bottom live result textarea 96px → 150px
- Add-edit modal in fullscreen: content textarea flexibly fills the remaining space (min 40vh floor, still manually resizable)
- Template stamp prompt-pouch@12 → @13 (page interaction & layout change); SKILL.md / usage-guide.md synced (also fixed the stale "detail modal capped at 52vh" note to 56vh)

## 1.3.3 (2026-11-13)

**prompt-pouch "retrieval" task type + tuning/feedback loop (@12)**

- New "retrieval" task (check-before-use): "what in the pouch fits XX?" → AI reads prompts.json, semantically matches and lists candidates (index/title/group/match reason), applies the chosen one directly; for daily tasks (daily/weekly reports, retrospectives, emails) AI silently scans the pouch first — reuse when a template matches, otherwise finish normally and ask once whether to stash the result; SKILL.md task types 3 → 4, usage-guide gains item 11 "retrieval" plus an "active retrieval" scenario
- Tuning & feedback loop: "this one doesn't work, fix it" → read original + feedback → before/after diff → confirm and write back (updatedAt timeline visible); "this one is good" → recorded into the optional notes field (AI-maintained only); detail modal gains a read-only "📝 使用心得" (usage notes) section (hidden when absent, legacy data compatible); data-format.md schema example / field spec / maintenance rules updated in three places
- user-config.md aligned to the SkillForge standard shape: yaml fence + "⚙️ 默认配置" section + upgrade-protection intro + temporary verbal override block (keys unchanged, CONFIG_VERSION still 4)
- Template stamp prompt-pouch@11 → @12 (detail modal gains the usage-notes section, page structure change)

## 1.3.2 (2026-11-13)

**prompt-pouch in-page usage scenarios + full functional check**

- Functional check all green: 18/18 cards, zero JS errors; search/detail/delete-confirm/add/sort/theme-switch interactions verified; deleting a non-empty group triggers toast guard (confirm only for empty groups, both by design); the template page's three-tier fallback 404 probes are by design
- In-page "usage tips" sidebar card and help panel (4 → 6 blocks) now cover conversation-saving scenarios: "save the last few rounds of chat into the pouch" with two-step confirmation, delete-first-confirm with prompts.json.bak-timestamp backup before write, and "rollback/restore pouch data" archive selection
- usage-guide gains a "Typical scenarios" section: conversation capture / starting from scratch / delete & rollback / migration to a new machine
- Template stamp prompt-pouch@10 → @11 (help panel structure change)

## 1.3.1 (2026-11-12)

**Daily/weekly template sample data generalized + CSDN article visual refresh**

- Daily/weekly reference.html template samples fully generalized: all real project/component/product names removed (srf-web-* end names, MyServiceMenu/PaymentZone/ServiceMenuGrid, MoreServicesSection/StudentProfileCard, DISPATCHING state machine, product alias names, error code 43001, wsprobe probe, APK gate, WeChat/Alipay binding, viewer-side, etc.); concrete business-side names and component names replaced with generic wording (multi-side, menu/payment/grid modules, info cards, payment-channel binding, app-package version gate, viewing experience); only industry-generic technical terms (client/server/gateway, API/JWT/SSL) and quantitative data kept; DOM display and TXT copy source updated in lockstep
- CSDN promo article visual refresh: new title + six skill screenshots + two mermaid structure diagrams

## 1.3.0 (2026-11-12)

**prompt-pouch native dialogs eliminated: unified in-page confirm dialog in three modes**

- New cfMask unified dialog (confirm / alert / prompt modes) with Promise-based uiConfirm / uiAlert / uiPrompt; all 11 native window.confirm / alert / prompt calls absorbed — delete prompt/group, quick tag add, overwrite import, restore backup (corrupt notices x2 + overwrite confirm), auto-backup authorization (dual-semantics "Authorize directory" / "Not now"), change backup directory — zero native white dialogs left
- Dialog styling matches the page: reuses the .modal-mask overlay system (frosted glass + pop-in animation), adopts the five theme variables (warm gold / tech blue / IDEA dark / IDEA light / mint auto-recolor); destructive actions (delete / overwrite / restore) get a red-tinted confirm button; Esc / mask click cancel, prompt mode submits on Enter with default value prefilled
- Version stamp prompt-pouch@9 -> @10; usage-guide gains a "unified confirm dialog" entry

## 1.2.0 (2026-11-12)

**Chinese-style poster octet + collapsible dual docks + directory-visibility trio**

- one-pager gains the Chinese-style school (inkwash / red-gold palace / blue-green landscape, style-native fixed palettes by charter) plus the scenario-specific watermark memo template (follows theme tokens): 28 → 32 layout templates, seven schools × 25 color themes = 800 combos (one-pager@2 → @10); theme dock trio upgrade — dots 14 → 18px, hover shows a theme-name tooltip, the handle always displays "Theme · current name"
- one-pager template dock / theme dock collapsible: folded into capsule handles by default so they never block the poster (handles show the current template / theme name in real time); click to expand, auto-collapse after selection
- prompt-pouch sort dropdown rebuilt as a self-drawn component (the dialog adopts the five-theme variables, dropdown options rendered with the unified theme) + sort-arrow edge fix (custom arrow with proper margin)
- Directory-visibility trio: new SKILLS_CATALOG.md (per-skill bilingual standalone profiles for all 21 skills, ready to excerpt for skills.sh / awesome-claude-skills submissions and article citations); both READMEs fix the one-pager drift (8 templates × 10 themes / 80 combos → 32 templates in seven schools × 25 themes / 800 combos) + documentation navigation links the catalog / articles / submission kit; new docs/articles/ with two hands-on articles (managing prompts with AI skill packs, the right way to write daily reports with AI); new docs/directory-submission.md submission kit (awesome-claude-skills PR material & steps / skills.sh publishing guide / gh login guide)
- skillforge-guide (root page + the 21 skills' bundled txt/html copies) gains a document-entry row in the cheat sheet: SKILLS_CATALOG.md / docs/articles/ / docs/directory-submission.md

## 1.1.0 (2026-11-12)

**Harvest season: 8 new skills (13 → 21, seven categories) + built-in usage guide + theme system alignment**

- 8 new skills (seven categories take shape): team-report-collector joins Report showcase (team daily-report collector: three intake paths — verbal / file batch / page export → reports.json as the single source of truth + a single-file offline collection HTML + a date-grouped summary md); twin-docs (Chinese ↔ English twin documents) and one-pager (one-page poster: big gradient title + quote + key-point blocks + optional PNG capture) join Document mounting; release-notes joins Engineering efficiency (commits between two version tags → bilingual release notes + CHANGELOG entry + pre-publish npm self-check list); the new Data preparation category (data-prepper cleaning & structuring + commit-heatmap commit heatmaps); the new Communication & collaboration category (decision-log decision logs, with meeting-minutes and prompt-pouch moved in); skill-doctor joins Skill crafting (skill health check: static checks + three-section report with line-level locations); cli.js CATEGORIES seven-category mapping and both READMEs updated
- Built-in usage guide: every skill ships skillforge-guide txt+html dual copies in resources/; SKILL.md gains the "how do I use skillforge" overall consultation trigger; guide typical-workflow cards reorganized into scenario bullets (html four cards 20 items + txt sync); root index.html redirects to skillforge-guide.html, making the online guide reachable directly at the GitHub Pages root; both READMEs switch links to absolute addresses + package.json gains the homepage field
- Theme system alignment: team-report-collector upgrades from two themes to the five-theme system (tech/biz/mono/light/warm 12 core contracts) + tech background layer quartet + container widened to clamp(640px,60%,1200px); one-pager upgrades from three themes to five themes + background layer + key-point three-column grid filling the page width (template upgraded one-pager@2); the skin docks of the collector and the poster are pinned to the bottom-right corner (right/bottom 18px), aligned with the report family
- Upgrade-command docs completed: 43 documents across README/install/usage-examples/guide gain npm update -g skill-forge-hub (upgrade the CLI itself) alongside skill-forge update (upgrade the skills) — two-tier wording, copy-paste friendly for non-technical users
- Doc checkup fixes: README.en skill list gains the 8 missing rows; both READMEs align the annual-report wording (multi-source data, developer users can aggregate the year's git commits); stale "two themes" (collector) and "three themes" (poster) wording cleared; output-producing skills now always report output paths in conversation after saving; meta-forge-generated skills embed the SkillForge guide
## 1.0.7 (2026-11-12)

**Docs split into pure Chinese & English mirrors + meta-forge lessons fully codified**

- Docs Chinese/English split: README/docs/CHANGELOG switched from mixed bilingual to pure Chinese + pure English one-to-one mirrors (README.en.md, docs/install.en.md, docs/architecture.en.md, CHANGELOG.en.md — full translation 0.1.0→1.0.6), cross-linked at the top of every document; architecture mechanism table four → eight (CONFIG_VERSION key / user-config extraction / reference dual-track / doc-sync self-check discipline / preserve list / multi-file isolation / infringement-free, desensitized & offline / output reforge upgrades, aligned with the forge-rules numbering); both READMEs drop the outdated "config stays in SKILL.md" wording — config moves out to user-config.md; package.json files gains README.en.md and CHANGELOG.en.md
- meta-forge lessons fully codified: ① repo registration checklist gains package.json files — the 1.0.5 exam③ lesson (monthly-report/meeting-minutes/quarterly-report missing from the npm package) is now a rule, verified with `npm pack --dry-run` after registration; ② validation ring gains the self-heal double check — static gate A-14 (embedded JS validates the id meta, heals via the path key and writes back, console.warn alert) + runtime test B-5 (break the id meta → reopen heals to a valid v4 + memories recovered via the path key), so mechanism 6's page-level self-healing is now backed by validation; SKILL.md description / flow steps 4-5 / usage-guide / README both languages synced

## 1.0.6 (2026-11-12)

**meta-forge spec & template alignment: three real-world lessons codified + template modernization**

- template/ aligned with the new forge-rules spec: SKILL.md rewritten (step 0 reads user-config, config-version mechanism section, output-reforge section (conditional), doc-sync self-check section, pre-delivery self-check hard gate); new template/user-config.md (CONFIG_VERSION: 1 + protection declaration) and template/resources/usage-guide.md (usage-answer template); README drops the outdated "config must stay in SKILL.md" sentence — config now moves out
- forge-rules mechanism 3 gains the entry-animation fallback: reference.html with scroll-entry animations (IntersectionObserver + JS gating) must carry a 2s fallback setTimeout that forces everything visible — in environments where IO never fires (headless capture / print preview / PDF export / embedded webviews), cards must never stay permanently hidden (the meeting-minutes 1.0.5 blank-screenshot lesson, codified)
- forge-rules mechanism 6 gains page-level self-healing: when the id meta is invalid/missing, heal it to a standard UUID v4 via a path key (sf-heal: + pathname) and write it back to the meta, with a console.warn alert — the third line of defense at the execution layer, codified
- forge-rules mechanism 8 gains user-data specifics: deep-upgrade rebuilds must keep the page's original stable ID meta value (a new ID = data loss), data files are never touched
- validation ring expanded: static gates gain item 13 (entry-animation fallback check); runtime tests gain item 4 (headless capture proves content complete — a blank capture fails)
- meta-forge self-alignment: SKILL.md description / flow step 3 / rules summary gain the preserve list and mechanism conditions (HTML gains mechanisms 3-7-8, localStorage memory gains 6, semi-custom assets gain 5); usage-guide mechanism list aligned to the eight forge-rules numbers; user-config.md fixes the newline bug where the CONFIG_VERSION end-of-line comment swallowed the DIR line

## 1.0.5 (2026-11-12)

**monthly-report joins the forge: four-way report-family disambiguation + deck-stage monthly mapping**

- New monthly-report skill: four-section monthly report (monthly overview / key achievements / problems & improvements / next month's plan), differentiated assets — data cards with QoQ subtext (vs last month ±x%, green up red down), W1-W4 week timeline, monthly calendar heatmap (echarts calendar heatmap, CSS-variable-driven five-theme skinning); data collection supports monthly git aggregation + same-caliber last-month comparison + daily heatmap statistics; natural-language month targeting (this month / last month / last 30 days / 2026-10); isomorphic with the three report skills: 12-industry dictionary, custom templates, five-theme deep-blue panel, content-png captures
- Disambiguation upgrade: daily/weekly/annual SKILL.md cycle-ambiguity routing three-way → four-way (daily / weekly / monthly / annual)
- deck-stage linkage: report four-piece mapping gains the monthly segment (overview→overview, achievements→timeline W1-W4, problems/plan→bullets, calendar heatmap→chart-heatmap); usage-guide examples gain monthly
- CLI & docs: cli.js CATEGORIES report showcase includes monthly-report; README category row / skill table / install command synced
- Real-device: monthly reference.html headless rendering of the four section cards + calendar heatmap + skin dock all pass; content-capture height formula calibrated on real captures (~2020px at 760px width baseline + linear item scaling), fixing the old formula's underestimation truncation

**Minutes-series grouping + article save governance + ID uniqueness hardening + four exam fixes + bilingual docs**

- Minutes-series grouping: meeting-minutes gains SERIES_GROUP three-state (auto extracts series names into meetings/{series}/, series always uses series dirs, off flat months); series-name extraction rules + illegal-character dir-name cleaning + rename mechanism ("call this series XX" applies now / "always call this series XX" persists) + one-shot organizing command (scan all old minutes → move-plan confirmation → three-part report, empty month dirs kept); CONFIG_VERSION 1→2
- article-to-html save governance: captures isolated per article as 文章截图/<title-slug>/C00-cover.png (the redundant "chapter captures" layer removed, same-name articles across different docs no longer overwrite each other); DIR configurable (DIR: auto + DIR_MAC default ~/articles + DIR_WIN, nonexistent dir falls back to the user home); same-name different-article slugs append -2/-3; CONFIG_VERSION 1→2
- ID uniqueness, two hardenings: ① format locked — crypto.randomUUID() standard UUID v4 (8-4-4-4-12 lowercase hex), handwritten variants / reusing placeholders or old values forbidden; ② pre-write collision check — before writing a file, scan the save directory for this skill's html files and read their id metas, re-roll on collision. Three lines of defense: generation rules in 8 SKILL.mds + the "format self-heal block" in 9 reference.html files (invalid/missing meta heals to a valid v4 via a path key, stable reuse across opens on the same path, console.warn alert) + meta-forge forge-rules mechanism sentence & validation ring; Playwright 9/9 real-device pass
- Four exam fixes: ① quarterly-report user-config CONFIG_VERSION 1→3 (content was already v3-shaped, the version number was never bumped); ② prompt-pouch gains the sf-template@2 version stamp + the SKILL.md "output upgrade (reforge)" section (deep-upgrade rebuilds must keep the original page pouch-id — IndexedDB user data is namespaced by pouch-id, a new ID = data loss; prompts.json data files never touched); ③ package.json files gains monthly-report/meeting-minutes/quarterly-report (the npm package was missing these three skills); ④ meeting-minutes gains the 2s entry-animation fallback setTimeout (environments where IntersectionObserver never fires — headless capture / print preview — suffered permanently hidden cards; aligned with the rest of the report family) + version stamp @2→@3
- Bilingual docs rework: README rebuilt as a full bilingual mirror + new "output gallery" (6 real screenshots of skill outputs, richly illustrated); split out docs/install.md (both install methods / command reference / upgrade & config-protection mechanics in depth) + docs/architecture.md (directory layout / skill anatomy / four mechanisms / splitting conventions), all Chinese-English mirrored

## 1.0.4 (2026-11-11)

**Charts echarts-ized + data sources generalized + upgrade mechanism strengthened**

- Charts echarts-ized: the weekly/annual four chart types (monthly commit bars / daily commit bars / ring chart / heatmap) switched to CDN echarts rendering (jsdelivr 5.5.1) — five-theme linked skinning, animations stopped in shot capture mode, offline auto-degradation notice (.ech-off hint); fixed the weekly overview DOM nesting (ov-bento nine-child structure restored) and ring center text overflow
- Data sources generalized: the three reports gain a DATA_SOURCES source list (git repo aggregation / file directory / remote source, three type examples, mac/win dual fields); default templates no longer show real machine paths (~/reports, %USERPROFILE%\reports generic path templates); CONFIG_VERSION 2→3; deck-stage/prompt-pouch template values generalized too; zero real addresses left anywhere in the repo
- Upgrade mechanism strengthened: ① new .installed-manifest install list — upgrades only clean files the manifest shows the official version deleted, plus now-empty directories; user-created files are never touched (older installs without a manifest skip cleanup and get it written after upgrade); ② article-to-html embeds the .preserve list (design-system.md never overwritten, official updates saved as .upstream companions); ③ meta-forge mechanism 5 — conditional .preserve list embedding spec + validation-list item 4b
- Verified: upgrade-mechanism three-scenario real-device test, 12 assertions all pass (old-version-no-manifest upgrade / official-file-deletion precise cleanup / user-created & customized file protection)

## 1.0.3 (2026-11-11)

**Narrow-screen responsive adaptation + default chart animations**

- Narrow-screen: the three reports converge at <680px breakpoints (wrap full-width flow, tightened margins, unified 26px h1, clamp 640px floor — no more horizontal overflow); annual monthly-commit chart 12 columns flex-shrink + tip layer first/last column anchoring; weekly daily-commit chart tip long-text wrap width limit; cover page <1280px viewport proportional zoom preview (calc division length÷length type-correct; captures use headless 1280×720, unaffected)
- Default chart animations: annual monthly-commit bars gain cbGrow growth animation (aligned with weekly); weekly ring chart gains ringSweep sweep stroke (--ring-offset data-driven, animation stops exactly at the target); weekly heatmap gains hmOn staggered lighting (morning/afternoon/evening three batches)
- Verified: nine viewports (1920→390) zero overflow; cover right edge pixel-precise per viewport; animation timing sampled + mid-state captures accepted; zero pageerrors

## 1.0.2 (2026-11-11)

**Three reports scroll-entry: off-screen cards float in as they scroll into view**

- Scroll-entry: cards initially outside the viewport float up and fade in as they scroll into view (first-screen cards keep the staggered load animation; IntersectionObserver + html.js gating, always fully visible in no-JS / print / capture modes)
- translate as an independent property, not touching transform — zero conflict with hover 3D tilt; transition-delay cleared after entry so hover stays snappy; stagger 70ms capped at 280ms; 2s fallback force-show

## 1.0.1 (2026-11-11)

**Post-release triple fix: three reports mono ambience reskin + prompt-pouch four-layer tech ambience + daily/weekly noise fade-out**

- Daily/weekly/annual mono ambience reskin: stripes retained in the black theme, colors de-saturated — star dots become neutral gray-white, grid/scan-line/light-band follow --scan-dim using IDEA text-color low-opacity gray-white, body solid #1e1f22 no longer polluted by the blue ambience (previously bluish (38,45,60); after reskin the pure background recovers pixel-perfect (30,31,34), stripe rows gray-white neutral); tech/biz/light/warm ambience unchanged
- Daily/weekly mono noise layer fade-out: body::before grayscale grain hidden in mono (annual/pouch never had noise), pure background pixel-identical with annual; colored themes keep the noise
- Prompt-pouch gains four-layer tech ambience: grid/stars/scan-line/light-band from the same source as the three reports (opacity one half-step lighter so reading stays comfortable), cards gain 8px fine horizontal stripes, mono reskinned gray-white

## 1.0.0 (2026-11-11)

**1.0.0 official release**: through a dozen versions from 0.1.x to 0.5.x, nine skills + the upgrade-protection CLI + the five-theme system are all stable — officially promoted. This release closes three big changes: whole-forge exam with three fixes, CLI init/update mechanism review & repair, prompt-pouch continued forging (two-stage confirmation / full tag interactions / emoji panel / dialog enlargement / background renaming).

**Whole-forge exam, three fixes: intent routing + usage guidance + three prompt-pouch features**

- Intent routing ①: magic-deck (HTML web slides) and deck-stage (.pptx editable files) gain an "intent boundary" section — when "make a PPT" doesn't specify the form, AskUserQuestion two-way choice, no more two-skill collision; also fixed the magic-deck description's stale "sixteen themes" → "seventeen"
- Intent routing ②: daily/weekly/annual gain "0.5 cycle-ambiguity routing" — "write a summary / work summary" without a stated cycle triggers an AskUserQuestion three-way choice, never silently defaults
- Intent routing ③: spec-doc2spec / spec-spec2doc descriptions gain usage-query trigger words (asking "how to use / usage" routes to the usage-guide answer instead of missing the trigger)
- Usage guidance: article-to-html's usage instructions extracted from SKILL.md into a standalone resources/usage-guide.md ("Article Mounting Master Usage Guide"), aligned with the other 8 forge skills
- Three prompt-pouch features: ① import/export — top-bar "⤓ export" downloads a full JSON backup (timestamped), "⤒ import" picks a file for whole-library overwrite (auto-backup before import for rollback, import disabled in unauthorized directories); ② tag click filtering — clicking a card tag filters by that tag (top-bar pill shows the current tag, click ✕ or re-click the same tag to cancel, switching groups auto-clears, stacks with search); ③ group sidebar drag sorting — dragging group bars reorders the groups list (authorized directories write through immediately; unauthorized ones produce a "reorder groups to…" instruction for the AI to save)

**CLI init/update mechanism review & repair**

- Copy excludes impurities: copyDir skips .DS_Store/.git and other metadata files, no longer copied into user directories with skills
- Upgrade structure sync: new pruneDir — cleans files the official version deleted (and empty directories) before upgrade (historically grow-only stale files no longer linger); user-config.md, .preserve list files, .upstream companions, .bak- backups, node_modules dependencies are all left untouched
- Three-way [3] differentiation: [3] decide later no longer generates a .upstream companion (truly distinct from [2] keep mine); when the config content matches the official version, old .upstream companions are auto-cleaned
- deck-stage gains the "config version mechanism (upgrade protection)" section (current required version 2), aligned with the rest of the forge; the whole-repo "four themes" wording unified to five themes (including light IDEA white)
- prompt-pouch mechanism section gains an explicit "current required version is 4" declaration
- README upgrade-protection notes synced (three-way [3] semantics + new "structure sync" item)

**Prompt-pouch continued forging: batch-organize two-stage confirmation + full tag interactions + emoji quick panel**

- Batch-organize upgraded to two-stage confirmation: stage one settles entries (default AI smart tagging — each entry auto-fitted with 1-3 semantic tags, user-editable & deletable + interpolation generalization suggestions) → stage two settles groups (grouping rationale + recommended new group names); few entries (≤3) merge both stages
- Full tag interactions: card tag hover shows "✕" to delete a single tag, tags under 3 hover shows "+" to quickly add (authorized directories write through immediately, unauthorized produce instructions for the AI); closes the loop with the existing click-to-filter and edit-form tag editing
- Group dialog emoji quick panel: 95 common emoji preset grid under the icon input (9 columns scrollable, click to fill, current selection highlighted), the input keeps manual typing / pasting any character
- Group dialog enlargement: width 460→640px, emoji panel font 17→28px, larger grid spacing, taller view (96→200px multi-row), more comfortable
- mono/light body background renaming: body's three-layer composite background (top glow + grid lines + 160° gradient) becomes theme solid colors — mono solid #1e1f22, light solid #ffffff, removing the "gray-top black-bottom" gradient seam, consistent with the IDE editor area (tech/mint keep their ambience backgrounds)

## 0.5.5 (2026-11-11)

**Whole-forge theme reskin: IDEA dark + new IDEA light**

- mono "black" theme upgraded to IDEA dark (JetBrains New UI Dark official palette): editor/body #1e1f22 + panel/dialog #2b2d30 + border #3c3f41 + text #dfe1e5 + IDEA blue #3574f0, fixing the previous old Darcula palette (#2b2b2b family) mismatch with the IDE look
- New light "white" theme (IntelliJ Light official palette): white editor #ffffff + light-gray panels #f2f2f2 + border #d1d1d1 + IDEA blue #2675bf
- Coverage: prompt-pouch (4→5 themes), daily/weekly/annual (4→5), magic-deck (16→17), deck-stage (4→5); skin dock / theme arrays / doc lists all synced
- article-to-html excluded: its A-set four themes are an "accent color" system, not light/dark semantics; D terminal-geek (black) and C minimal-white (white) are already covered by style variants

## 0.5.4 (2026-11-11)

**Prompt-pouch interaction polish (SKILL.md)**

- Intent recognition & confirmation: explicit pouch-entry trigger phrases (put this passage / this conversation / this file into the pouch, etc.); vague intent ("save this") confirms first; ordinary chat never triggers file operations
- Existing page three-branch: when creating and the directory already has a page → open existing (recommended) / overwrite rebuild (old page backed up .bak, data dir untouched) / cancel
- Save confirmation: show the content to be written and wait for user confirmation before writing back ("save directly" skips); group smart matching (semantically matches existing groups and explains why)
- Interpolation generalization suggestions: on add/organize, detect generalizable concrete words, suggest turning them into {variables} (with rewrite examples and reuse effects), only change with user confirmation

## 0.5.3 (2026-11-11)

**Prompt-pouch data directory rename: cache/ → data/**

- DATA_DIR default `cache` → `data` (semantic rename: the directory holds full data, not cache; "cache" semantics reserved for future true process caches); CONFIG_VERSION v3 → v4
- Page read-side three-tier fallback: `data/prompts.json` → old default `cache/prompts.json` → root-level old flat files; write side always writes `data/`; page copy all synced
- Upgrade migration: when the AI finds a v3 old-default cache/ dir → back up, rename-migrate to data/ and inform the user (explicitly customized directory names are respected and left alone)

## 0.5.2 (2026-11-11)

**Prompt-pouch mono theme reskin to JetBrains Darcula**

- From "Linear-style pure black" to the Darcula official palette: background `#2b2b2b` / panel `#3c3f41` / card gradient `#313335` / body blue-gray `#a9b7c6` / border `#4e5254` — dark-gray base + blue-gray text + gray-scale panels, consistent with the JetBrains IDE look, easy on the eyes for long sessions
- Components fully blue-gray adapted: wand/icon filters, tags, stars, popovers, input area, card inner borders and hover borders, skin-dock color dots
- Theme names synced: "minimal black-white" → "Darcula dark gray-blue" (SKILL.md / user-config.md / usage-guide.md / skin-dock titles)

## 0.5.1 (2026-11-11)

**Self-check loop completed** (hard gates before delivery, all four skills covered)

- magic-deck: SKILL.md gains "2.5 pre-delivery self-check" (Playwright zero errors + flip through every page + first/middle/last three-page capture self-inspection); new resources/content-guide.md content adaptation manual (content temperament → layout / domain → template packs / page pacing / chart selection)
- Prompt-pouch: SKILL.md gains "2.5 pre-delivery self-check" (json machine validation + zero page errors + card count equals data count)
- deck-stage: step 5 validation strengthened into the "pre-delivery self-check" hard gate (slide XML count matches pages, no empty pages)
- template: new-skill template gains a "3.5 pre-delivery self-check" placeholder (pick check methods by skill type)

## 0.5.0 (2026-11-11)

**New**

- **deck-stage joins the forge**: reports / materials → professional .pptx stage decks — three-question interaction (materials → page skeleton table → build method), regular pages natively editable (data cards / timelines / bar charts / pie charts / line charts), cover & closing pages captured losslessly from HTML, speaker notes per page; visuals share the same source as the reports (tech/biz/mono/warm four themes)
- magic-deck "💼 domain" tab gains 21 template packs (six categories, one-click full deck generation, two-stage confirmation with undo)
- magic-deck gains resources/usage-guide.md (usage-answer source), hooked at SKILL.md step 4

**Improvements**

- Prompt-pouch time fields precise to the second (cards / detail timeline / AI copy)
- Prompt-pouch default save structure: data & backups subdirectorized (`cache/prompts.json` + `backup/` rolling backups), `DATA_DIR` / `BACKUP_DIR` configurable, old flat structure still readable
- Prompt-pouch sidebar partial scrolling (favorites + groups scroll when groups are many; "all" / new group / usage stay fixed) + wider dialog + backup-area buttons no wrap
- magic-deck template panel dialog widened; "profession" wording unified to "domain" (more general, fits six categories)
- CLI: init/update run dependency detection for skills with a package.json (prompts npm install when node_modules missing)
- README rewritten: full command reference (complete flag tables), deck-stage registered, directory layout fully updated, stale copy fixed

**Fixes**

- **npm package content omission**: 0.4.0's `files` list missed prompt-pouch (the package had no pouch), fixed and deck-stage added

## 0.4.0 (2026-11-10)

- magic-deck template runtime switching: toolbar "🎨 templates" panel five layouts click-to-apply (all pages / this page only / checked pages), titles auto-mapped, switching back to classic business restores without losing content
- Prompt-pouch time fields: createdAt / updatedAt saved and displayed
- Report skills' outward wording de-git-ified: multi-source data reworded as a paragraph / file descriptions / images / verbal additions, fitting all industries
- Prompt-pouch default save directory migrated to MyWork/prompt-pouch (html/json/backups collected in one directory)

## 0.3.0 (2026-11-09)

- magic-deck magic slide deck joins the forge (16:9 stage + playback engine + templates & themes + page-select captures + fullscreen presentation)
- meta-forge meta-smithy joins the forge (the skill that forges skills, four mechanisms self-referential)
- Three-piece mechanism backfill: CONFIG_VERSION key, reference dual-track, self-check discipline
- spec-doc2spec / spec-spec2doc fully detached from Speccore, reborn as standalone Pandoc-centric skills (detection & install guidance + AI proofreading loop), config extracted to user-config
- Three-piece professional reporting conventions (conclusion-first, risk four-ring, value translation) + HTML effect layer upgrade

## 0.2.0 (2026-11-08)

- New annual-report skill (five sections, industry-agnostic skeleton)
- Upgrade protection: user-config.md config extraction + copyDir preserve list + .preserve list
- Daily & weekly whole-page content-area captures + meteor progress-bar particle polish
- spec-doc2spec / spec-spec2doc advanced upgrade with resources volumes

## 0.1.0 (2026-11-06)

- First npm release: `skill-forge-hub` (command name `skill-forge`), zero-dependency Node>=14
- CLI: ls list / init interactive multi-select install (auto-detects common AI assistant skill directories, supports --target/--skills)
- Skills included: daily-report, weekly-report, article-to-html, spec-doc2spec, spec-spec2doc

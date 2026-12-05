# Spec: Monitor board — full parity with Strata's live facts

## Problem Statement

The operator opens the gateway console and its **monitor board** (引擎实况) to watch a
resident backend. Strata's own webui monitor shows a set of facts the console never drew:
which model is actually running and with what window and engine version, the run's average
and worst/best speeds, power and temperature averaged over busy time, the context window
split into what is prefix-reused / being read / written / free, per-card readings and the
weakest PCIe link when an engine spans several cards, the toggle to see every request the
engine still remembers, and the conversation-cache summary in its current wording. A second
backend's page is one click away, but ADR-0001 makes the console the only surface for a
multi-backend box — so the operator either leaves the console or watches less than the engine
already reports.

## Solution

Rebuild the monitor board's layout to match Strata's monitor tab field-for-field, fed entirely
by the running engine's own answers: the same card row starting with a **Model card**, the
context card drawn with **Context segments**, the request table with the engine-sized **Run
window** toggle, and the **conversation cache** card restated to the engine's current wording.
Figures the engine computes in its own page are **derived** here under the same formula
(ADR-0002) — never synthesized. Gateway-only cards (engine queue, MCP servers, the health
badge) stay; nothing about card yield or the generation gate changes.

## User Stories

1. As an operator, I want the monitor board to say which model is resident, in words taken from the running engine, so that I never guess which backend the numbers below belong to.
2. As an operator, I want the model's context window and the engine's version shown as the engine reports them, so that I can tell a long-context run from a short one and know what I am running.
3. As an operator, I want the run's average decode and prefill speeds in the same card, so that I can judge the whole session instead of the last request.
4. As an operator, I want average in/out tokens per request and the prefix-reuse share of prompt tokens, so that I can see whether follow-ups are cheap.
5. As an operator, I want the moment the totals window began and how many requests it covers, so that I know what span every average speaks for.
6. As an operator, I want the slowest and fastest decode and prefill speeds of the recent requests, so that I can spot the outlier instead of trusting a mean.
7. As an operator, I want power and temperature averaged over busy time only, so that idle minutes do not wash out what the card did under load.
8. As an operator, I want a sparkline next to every hardware figure, as today, so that trends stay readable while the headline number changes.
9. As an operator, I want the GPU load card to name the card the engine reports, so that I know which physical card this box is talking about.
10. As an operator, I want the VRAM card to say how many experts are cached, so that the memory figure means something model-wise.
11. As an operator, I want GPU temperature also drawn as a bar in the context card, as Strata's page does, so that a hot card is visible where I am already looking at the window.
12. As an operator, I want the power card to show the engine's reported power cap and the busy-run average, so that I can see how close to the cap the run is.
13. As an operator, I want the PCIe card to state the trained link and generation, plus a narrower-than-capable note when the engine reports one, so that a degraded link is not mistaken for a chosen one.
14. As an operator, I want the CPU card to state cores and threads as the engine reports them, so that a load percentage has a denominator.
15. As an operator, I want the disk card to show the read rate with the write rate under it, so that streaming-from-SSD is visible without a second glance.
16. As an operator, I want the context window drawn as four segments — prefix reuse, reading, answer, free — so that I can see what filled the window, not only how full it is.
17. As an operator, I want the segment the engine is working in right now emphasised, so that "reading" versus "writing" is readable at a glance.
18. As an operator, I want the idle face of the context card to attribute the occupied tokens to the previous request rather than to a cache that a restart already dropped, so that I do not chase a phantom cache.
19. As an operator, I want the bars for experts in VRAM, system RAM and GPU temperature under the context card, as Strata's page has them, so that the board reads in one column.
20. As an operator, I want the request table to offer "show all" with the number of records the engine actually keeps, so that I can audit the whole retained window instead of the last page of rows.
21. As an operator, I want the table's expert-hit-rate column to appear only when the engine reports hit rates for the rows in view, so that a fully-resident model does not show a meaningless column.
22. As an operator, I want the totals line under the table to keep counting from the engine's own totals window across a widened pull, so that widening the table does not change what the totals mean.
23. As an operator, I want readings the engine does not report drawn as a dash with the engine's own reason, so that an absent sensor is never mistaken for zero.
24. As an operator with an engine split over several cards, I want per-card sub-readings and the weakest PCIe link named as the headline, so that the board describes the whole machine.
25. As an operator on a single-card box, I want the single-card face unchanged, so that parity work never adds noise I did not ask for.
26. As an operator, I want the engine-queue card, the MCP card and the health badge kept, so that the gateway-only view of queue truth and yield state survives the re-layout.
27. As an operator, I want the conversation-cache card restated in the engine's current wording, so that parking and restoring read the same way in both places.
28. As an operator, I want every new figure bilingual (中文/English) with the rest of the console, so that switching language leaves nothing half-translated.
29. As an operator, I want the widened request pull to stop asking when it fails and resume on an event, so that a dead backend does not produce a request storm.
30. As an operator, I want no load/unload control added inside the monitor board, so that lifecycle stays in the deck where the yield and queue gates are enforced.
31. As a maintainer, I want the shapes these figures read from pinned in the simulation kit, so that a future Strata drift turns a test red instead of a blank card.
32. As a maintainer, I want the drift tripwires re-pinned in the same commit that grows the face, so that the repo never claims a walk-through it has not done.
33. As a maintainer, I want the shipped surfaces free of machine-specific literals, so that the sanitised scan stays green as the board grows.
34. As a reviewer, I want the derived figures labelled as derived, so that I can audit ADR-0002 without reading the code.
35. As a reviewer, I want the fetch discipline stated as one declared exception, so that "no new timers" survives this feature.

## Implementation Decisions

**Modules touched.** Console only (page structure, panel logic, bilingual table) plus the
simulation kit and the compat tripwires. The gateway's forwarding layer grows **zero new
routes**: the widened request window rides the existing catch-all verbatim forward with the
model selector, the precedent already set for the queue panel and the expert-heat probe
(recorded as a deliberate deviation in issue #22). Consequence: this feature needs no gateway
restart; the commit that re-pins the compat trio does not change gateway behaviour.

**Data source of every displayed fact.** The monitor board's numbers come from what the running
engine answers (its metrics payload, health, run-config) for the selected backend. No model
name, context size, engine version, card name or capacity is written into console, gateway,
launcher or config-example files — including examples inside comments and tooltips. A field the
engine does not report is drawn as a dash with the engine's own stated reason, never a fallback
value.

**Layout.** The board becomes: health badge → **model card** row (model, speed, GPU load, VRAM,
temperature; then power, PCIe, CPU, disk) → **context card** (segments, legend, experts-in-VRAM
/ system-RAM / temperature bars) beside the **request table** → **conversation cache** → engine
queue → MCP. The gateway's own four-band grouping is retired as a grouping (its per-card accent
colours survive as card accents); the board keeps the console's existing theme tokens, spacing
rhythm and density so it still reads as one page.

**Derivation, permitted (ADR-0002).** Four derived views, each recomputable from the poll it
reads: run averages (decode, prefill, per-request, reuse share) from the engine's totals fields;
speed min/max over the retained request rows; busy-run power/temperature means from the samples
taken while the engine state is not idle or unloaded, weighted by the seconds since the previous
sample and capped by a declared gap; the context segment split from the reported prompt, reused,
read and generated fields. Formulas match Strata's page; a derived figure is always labelled
with what it is. Nothing is extrapolated when a sample is missing.

**Run window.** The engine retains its own request history and states how many it keeps. The
table defaults to the newest dozen rows; "show all" flips the poll to the widened window, is
hidden when the engine keeps no more than the default, and its label always carries the engine's
number. The widened pull is one on-demand request per totals window, uses the same fail-and-stop
discipline as the queue panel's extra fetch, and is the single declared exception to the
console's fetch-count pins. The derived speed window is held in memory only: a page reload, a
totals-window change or a model switch restarts it from one full pull.

**Multi-card face.** Rendering follows what the engine reports: a single-card answer draws the
top-level fields as today; when the engine's per-card list or its bottleneck field is present,
card sub-readings appear and the weakest link becomes the headline. Card aggregates follow the
engine's own rule (totals for memory and power, mean for load, hottest for temperature) — the
console does not re-aggregate.

**Bilingual copy.** Every new string is a table entry or a paired literal, following the existing
lint; the term for the context card's first segment is **prefix reuse**, per the glossary, and
"cache" is not used for it in either language.

**Compat tripwires.** The Strata tag stamp, the tested-up-to stamp and the simulation kit stamps
move in the same commit as the new face; the kit grows the shapes this board reads (the per-card
list, the bottleneck link, the engine generation marker, the widened window, the parallel slot
extras) so both the old-engine face (dashes) and the new face (values) are pinned.

## Testing Decisions

Tests assert external behaviour at two existing seams, no new seam, one place per concern:

1. **Console seam (the highest one for the board itself).** The pure panel functions are extracted
   and run under a node shim over engine-shaped payloads, exactly as the queue and
   conversation-cache panels are pinned today: given a payload, the markup must contain the
   expected figure, the dash, or the engine's stated reason; and every bilingual screen pair must
   ride the paired-literal helper. Precedent: the queue-panel and cache-panel series in the
   console suite, and the deck-geometry browser checks for layout.
2. **Gateway contract seam.** The big gateway suite keeps asserting the proxied shapes verbatim and
   now also that the widened request window reaches the backend through the catch-all with the
   model selector, and that a backend which does not answer it degrades the table instead of the
   board.
3. **Drift seam.** The compat canary compares the pinned baseline against the pinned Strata tag;
   re-pinning is part of the same commit, and the canary stays red until the kit matches.
4. **Hygiene.** The sanitised scan runs after any copy change; the shipped-surface token scan must
   stay clean, and simulation fixtures keep neutral names and sizes even though the kit sits
   outside the scan scope.

A test is good when it drives a panel with a payload the engine could really answer and checks
what the operator sees; tests do not assert on internal helper names, DOM churn, or the number of
fetches beyond the declared discipline pins.

## Out of Scope

- Strata's request-capture page (kept request bodies, reasoning and responses, per-request
  queue/load/first-token timings, its own load/unload buttons) and the engine's request-monitor
  run-config switch.
- The webui's Experts grid view (the console already has its own expert-heat section) and its
  About / disk-usage pages.
- Any change to card yield, the generation gate, backend lifecycle, or gateway routing.
- Persistence across reloads of the derived speed and busy-average windows.
- Any literal identifying this box's hardware or models in shipped files.

## Further Notes

- The layout restructure follows the dashboard guidance from the UI skill set (one anchor card,
  dense rows, shared spacing rhythm) but stays inside the console's existing theme tokens; a
  rendered sample is reviewed before the copy is finalised.
- Open point for the owner: the drift stamps currently name one Strata tag and one engine build,
  while the running box may already answer a newer engine build than the stamp. The stamps are
  tests-only tripwires — nothing on the board reads them — but they should be re-pinned against
  the box's own reported version, not against a guess.
- Contradiction handled, not silent: ADR-0001's "never synthesizes engine data" line is narrowed
  by ADR-0002 (derivation of engine-reported fields is allowed, synthesis is not), and ADR-0001's
  proxy wording was corrected to name the catch-all forward it already relied on.

# Derivation, not synthesis

ADR-0001 said the gateway "never synthesizes engine data", and Strata's own
Monitor page computes several figures in the browser (run averages, min/max
speed, busy-window power and temperature means, the context-window segment
split). We decided the console may show **derived** figures — arithmetic over
fields the running engine reported, using the same formula Strata's own page
applies, with a missing field still drawn as a dash — and still forbids
**synthesis**: any number the engine never reported (fallback zeros,
extrapolated samples, estimated readings). A derived figure is labelled as what
it is (a run average, a busy-window mean, a segment split) so a reader cannot
mistake it for an engine reading.

Considered options: show only literal engine fields (rejected — the console then
permanently trails Strata's page, and "与原版同字段" becomes untrue); copy
Strata's computations wholesale with a parallel data model (rejected — the
derivation must stay recomputable from one poll, or the console invents state).

Hard rule that comes with it: every displayed fact is **read at runtime from the
running engine** (its metrics, health, run-config answers). No model name,
context size, engine version, card name or capacity lives in the console, the
gateway, the launchers or the config examples. The compat trio (baseline stamp,
TESTED_UP_TO, sim-kit stamp) is a drift tripwire for tests only — it must never
paint a number the engine was asked to report.

Consequence: the fetch-discipline pins in the console suite gain one declared
exception (the engine's own widened request window, pulled on demand and
fail-and-stop), because Speed range and Show all need it. Every other card still
rides the existing poll.

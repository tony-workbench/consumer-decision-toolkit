# Decisions

Choices made while building from the plan, with the reason for each. Dated 2026-12-13.

## One repository, five tools

The plan asks for one modular service with five separately deliverable products (p.1, p.9). This repository keeps them in one package, `decisionkit`, with one subpackage per tool and a shared `core/`. Each tool still has its own command line (`python3 -m decisionkit.<tool>`), page, API paths, Skill, evaluation, evidence and delivery pack, and runs with the other four deleted. Splitting into five repositories later is mechanical: copy `core/` plus one tool folder.

## Local stand-ins for everything that needs a key, an account or the network

| Plan asks for | Here | Why |
|---|---|---|
| A language model | `decisionkit/core/simmodel.py`, seeded, with injectable errors | No API key; the program checks every model proposal anyway |
| OCR for photos | `decisionkit/core/simocr.py` (text carried inside the PNG) | No OCR service |
| PostgreSQL, object storage, a queue | SQLite, a blob folder, an outbox table | Nothing to install |
| Official recall feeds (CPSC, NHTSA, FDA, USDA) | Recorded fixtures; live adapters off unless `DK_LIVE_RECALLS=1` and a recorded review | The official sites could not be reached from the build machine |
| Real store policy pages | Generated fictional stores | Same; real-store coverage is reported as 0 |
| Payments | A sandbox ledger | Real money needs its own review |
| Email, push, webhooks | A local outbox and local receivers | No accounts |

Every stand-in is labelled "simulated" in the evidence it produces, and `python3 -m decisionkit validate` fails an evidence file that does not say whether the model was simulated.

## Numbers

The plan says its scenarios, prices, sample counts and thresholds are examples or targets. Every number this repository shows comes from a stored run that the validator checks, and published evidence is byte-reproducible (no timings, generated ids or timestamps). A target that is not met is reported with its misses, never gated away silently.

## Fine Print evaluation sets

The synthetic planted set was used while writing the rules, so a separate held-out set was written afterwards and 20 real public agreements (Common Paper, CC BY 4.0, unmodified, with attribution and hashes) were labelled by one annotator. Both are reported, not gated: their results are well below the synthetic set's, and that gap is the honest state of the rules.

## Owner rules over the generic checklist

Where the repository owner's own rules differ from the generic GitHub checklist (`docs/plugin-check.md`), the owner's rules win:

- one commit on `main`, kept at one commit by amending and force-pushing after each round;
- a one-sentence commit message, files staged by explicit path;
- English only in code, pages and docs; no event names;
- MIT license (same as the owner's other public projects).

## Fictional data

All stores, sellers and products are fictional and use `.example` domains, so no real business is described or rated. The only real documents are the 20 public agreements above.

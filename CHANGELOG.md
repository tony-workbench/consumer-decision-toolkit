# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Browser page check: `run_on_mac.sh` and `scripts/screens.py` open all 17 pages at 1440 x 900, read each page's own self-check (`?measure=1`) and screenshot, and fail on script errors, failed requests, error boxes, leftover loading text, broken text or blank pictures.
- Sample links (`?sample=`) on Haggle, Fine Print and Recall Check so a sample result opens directly.
- Cloud dry run of the Mac script (`tests/mac_dry_run.py`) with a jsdom stand-in browser, macOS differences and injected faults.

### Changed

- The repository is public, after `run_on_mac.sh` passed in real Chrome with all 17 pages and no display fault in its pictures.

### Fixed

- Requests to the local server bypass any proxy setting, so a proxy on the machine cannot break the SDK, tests or page check.
- `eval/*/check.sh` use the Python chosen by `PYTHON`, like `verify.sh`.
- Recall Check box labels were 11 px; they are now 12 px, and `tests/test_site_style.py` fails any font size under 12 px written in the site.
- Fine Print status badges no longer wrap onto two lines.
- The page self-check no longer counts text hidden for screen readers as cut-off or too wide (`tests/measure_checker.js` covers it).
- The page check also saves a picture of each sample result (`<page>-result.png`), so results below the first screen can be seen.
- Haggle no longer shows the word "null" where a result has no reasons to list; the same mistake is fixed on the status page, Haggle's order panel, Fine Print's date question, Policy Book's subscription result and Recall Check's batch result, and `tests/test_site_nulls.py` scans every page script for it.
- Haggle's three-quote comparison shows one card per seller, and the quote fields use the full width, so names and IDs are not cut off.
- Recall Check photo labels sit in a list beside the photo, level with their box, instead of over the box above.
- Dates and codes (such as 2026-12-01) no longer break across lines.
- The page self-check also fails a page on a stray "null", text or labels drawn over other text or boxes, values cut off in their inputs, text squeezed to a word or two per line, dates split across lines and tables sticking out of their panel; result pictures start where no line of text is cut (`tests/measure_checker.js`, `tests/test_screens_layout.py`).
- The page self-check's layout rules look only at what is drawn: the inside of a closed section, transparent text, a link parked off the page and anything behind an open dialog no longer count as overlapping (Chrome gives closed sections a place but does not draw them).
- Recall Check sample pages no longer scroll by themselves when opened from a link (it scrolls to a new part only after a click or key press), pages no longer bounce at their top edge, and the page check fails a page that scrolls by itself while loading.
- The stand-in browser of the cloud dry run lays pages out in a simple way, so the layout rules run on all 17 real pages before a Mac run.

## [0.1.0] - 2026-12-13

### Added

- Haggle: quote review against a purchase order, all-in price in minor units, budget block, counter-offer text, quote comparison, sandbox approval and submission, regression set and 150-session simulated evaluation.
- Fine Print: page-by-page contract cards with exact quotes, conditions and exceptions, pre-signing questions, version compare, notice proofs, purge with tombstones, synthetic, held-out and real-document evaluations.
- Store Policy Book: versioned return, price-match and warranty records with scope, effective dates, original text, review queue, simulated webhooks and schema.org export.
- Return By: per-item last return dates from order emails, receipts and screenshots, reminders, return proof, refund follow-up, re-check when a policy source comes back.
- Recall Check: matching of labels against recorded official recall notices, missing-field requests, batch checks, household sharing, five-stage traces.
- Shared core: purchase records and confirmed field hand-offs, router, accounts and households, outbox, ledger and metrics, switches, backup and restore with tombstones, validator for every published number.
- Web app, command lines, HTTP API, Python SDK and an agent Skill for every tool.
- Delivery pack per tool, plan checklist and item-by-item verification.

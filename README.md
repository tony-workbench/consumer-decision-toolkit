# Consumer Decision Toolkit

**Five small tools that check a purchase before and after you buy, and show the exact words behind every answer.**

| Tool | You give it | It gives back |
|---|---|---|
| **Haggle** | what you need, your budget, a seller's quote | the all-in price, blocked if over budget, with each number tied to the quote's text |
| **Fine Print** | a contract or terms (PDF, photo or text) | page-by-page cards for renewals, fees, notice periods and exceptions, each with its quote, and questions to ask before signing |
| **Store Policy Book** | a store name or policy link | a versioned return, price-match and warranty record for a date, region and channel, with the original text |
| **Return By** | an order email, receipt or screenshot | the last return date for each item, a reminder, return proof and refund follow-up |
| **Recall Check** | a product label, nameplate or packaging | whether an official recall notice matches, on which fields, what is missing, and where to confirm |

Each tool is also its own repository that runs on its own: [Haggle](https://github.com/tony-workbench/haggle), [Fine Print](https://github.com/tony-workbench/fine-print), [Store Policy Book](https://github.com/tony-workbench/store-policy-book), [Return By](https://github.com/tony-workbench/return-by) and [Recall Check](https://github.com/tony-workbench/recall-check). Here they run side by side and share one purchase record: a quote checked in Haggle can be carried, field by field and only after you confirm, into Fine Print, Return By and Recall Check.

Everything in this repository runs offline with the Python standard library. The model is a seeded local stand-in, the stores, sellers and products are fictional (`.example` domains), and every number below comes from a stored run that `python3 -m decisionkit validate` checks.

---

## Quick start

Requirements: Python 3.9 or newer and a web browser. No account, no API key, no network, nothing to install.

```bash
python3 -m decisionkit demo      # one used-appliance purchase carried through all five tools
python3 -m decisionkit serve     # web app at http://127.0.0.1:8765/ ("What do you have?")
python3 -m decisionkit products  # each tool's own command line and page
```

Each tool also stands alone, for example:

```bash
python3 -m decisionkit.haggle demo
python3 -m decisionkit.fineprint demo
python3 -m decisionkit.policybook demo
python3 -m decisionkit.returnby demo
python3 -m decisionkit.recallcheck demo
```

Every tool has a command line, a web page, an HTTP API, a Python SDK call (`decisionkit.sdk.Client`) and an agent Skill (`skills/<tool>/SKILL.md`). Data is kept in `./.dk-data` unless `DK_HOME` points elsewhere.

## How it works

1. **The model proposes, the program decides.** The model may suggest a price line, a clause, a date or a match. Each suggestion must quote the source text exactly; the program re-reads that range, recomputes the number with fixed rules and drops anything it cannot find.
2. **Uncertain means "to confirm", never a guess.** A missing receipt date, two policy versions, an unreadable lot code or a time zone that cannot be told apart gives the earliest safe date or a question, not a confident answer.
3. **One purchase, one record.** Quotes, terms, orders, items and evidence are kept apart inside a purchase record. Moving fields between tools needs your yes, carries only the fields you saw, and unlinking leaves the originals alone.
4. **You stay in charge.** Results come first; sign-in is asked for only to save, sync or set reminders. Approvals and payments exist only in a sandbox ledger.
5. **Deletion holds.** Deleting a document removes the original and everything derived from it, and writes a tombstone so a restored backup does not bring it back.

More: `docs/architecture.md`, and each tool's own pack in `docs/<tool>/` (README, data dictionary, known failures, runbook, test report, versions).

## Measured results

All on synthetic data with the simulated model unless the row says otherwise. Each tool's evaluation is `sh eval/<tool>/check.sh`; two runs write byte-identical evidence.

| Check | Result | Evidence |
|---|---|---|
| Haggle: simulated seller sessions ending as the strategy expects | 150 of 150 with rule checks; prompt only 72 of 150 <!-- claim:haggle#10 value:150 --> <!-- claim:haggle#15 value:72 --> | `evidence/haggle/sessions-150.json`, `comparison.json` |
| Haggle: overspend with rule checks | 0 of 150 sessions; prompt only 24 of 150 <!-- claim:haggle#6 value:0 --> <!-- claim:haggle#12 value:24 --> | `evidence/haggle/` |
| Haggle: stress cases (double orders, expired quotes, timeouts) | 95 of 95 correct <!-- claim:haggle#16 value:95 --> | `evidence/haggle/stress.json` |
| Fine Print: planted clauses on synthetic contracts | 80 of 80 found, 0 of 40 clean documents with a false alarm <!-- claim:fineprint#0 value:80 --> <!-- claim:fineprint#3 value:0 --> | `evidence/fineprint/planted-clean-v1.json` |
| Fine Print: held-out synthetic set written after the rules | 17 of 51 found, 0 of 24 false alarms <!-- claim:fineprint#33 value:17 --> <!-- claim:fineprint#35 value:0 --> | `evidence/fineprint/heldout-v1.json` |
| Fine Print: 20 real public agreements (CC BY 4.0), one annotator | 43 of 49 labeled clause types found; notice periods read right 5 of 14 <!-- claim:fineprint#29 value:43 --> <!-- claim:fineprint#32 value:5 --> | `evidence/fineprint/real-v1.json` |
| Fine Print: invented quotes shown on real documents | 0 <!-- claim:fineprint#21 value:0 --> | `evidence/fineprint/real-v1.json` |
| Store Policy Book: wrong values published under injected model errors | 0 with rule checks; prompt only 115 <!-- claim:policybook#11 value:0 --> <!-- claim:policybook#10 value:115 --> | `evidence/policybook/two-way.json` |
| Store Policy Book: stratified spot check | 208 of 208 published field slots agree <!-- claim:policybook#1 value:208 --> | `evidence/policybook/spot-check.json` |
| Return By: whole orders right (every item's date and status) | 200 of 200 with rule checks; prompt only 176 of 200 <!-- claim:returnby#17 value:200 --> <!-- claim:returnby#50 value:176 --> | `evidence/returnby/eval-200.json` |
| Return By: dates confirmed later than the truth | 0 with rule checks; prompt only 14 <!-- claim:returnby#24 value:0 --> <!-- claim:returnby#52 value:14 --> | `evidence/returnby/eval-200.json` |
| Recall Check: wrong answers on 200 samples | 1 with rule checks; prompt only 21 <!-- claim:recallcheck#14 value:1 --> <!-- claim:recallcheck#9 value:21 --> | `evidence/recallcheck/two-way.json` |
| Recall Check: near negatives reported as a match | 0 <!-- claim:recallcheck#3 value:0 --> | `evidence/recallcheck/eval-200.json` |

The plan's thresholds are targets, not results. Fine Print falls short of its recall target on the held-out set and on real documents; the misses are listed in `docs/fineprint/failures.md` and are reported, not hidden. Store Policy Book's real-store coverage is 0 of 150, because no real store page could be fetched here. <!-- claim:policybook#0 value:150 -->

Simulated, and labelled so wherever it appears: the model and the OCR step (local stand-ins), official recall feeds (recorded fixtures; live adapters exist but are off and untested), store pages (generated), payments (sandbox ledger), notifications and webhooks (local outbox), PostgreSQL and object storage (SQLite and a folder). `docs/verification.md` lists every plan item as Met, Simulated or Not doable here.

## Development

```bash
./verify.sh                                        # everything below, with a PASS/FAIL summary; exits non-zero on any failure
PYTHONPATH=. python3 -m unittest discover -s tests # unit and integration tests
sh eval/haggle/check.sh                            # one tool's evaluation (also fineprint, policybook, returnby, recallcheck)
python3 -m decisionkit validate                    # every claimed number against its evidence file
python3 -m decisionkit drills                      # stale source, concurrent approval and user-exit drills
python3 -m decisionkit ops --help                  # status, switches, jobs, backup and restore
```

Pages in a real browser (macOS with Google Chrome; other systems: set `CHROME`): `./run_on_mac.sh` checks the checkout, runs `./verify.sh`, then `scripts/screens.py` opens all 17 pages at a 1440 x 900 page and fails a page on any script error, failed request, error box, leftover "Loading", broken text (including a stray "null"), missing part, overflow, cut-off text, text under 12 px, text or labels drawn over other text or boxes, values cut off in their inputs, text squeezed to a word or two per line, dates or codes split across lines, tables sticking out of their panel, a page that scrolls by itself while loading, or a blank screenshot (only what is drawn counts for layout: text hidden on purpose for screen readers and the inside of closed sections are left out). These rules need a real browser's layout and catch the faults found so far; the pictures are still worth a look. Pages that open a sample result also get `<page>-result.png`, cut from a tall window so it shows the result itself, starting where no line of text is cut. Pictures and `report.json` land in `.mac-run/screens/`. Without Chrome, `tests/mac_dry_run.py` runs that whole script against a stand-in browser built on jsdom (needs Node 18+ and `FAKE_CHROME_NODE_PATH` pointing at a `node_modules` folder with jsdom 25; development only; it lays the pages out in a simple way, so the layout rules run on every page there too, but real widths and line wrapping need Chrome) and writes `evidence/mac-dry-run.json`. Last real run: Chrome on macOS, 2026-12-14, all 17 pages passed and the pictures showed no display fault (`docs/verification.md`).

Tech stack: Python standard library (3.9+), plain HTML, CSS and JavaScript, no dependencies. Layout: `decisionkit/` (shared `core/` plus one package per tool), `site/` pages, `skills/`, `eval/` evaluations, `evidence/` stored results, `tests/`, `docs/`.

## Limits

- All stores, sellers, products, quotes and orders are fictional. Fine Print's real-document set is 20 public agreements; no other real data is used.
- Fine Print does not reach its recall target outside the synthetic set it was tuned on (see the table above).
- Nothing is sent to a store, a seller, a payment provider or an official recall service. Recall results always point to the official notice to confirm.
- US market only; dates follow US store policies and US time zones.
- Advice, not legal, financial or safety advice.

More: `docs/verification.md` (every plan item and how it was checked), `docs/decisions.md`, `docs/checklist.md`, `docs/plugin-check.md`, `CHANGELOG.md`.

## Contributing

Open an issue before a larger change, run `./verify.sh` before a pull request, keep every on-screen text in English, and add a claim marker to any new number in the docs.

## License

MIT. See [LICENSE](LICENSE).

Last reviewed: 2026-12-13.

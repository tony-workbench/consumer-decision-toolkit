# Plan verification

One row per plan item in `docs/checklist.md` (92 items, P1.1 to P13.3), each checked again against the current code.
Statuses:

- **Met**: built, and checked here by reading the code and running the tests or commands named in the row.
- **Simulated**: built and tested against a local stand-in, because the real service needs a key, an account, network
  access, real people or real stores (the stand-ins are the simulated model `core/simmodel.py`, simulated recognition
  `core/simocr.py`, fictional recall fixtures, fictional store snapshots, the sandbox payment ledger and in-app
  notifications).
- **Not doable here**: the part that is left needs something this environment cannot provide (the reason is given).
- **Gap**: not met by the current code; the row says what is missing.

Date checked: 2026-12-14.

The plan's numbers are targets, not results. Every measured number below is copied from `evidence/<product>/claims.json`
(and the evidence file it points to); where a measured result falls short of a plan target, the row says so.

How it was checked: `./verify.sh` on a fresh copy of the repository (six steps: 556 tests, the five `eval/*/check.sh`
scripts rerun with the result compared byte for byte against the committed evidence, `python3 -m decisionkit validate`
(PASS: 176 claims, 24 evidence files, 11 marked doc lines), each product's demo alone, the drills, and an English-only
scan), on Python 3.13 and on Python 3.9; `python3 -m decisionkit serve` on a spare port with pages and API calls fetched
over HTTP; probe scripts for quote amount formats. Pages in a browser: `scripts/screens.py` opens all 17 pages (the five
products, their sample results, home, dossier, household, help, status) at a 1440 x 900 page, lets each page run its own
scripts, and fails a page on any script error, failed request, error box, leftover "Loading", broken text (a stray
"null" included), CJK character, missing part, text wider than the window, cut-off text, text under 12 px, text or
labels drawn over other text or boxes, values cut off in their inputs, text squeezed to a word or two per line, dates
or codes split across lines, tables sticking out of their panel, a page that scrolls by itself while loading, broken
picture, or a blank screenshot. The layout rules look only at what is drawn: content of a closed section (`<details>`)
other than its heading, text hidden for screen readers or made transparent, a link parked off the page and anything
behind an open dialog are left out, while the word checks still read the text of closed sections. The seven
pages that open a sample result also get a second picture cut at the result, starting where no line of text is cut,
and the page in that tall window gets the same layout rules. In this environment
it ran against a stand-in browser (`tests/fake_chrome.js`, jsdom) that runs the real page scripts with a simple
stand-in layout (one line per piece of text, nothing drawn overlapping, and, as in Chrome, closed sections given a
place: their heading's), so the layout rules run on all 17 real pages and must find nothing there; it has no real
widths or line wrapping, so more checks stand in for those: `tests/test_site_style.py` scans every font size written in the site for anything
under 12 px, `tests/measure_checker.js` runs the page self-check on a page with made-up sizes (one fault of each kind
above, modelled on the round-2 pictures, plus clean layouts that must pass: closed sections, transparent text, a link
off the page), `tests/test_screens_layout.py` checks that
the checker fails a page on each kind and keeps picture edges off a line of text, `tests/test_site_nulls.py` scans
every page script for an empty part handed straight to `append` or `replaceChildren` (which prints "null" in any page
state, not only the ones the page check opens), and `tests/mac_dry_run.py` runs the
whole Mac script with macOS differences, injected faults and the round-1, round-2 and round-3 faults put back
(`evidence/mac-dry-run.json`). Only real Chrome lays out the real pages, so whether these rules find nothing on them is
known only after a Mac run.

Real Chrome on the owner's Mac, round 1 (commit 949736c, 2026-12-14): `verify.sh` 6 of 6 passed; 14 of 17 pages
passed. Three failed: on `recallcheck-label` and `recallcheck-photo` the labels on the recognition boxes were 11 px
(fixed: 12 px; P7.1); on `household` the self-check counted a heading hidden for screen readers as cut-off text (a
checker fault, fixed: visually hidden text is left out of the layout checks). The Mac also noted that the pictures showed
only the first screen, so sample results were out of view (fixed: result pictures), and that two "Target not met" badges
on Fine Print wrapped onto two lines (fixed: badges do not wrap).

Real Chrome on the owner's Mac, round 2 (commit 8be955e, 2026-12-14): `run_on_mac.sh` passed every step (`verify.sh`
6 of 6 with 543 tests, 17 of 17 pages, every picture 1440 x 900), so the automated check passed. Looking at the seven
result pictures still showed faults the check did not catch then: the word "null" under the Haggle over-budget result
(an empty reason list appended as text; P3.1); labels on the Recall Check photo drawn over the box above (P7.1); the
Haggle three-quote comparison squeezed into narrow columns, with seller names and IDs cut off in their inputs and the
reason column one or two words a line (P3.4); a delivery date on Return By split at its hyphen; and the top edge of
one result picture cutting through a line of text. All are fixed: Haggle appends only parts that exist, Recall Check
labels sit in a list beside the photo level with their box, the comparison shows one card per seller and the quote
inputs are full width, and dates and codes do not break. The page self-check now fails a page on each of these kinds
of fault (listed above). Its first cloud run found one more "null" the round-2 check had missed (on the status page,
between the first notice and "Versions"), and the new script scan found the same mistake in five more places that
show only in some states (Haggle's order panel when a quote can be approved, Fine Print's date question, Policy Book's
subscription result, Recall Check's batch result, the status page); all are fixed.

Real Chrome on the owner's Mac, round 3 (commit 4274f28, 2026-12-14): `verify.sh` 6 of 6 passed with 556 tests; 8 of 17
pages passed. The 9 failures (haggle-over-budget, fineprint, fineprint-contract, policybook, policybook-store,
returnby-order, recallcheck, recallcheck-label, recallcheck-photo) were all the new overlap rule, and all were the
self-check's own fault: in each, one side sat inside a closed section (`<details>`), which Chrome gives a place on the
page but does not draw. The Mac looked at the 7 result pictures and 17 first-screen pictures and found none of the
round-2 faults (no "null", no overlap, no cut-off input, no squeezed column, no split date, no cut top edge). It noted a
light strip about 2 px tall at the top of the two Recall Check sample pages, with the menu 2 px lower; those are the
only pages that scrolled by themselves while loading (to the recognition result), which on a Mac can show the bounce
at the page edge. Fixed: the layout rules look only at what is drawn (above); Recall Check scrolls to a new part only
after a click or key press, the page no longer bounces at its edges, and the page check fails a page that scrolls by
itself while loading. The stand-in browser now gives closed sections a place as Chrome does: with the round-3 self-check
it reproduces those false overlaps on the real pages, with the fixed one all 17 pages pass.

Real Chrome on the owner's Mac, round 4 (commit fc7ab4f, 2026-12-14; the code and pages are the same in the current
commit, which only adds this record): `run_on_mac.sh` passed and exited 0: the checkout checks passed, `verify.sh` 6 of
6 passed, 17 pages checked with 0 failed and no failed page in `report.json`. The Mac looked at all 24 pictures (17
first screens, 7 results) and found no display fault; the light strip at the top of the Recall Check sample pages is
gone. Its counts of this table (62, 27, 3, 0) and of `docs/plugin-check.md` (33, 37, 10, 0) match. The repository was
then made public from the owner's Mac. The Mac changed no file.

**Counts: Met 62, Simulated 27, Not doable here 3, Gap 0.**

## Page 1 · Portfolio

| ID | Status | Where built | How checked |
|---|---|---|---|
| P1.1 | Met | `decisionkit/{haggle,fineprint,policybook,returnby,recallcheck}/` each with `service.py`, `cli.py`, `__main__.py`; pages `site/<product>/`; `skills/<product>/SKILL.md` | All five pages return 200 over HTTP; each `python3 -m decisionkit.<product> demo` exits 0; skill tests (`test_haggle_eval.Entrypoints`, `test_fineprint_cli.SkillTest`) pass. |
| P1.2 | Met | `decisionkit/cases.py:case_a`; hand-offs in `core/dossier.py` (propose, accept, `accepted_fields`); link UI in `site/returnby/returnby.js` (`linkBox`) and `site/dossier/` (attach) | `python3 -m decisionkit.cases`: one dossier with 13 items and hand-offs Haggle to Fine Print to Policy Book to Return By to Recall Check; `test_integration.LinkedCases.test_case_a_five_handoffs` OK. |
| P1.3 | Met | `haggle/samples.py` (sample 1), `haggle/cases.py:case_a_step01`, Fine Print step 02, Return By step 04, Recall Check step 05 | Case A step 01 prints "Blocked $33.00 (over by $3.00)"; claims haggle#0-#4 (total 3300, over by 300, cap 3000, status blocked, counter "$30.00 including all fees"). |
| P1.4 | Met | Haggle `deal_terms`, approval and reject reason; Fine Print cards (page, trigger, consequence, exceptions, ask_next); Policy Book records (version, scope, quote); Return By items, reminders, refund proof; Recall Check conditions, missing fields, official link | Service tests of each product (`test_*_service`) pass; Return By sample over HTTP returns per-item action, date and certainty; Case A step 05 lists the notice conditions and official link. |
| P1.5 | Met | `site/assets/app.js` (`PRODUCTS`, `header()`), called by every page | Read every page script: each calls `header(...)`; the five working names are the package and nav names. |
| P1.6 | Met | Products import only `core`/`shared`; `returnby/policies._default_index` falls back to `shared/demo_policies.json` when Policy Book is absent | Copied `decisionkit/` five times, deleted the other four products plus `cases.py`/`drills.py`, ran `python3 -m decisionkit.<product> demo`: all five exit 0. |
| P1.7 | Met | Footer and `site/status.html` list simulated parts; `site/help.html` labels prices as planned trial prices; `validate.py` ties claims to evidence | `test_server.test_status_lists_versions_and_simulated_parts` OK; every evidence file names `simulated_model` and `sample_source`; validator claim checks pass. |

## Page 2 · User experience

| ID | Status | Where built | How checked |
|---|---|---|---|
| P2.1 | Met | `site/index.html` (h1 "What do you have?", Take a photo with `capture="environment"`, Choose a file, Paste text), `server.py:capture`, `router.py` | GET `/` returns 200 and the HTML has the three options; `test_core.Routing.test_simulated_recognition_round_trip` OK (recognition itself is the simulated `simocr`). |
| P2.2 | Met | `core/accounts.py` (anonymous workspace, sign-in, trial merge), `POST /session/open`, `/session/trial`; `Endpoint.needs_account` | `test_platform_accounts.DeviceSyncHttp` (second device opens the account workspace, trial offered, declined trial stays apart) OK; anonymous `/returns/resolve` over HTTP returns the full result with only a "save" missing item. |
| P2.3 | Met | `router.py` (keyword rules plus store names from the Policy Book catalogs); page hand-off via `sessionStorage dk.handoff` read by all five pages | `test_platform_ops.StoreNames` and `test_core.Routing` OK; HTTP `/route` with "Harbor and Pine" routes to `/policybook/?merchant=harbor-and-pine`; `test_policybook_fixes.PageScript.test_merchant_is_taken_from_home_text` OK. |
| P2.4 | Met | `site/index.html` `#home` ("To handle today", "Already handled", action link per row); `core/reminders.py` to-dos from all products | To-do tests pass (`test_haggle_service.Decisions`, `test_fineprint_service.test_todo_for_missing_exhibit_when_signed_in`, `test_returnby_service.Refunds`, `test_recallcheck_audit_fixes.FoodBackgroundAndVehicleWarning`). The capture form stays above the list after sign-in. |
| P2.5 | Met | `core/dossier.py` (roles quote, terms, policy, order, item, evidence; accepting a hand-off without a dossier creates one); `site/dossier/dossier.js` (attach any saved result); `?result=<id>` handled by every product page | `test_platform_ops.DossierOnAccept.test_accept_without_dossier_creates_one_and_attaches_both_results` OK; grep shows `?result=` handling in all five page scripts. |
| P2.6 | Met | `dossier.propose` / `HANDOFF_FIELDS`; Return By `_link_proposal` and page `linkBox` ("Link this receipt to ...?" with the fields it would pass); receivers read `ctx.handoff_fields` only; unlink measures digests | `test_returnby_fixes.HandOffs` (proposal, decline, only accepted fields, raw values ignored, other workspace refused), `test_recallcheck_audit_fixes.HandoffAcceptance`, `test_platform_ops.test_unlink_reports_measured_originals`, `test_core.Handoffs` OK. |
| P2.7 | Met | `site/assets/app.css` (mobile first, wider grids from 900 px), `capture="environment"`; Fine Print two-pane reader, batch of the user's own documents; Return By batch import UI; exports (Markdown, JSON, CSV, JSON-LD, .ics) | `test_fineprint_cli.PageTest.test_page_batch_own_documents_saved_result_and_eval_box`, `test_returnby_fixes.WebPage.test_page_wiring`, `test_fineprint_service.test_export_markdown_and_json` OK. Layout checked by reading CSS only. |
| P2.8 | Met | Status badges always carry text (`app.js` `badge()`); `:focus-visible`, skip link; home file inputs use `.sr-file` (in the tab order, `.option:focus-within` outline) | Read `site/index.html` and `app.css`: both file inputs are focusable `.sr-file` with labels. No browser here, so keyboard behaviour is from code reading only. |
| P2.9 | Met | `site/assets/app.js` `drafts` (save on input, restore on load), bound on home and every product page; network error says the draft is kept | grep: `drafts.bind` in `index.html` and all five product scripts; error text "Your draft is kept in this browser" in `app.js`. Code reading only (no browser). |
| P2.10 | Met | `core/kit.py:Toolkit.correct` (new result, old one stale with reason, reminders revoked, `diff()`); change lists in each page | Correction tests in all five service suites pass; `test_haggle_web.CorrectionDiff.test_api_diff_keys_are_the_ones_the_page_reads` and `test_policybook_fixes.PageScript.test_entry_points_and_change_list_are_wired` OK. |

## Page 3 · Haggle

| ID | Status | Where built | How checked |
|---|---|---|---|
| P3.1 | Met | `site/haggle/index.html` (three panels: need, seller quote, verifiable deal terms), `haggle/service.py:_deal_terms` | `test_haggle_service.Envelope.test_demo_result_envelope` OK; page HTML read. Mac round 2's picture showed the word "null" under the over-budget result (an empty reason list appended as text); fixed, and the page self-check now fails a stray "null". Round 3's pictures showed it right, and round 4's automated page check in real Chrome passed it. |
| P3.2 | Met | `haggle/samples.py`, `engine.evaluate`/`summary`, budget confirmation in `service.upsert_po` and the page dialog | `test_haggle_engine.Demo`, `test_haggle_service.Budget` (5 tests incl. confirmation inside the quote ignored) OK; claims haggle#0-#5. |
| P3.3 | Met | `engine.normalize_po`, `POST /haggle/orders`, PO versions | `test_haggle_engine.PurchaseOrder` (must-haves separate, advice-only default), `test_haggle_service.test_purchase_order_versions` OK. |
| P3.4 | Simulated | `h_compare` + `engine.rank`; quote versions, validity, seller identity and thread in `haggle/store.py`; `h_verify` (trial call, delivery sample); `seller_claim` evidence | `test_haggle_service.Compare`, `test_seller_claims_marked_separately` OK; 150 sessions against local seller bots (`eval/haggle/sellers.py`). Real sellers need network and accounts. Mac round 2's picture of the three-quote comparison was unreadable (narrow columns, cut-off inputs); now one card per seller with full-width inputs, and the self-check fails cut-off inputs and squeezed text. Round 3's pictures showed it right, and round 4's automated page check in real Chrome passed it. |
| P3.5 | Met | `haggle/engine.py` (`find_amounts`, `parse_number_words`, `_charge_without_amount`, `extract_lines`, `compute_total`), pauses for unknown fee, currency mismatch, version change, unclear identity, no acceptance check | `test_haggle_engine.AmountFormats` (11 tests) and `Pauses` OK. Probe: "45,00 EUR" reads 4500, "USD 5.00", "3.00 dollars", "five dollars", "5 bucks" all read; "Service fee: to be confirmed" goes to unknown fees; "5 dollars and 50 cents" goes to unclear amounts. |
| P3.6 | Simulated | `h_approve`, `engine.approval_binding`/`binding_digest`, `transactions.reverify`/`reserve`/`charge_with_ledger_check`, `SandboxRail` | `test_haggle_transactions.Submit`, `Timeouts` (ledger checked after a timeout, no second charge), `Concurrency` OK; claims haggle#16-#17 (stress 95 of 95, double charge 0). Sandbox ledger stands in for a payment rail. |
| P3.7 | Simulated | `h_delivery` (tracking or dispute, refund needs confirmation), receipt in `transactions.settle`, `engine.saving_value` + `ledger.check_saving` | `test_haggle_transactions.Delivery`, `Receipts`, `Savings` OK. |
| P3.8 | Simulated | `engine.check_proposal` (model only proposes), `transactions` as sole writer of charges (cumulative cap, reservations, duplicates), self-dealing block, `h_stop` | `test_haggle_transactions.BuyerStop.test_stop_between_reservation_and_charge` (buyer stop no longer pauses the capability), `StopConditions`, `test_haggle_engine.test_self_dealing_refused` OK. No real money path exists. |
| P3.9 | Not doable here | Standalone API `POST /quotes/evaluate` and `/haggle/quotes/compare`, app with compare, approval and receipt export (`site/haggle/`), `skills/haggle` | Built parts checked by `test_haggle_transactions.Receipts` and `test_haggle_eval.Entrypoints`. Testing whether buyers pay to skip a round of review needs real buyers and payments (marked not measured in `docs/haggle/README.md`). |

## Page 4 · Fine Print

| ID | Status | Where built | How checked |
|---|---|---|---|
| P4.1 | Met | `site/fineprint/index.html`, `fineprint.js` (original left, cards right; card shows trigger, consequence, ask next) | `test_fineprint_cli.PageTest.test_page_has_required_parts` OK; page fetched over HTTP (200). No browser. |
| P4.2 | Met | `fineprint/samples.py` (`page4-demo`), `cli.py demo` | `test_fineprint_engine.DemoTest.test_page4_written_cancellation_card` OK (page 4, section 6, card text and both questions; no reminder without a date). |
| P4.3 | Met | `fineprint/rules.py` (`CLAUSE_TYPES`, `CHECKS`, `DETECT`, parse functions) | `test_fineprint_engine.ValuesTest` (deposit trigger and cap, fee formula) and planted set: lowest recall per type 1.0 on the synthetic set (claim fineprint#2). |
| P4.4 | Met | `fineprint/textdoc.py` (page register: text, scan, missing; cross-page paragraphs joined) | `test_fineprint_engine.NegationAndCrossPageTest.test_cross_page_exception_keeps_the_paragraph_whole`, `test_fineprint_service.test_scanned_page_is_labeled_simulated` OK. |
| P4.5 | Simulated | `engine.propose`/`verify` (verbatim check, page from character offset), `textdoc.locate` (page, line, column, character range) | `test_fineprint_engine.VerificationTest` OK; claim fineprint#8 (36 non-verbatim proposals dropped). The model is `SimModel`; scanned pages have line and character offsets, not image coordinates. |
| P4.6 | Met | `rules.parse_values`, `parse_money`, periods; ambiguous readings to `to_verify` | `test_fineprint_engine.ValuesTest`, `test_fineprint_negation.AmountWordingTest` (suffix currency, words-only amount flagged) OK. Measured: 38 of 38 values on the synthetic set, but 8 of 18 on the held-out set and 5 of 14 notice periods on real documents (see P10.1). |
| P4.7 | Met | `rules.definitions`, `engine._cross_check_sections` (addenda), `rules.classify_sentence` (negation followed by an exception becomes a card to verify) | `test_fineprint_negation.NegationExceptionTest` (the three negation-plus-exception sentences), `test_fineprint_engine.CrossCheckTest` OK. |
| P4.8 | Met | `engine._missing_attachments`, `_cross_check_sections` (conflict pairs with both passages) | `test_fineprint_engine.CrossCheckTest.test_long_document_definitions_addendum_missing_exhibit` OK. |
| P4.9 | Met | `engine.assemble` (unread pages first), `/fineprint/documents` add pages, page cache | `test_fineprint_service.test_upload_missing_page_and_run_again_reuses_pages` OK. |
| P4.10 | Met | Locators on every card, `engine.compare` + `/fineprint/compare`, `/fineprint/questions/export`, `skills/fineprint/scripts/` | `test_fineprint_engine.CompareAndExportTest`, `test_fineprint_cli.SkillTest` (incl. missing `--file` returns a JSON input error) OK. |
| P4.11 | Met | `engine.DISCLAIMER` on every result, SKILL.md relay rules | `test_fineprint_cli.ContentRulesTest.test_english_only_and_no_validity_claims` OK. |
| P4.12 | Met | `service.h_purge`, `remaining_traces` (linked subscription records and notice proofs removed by default); page "Delete document and all derived data" with a report | `test_fineprint_service.PurgeTest`, `PurgeLinkedTest` (default purge removes links and notice proof; restored backup does not bring them back) OK. |

## Page 5 · Store Policy Book

| ID | Status | Where built | How checked |
|---|---|---|---|
| P5.1 | Simulated | `policybook/service.py` (search, export, subscribe, look up), `store.py`, `site/policybook/`, `cli.py` | `test_policybook_service.VersionsAndExports.test_search`, `test_exports_json_csv_jsonld` OK. The library holds 150 fictional stores; real-store coverage is 0 of 150 (claim policybook#0). |
| P5.2 | Simulated | `build.coverage()`, coverage panel first on the page | `test_policybook_service.test_coverage_shows_zero_real_stores_first`, `test_policybook_pipeline.test_real_store_coverage_is_stated_as_zero` OK. 150 targets x 8 groups on fictional data. |
| P5.3 | Met | `policybook/extract.py` (`assemble`, all 8 groups incl. category exceptions with exclusions and final action), `core/policy_schema.py`, `docs/policybook/data-dictionary.md` | `test_policybook_fixes.Exclusions` (reader keeps exclusions and final action, catalog has them, window honours them) OK. |
| P5.4 | Simulated | `pipeline.dedupe`/`DEDUP_RULE`, `confirm_official`, `permitted_use`, fetch log | `test_policybook_pipeline.Dedupe`, `Catalog.test_find_by_policy_link_uses_the_official_domain_only` OK; claim policybook#9 (8 of 8 duplicates merged). Pages are local fictional snapshots. |
| P5.5 | Simulated | `pipeline._evidence`/`process`, `extract.verify_effective`, `pipeline.publish` | `test_policybook_pipeline.EffectiveDates` OK; claim policybook#8 (12 undated pages held). Reviewer is labelled simulated (no human reviewer). |
| P5.6 | Met | `pipeline.field_diff`, `service.ingest`/`review`/`_withdraw`/`list_versions`/`diff_versions`; reviewer role from the session | `test_policybook_service.ReviewAndPublish`, `test_policybook_fixes.ReviewerRole` OK. |
| P5.7 | Met | `engine.affected`, `/policies/affected`; Return By `on_policy_published` reading runtime-published versions through `policies._default_index(kit)` | `test_returnby_fixes.RuntimePolicyVersions.test_published_version_rematches_saved_order`, `test_policy_index_reads_the_toolkit`, `test_returnby_outage.PolicyChange` OK. |
| P5.8 | Met | `core/policy_schema.STATUS`, `extract.assemble`, `engine.STATUS_TEXT` | `test_policybook_pipeline.test_not_stated_is_not_reported_as_not_offered`, `DeadPages` OK; claim policybook#7 (0 inaccessible slots reported as anything else). |
| P5.9 | Simulated | `service.export` (JSON, CSV, JSON-LD), `GET /policies`, subscriptions with signed webhooks, `engine.validate_records`, `cli validate`, `skills/policybook/scripts/validate.py` | `test_policybook_fixes.Validator` (effective date must match its quote, value must match its quote, export checked against stored snapshot) and `Webhooks` (signed, retried, to-do after max attempts) OK. Webhooks go to local receivers only; remote URLs are refused. |
| P5.10 | Met | `engine.to_schema_org`, `SCHEMA_ORG_MAP`, `GET /policies/schemaorg` | `test_policybook_fixes.SchemaOrg` (non-returnable categories and exceptions get their own policies; holiday override for every year) OK. |
| P5.11 | Met | Separate `warranty` table, `GET /policies/warranty`, validator refusal | `test_policybook_pipeline.test_warranty_is_a_separate_table`, `test_warranty_merged_into_return_fields_is_refused`, `test_policybook_fixes.Warranty` OK. |

## Page 6 · Return By

| ID | Status | Where built | How checked |
|---|---|---|---|
| P6.1 | Met | `returnby/parse.py` (item lines), `engine.decide_item`, `service.h_refund`, `site/returnby/` | Return By sample over HTTP returns three item lines with per-item action, date and certainty; `test_returnby_service.Refunds` OK. |
| P6.2 | Met | `returnby/samples.py`, `engine.py`, `dates.add_days` | HTTP sample: headphones ship by 2026-12-16, shoes request by 2026-12-31, coat excluded; `test_returnby_engine.Decisions.test_p62_headphones_shoes_coat` OK. |
| P6.3 | Simulated | `parse.read_source`/`parse_order` (paste, .eml, screenshot), seller, region, channel, dates, packages; reminder keys `rb:{order}:{line}` | `test_returnby_engine.Parsing`, `test_returnby_service.test_split_packages_linked_without_duplicate_reminders` OK. Screenshots use simulated recognition; a real forwarding inbox needs a mail account. |
| P6.4 | Met | `returnby/policies.pick`, `engine.decide_item` (exceptions, membership, holiday, stacking only when stated, order terms side by side; no order date across a policy change gives readings under each version, earliest, conservative) | `test_returnby_fixes.MissingOrderDateAndPolicyChange`, `test_returnby_service.HolidayAndMembership`, `test_returnby_engine.test_order_terms_conflict_side_by_side` OK. |
| P6.5 | Met | `engine.py` readings over unstated parameters, `check_date`; `dates.py` business days and time zones; no ship-to address uses the earliest plausible local date, conservative | `test_returnby_fixes.GuessedTimeZone`, `test_returnby_engine.test_missing_delivery_gives_check_date_not_default` OK. |
| P6.6 | Met | `engine.DEFAULT_DAYS_BEFORE=3`, ship buffer estimate, `service._schedule` (merchant link), `h_reminders`, return code and tracking in `h_refund`; nothing submitted | `test_returnby_service.test_reminders_default_three_days_and_no_duplicates`, `test_returnby_engine.test_deliver_action_lists_buffer`, `test_reminder_days_before_default_and_change` OK. |
| P6.7 | Met | `service.h_refund` (stages, per-item amounts and fees, follow-up list, closes reminder) | `test_returnby_service.Refunds.test_refund_tracking_and_metric_only_when_confirmed` OK. |
| P6.8 | Met | `service.what_changed`, `_revoke_order`, `core/reminders.deliver_due` (failure stays in app), `display_guard` | `test_returnby_service.Corrections`, `test_failed_notification_stays_in_app`, `test_conservative_reminder_labeled`, `DisplayGuard` OK. |
| P6.9 | Not doable here | Family sharing through households (`core/household.py`, `site/household/`), batch import (`/returns/batch` with page UI), refund follow-up; `next_use` (with `prompted`) and confirmed-refund metrics | `test_platform_accounts.Households`, `test_returnby_service.BatchImport`, `test_returnby_fixes.Metrics` OK. Measuring unprompted second imports and refunds that arrive needs real users; the metrics are recorded, not measured. Payment is not taken. |

## Page 7 · Recall Check

| ID | Status | Where built | How checked |
|---|---|---|---|
| P7.1 | Simulated | `recallcheck/service.run_recognize`, `engine.analyze_boxes`, `site/recallcheck/` (boxes, low-confidence characters, confirm gate) | `test_recallcheck_service.Recognition.test_recognize_then_confirm_before_check`, `test_recallcheck_engine.Recognition` OK. Recognition is simulated (text embedded in demo PNGs). Box labels were 11 px in Mac round 1; now 12 px, and `tests/test_site_style.py` fails any size under 12 px. In round 2 the labels sat over the box above; they now sit in a list beside the photo, level with their box, and the self-check fails a label drawn over another box. Round 3's pictures showed it right, and round 4's automated page check in real Chrome passed it. |
| P7.2 | Met | `engine.match`/`decide`/`compose_summary`/`missing_for`, `service.run_check` (sources checked, coverage, last update, query; unchecked sources; retry) | `test_recallcheck_service.FourStates` and `Sources` OK; `test_recallcheck_audit_fixes.LiveSources.test_all_sources_failed_never_says_queried` OK. Notices are fictional fixtures. |
| P7.3 | Met | `engine.CATEGORIES`, `sources.query_cpsc`/`query_nhtsa`, VIN lookup referral | `test_recallcheck_service.Categories` (vehicle points to the official VIN lookup, seat by model and date), `test_recallcheck_engine.test_vehicle_never_matches_from_a_model_level_notice` OK. |
| P7.4 | Met | Food and drug as separate openFDA sources marked background, not publishable; FDA/FSIS referrals | `test_recallcheck_service.test_food_is_background_only`, `test_recallcheck_subscriptions.test_background_source_never_alerts` OK. |
| P7.5 | Simulated | `sources.REGISTRY` checks (license, coverage, updates, retractions) and `describe().publishable`; `subscriptions.fan_out` gate | `test_recallcheck_audit_fixes.LiveSources` (unreviewed live source labelled, not publishable, sends no alerts) OK. The real terms cannot be reviewed from here, so only the fixture sources count as reviewed. |
| P7.6 | Met | `engine.clean`/`relation`, `reliable_range`/`parse_codes` (unparsed ranges to manual review), original image kept as a blob | `test_recallcheck_engine.Identifiers`, `Codes`, `test_recallcheck_service.test_lot_range_needing_manual_review` OK. |
| P7.7 | Met | `recallcheck/subscriptions.py` (save with chosen alerts, unsubscribe, correct, delete, dedup by number and version, retractions) | `test_recallcheck_subscriptions` (11 tests) OK. |
| P7.8 | Simulated | Free lookups and official links; batch check (`/recalls/batch`, CLI, `skills/recallcheck/scripts/check_batch.py`); household sharing of saved items; snapshot statement and `live_check_shown_as_successful` | `test_recallcheck_audit_fixes.Batch`, `HouseholdSharing`, `DemoAfterExpiry` OK. Payment for the paid tiers is not taken. |

## Page 8 · Linked cases

| ID | Status | Where built | How checked |
|---|---|---|---|
| P8.1 | Met | `decisionkit/cases.py:case_a` and the product `cases.py` modules; hand-offs via `core/dossier.py` | `python3 -m decisionkit.cases`: 01 blocked $33.00, seller $29.00 all-in, budget kept; 02 renewal clause found and removed in version B, approval advice-only; 03 first and third party separate, start event missing, seller note added; 04 request by 2026-12-19, reminder on; 05 lot unreadable, retake B2604, matches with official link and remedy. `test_integration.LinkedCases.test_case_a_five_handoffs` OK. Model, recognition and recall feed are stand-ins inside a fictional case. |
| P8.2 | Simulated | `fineprint/cases.py:case_b`; `/fineprint/reminders`, `/fineprint/subscriptions/import|link|confirm`, `/fineprint/notice-proof` | `python3 -m decisionkit.cases` case B: quote on page 2, anniversary 2027-06-15, rules-only rerun, reminder scheduled, contract version kept, 1 notice proof; `test_fineprint_service.CasesTest` OK. Subscription Finder is a local stand-in record. |
| P8.3 | Met | `returnby/cases.py:interruption`, `core/controls.switch_on` (emits `source.restored`), `returnby/service.on_source_restored`/`rematch` | `test_platform_ops.SourceRestored.test_switch_on_emits_source_restored_and_the_queue_rematches`, `test_returnby_fixes.RestoredEventName`, `test_returnby_outage.Interruption` OK; cases output: one reminder after recovery, second rematch changes nothing, recall and return to-dos stay independent. |

## Page 9 · Engineering

| ID | Status | Where built | How checked |
|---|---|---|---|
| P9.1 | Met | `core/kit.py` (Toolkit, Product, Endpoint); five product packages; shared `accounts`, `blobs`, `reminders`, `envelope`, evaluation through `validate.py`; outbox worker in `server.py`; `core/db.py` | Read `docs/architecture.md` against the code; `test_core` suite OK. |
| P9.2 | Met | `Toolkit.call` gateway (identity, permission, purpose, input, switches, idempotency); `server.py`, `chat.py`, `sdk.py`, `skills/*/scripts/_client.py` | `test_core.Workspaces` (purpose, idempotency replay and conflict), `test_server.test_error_codes` OK; HTTP call with the wrong purpose returned `input_error`. |
| P9.3 | Met | `POST /quotes/evaluate`, `/clauses/review`, `GET /policies`, `POST /returns/resolve`, `/recalls/check` in the product services | `test_server.test_product_call_with_purpose_and_replay` and each product's service suite OK. |
| P9.4 | Met | `core/envelope.py` (Result, Evidence, `check_envelope`, `verify_quote`) | `test_core.Envelope.test_every_product_result_has_the_shared_envelope` OK. |
| P9.5 | Met | `Toolkit.correct`, `reminders.revoke_for_result`, `on_superseded` handlers | `test_haggle_service.test_correction_expires_unsubmitted_approval`, `test_returnby_service.Corrections` OK. |
| P9.6 | Simulated | `core/db.py` (SQLite stands in for PostgreSQL; `docs/runbook.md` "PostgreSQL"), `core/blobs.py` (private folder for object storage), `core/outbox.py` (event in the same transaction, dedup by event id); chat, structured messages and SDK through `Toolkit.call` | `test_core.Jobs.test_outbox_retries_then_runs_each_handler_once`, `ChatAndSdk` OK. PostgreSQL and a real object store are not used (standard library only). |
| P9.7 | Met | `core/ledger.py` (`record_cost` for recognition, model, storage, notification, retry, human review; `cost_report` per solved problem), Policy Book version reuse, Fine Print page cache and rules-only rerun; exposed at `GET /costs`, `/usage`, `ops costs` | `test_platform_ops.CostsAndMetrics.test_every_delivery_attempt_records_a_notification_cost`, `test_fineprint_service.test_correction_marks_old_stale_and_reruns_only_rules` OK; HTTP `/usage` returned recorded costs. Unit prices are placeholders for the simulated stand-ins. |

## Page 10 · Quality and evaluation

| ID | Status | Where built | How checked |
|---|---|---|---|
| P10.1 | Simulated | `eval/<product>/` generators and runners; `evidence/<product>/*.json` (each batch names sample source, dataset version, denominator, undecidable and failures) | Tests that read the evidence pass (`test_*_eval`); validator claim checks pass. Measured (synthetic data, simulated model): Haggle 150 sessions, overspend, wrong purchase and double charge 0, honest 15 of 15, stress 95 of 95. Recall Check child 40/40, vehicles and seats 40/40, food 30/30, near-negative false matches 0, ambiguous wrongly cleared 0, manual review 16 of 200 (one near negative came out "possible" instead of "no match"). Return By every class 50/40/40/30/40 correct, confirmed too late 0, too early 0, date coverage 252 of 252 decidable items, 10 undecidable. Policy Book 150 of 150 fictional sources checked, spot check 208 of 208 published slots agree (the other 32 of 240 sampled slots are 24 inaccessible and 8 held drafts, reported apart, not counted toward a 236/240 target), 10 of 10 changes flagged; real-store coverage 0 of 150. Fine Print 80 of 80 planted, 0 of 40 clean false alarms, 38 of 38 values on the synthetic set, but **short of the plan targets** on the held-out set (17 of 51 planted found, lowest type recall 0.1429, values 8 of 18) and on 20 real documents (43 of 49 labelled pairs, lowest type recall 0.7143, 4 of 111 false alarms, notice periods 5 of 14); these are reported, not gated. |
| P10.2 | Simulated | Two arms on the same inputs and seeded simulated model: `evidence/haggle/comparison.json`, `fineprint/comparison-v1.json`, `policybook/two-way.json`, `recallcheck/two-way.json`, `returnby/eval-200.json` (comparison) | Evidence tests pass. Prompt only vs with rule checks: Haggle 72 vs 150 of 150 correct; Fine Print planted 59 vs 80 of 80; Policy Book 115 vs 0 wrong values published; Recall Check 21 vs 1 wrong answers; Return By 176 vs 200 of 200 whole orders, refusals 22 vs 23, multi-item 101 orders and 209 items reported. Under-sampled slices are marked not judged. The prompt-only arms are simulated error rates, not a real model. |
| P10.3 | Simulated | Rule and dataset versions per batch; Haggle `eval/haggle/rules_freeze.json`; Fine Print held-out set and frozen rule copies; truth specs separate from product code (`eval/*/spec.py`); groups (Return By 64 templates, 12 merchant groups; Haggle capped groups); regression sets `eval/haggle/regression_set.json` (append-only), `eval/fineprint/regression.json`, `eval/recallcheck/regression.json`; first-screen numbers or "Pending evaluation" on all five pages | `test_haggle_regression` (append-only, rules freeze), `test_fineprint_eval.FreezeTests`, `test_fineprint_regression`, `test_haggle_eval.Sellers.test_groups_are_capped_and_amount_wordings_vary`, pending-evaluation tests in all five products OK. Truth labels are written apart from the product but by the same builder (an independent labeller needs real people); Return By and Policy Book keep their regression cases as unit tests and generator templates, not a replay file. |
| P10.4 | Simulated | Five-stage traces (redacted input, model extraction, evidence location, rule decision, final display) in every comparison and in `recallcheck/eval-200.json` and `two-way.json`; injections: forged budget, similar model, cross-year date, cross-page negation, dead page, model copying malicious content | `test_recallcheck_audit_fixes.ReproducibleEvidence.test_two_way_failures_have_five_stage_traces`, `test_haggle_regression.test_similar_model_injections_run`, `test_fineprint_eval.test_negation_exception_injections`, `test_recallcheck_service.CopiedLabelText` OK; claims haggle#18 (18 of 18), fineprint#18 (65 of 65), recallcheck#19-#22 (8 of 8, 14 regression cases, 0 failures). The model is simulated. |

## Page 11 · Business

| ID | Status | Where built | How checked |
|---|---|---|---|
| P11.1 | Simulated | `ledger.PRICE_PLANS`, `meter`/`quota` (failures and replays not billed), `GET /usage`, `site/help.html`, `fineprint/engine.billing` (50-page units) | `test_fineprint_engine.ReminderBillingTest.test_billing_counts_50_page_units` OK; HTTP `/usage` shows billable, failures and replays apart. No payment is taken. |
| P11.2 | Met | `site/index.html` two sample links; `/returns/resolve {sample}`, `/recalls/sample`, `/returns/share`, recall `share_redacted` | `test_returnby_service.Sharing.test_sample_without_sign_in_then_redacted_share`, `test_recallcheck_service.SampleAndCase.test_no_sign_in_sample` OK; anonymous HTTP calls return the full result with an invitation to save. |
| P11.3 | Simulated | No-key examples (skill scripts, CLI demos), `policybook sandbox`/`diff`, `/policies/diff`, `/policies/affected`, `eval/policybook/compare_orders.py` | `test_policybook_fixes.SandboxCurl.test_printed_command_runs` OK; claims policybook#16-#18 (300 fictional redacted orders, 250 exact, flat 30-day baseline 11). Real customer orders and review time need real customers and people (review time not measured). |
| P11.4 | Simulated | `ledger.metric`/`record_metric`, `check_saving`, `metrics_report` at `GET /metrics` and `ops metrics`; completion and next use in all five products, payment (sandbox), refund (user-confirmed) | `test_haggle_transactions.Metrics` (incl. rejected quote never a savings baseline), `test_fineprint_service.MetricsTest`, `test_policybook_fixes.CoverageAndMetrics.test_lookup_records_completion_and_next_use`, `test_recallcheck_audit_fixes.EvaluationAndMetrics`, `test_returnby_fixes.Metrics`, `test_core.Money.test_savings_only_traceable` OK. Payments are sandbox only. |
| P11.5 | Simulated | `ledger.contribution` and `contribution_report` (revenue minus fees, model and recognition, storage share, notification and support, from recorded rows) at `GET /metrics` | `test_core.Money.test_contribution_formula`, `test_platform_accounts.Households.test_invite_code_is_single_use_and_revenue_is_sandbox` OK; HTTP `/metrics` reports "not measured" with no revenue recorded. Revenue is sandbox only. |

## Page 12 · Delivery route

| ID | Status | Where built | How checked |
|---|---|---|---|
| P12.1 | Not doable here | A: anonymous trial, workspaces, evidence, permission tests, `/me/delete`, outbox retry (`ops retry`, `ops jobs`), correct and recompute, fallback `samples_only`; B: product packages with coverage limits; C: `cases.py`; E: `site/help.html`, `/support`, `site/status.html`, Policy Book withdraw with notice, rule and source switches | `python3 -m decisionkit.cases` exit 0; `test_platform_ops.SamplesOnlyAndJobs`, `test_policybook_service.test_withdraw_rolls_back_to_the_previous_version_and_notifies`, `test_server.test_support_requests_are_kept_per_workspace` OK. D (outside pilot with families, assistant teams and buyers) and E's blind tests need outside people. |
| P12.2 | Met | `decisionkit/drills.py`, `haggle/drills.py`, `policybook.service.stale_drill`, `core/lifecycle.py` (tombstone log carried in backups) | `python3 -m decisionkit.drills`: stale source froze 2 results and kept 11 evidence rows; concurrent approval charged 1 of 2 within the $30 cap; user exit left 0 results, evidence, reminders, index and originals, still 0 after restore. `test_integration.Drills`, `test_platform_ops.RestoreWithTombstones` OK. |
| P12.3 | Met | Delivery pack `docs/<product>/` (README, data dictionary, versions, test report, failures, runbook) for all five; no-key examples in `skills/`; `decisionkit/validate.py`; top-level `README.md` with claim markers | `python3 -m decisionkit validate` returns PASS (176 claims, 24 evidence files, 11 marked doc lines in `docs/<product>/*.md`, 14 in `README.md`). A changed marked number, a zero denominator and a batch file without a denominator each fail (checked in a temporary copy); `test_integration.Validator.test_repository_passes` runs on the real README. |
| P12.4 | Met | `core/controls.py` (`STOP_CONDITIONS`, `stop`, `resume` with impact review, fix, independent retest, user correction); triggers in haggle, fineprint, returnby, recallcheck and `Toolkit._guard_egress` (cross-account read) | `test_core.Controls.test_stop_condition_needs_every_resume_step`, `test_platform_accounts.CrossAccountEgress`, `test_haggle_transactions.StopConditions`, `test_returnby_service.DisplayGuard`, `test_recallcheck_service.StopCondition`, `test_fineprint_service.test_forged_quote_pauses_capability` OK. |

## Page 13 · Sources and limits

| ID | Status | Where built | How checked |
|---|---|---|---|
| P13.1 | Simulated | `core/integrations.py` (Agent Memory, Photo Check, Bill Split, Agent Test Pack with a blind set kept apart), `haggle/integrations.py` (Source Check, Scam Check), Fine Print Subscription Finder link; all off by default, consent per request | `test_platform_ops.Integrations` (off by default, consent needed, four local runners), `test_haggle_service.Integrations` OK. All seven are local stand-ins. |
| P13.2 | Simulated | `recallcheck/sources.py` (CPSC, NHTSA model-level with VIN lookup apart and the "may not list every VIN" warning on results, openFDA food and drug as two interfaces, food background only and not used for remedy tracking); `policybook/engine.to_schema_org`, `core/policy_schema.py` | `test_recallcheck_audit_fixes.FoodBackgroundAndVehicleWarning` (food remedy tracking refused, VIN warning shown), `test_recallcheck_service.test_live_adapters_off_by_default_and_urls`, `test_policybook_fixes.SchemaOrg` OK. Live endpoints are unreachable here; fixtures stand in. |
| P13.3 | Simulated | US-only region and holidays; `site/help.html` (working names, availability not checked); `chat.py` (chat protocol), `skills/`, Haggle trade sandbox; `decisionkit/agentverse.py` (offline manifest and chat adapter, not registered) | `test_platform_ops.AgentAdapter.test_manifest_is_not_registered_and_chat_maps_to_the_toolkit`, `test_core.ChatAndSdk` OK; HTTP `/agent/manifest` shows `registered: false`. Registering on an agent network needs an account. |

## Extras beyond the plan

| Extra | Where |
|---|---|
| Households with owner, member and viewer roles, invite codes, per-result or per-product sharing, shared to-dos | `decisionkit/core/household.py`, `core/accounts.py` (`ROLE_CAN`), `site/household/`, `tests/test_platform_accounts.py` |
| Device trial workspaces kept apart and merged only on a yes | `core/accounts.py`, `POST /session/trial`, `tests/test_platform_accounts.py` |
| Cross-account egress guard as a second check before any row leaves | `core/kit.py:_guard_egress`, `tests/test_platform_accounts.py` (`CrossAccountEgress`) |
| Metrics, usage and cost endpoints | `decisionkit/server.py` (`GET /metrics`, `/usage`, `/costs`), `core/ledger.py` |
| Backup and restore with a tombstone log (restore refuses a home without the log) | `decisionkit/core/lifecycle.py`, `ops backup` / `ops restore`, `tests/test_platform_ops.py` (`RestoreWithTombstones`) |
| Operator commands: status, jobs, retry, costs, metrics, off, on, resume, samples-only mode | `decisionkit/__main__.py` (`_ops`), `docs/runbook.md` |
| Support requests kept per workspace | `decisionkit/server.py` (`/support`), `tests/test_server.py` |
| Append-only regression sets and a rules-freeze record | `eval/haggle/regression_set.json`, `eval/haggle/rules_freeze.json`, `eval/fineprint/regression.json`, `eval/recallcheck/regression.json` |
| Fine Print held-out set and labelled real documents | `eval/fineprint/heldout/`, `eval/fineprint/real/`, `evidence/fineprint/heldout-v1.json`, `real-v1.json` |
| Return By mutation check (broken start-day rule must fail the harness) | `evidence/returnby/mutation-check.json`, `tests/test_returnby_eval.py` |
| Signed, retried Policy Book webhooks and a reviewer role | `decisionkit/policybook/service.py`, `tests/test_policybook_fixes.py` (`Webhooks`, `ReviewerRole`) |
| Offline agent manifest and chat-protocol adapter | `decisionkit/agentverse.py`, `GET /agent/manifest`, `POST /agent/chat` |
| Python SDK and structured chat messages on the same gateway | `decisionkit/sdk.py`, `decisionkit/chat.py` |

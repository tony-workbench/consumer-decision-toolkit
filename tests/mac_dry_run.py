"""Cloud dry run of run_on_mac.sh, done before anything is sent to the owner's Mac.

It commits the current folder as one commit in a fresh clone (as the Mac will clone it) and runs
the real script there with macOS stand-ins and injected faults:
  - PATH holds only tools a stock Mac has, and uname says Darwin,
  - Python 3.9 (the oldest supported, what /usr/bin/python3 is on many Macs) for the full run,
    and the newest Python here for a second, shorter run,
  - a disk that acts like APFS (tests/apfs_shim): names that differ only in letter case are one
    file, and a removed folder's identity is not reused,
  - a proxy setting that points nowhere (http_proxy, https_proxy, all_proxy) and no outside
    network, so nothing may depend on either,
  - a stand-in Chrome (tests/fake_chrome.js) that really runs every page's scripts and its own
    check in jsdom, gives the page 87 px less than the window, shoots the whole window, reaches
    only 127.0.0.1 ("localhost" fails, as it can when IPv6 is blackholed), and can crash, return
    nothing, run no script, or write a blank or no screenshot,
  - stale output from an earlier run left in the output folder.
Then it puts known faults back into a copy and expects the check to catch each one ("canaries").
Writes evidence/mac-dry-run.json. Exit non-zero if any case does not behave as expected.
Needs Node 18+ and jsdom 25: set FAKE_CHROME_NODE_PATH to a node_modules folder that holds it.

Layout-based checks are covered three ways here, since jsdom has no layout: tests/measure_checker.js
runs the page self-check on a page with made-up sizes (cut-off text found, .sr-only text left out,
text size and the result part's place reported), tests/test_site_style.py scans every font size
written in the site for anything under 12 px, tests/test_site_nulls.py scans every page script for
an empty part handed straight to append (it prints "null"), and canaries put the round-1 and round-2 faults back
(round 2: the word "null" on a result page, labels drawn over other boxes, values cut off in their inputs,
a column squeezed to a word or two per line, a date split across lines, a result picture that starts
through a line of text; tests/measure_checker.js models each with made-up sizes; round 3: content of closed
<details> measured as overlap, and a page that scrolls by itself while loading). tests/fake_chrome.js also
lays the real pages out in a simple way (one line per text, nothing drawn overlapping, closed sections given
their summary's place as Chrome gives them a place), so the layout rules run on every real page here too and
a self-check that measures hidden content fails there as it did on the Mac.
Stubbed here (only the Mac can check these): Chrome's real layout and drawing on the real pages: real widths
and line wrapping ("wider than the window", "cut-off text", "text under 12 px" measured, the round-2 layout rules
(text or labels drawn over other text or boxes, values cut off in inputs, squeezed columns, split
dates, tables out of their panel, result picture edges) on the real pages, broken pictures drawn as
broken; here a missing picture shows as a failed request, the screenshot is a stand-in picture, and
the result picture's slice is placed by the stand-in layout, not a real one), Chrome's real window inset and screenshot size (screens.py
measures both on the Mac), whether Chrome keeps localStorage between runs (the pages do not need
it), macOS bash 3.2 itself (the scripts are scanned for bash 4 and GNU-only features instead),
APFS habits other than letter case and folder identity, SQLite file names on APFS (C code is not
folded), Gatekeeper prompts, macOS fonts, the Mac's real speed.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MAC_TOOLS = ["bash", "sh", "env", "mkdir", "date", "df", "awk", "tee", "grep", "rm", "mktemp", "dirname", "cat",
             "sed", "ls", "git", "head", "tail", "wc", "sleep", "cp", "mv", "tr", "basename", "sort", "uniq", "cut", "cmp",
             "diff", "find", "chmod", "xargs", "touch", "od", "expr", "printf", "true", "false", "test", "id", "which"]
SYSTEM_BIN = "/usr/bin:/bin"   # the real tools, not wrappers this environment puts first on PATH
PROXY = "http://127.0.0.1:9"   # nothing listens there
PAGE_COUNT = 17


def find_python(version):
    for c in (shutil.which("python" + version), os.path.expanduser("~/.local/bin/python" + version),
              "/usr/bin/python" + version, "/usr/local/bin/python" + version):
        if c and Path(c).exists():
            return c
    return None


def py_version(py):
    return subprocess.run([py, "--version"], capture_output=True, text=True).stdout.strip()


def shim(tmp, py, name, node_path):
    b = tmp / ("bin-" + name)
    b.mkdir()
    for t in MAC_TOOLS:
        real = shutil.which(t, path=SYSTEM_BIN) or shutil.which(t)
        if real:
            os.symlink(real, b / t)
    # python3 starts with the APFS shim on its path, also when verify.sh sets PYTHONPATH
    (b / "python3").write_text('#!/bin/sh\nexport PYTHONPATH="%s${PYTHONPATH:+:$PYTHONPATH}"\nexec "%s" "$@"\n'
                               % (REPO / "tests" / "apfs_shim", py))
    (b / "uname").write_text('#!/bin/sh\nif [ "$1" = "-r" ]; then echo 24.1.0; else echo Darwin; fi\n')
    node = shutil.which("node") or "node"
    (b / "fake-chrome").write_text('#!/bin/sh\nNODE_PATH="%s" exec "%s" "%s" "$@"\n' % (node_path, node, REPO / "tests" / "fake_chrome.js"))
    for f in ("python3", "uname", "fake-chrome"):
        (b / f).chmod(0o755)
    return b


def snapshot(dst):
    """The folder as it would be committed: tracked and new files, without ignored ones, as one commit."""
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=str(REPO), capture_output=True,
                           check=True).stdout.decode().split("\0")
    src = dst.parent / (dst.name + "-src")
    for f in filter(None, files):
        p = REPO / f
        if p.is_file():
            (src / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, src / f)
    g = ["git", "-c", "user.name=dry-run", "-c", "user.email=dry-run@example.invalid", "-c", "init.defaultBranch=main"]
    subprocess.run(g + ["init", "-q"], cwd=str(src), check=True)
    subprocess.run(g + ["add", "-A"], cwd=str(src), check=True)
    subprocess.run(g + ["commit", "-qm", "dry run snapshot"], cwd=str(src), check=True)
    subprocess.run(["git", "clone", "-q", str(src), str(dst)], check=True)
    shutil.rmtree(src)
    return dst


def edit(path, old, new):
    s = path.read_text()
    if old not in s:
        raise SystemExit("canary edit failed: %r not in %s" % (old[:60], path))
    path.write_text(s.replace(old, new, 1))


def main():
    node_path = os.environ.get("FAKE_CHROME_NODE_PATH", "")
    if not node_path or not (Path(node_path) / "jsdom").is_dir():
        print("STOPPED: set FAKE_CHROME_NODE_PATH to a node_modules folder that holds jsdom")
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="dk-macdry-"))
    disk = tmp / "disk"      # everything the runs write goes here, and acts like APFS
    disk.mkdir()
    py9 = find_python("3.9")
    py_new = sys.executable
    if not py9:
        print("STOPPED: no Python 3.9 found")
        return 2
    b9, bnew = shim(tmp, py9, "39", node_path), shim(tmp, py_new, "new", node_path)
    base_env = {"PATH": str(b9), "HOME": str(disk), "TMPDIR": str(disk), "APFS_ROOT": str(disk), "LANG": "en_US.UTF-8",
                "CHROME": str(b9 / "fake-chrome"), "http_proxy": PROXY, "https_proxy": PROXY, "all_proxy": PROXY,
                "HTTP_PROXY": PROXY, "HTTPS_PROXY": PROXY, "ALL_PROXY": PROXY}
    clone = snapshot(disk / "consumer-decision-toolkit")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(clone), capture_output=True, text=True).stdout.strip()
    cases = []

    def record(name, ok, **info):
        cases.append(dict({"case": name, "ok": bool(ok)}, **info))
        print(("PASS " if ok else "FAIL ") + name, flush=True)

    def case(name, cmd, cwd, extra, expect_code, expect_text, refuse_text=()):
        env = dict(base_env, **extra)
        t0 = time.time()
        p = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=3600)
        out = p.stdout + p.stderr
        missing = [t for t in expect_text if t not in out]
        refused = [t for t in refuse_text if t in out]
        ok = p.returncode == expect_code and not missing and not refused
        record(name, ok, exit=p.returncode, expected_exit=expect_code, seconds=round(time.time() - t0, 1),
               missing_text=missing, unexpected_text=refused, tail=out.strip().splitlines()[-6:])
        if not ok:
            print("\n".join(out.strip().splitlines()[-40:]), flush=True)
        return out

    screens = ["python3", "scripts/screens.py"]
    out_dir = disk / "screens-out"

    # 1. the whole Mac script as the Mac would run it
    case("full run_on_mac.sh: %s, APFS-like disk, Mac tools only, dead proxy, Chrome page 87 px short"
         % py_version(py9), ["bash", "run_on_mac.sh"], clone, {}, 0,
         ["PASS one commit: " + head, "PASS no local changes", "PASS verify.sh", "17 pages checked, 0 failed",
          "PASS screens", "all passed"], ["FAIL"])
    rep_file = clone / ".mac-run" / "screens" / "report.json"
    rep = json.loads(rep_file.read_text()) if rep_file.is_file() else {}
    sizes = sorted({tuple(p["screenshot"]["png_size"]) for p in rep.get("pages", [])})
    record("window found for a 900 px page (987 px), every PNG 1440 x 900 after cropping the window shot",
           rep.get("window_height_for_900") == 987 and sizes == [(1440, 900)] and len(rep.get("pages", [])) == PAGE_COUNT
           and all(p["screenshot"]["cropped_from_window"] for p in rep.get("pages", [])),
           window=rep.get("window_height_for_900"), png_sizes=[list(s) for s in sizes], pages=len(rep.get("pages", [])))
    pages_with_requests = sum(1 for p in rep.get("pages", []) if p["measure"].get("requests", 0) > 0)
    record("the pages really ran: their own scripts called the server and the page check settled",
           pages_with_requests >= 12 and all(p["measure"].get("settled") for p in rep.get("pages", [])),
           pages_that_called_the_server=pages_with_requests)
    results = [p for p in rep.get("pages", []) if "result_png" in p]
    record("7 sample pages got a result picture: the result part was found and the picture is 1440 x 900",
           len(results) == 7 and all(p["result_screenshot"]["png_size"] == [1440, 900] and p["result_screenshot"]["focus"].get("shown")
                                     and (clone / ".mac-run" / "screens" / p["result_png"]).is_file() for p in results),
           result_pictures=[p["result_png"] for p in results])
    log = clone / ".mac-run" / "run.log"
    record("verify.sh ran all six steps on the Mac Python", log.is_file() and log.read_text().count("PASS  ") == 6
           and "Python 3.9" in log.read_text())

    # 2. newest Python, Chrome that gives the page the whole window and shoots only the page
    case("%s, Chrome with no inset and page-only screenshots" % py_version(py_new),
         screens + ["--out", str(out_dir), "--only", "home", "status", "policybook-store"], clone,
         {"PATH": str(bnew), "CHROME": str(bnew / "fake-chrome"), "FAKE_CHROME_INSET": "0", "FAKE_CHROME_SHOT": "page"},
         0, ["window 1440 x 900 gives the page", "3 pages checked, 0 failed"])

    # 3. output from an earlier run must not count
    (out_dir / "old.png").write_bytes(b"old")
    (out_dir / "report.json").write_text('{"ok": true, "pages": ["from an earlier run"]}')
    case("stale output removed before the run", screens + ["--out", str(out_dir), "--only", "home"], clone, {}, 0,
         ["1 pages checked, 0 failed"])
    stale = json.loads((out_dir / "report.json").read_text())
    record("no picture or report from the earlier run left", not (out_dir / "old.png").exists()
           and [p["page"] for p in stale.get("pages", [])] == ["home"])

    # 4. failures the scripts must report, not hide
    case("Chrome missing", ["bash", "run_on_mac.sh"], clone, {"CHROME": str(tmp / "nope")}, 2, ["FAIL chrome"])
    for mode, text in (("crash", "STOPPED: could not read what the browser drew"),
                       ("nodom", "STOPPED: could not read what the browser drew"),
                       ("noscript", "STOPPED: could not read what the browser drew")):
        case("Chrome %s" % {"crash": "crashes", "nodom": "returns an empty page", "noscript": "runs no script"}[mode],
             screens + ["--out", str(out_dir), "--only", "home"], clone, {"FAKE_CHROME_MODE": mode}, 2, [text])
    case("Chrome writes no screenshot", screens + ["--out", str(out_dir), "--only", "home"], clone,
         {"FAKE_CHROME_SHOT": "none"}, 2, ["STOPPED: screenshot failed"])
    case("Chrome writes a blank screenshot", screens + ["--out", str(out_dir), "--only", "home"], clone,
         {"FAKE_CHROME_BLANK": "1"}, 1, ["FAIL page home: screenshot is blank"])

    # 5. a checkout that is not the one commit, with a local change
    two = disk / "two-commits"
    subprocess.run(["git", "clone", "-q", str(clone), str(two)], check=True)
    (two / "NOTE.txt").write_text("extra\n")
    g = ["git", "-c", "user.name=dry-run", "-c", "user.email=dry-run@example.invalid"]
    subprocess.run(g + ["add", "NOTE.txt"], cwd=str(two), check=True)
    subprocess.run(g + ["commit", "-qm", "second"], cwd=str(two), check=True)
    with open(two / "README.md", "a") as f:
        f.write("\nlocal change\n")
    case("second commit and a local change are reported", ["bash", "run_on_mac.sh"], two,
         {"CHROME": str(tmp / "nope")}, 2, ["FAIL one commit: found 2 commits", "FAIL local changes", "FAIL chrome"])

    # 6. canaries: put faults into a copy and expect the check to catch each one
    can = disk / "canary"
    subprocess.run(["git", "clone", "-q", str(clone), str(can)], check=True)
    edit(can / "scripts" / "screens.py", 'base = "http://127.0.0.1:%d" % port', 'base = "http://localhost:%d" % port')
    case("canary: server address 'localhost' fails in Chrome (IPv6 first)", screens + ["--out", str(out_dir), "--only", "home"],
         can, {}, 2, ["STOPPED"])
    subprocess.run(["git", "checkout", "-q", "--", "scripts/screens.py"], cwd=str(can), check=True)
    with open(can / "site" / "haggle" / "haggle.js", "a") as f:
        f.write('\nthrow new Error("canary: script fault");\n')
    edit(can / "site" / "status.html", 'el("h2", {}, "Versions")', 'el("h2", {}, "Versions " + s.no_such_field)')
    (can / "site" / "recallcheck" / "samples" / "child-seat.png").unlink()
    edit(can / "site" / "returnby" / "returnby.js", 'else if (q.get("sample")) run({ sample: q.get("sample") });',
         'else if (q.get("sample")) run({ sample: q.get("sample") + "-gone" });')
    edit(can / "site" / "help.html", "</main>", "<p>" + chr(0x4E2D) + chr(0x6587) + "</p></main>")
    edit(can / "site" / "policybook" / "policybook.js", "  loadCoverage();\n  loadMerchants();", "  loadMerchants();")
    case("canary: page faults are caught (script error, undefined, missing picture, error box, CJK, stuck loading)",
         screens + ["--out", str(out_dir), "--only", "haggle", "status", "recallcheck-photo", "returnby-order", "help", "policybook"],
         can, {}, 1,
         ["FAIL page haggle:", "canary: script fault", "FAIL page status: broken text: undefined",
          "FAIL page recallcheck-photo: failed requests: /recallcheck/samples/child-seat.png 404",
          "FAIL page returnby-order:", "error box shown", "FAIL page help: CJK characters shown",
          "FAIL page policybook:", "still loading", "6 pages checked, 6 failed"])

    # the checker's own logic, with made-up layout (jsdom has none): cut-off text, screen-reader-only text,
    # text size, overflow and the result part's place
    node = shutil.which("node") or "node"
    nenv = dict(os.environ, NODE_PATH=node_path)
    def checker(name, root, expect_ok, expect_text):
        p = subprocess.run([node, str(root / "tests" / "measure_checker.js")], env=nenv, capture_output=True, text=True, timeout=120)
        ok = (p.returncode == 0) == expect_ok and all(t in p.stdout for t in expect_text)
        record(name, ok, exit=p.returncode, output=p.stdout.strip().splitlines()[-8:])
    checker("page self-check logic: cut-off text found, .sr-only text left out, 11 px text and focus part reported", clone, True,
            ["PASS cut-off text found in a normal box", "PASS sr-only heading left out of cut-off text",
             "PASS smallest drawn text size reported as 11 px", "PASS focus part found with its place"])
    can2 = disk / "canary2"
    subprocess.run(["git", "clone", "-q", str(clone), str(can2)], check=True)
    edit(can2 / "site" / "assets" / "app.js", "if (!shown(n) || visuallyHidden(n) || closedAway(n)) return false;",
         "if (!shown(n) || closedAway(n)) return false;")
    edit(can2 / "site" / "assets" / "app.js", "if (!shown(e) || visuallyHidden(e)) continue;", "if (!shown(e)) continue;")
    checker("canary: the round-1 checker (no .sr-only exclusion) is caught", can2, False,
            ["FAIL sr-only heading left out of cut-off text"])
    # text under 12 px, caught without a browser: the round-1 label size put back
    edit(can2 / "site" / "recallcheck" / "index.html", "font-size: 12px; line-height: 16px", "font-size: 11px; line-height: 16px")
    case("canary: the round-1 11 px label is caught by the text-size scan",
         ["python3", "-m", "unittest", "tests.test_site_style"], can2, {"PYTHONPATH": str(can2), "PYTHONDONTWRITEBYTECODE": "1"},
         1, ["recallcheck/index.html:14", "font-size: 11px", "FAILED"])
    # a result picture whose part is not on the page
    edit(can2 / "scripts" / "screens.py", '{"out": 500}, "out"),', '{"out": 500}, "no-such-part"),')
    case("canary: a result part that is not on the page fails the result picture",
         screens + ["--out", str(out_dir), "--only", "haggle-over-budget"], can2, {}, 1,
         ["FAIL page haggle-over-budget: result picture: #no-such-part not on the page"])

    # round-2 faults (seen in the result pictures of Mac round 2) put back
    can3 = disk / "canary3"
    subprocess.run(["git", "clone", "-q", str(clone), str(can3)], check=True)
    # Haggle printed the word "null" where an empty reason list was appended; the page check must fail it
    edit(can3 / "site" / "haggle" / "haggle.js",
         "function add(parent, ...kids) { for (const k of kids) if (k !== null && k !== undefined && k !== false) parent.append(k); }",
         "function add(parent, ...kids) { parent.append(...kids); }")
    case("canary: the round-2 'null' on the over-budget result is caught", screens + ["--out", str(out_dir), "--only", "haggle-over-budget"],
         can3, {}, 1, ["FAIL page haggle-over-budget: broken text: null", "1 pages checked, 1 failed"])
    # the same fault in any page state, found without a browser: an empty part handed straight to append
    edit(can3 / "site" / "haggle" / "haggle.js", 'add(box, reasonList("Why it is blocked"', 'box.append(reasonList("Why it is blocked"')
    case("canary: the round-2 'null' fault in the code is caught by the empty-part scan",
         ["python3", "-m", "unittest", "tests.test_site_nulls"], can3, {"PYTHONPATH": str(can3), "PYTHONDONTWRITEBYTECODE": "1"},
         1, ["haggle/haggle.js", "append(reasonList(", "FAILED"])
    checker("page self-check logic: round-2 rules (null, label over a box, text over text, input too narrow, squeezed column, "
            "split date, table out of its panel, result picture edge) find their faults and leave clean layouts alone", clone, True,
            ["PASS null printed as text found", "PASS label drawn over another box found", "PASS label in a rail beside the boxes not counted",
             "PASS text drawn over other text found", "PASS value wider than its input found", "PASS text squeezed to a word or two per line found",
             "PASS normal paragraph not counted as squeezed", "PASS date split across two lines found",
             "PASS text scrolled out of its box not counted as overlap", "PASS table sticking out of its panel found",
             "PASS picture start keeps off the line above the part"])
    # the same rules switched off one by one: each loss must show
    app = can3 / "site" / "assets" / "app.js"
    edit(app, "if (/^(null|undefined|true|false|NaN|\\{\\}|\\[\\])$/.test(tv)", "if (false")
    edit(app, "if (w > 2 && h > 2 && overlap.length < 8) overlap.push(lab(a.e)", "if (false) overlap.push(lab(a.e)")
    edit(app, "if (w > 2 && h > 0.3 * Math.min(", "if (false && w > 2 && h > 0.3 * Math.min(")
    edit(app, "if (over) inputCut.push(", "if (false) inputCut.push(")
    edit(app, "if (tops.size >= 3 && words / tops.size < 2.5", "if (false && tops.size >= 3")
    edit(app, "if (tops.size > 1 && splitTokens.length < 8)", "if (false)")
    edit(app, "for (const f of frags) if (f.top < safe && safe < f.bottom)", "for (const f of frags) if (false)")
    checker("canary: a self-check without the round-2 rules is caught, rule by rule", can3, False,
            ["FAIL null printed as text found", "FAIL label drawn over another box found", "FAIL text drawn over other text found",
             "FAIL value wider than its input found", "FAIL text squeezed to a word or two per line found",
             "FAIL date split across two lines found", "FAIL picture start keeps off the line above the part"])
    # the checker side: a layout list from the page must fail the page, and a picture must not start through a line
    case("checker turns every layout finding into a failure and keeps result pictures off a line of text",
         ["python3", "-m", "unittest", "tests.test_screens_layout"], clone, {"PYTHONPATH": str(clone), "PYTHONDONTWRITEBYTECODE": "1"},
         0, ["OK"])
    edit(can3 / "scripts" / "screens.py", "    problems += layout_problems(m)\n", "")
    case("canary: a checker that ignores the page's layout findings is caught",
         ["python3", "-m", "unittest", "tests.test_screens_layout"], can3, {"PYTHONPATH": str(can3), "PYTHONDONTWRITEBYTECODE": "1"},
         1, ["test_every_layout_list_fails_the_page", "FAILED"])

    # round-3 faults (Mac round 3): the self-check measured text inside closed <details>, which Chrome gives a place
    # but does not draw, and called it overlap on 9 pages; and two Recall Check pages scrolled by themselves on load
    checker("page self-check logic: closed sections, transparent text and a link parked off the page are left out, an open "
            "section's overlap and a scroll on load are still found", clone, True,
            ["PASS closed section: label over a box not counted", "PASS closed section: text over text not counted",
             "PASS closed section: summary still counted", "PASS closed section: input, squeezed text, split date and table not counted",
             "PASS closed section: a printed program value still found", "PASS open section: text over text still found",
             "PASS transparent text not counted", "PASS link parked off the page not counted",
             "PASS scroll started by the page while loading found, scroll after a click not"])
    can4 = disk / "canary4"
    subprocess.run(["git", "clone", "-q", str(clone), str(can4)], check=True)
    app4 = can4 / "site" / "assets" / "app.js"
    edit(app4, "if (!shown(n) || visuallyHidden(n) || closedAway(n)) return false;", "if (!shown(n) || visuallyHidden(n)) return false;")
    checker("canary: the round-3 self-check (closed sections measured) is caught by the made-up layout", can4, False,
            ["FAIL closed section: label over a box not counted", "FAIL closed section: text over text not counted"])
    # the same on the real pages: the stand-in Chrome gives closed sections a place, as Chrome does
    case("canary: the round-3 false overlaps come back on the real pages when closed sections are measured",
         screens + ["--out", str(out_dir), "--only", "haggle-over-budget", "fineprint", "policybook-store", "returnby-order", "recallcheck"],
         can4, {}, 1, ["FAIL page haggle-over-budget:", "text drawn over other text or a box", "FAIL page fineprint:",
                       "FAIL page policybook-store:", "FAIL page returnby-order:", "FAIL page recallcheck:"])
    subprocess.run(["git", "checkout", "-q", "--", "site/assets/app.js"], cwd=str(can4), check=True)
    edit(can4 / "site" / "recallcheck" / "recallcheck.js", 'function bringIntoView(id) { if (userActed) $(id)',
         'function bringIntoView(id) { if (true) $(id)')
    case("canary: a Recall Check page that scrolls by itself on load (the round-3 2 px strip) is caught",
         screens + ["--out", str(out_dir), "--only", "recallcheck-label"], can4, {}, 1,
         ["FAIL page recallcheck-label: page scrolled by itself while loading: #recog scrollIntoView"])

    # 7. checks that need no browser
    tracked = subprocess.run(["git", "ls-files"], cwd=str(clone), capture_output=True, text=True).stdout.split("\n")
    seen, clash = {}, []
    for f in filter(None, tracked):
        k = f.casefold()
        if k in seen:
            clash.append([seen[k], f])
        seen[k] = f
    record("no two committed paths differ only in letter case", not clash, clashes=clash[:5], files=len(seen))
    gnu = re.compile(r"declare -A|\$\{\w+(,,|\^\^)|\bmapfile\b|\breadarray\b|\|&|&>>|sed -i|readlink -f|date -d|grep -P|"
                     r"stat -c|\brealpath\b|\btimeout\b|\bnproc\b|sort -V|head -n -|xargs -r|-printf")
    hits = []
    for sh in ["run_on_mac.sh", "verify.sh"] + sorted(str(p.relative_to(clone)) for p in (clone / "eval").glob("*/check.sh")):
        for i, line in enumerate((clone / sh).read_text().splitlines(), 1):
            if gnu.search(line.split("#")[0] if not line.lstrip().startswith("#") else ""):
                hits.append("%s:%d" % (sh, i))
    record("shell scripts use no bash 4 or GNU-only feature (macOS has bash 3.2 and BSD tools)", not hits, found=hits)

    shutil.rmtree(tmp, ignore_errors=True)
    report = {"made_by": "tests/mac_dry_run.py",
              "checked": "the working tree, committed as one throwaway commit in a fresh clone (its hash is not the pushed one)", "python_full_run": py_version(py9),
              "python_newest": py_version(py_new),
              "stubbed": re.sub(r"\s+", " ", __doc__.split("Stubbed here")[1]).strip(), "cases": cases,
              "ok": all(c["ok"] for c in cases)}
    text = json.dumps(report, indent=1) + "\n"
    for path, name in ((str(tmp), "<dry-run temp>"), (str(REPO), "<repo>"), (os.path.expanduser("~"), "<home>")):
        text = text.replace(path, name)
    text = re.sub(r"/(?:root|home/\w+|Users/\w+)/[^\s\"']*", "<path>", text)
    text = re.sub(r"/tmp/[^\s\"']*", "<temp path>", text)
    (REPO / "evidence" / "mac-dry-run.json").write_text(text)
    print("dry run: %d/%d cases as expected" % (sum(c["ok"] for c in cases), len(cases)))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

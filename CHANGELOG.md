# Changelog

## 0.5.2 (unreleased)

### Security

- With `--proxy-from-env`, a host that cited could not resolve itself was handed to the proxy unchecked. It is now refused. Where only the proxy can resolve names, every source comes back `broken` with "could not be resolved".
- A source that failed to load was looked up on the Wayback Machine with its full URL, so a user name, password or token in it reached archive.org. The lookup now sends only the scheme, host, port and path.
- The address of the connected socket is checked again before the request is sent, in case a later Python stops using the hook that the address check relies on.
- New cache directories are created with mode 0700, and a cache directory that another user owns, or that its group or others can write to, is ignored.

### Changed

- No retry starts that could end more than 60 seconds after the first attempt at a URL, and a host that fails 3 fetches in a row is skipped for the rest of the run. HTTP 429 does not count as a failure, so those claims stay `snippet_only`.
- `bench/run.py` also prints the tier of every claim by label, recall counting `unsupported` alone with its interval, and two baselines on the same claims (flag everything; flag unless the claim is a verbatim substring of the page). The README first screen and Results state them, including that the verbatim baseline's recall is higher.
- CI also runs the tests on Python 3.14.
- README, `.claude/CLAUDE.md` and `docs/decisions.md` said the sous marketplace installs this repository at a pinned commit. It does not: sous `main` ships its own copy, `plugins/cited` at 0.5.0. The docs now say so.
- README: the tier table said any HTTP 403 gives `snippet_only`. It does only for the sites on the built-in list; a 403 from another site is `broken`. The table now says so.
- The plugin manifest no longer lists `fact-checking` as a keyword: cited checks containment, not truth.

### Fixed

- A run that checked no claims (an empty claims file, or a draft where no link had a claim attached) exited 0 and its certificate read "Every claim was quoted from its cited source". It now exits 5 and the certificate reads "Nothing was checked".
- Drafts that cite with numbered markers and a Sources list, footnotes or reference-style links yielded no claims. The extractor now resolves those to their URLs.
- A claim cited with a grouped marker (`[1, 2]`, `[1-3]`) was not extracted, so a certificate could say "Every claim was quoted" and never mention it. It is now checked against each source the marker lists, and one that supports it is enough. A claim whose number has no URL in the Sources list is reported as `unverified` instead of being left out, and a marker after the full stop (`It rose.[1]`) goes with the sentence before it.
- A claim came back `verified` when its number matched only footnote markers (`12` against `1,2`), another currency (`€40 million` against `$40 million`) or the opposite sign (`5%` against `-5%`). A comma now joins digits only as a thousands separator, and a number the page writes only with another currency symbol or sign is reported as not on the page.
- A claim assembled from phrases in different parts of a page came back `verified`. The quoted score now counts only word sequences found in one passage, and a name that is on the page but not near that passage sends the claim to `low_match`. Benchmark after the change (`python3 bench/run.py`): 11 of 15 absent claims flagged (was 10), 6 of 14 supported claims flagged (was 5).
- A true claim came back `unsupported` when the page was minified HTML (text of adjacent table cells, list items, headings and paragraphs was joined with no space), used the possessive of a name (`Sequoia's` against `Sequoia`), or wrote a number as `15 per cent`, `0.50` or `.5`.
- A response sent with `Content-Encoding: gzip` despite `Accept-Encoding: identity` had its compressed bytes scored as page text. It is now `unverified`.
- `--timeout` did not bound a request: a server sending its headers one byte at a time held a fetch open for as long as it kept sending (`test_trickled_headers_are_cut_off_by_the_total_timeout`). A timer now shuts the request's sockets down at the timeout.
- A page declaring `charset=undefined` or `charset=idna`, in its Content-Type or a `<meta>` tag, raised `UnicodeError` out of `fetch_page`. Those codecs now fall through like an unknown charset.
- With `--proxy-from-env`, a percent-escaped host (`https://%31%32%37.0.0.1/`) passed the address check and was sent to the proxy as `CONNECT 127.0.0.1:443`. Hosts containing `%` are refused in every mode.

## 0.5.1

### Added

- Listing metadata: a homepage and the required programs in the SKILL.md frontmatter, and a Gemini CLI extension manifest, `gemini-extension.json` (0783cad).
- `docs/decisions.md` records the design decisions, and the README has a component diagram (a75145d).
- `cited` with no arguments prints a 4-line start (two forms and the sample draft) instead of an argparse error. Exit code stays 2.
- When every source fails and `HTTPS_PROXY` or `HTTP_PROXY` is set, cited says on stderr that it ignores the proxy by default and names `--proxy-from-env`. Before, it only said "find a working source".
- `bench/`: 29 hand-labelled claims against the recorded RFC 2606 page and `bench/run.py`, which prints recall and false-positive counts offline. `tests/test_bench.py` pins the numbers.
- `hosted/`: an optional demo lane. `CITED_DEMO_MAX_CLAIMS=N` (unset means off) lets a visitor make a certificate with no access code for a draft of at most N claims; the page is labelled "Demo certificate". Requests with a code are unchanged.
- `docs/examples/`: a sample draft, its certificate, JSON report and PNG preview, regenerated by `docs/examples/render.sh`.
- `hosted/DEPLOY-RUNBOOK.md`: the owner's deploy steps and first-preview checklist.

### Changed

- The docs called this repository the only copy of cited, installed by the sous marketplace at a pinned commit (2e5552b). That was wrong: see 0.5.2.
- Agent harness: `.claude/CLAUDE.md` (it moved from the repo root, where `claude plugin validate --strict` fails on it), `.brigade/config.yaml` gates, and a fast-gates hook that runs on bash 3.2 (5d45401, 1082c3a, cb40f2c).
- CI installs Claude Code 2.1.322 for `claude plugin validate --strict`. 2.1.337 fails `--strict` on the `bin/` folder (cb40f2c).
- README: the first screen says what cited is, who it is for, the benchmark number with its interval, and one command (07ec0f8, bd29727).
- CI: workflow actions are pinned to full commit shas (same majors: checkout v7, setup-python v7, setup-node v7).
- `bench/run.py` also prints 95% bootstrap intervals over claims for recall and precision (2000 resamples, seed 0).
- `hosted/`: pages and certificates carry an inline favicon (the CSP now allows `img-src data:`), the landing page has a meta description, and 404 pages link back to the form.
- `hosted/`: with `CITED_PAYMENT_LINK` unset, Buy links are hidden instead of pointing at a `STRIPE_PAYMENT_LINK_TODO` placeholder.

### Fixed

- Removed a duplicated `Fixed` block under 0.5.0.

### Removed

- The hosted web app moved to [OrenSegal/cited-hosted](https://github.com/OrenSegal/cited-hosted) with its history: `hosted/`, `api/index.py`, `vercel.json`, `tests/test_hosted.py` and `tests/test_recheck.py`. A plugin install no longer copies them: Claude Code 2.1.322 installed 84 files at fdb80a7 and installs 73 after the move (temporary HOME, `find . -type f | wc -l` in the install path). `python -m pytest tests -q`: 299 passed before, 231 after; the 68 hosted tests pass in cited-hosted.

## 0.5.0

### Added

- Markdown drafts as input: `cited draft.md` finds every inline link, works out which claim each one supports, and checks those pairs. Links with no claim attached (a bare "here", a bibliography entry, a relative path) are listed, never fetched, and never fail the run. `--extract-only` prints the pairs without touching the network. In `--json`, results gain `line` and `bucket`, and the report gains a `draft` object.
- `--certificate PATH` writes an HTML certificate of the run, for a draft or a claims file.
- The extractor (`extract.py`), its regression tests and the certificate (`certificate.py`) come from receipts by Oren Segal (MIT), a standalone tool that turned prose with links into claim/source pairs and wrote a certificate. receipts' own fetcher, tiering and specifics audit were not ported: cited's `safe_fetch`, `check_source` and specifics check already cover them.
- `hosted/`: a stdlib web front end, deployable as a Vercel Python function (`api/index.py`, `vercel.json`). A free link check (dead and redirected sources, first 25 links, nothing stored) and a certificate gated by single-use access codes, stored locally or in Supabase Storage and served at `/c/{id}`. See `hosted/README.md`.
- Bare URL citations: the extractor also reads a URL after a claim (including in a bracketed tag such as `[S: https://...]`), a table row whose cell is a URL (the claim is the row's first prose cell), and a scheme-less `(domain.tld/path)` reference, which gets `https://` and says so in its reason. Found on real research notes, which cited with these and extracted to zero pairs. Each bare URL's claim is the clause nearest it (split at ';', sentence ends and table cells), not the whole sentence, so a sentence citing three sources is no longer checked whole against each.
- Hosted certificates run as polled jobs (each visit to `/c/{id}` checks batches within a time budget), with a per-address rate limit on `POST /check`, web page URLs as drafts, a private delete link, `hosted/recheck.py` for the 30-day re-check, and an unverified Stripe webhook that mints access codes.
- `verify_claims.check_entries` runs the check for a list of entries and returns the report rows; `main()` uses it. `certificate.render` takes `footer_link`, which signs the footer "Checked by cited" with a link. `safe_fetch.fetch_page` takes `keep_body`, which returns the raw body in `extra`.

### Changed

- The certificate leads with the verdict, a tally of tiers, and claims grouped by tier, and follows the reader's light or dark setting. A Wayback verdict note joins its parts with a semicolon instead of a dash.

### Fixed

- A number in a quoted claim now has to sit near a word the claim puts next to it. `"founded in 2022"` on a page that says 2019 and mentions 2022 elsewhere came back `verified`, and so did swapped percentages. Both are now `low_match`.
- `$15.0 million` no longer counts as missing against `$15 million`, and the first word of a later sentence ("Moreover") no longer counts as a missing name.
- `--proxy-from-env` fetches no longer come back short behind Claude Code's sandbox proxy. urllib always sent `Connection: close`, and the proxy dropped the tail of the body when the server closed; proxy mode now asks to keep the connection open. The direct path is unchanged.
- The evals measure the skill text: `invalid-claims-file` needs a real `cited` run on a claims file and fails with the plugin absent, `catch-fabricated-citation` runs offline against recorded pages and checks the disclosed tally, and `cited:check` passes `--proxy-from-env` in a sandbox.

## 0.3.1

### Changed

- `cited --help` lists the exit codes and the `Retry-After` cap.
- Page decoding and text extraction moved to `page_text.py`, and retries, caching and the Wayback lookup to `fetcher.py`. Behavior is unchanged.
- The README tier table, exit codes, option defaults and JSON example, and the blocked networks in SECURITY.md, are checked against the code by `tests/test_docs.py`.
- `/cited:check` runs `${CLAUDE_PLUGIN_ROOT}/bin/cited` when `cited` is not on PATH, instead of searching the filesystem for the script.
- The `catch-fabricated-citation` eval graders match the namespaced skill name and a real `cited` run by name or path, and no longer count `cited --help` or `which cited` as a run.

## 0.3.0

### Security

- The fetcher no longer reaches internal addresses. Only `http` and `https` are fetched; `file:`, `ftp:` and `data:` URLs (which were read before) are refused. Loopback, private, link-local, cloud-metadata, CGNAT, multicast and reserved addresses are refused for IPv4 and IPv6, including IPv4-mapped and NAT64 forms, decimal, hex and short IP spellings, hostnames that resolve to such an address, and redirects to any of them. The check runs on the address actually connected to, so DNS rebinding does not get around it. `--allow-host`, `--allow-private-addresses` and `--proxy-from-env` relax it explicitly. SECURITY.md lists what is and is not enforced.
- Redirects (5), response size (5 MB) and total time per request are capped. Compressed responses are not requested.
- The Wayback snapshot URL is checked like any other URL.

### Fixed

- A page cut off at the size cap was reported `unsupported` when the claim was in the unread part. It is now `unverified`.
- A page in an unknown or wrong charset was reported `broken`. Bodies are decoded from the header, then the page's own `<meta charset>`, then UTF-8 or cp1252.
- Deeply nested HTML or JSON-LD crashed the run with `RecursionError`.
- Wayback captures were fetched with the archive's toolbar wrapper, so an archived PDF was read as a short HTML page and the claim reported `unsupported`. Captures are now fetched raw (`id_`), archived PDFs come back `unverified`, and captures of error pages are not used.
- An invalid claims file produced a traceback.

### Added

- `unverified` tier for sources that were never checked: PDFs and other binary files, thin pages, truncated pages, and `--offline` cache misses. It blocks only under `--strict`.
- Input validation that lists every problem in the claims file and exits 2 before fetching anything. `-` reads from stdin.
- Documented exit codes: 0 ok, 1 blocking, 2 usage or input error, 3 offline cache miss, 4 internal error, 130 interrupted.
- `--json`: a versioned report (`schema_version` 1), documented in the README.
- `--cache DIR` and `--offline` for reproducible runs and CI.
- Concurrency (`--concurrency`), a per-host delay (`--per-host-delay`), retries with backoff that honor `Retry-After` (`--retries`), and one fetch per distinct URL.
- `--timeout`, `--max-bytes`, `--max-redirects`, `--no-wayback`, `--version`.
- `bin/cited`, on PATH when the plugin is enabled, and the `/cited:check` command.
- A `claude plugin eval` suite under `evals/` (not run in CI).
- Offline end-to-end tests that cover every tier over real HTTP against a local fixture server.
- CI on Python 3.10 to 3.13 with ruff and shellcheck, and `claude plugin validate --strict` on the manifest, marketplace, commands and skills. Dependabot, issue and PR templates, code of conduct.

## 0.2.0

- Renamed from verify-before-ship to cited. The old GitHub URL redirects.
- Now a valid Claude Code plugin: `.claude-plugin/plugin.json`, with the skill at `skills/cited/`.
- The script and references moved with the skill to `skills/cited/scripts/` and `skills/cited/references/`.
- CI runs `claude plugin validate`.

## 0.1.0

- Containment check with tiers `verified`, `low_match`, `snippet_only`, `unsupported`, `broken`.

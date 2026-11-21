# Final review: governed-projects-security-repairs (2026-11-21)

**Work item:** `governed-projects-security-repairs`
**Subject:** `a64d189..dda9466` (12 contiguous commits, every one with
`Work-Item: governed-projects-security-repairs`)
**Review point state:** CLOSED (operator-resolved, see Closing). The
closure round's Claude `tdc-security-reviewer` participant was first NOT
OBTAINED and was then obtained in a new session (see Closure round
addendum). Every ledger finding is repaired.

## Contract

- The operator's security-repair rows for tdcweb: P10.1 public locations
  list never returns inactive rows; P10.2 `wsgi.py` binds loopback and arms
  the debugger only with `FLASK_DEBUG=1`; P10.3a production refuses missing,
  short, placeholder or `.env.example` secrets, has no literal fallbacks and
  is the default for an unset or unknown `FLASK_ENV`; P10.3b remove the
  unused Nuxt `cookieSecret`; P10.4 CORS origins per configuration, no
  credentialed CORS; P10.5 CSP and HSTS in the production vhost (CSP unset
  for `/trullo`) and the configtest fix; P10.6 document the revalidate
  prefix over-invalidation. Plus the documentation pass and the correction
  of stale agent contracts on both harnesses.
- No spec or plan governs the work item; the implementation reports'
  row-by-row proofs are the acceptance matrix.
- SECURITY DOMAIN INTERSECTION: YES. Participants: `tdc-code-reviewer` and
  `tdc-security-reviewer`, each on Claude (native `Agent`) and Codex (code
  eye through the governed `codex-review` launcher; security reviewer
  through the governed read-only Codex child).
- Credential handling: the removed side of five lines at the base held the
  dev MySQL password. The Codex code eye's initial packages were split
  (`a64d189..a2a2ea2`, `929975c..d034040`) so that no package body carried
  those hunks; `929975c` and `3373c6d` were reviewed by their other paths
  and by the code at head. No participant reported a sighting.

## Rounds

| Round | Range | Claude `tdc-code-reviewer` | Codex `tdc-code-reviewer` | Claude `tdc-security-reviewer` | Codex `tdc-security-reviewer` |
|---|---|---|---|---|---|
| INITIAL | `a64d189..3373c6d` | CHANGES_REQUESTED | CHANGES_REQUESTED | CHANGES_REQUESTED | CHANGES_REQUESTED |
| CLOSURE | `3373c6d..81fe833` | APPROVED | CHANGES_REQUESTED (L6 only) | NOT OBTAINED (obtained later, below) | CHANGES_REQUESTED (L6 only) |
| CLOSURE (late participant) | `3373c6d..dda9466`, candidate `8d539f9` | n/a | n/a | APPROVED | n/a |

The closure round's Claude security participant could not be launched: its
contract changed in `81fe833`, Fleet wrote the new projection, and the
headless orchestrating session could not load it (`agent launch REFUSED ...
has not loaded it yet. Run /reload-plugins`). No generic agent was
substituted.

## Frozen finding ledger and dispositions

| # | Finding (sources) | Disposition |
|---|---|---|
| L1 | Production vhost sent `/api/auth/**` and `/api/revalidate` to Flask: the generic `<Location /api/>` came last and a later matching `<Location>` overrides an earlier one (Codex code, Codex security) | Fixed in `81fe833`: generic block first; `backend/tests/test_apache_vhost.py` (3 passed; red with the `3373c6d` and `a64d189` vhosts); private Apache with sentinel upstreams and with the real Nuxt build + Flask shows BFF paths on Nuxt (zod 400 on login) and Flask paths on Flask, candidate vhost on Flask; runbook, contracts and twins corrected. Closed by every closure participant that ran |
| L2 | P10.5 proof was an agent-written summary only (all four) | Fixed: tool output recorded (configtest base exit 1 / candidate and repair exit 0, per-path headers, `/trullo` negative control). Closed |
| L3 | No real browser check of the CSP; exemption did not hold (all four) | Fixed: built candidate behind the private Apache, Playwright + Chrome 1920x1080, 6 routes + client navigation, 0 violations; positive control 2 violations under CSP, 0 without. Exemption withdrawn. Closed |
| L4 | P10.2 / P10.3a lacked real-process proof (Codex code) | Fixed: real `python wsgi.py` (127.0.0.1, debugger only with `FLASK_DEBUG=1`) and real `gunicorn "app:create_app()"` (four weak cases refused, exit 3, key named, no value logged; strong secrets serve); mutated copy reverses every result. Closed |
| L5 | Reload test left `create_app` bound to a stale `ProductionConfig` (Codex code) | Fixed in `81fe833`: test runs in a fresh interpreter; red-before reproduced (`DID NOT RAISE`), green after, fails on a reintroduced literal fallback. Closed |
| L6 | Playbook and runbook described a catch-all `/api` `devProxy` (Codex code) | Partly fixed in `81fe833`; closure round (Codex code, Codex security; Claude code as non-blocking) found five more passages plus `README.md:28`. Fixed in `dda9466` (operator decision 17: small repair named and measured); structural check: `devProxy` mentions in the three files go from 8 at `81fe833` to the 2 that explain why no catch-all exists |

## Observations (non-blocking) and dispositions

- `tdc-testing` skill sample `create_app('testing')`: fixed in `81fe833`.
- `docs/plans/pdp-v3.md:316` lists `NUXT_COOKIE_SECRET`: closed, dated
  historical record.
- Static `/_nuxt/` and `/favicon.ico` proxied to Nuxt: deferred to
  `docs/TECH_DEBT.md` TD-019 (first production deploy).
- `dev.sh` / `devServer.host` bind `0.0.0.0`: deferred to TD-020 (operator
  decision).
- Long low-entropy secrets pass `validate()`: closed, not a row requirement.
- `.env.example` absent disables the equality check: closed, every example
  secret also carries a placeholder marker.
- TipTap `<style>` vs `style-src 'self'`: deferred to TD-021.
- Playbook still says nginx elsewhere (pre-existing, outside the ledger):
  the two passages L6 touched now say Apache.

## Evidence executed

- Backend pytest at the `81fe833` bytes: 91 passed, exit 0 (88 at
  `3373c6d`); frontend vitest 86 passed at `3373c6d`, frontend unchanged
  since.
- Apache, browser, process, reload and devProxy captures as listed in the
  ledger; each bound to the committed bytes by sha256 (vhost, repair diff,
  new test file) with frontend, `backend/app` and `wsgi.py` unchanged since
  `3373c6d`.
- Checkout comparison: the Codex code launcher reported `SUBJECT_GUARD:
  UNCHANGED` in both rounds; the orchestrator's before/after snapshot of
  status, worktrees, other refs, git config and hook files is unchanged
  apart from its own branch commits.

## Declared gaps

- The production host (real TLS, the live `/trullo` service, `curl -I` on
  the public domain) is an operator step at first deploy.
- A location detail page and database images were not exercised: the dev
  database returns no active location.

SIMPLIFICATION / REMOVAL: Remove the obsolete `devProxy` routing descriptions (done in `dda9466`)
REPAIR EXECUTION: SMALL BATCH (initial round); DIRECT INTEGRATION (closure round, L6)

## Closure round addendum: Claude `tdc-security-reviewer`

Obtained in a new session with the current projection, on the closure brief
plus the L6 second commit `dda9466` and its evidence. Verdict: APPROVED.
All six ledger findings closed on valid, candidate-bound evidence; no
material regression. It re-ran the three vhost tests (pass at head, ordering
check fails with the `3373c6d` vhost) and a synthetic reload probe
reproducing the L5 red. Non-blocking observations, closed or left as
advisory: residual `devProxy` wording in `frontend/.env.example:7`,
`docs/plans/pdp-v3.md:134`, dated spec/plan records and two code comments
(all present before this work item; not ledger findings); a playbook sample
comment citing "see section 6" where the named proxies are not listed.
A secret-guard warning on two evidence lines (`SECRET_KEY:` label followed
by `serving=no/yes`) was traced to a false positive: no value is present.

CLOSURE: OPERATOR-RESOLVED (authorisation "Correggi e chiudi tu
(Recommended)", operator decision 17, for the `dda9466` repair)

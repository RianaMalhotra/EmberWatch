# Final demo and handoff — EmberWatch

Team Ash Detectives · ECE444 · Milestone 6 · Issue [#62](https://github.com/RianaMalhotra/EmberWatch/issues/62)

This guide is a reproducible walkthrough, release checklist and team-reported record of the completed final demo (Nov 30, 2026). EmberWatch is an educational decision-support prototype, not an emergency alert service.

## 1. Start here

- [Live application](https://ember-watch-xi.vercel.app/) and [README](../README.md): overview, architecture diagram, API reference and local setup.
- [Requirements](requirements.md) and [acceptance traceability matrix](acceptance-traceability.md): original criteria, evidence and remaining gaps.
- [Component interfaces](component-interfaces.md), [database setup](database.md), [deployment runbook](deployment-vercel-render.md).
- [Detection provenance](detection-data-provenance.md), [environmental sources](environmental-data.md), [risk model](risk-model.md), [threshold evaluation](threshold-backtest.md).
- [CI and testing](testing-ci.md), [integration verification](sprint6-integration-verification.md), [map performance](map-performance.md), [failure handling](failure-handling.md), [monitoring and security](monitoring-and-security.md), [reporting](reports.md).

## 2. Architecture and deployment

```mermaid
flowchart LR
  F[NASA FIRMS] --> I[Scheduled ingestion]
  W[Open-Meteo] --> I
  I --> D[(Supabase PostgreSQL / PostGIS)]
  D <--> A[Flask API / Render]
  A <--> U[React / Vite / Leaflet on Vercel]
  U --> S[Supabase Auth]
  A --> S
  A --> R[Risk scoring]
```

Use the README and deployment runbook for exact environment variables, migrations and local startup. Keep database credentials, staff credentials and salts server-side. Verify the frontend and backend deployed revisions independently; documentation-only or frontend-only changes may not trigger a backend build. Render auto-deploy was observed set to On Commit on Nov 28; the maintainer confirmed automatic deployment on commits to `main` on Nov 29.

## 3. Demonstration script (suggested 8–10 minutes)

| Step | Action and narration | Expected evidence |
| --- | --- | --- |
| 1 (1 min) | Open the live homepage and Explore map. Explain that satellite observations are not confirmed active fires. | Map loads, timestamps and freshness are visible; capture deployed URL and date. |
| 2 (1 min) | Select a monitored area and a detection; switch age filters and detection-density heatmap. | Area and observation details are distinct; heatmap represents detection density, not severity. |
| 3 (1 min) | Toggle 50 km risk zones; inspect environmental factors, score and coverage. | Risk is a weighted index; missing inputs and incomplete scores are labelled. |
| 4 (1 min) | Use historical records with a known region and UTC date range. | Results respect the chosen filters; an empty range is clearly identified. See [history API](detection-history-api.md). |
| 5 (2 min) | On a test environment, submit a clearly labelled test report; sign in as authorized staff, review it, and inspect audit history. Try protected access without staff authorization. | New report is unverified; authorized moderation works and unauthorized access is refused. Do not expose tokens or real reporter data. |
| 6 (1 min) | Open Understand Risk, Investigation Lab and Forecast; vary a simulated input or play historical observations. | Educational experiments and weather similarity are distinct from live wildfire probabilities. Story #8 early-warning alert simulation is deferred, not demonstrated as implemented. |
| 7 (1 min) | In a local or staging browser, block an API request using developer tools, then restore it and retry. | Clear error/retry state; no fabricated observations. Do not disrupt production. |
| 8 (1 min) | Show CI, acceptance matrix and known limitations. | Link exact commit, workflow runs, demo evidence and unresolved gaps. |

If a feature is unavailable, record the actual result and use a clearly labelled local fixture or prior recording rather than claiming a successful live demo.

## 4. Reproduce quality evidence

Follow the [README test commands](../README.md#tests-and-verification) and [CI guide](testing-ci.md). From the repository root, with the documented dependencies installed:

```bash
(cd backend && python -m pytest -q)
python -m pytest tests -q
(cd frontend && npm ci && npm test -- --run && npm run lint && npm run build)
python scripts/smoke_check.py https://<backend-host> --frontend-origin https://<frontend-host>
```

Replace the placeholder hosts before running the smoke check. Use the actual CI workflow for the authoritative coverage gate and database integration setup. Record skipped tests and their reasons. Mocked tests do not establish production connectivity.

## 5. Known limitations and security

- The risk index and thresholds are provisional; NDVI is unavailable, and incomplete/stale inputs must be disclosed.
- FIRMS observations may be delayed or represent other heat sources; historical observations are not current fires.
- Forecast similarity is not calibrated wildfire probability. Historical playback and weather experiments are not the deferred early-warning alert simulation (#8/#55).
- Reporting is not an emergency service; staff authorization, audit history and rate limiting must be checked against the deployed configuration. Shared IPs may share a report limit.
- Security hardening and least-privilege migration work in [#119](https://github.com/RianaMalhotra/EmberWatch/pull/119) has been merged; production deployment and migration status must still be verified separately. Do not rotate production database credentials or apply migrations as part of this documentation PR.
- Requirements updates in [#120](https://github.com/RianaMalhotra/EmberWatch/pull/120) and usability changes in [#115](https://github.com/RianaMalhotra/EmberWatch/pull/115) must be reconciled with the final release after review.

## 6. Team handoff

Use the [project board](https://github.com/users/RianaMalhotra/projects/1), [merged PR history](https://github.com/RianaMalhotra/EmberWatch/pulls?q=is%3Apr+is%3Amerged) and milestone reports for individual contribution evidence. All four team members' contribution and handoff confirmations were reported complete by the project lead on Nov 30, 2026. Do not infer hours or individual credit from commit counts.

## 7. Final release sign-off

- [ ] Merge approved final PRs; record final main SHA and CI links.
- [x] Record Vercel and Render live revisions and smoke-check results for `3ee55b6` (Nov 28).
- [x] Verify Render automatic deployment on commits to `main` (maintainer confirmed Nov 29, 2026).
- [ ] Repeat smoke checks after subsequent production revisions.
- [ ] Verify production reporting and staff authorization without exposing secrets.
- [ ] Reconcile acceptance matrix snapshot and production caveat with current evidence. README records manual reporting/moderation verification on Nov 26, while the older matrix caveat says it was not live; retain historical evidence but clearly label the current status after verification.
- [x] Complete the demo above (all eight steps passed, team-confirmed Nov 30, 2026).
- [ ] Attach demo recording or screenshots with date and commit.
- [ ] Confirm final requirements changes and known gaps. Team contribution/handoff confirmations completed Nov 30, 2026.
- [ ] Link the final milestone report, demo evidence and reviewed documentation in issue #62; close only after acceptance criteria are satisfied.

| Evidence | Final value (fill at sign-off) |
| --- | --- |
| Main commit / CI run | Pending |
| Vercel revision / Render revision | Both `3ee55b6` (Nov 28, maintainer-reported) |
| Smoke check / staff verification | 7/7 smoke checks passed Nov 28; prior staff verification Nov 26; final-release staff recheck pending |
| Demo recording / screenshots | All eight demo steps passed (team-confirmed Nov 30, 2026); recording/screenshots and exact demo revision not supplied |
| Final milestone report / contribution confirmation | Final milestone report pending; all four team members' contribution/handoff confirmations reported complete Nov 30, 2026 |

## 8. Evidence reconciliation — November 28, 2026

Prior production verification is recorded in [Sprint 6 integration verification](sprint6-integration-verification.md#production-verification--november-26-2026). The acceptance matrix now labels the pre-redeployment caveat as historical. The following deployment evidence records the Nov 28 baseline; repeat checks after subsequent production changes.

### Deployment verification — November 28, 2026 (maintainer-reported)

| Evidence | Recorded result |
| --- | --- |
| Render revision | `3ee55b6` (then-current `main`); manual deployment succeeded at 6:10 p.m. Toronto time in 59 s |
| Vercel production revision | `3ee55b6` |
| Smoke check | 6:19 p.m. Toronto time; **7/7 passed** |
| Individual checks | Service health, database connectivity, detections (5/5), risk areas (13), freshness, allowed-origin CORS, denied-origin CORS |

```bash
python scripts/smoke_check.py https://emberwatch-ccub.onrender.com --frontend-origin https://ember-watch-xi.vercel.app
```

Render settings showed On Commit, but recent deployment entries showed Manual. On Nov 29, 2026, the maintainer confirmed automatic deployment on commits to `main` is working; exact trigger run and build-filter configuration were not supplied. This evidence is specific to `3ee55b6`; repeat smoke checks after subsequent production revisions. The results were supplied by the project maintainer, not independently rerun for this documentation update.


| Integration PR | Status at review | Merge time (UTC) |
| --- | --- | --- |
| [#115](https://github.com/RianaMalhotra/EmberWatch/pull/115) | Merged | 2026-11-29T20:37:14Z |
| [#119](https://github.com/RianaMalhotra/EmberWatch/pull/119) | Merged | 2026-11-29T00:52:28Z |
| [#120](https://github.com/RianaMalhotra/EmberWatch/pull/120) | Merged | 2026-11-28T23:26:53Z |

### CI evidence for the earlier PR #121 revision

Commit: `4070a02bc5a67a8ec114e7bd0053fda0d1f00216`. These results do not certify subsequent documentation commits.

| Workflow | Status / conclusion | Evidence |
| --- | --- | --- |
| Dependency security | completed / success | [Commit checks](https://github.com/RianaMalhotra/EmberWatch/commit/4070a02bc5a67a8ec114e7bd0053fda0d1f00216/checks) |
| FIRMS full-stack integration contract | completed / success | [Commit checks](https://github.com/RianaMalhotra/EmberWatch/commit/4070a02bc5a67a8ec114e7bd0053fda0d1f00216/checks) |
| EmberWatch Tests | completed / success | [Commit checks](https://github.com/RianaMalhotra/EmberWatch/commit/4070a02bc5a67a8ec114e7bd0053fda0d1f00216/checks) |
| PostGIS database integration | completed / success | [Commit checks](https://github.com/RianaMalhotra/EmberWatch/commit/4070a02bc5a67a8ec114e7bd0053fda0d1f00216/checks) |

### Final demo execution record

Record actual outcomes as Pass, Fail, or Not run; attach dated screenshots or recording timestamps. Do not mark a step passed solely because it appears in the script.

### Final demo execution record

All eight demo steps were confirmed as passed by the team on
November 30, 2026.

**Demo walkthrough recording:** [Watch the full EmberWatch demonstration](https://drive.google.com/file/d/1b1S5S2grlLInoEdqOFcxHY7ExbXkVLNI/view?usp=sharing)

The recording will serve as consolidated visual evidence of the
final application walkthrough.

| Demo step | Final execution |
| --- | --- |
| 1. Homepage and freshness | Pass |
| 2. Detection selection and heatmap | Pass |
| 3. Risk explanation and missing inputs | Pass |
| 4. Historical records and empty results | Pass |
| 5. Reporting, staff moderation and authorization | Pass |
| 6. Investigation Lab and Forecast (excluding deferred #8) | Pass |
| 7. Failure and recovery in test environment | Pass |
| 8. CI and limitations walkthrough | Pass |

**Verification status:** All steps were team-confirmed on
November 30, 2026. The walkthrough recording provides
supplementary evidence for the demonstrated workflows.

### Team confirmation

| Member | Contribution summary and handoff confirmation |
| --- | --- |
| Riana Malhotra | **PRs created (36):** #14, #15, #16, #32, #33, #34, #35, #40, #41, #42, #70, #71, #72, #78, #80, #81, #82, #83, #84, #85, #86, #87, #91, #92, #96, #97, #98, #104, #107, #108, #109, #110, #112, #113, #115, #121. <br><br> **Closed assigned issues (15):** #2, #4, #12, #20, #22, #29, #30, #43, #46, #50, #53, #58, #62, #63, #95. <br><br> **Confirmed** — Individual contribution summary and outstanding handoff ownership reviewed (reported Nov 30, 2026). |
| Karen Mahrous | **PRs created (7):** #67, #79, #99, #100, #111, #114, #119. <br><br> **Closed assigned issues (11):** #10, #11, #17, #18, #25, #26, #44, #49, #56, #59, #61. <br><br> **Confirmed** — Individual contribution summary and outstanding handoff ownership reviewed (reported Dec 1, 2026). |
| Ireen Cheralody |**PRs created (8)**: #69, #74, #88, #103, #117, #118, #123, #127. <br><br> **Closed assigned issues (13):** #71, #72, #73, #79, #84, #90, #92, #97, #98, #99, #115, #119, #121 <br><br> **Confirmed** — Individual contribution summary and outstanding handoff ownership reviewed (reported Dec 1, 2026).|
| Faria Samanta Akbar | **PRs created (21):** #1, #7, #36, #37, #38, #39, #73, #75, #76, #77, #89, #90, #93, #94, #101, #102, #105, #106, #116, #120, #122 (closed unmerged). <br><br> **Closed assigned issues (12):** #9, #13, #19, #21, #28, #46, #48, #51, #52, #57, #66, #68. <br><br> **Confirmed** — Individual contribution summary and outstanding handoff ownership reviewed (reported Nov 30, 2026). |

All four contribution/handoff confirmations were reported complete by the project lead on Nov 30, 2026; this is a team-reported record, not independently collected individual signatures. Final release sign-off remains pending for final deployed revision checks, demo evidence attachment and review. All eight demo steps were reported passed by the team on Nov 30, 2026; these outcomes were not independently rerun for this documentation update. Do not close #62 based on this evidence template alone.

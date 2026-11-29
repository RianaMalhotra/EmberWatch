# Sprint 7 Final Acceptance Verification (#60)

## 1. Purpose and Scope

This document records the final acceptance and usability verification for the selected EmberWatch user stories in issue #60.

Selected stories:
- #2
- #3
- #4
- #5
- #6
- #8
- #9
- #10
- #12
- #13

Rejected story #11 is explicitly excluded.

The canonical acceptance criteria and their implementation references are maintained in `docs/acceptance-traceability.md`. This document records the actual Sprint 7 verification executions and their outcomes.

## 2. Verification Baseline

| Item | Value |
|---|---|
| Verification branch | `test/60-final-tests-for-selected-stories` |
| Original verification baseline | `860b3df` |
| Current commit | `0beb3e9` |
| Verification date | 2026-11-29 |
| Target environment | Local development environment; Docker Linux containers for backend and data-processing tests |
| Frontend test environment | Node.js 22, Vitest 5.0.5 |
| Browser/device combinations | Desktop and mobile manual verification still to be recorded |

The automated test results below were executed against the application and test code present at the current verification baseline. The latest documentation-only changes do not alter those results.

Only results actually executed are recorded as passing. Maintainer-reported production checks and historical measurements are distinguished from newly executed verification.

## 3. Automated Test Results

| Test suite | Command / environment | Result | Notes |
|---|---|---|---|
| Backend | Docker, Python 3.11; CI pytest and coverage configuration | Passed: 638 tests | 99% coverage; CI minimum is 80% |
| Data processing / ML | Docker; `python -m pytest tests -q` | Passed: 339 tests, 7 skipped | No test failures |
| Frontend | Node.js 22; `npm test -- --maxWorkers=2` | Passed: 32 test files; 259 passed, 1 skipped | Vitest 5.0.5 |
| Frontend lint | `npm run lint` | Completed: 0 errors, 18 warnings | Warnings remain for React hooks, unused code, and other lint rules |
| Frontend production build | `npm run build` | Passed | Vite production build completed |
| Frontend dependency installation | `npm ci` | Passed | 0 vulnerabilities reported |
| Full-stack contract checks | GitHub Actions | Not independently verified in this pass | Check CI status before final acceptance |
| Repository-wide CI | GitHub Actions | Not independently verified in this pass | Check CI status before final acceptance |

### Frontend performance regression fixtures

The frontend test suite also exercised map rendering with 200- and 1,000-detection fixtures.

- Search and area-selection interactions recorded zero marker renders and zero icon swaps in the tested fixtures.
- Zoom-level regression tests checked marker additions and preservation of existing markers.
- These are automated component-level regression measurements using Vitest/jsdom. They are not real-browser performance measurements or deployed-site p95 results.

### Environment-specific backend test issue

An initial attempt to run backend tests directly on Windows failed during test collection because Windows Application Control blocked the `psycopg` binary DLL. The backend suite was subsequently executed in a Linux Docker container to avoid this environment-specific issue. The Windows collection failure was not an application test failure.

## 4. Selected Story Acceptance Results

| Story | Verification performed | Result | Evidence / limitations |
|---|---|---|---|
| #2 | Pending | Not tested | |
| #3 | Pending | Not tested | |
| #4 | Pending | Not tested | |
| #5 | Pending | Not tested | |
| #6 | Pending | Not tested | |
| #8 | Pending | Not tested | |
| #9 | Pending | Not tested | |
| #10 | Pending | Not tested | |
| #12 | Pending | Not tested | |
| #13 | Pending | Not tested | |

## 5. Desktop and Mobile Usability Verification

Record the browser, viewport/device, task, outcome, and any issues observed.

| Story / task | Environment | Expected outcome | Actual outcome | Result |
|---|---|---|---|---|
| Pending | Desktop | | | Not tested |
| Pending | Mobile | | | Not tested |

### Participant usability study

| Metric | Result |
|---|---|
| Participants tested | Not conducted |
| Tasks completed successfully | Not measured |
| Participants identifying risk correctly | Not measured |
| Participants explaining confidence correctly | Not measured |
| Observed usability issues | Not recorded |

Do not count previous usability studies as new Sprint 7 participants.

## 6. Performance Verification

### 6.1 Existing browser measurements (historical)

The following measurements were recorded in `docs/map-performance.md` during the November 2026 map-performance work (#48, PR #105). They are retained as historical evidence and were not independently repeated during this Sprint 7 verification pass.

| Metric | Environment | Measurement | Result |
|---|---|---|---|
| Desktop map interaction INP | Edge, production build, 4× CPU slowdown | 125 ms | Good; below Google's 200 ms threshold |
| Mobile map interaction INP | iPhone 16 device emulation, Edge, 4× CPU slowdown | 555 ms | Still above the 500 ms poor threshold |
| Desktop, 1,000 detections | Edge, production build | INP 104 ms; area selection median 221 ms; detection selection median 274 ms | Small INP sample; application timings varied |
| Mobile page load | iPhone 16 emulation | 2.3 seconds | Historical observation, not a repeated load test |

Additional historical observations:

- Desktop, 200 detections: INP improved from 343 ms to 125 ms after CSS rendering optimizations.
- Mobile emulation, 200 detections: INP improved from 1,118 ms to 555 ms after the marker-key optimization.
- For the desktop 1,000-detection scenario, only four interactions contributed to the INP sample. App-level selection timings had medians of 221 ms for area selection and 274 ms for detection selection, with six samples each.
- The 1,000-detection mobile scenario was not measured.
- No physical-phone measurements were recorded.

The mobile interaction measurement improved substantially, but the 555 ms result remains above the 500 ms poor threshold. Mobile performance remains an outstanding concern.

### 6.2 Fresh automated map regression tests (November 29)

The frontend test suite exercised deterministic map fixtures with 200 and 1,000 detections.

| Fixture | Zoom | Markers | Search renders / icon swaps | Area-selection renders / icon swaps |
|---|---:|---:|---:|---:|
| 200 detections | 6 | 183 | 0 / 0 | 0 / 0 |
| 200 detections | 8 | 200 | 0 / 0 | 0 / 0 |
| 1,000 detections | 6 | 651 | 0 / 0 | 0 / 0 |
| 1,000 detections | 8 | 1,000 | 0 / 0 | 0 / 0 |

The test run also checked marker additions when zooming from level 6 to level 10:

| Fixture | Markers added |
|---|---:|
| 200 detections | 32 |
| 1,000 detections | 596 |

Search typing and area selection recorded zero marker renders and zero icon swaps in the tested fixtures. Zoom regression tests also verify that markers are not unnecessarily recreated when clusters split.

These results confirm the marker-rendering regression protections. They are Vitest/jsdom component-level results, not real-browser interaction or load measurements.

### 6.3 Outstanding performance measurements

| Metric | Target | Measurement | Result |
|---|---|---|---|
| Initial map load, desktop | 95% within 3 seconds | No new 30-load deployed measurement | Not verified |
| Initial map load, mobile | 95% within 5 seconds | No new 30-load deployed measurement | Not verified |
| Map interactions, desktop | 95% within 1 second | Historical INP: 125 ms | Historical evidence only |
| Map interactions, mobile | 95% within 1.5 seconds | Historical INP: 555 ms | Historical evidence only; target and INP are different measurements |
| Detail API latency | 95% within 500 ms | No new deployed p95 measurement | Not verified |
| API error rate | Below 1% | No new load-test measurement | Not verified |
| Concurrent API users | 20 users | No new 20-user load test | Not verified |

The required deployed Playwright/Lighthouse load measurements and 20-user API load test have not been completed in this verification pass. Existing browser measurements do not establish these acceptance targets.

Source: `docs/map-performance.md`.

## 7. Failure and Recovery Scenarios

| Scenario | Expected behavior | Actual behavior | Result |
|---|---|---|---|
| Missing or unavailable data | No fabricated detections; report the data gap | | Not tested |
| API unavailable | Show an understandable error or fallback | | Not tested |
| Database unavailable | Avoid partial or misleading success | | Not tested |
| Geolocation denied | Preserve manual location selection | | Not tested |
| Unauthorized staff action | Reject the request | | Not tested |
| Invalid or malicious report input | Reject or safely render the input | | Not tested |

## 8. Outstanding Limitations and Follow-ups

The following gaps are drawn from the canonical acceptance traceability matrix and subsequent implementation evidence. They remain open unless the relevant criterion has been reverified.

| Limitation | Affected story | Impact | Follow-up |
|---|---|---|---|
| Five-participant usability study not completed | #6 | Existing usability evidence covers only three participants; risk versus confidence remains difficult for first-time users | Conduct the five-participant study using the defined desktop and mobile tasks |
| Confidence-versus-risk explanation and missing-data comprehension need further validation | #6 | Existing participants did not consistently distinguish satellite detection confidence from area wildfire risk | Re-test the explanations and empty states with new participants |
| Early-warning simulation deferred | #8 | Historical early-warning alert simulation is not implemented | Keep deferred; record the limitation in the final acceptance summary |
| Deployed map load and interaction p95 measurements missing | #9 | Desktop/mobile acceptance targets have not been demonstrated using the required repeated browser measurements | Run the 30-load Playwright/Lighthouse protocol on the deployed site |
| 20-user API load test and API p95 measurements missing | #9 | API latency and error-rate targets have not been demonstrated under load | Run a reproducible k6 or Locust test |
| Mobile map interaction remains relatively slow | #9 | Historical mobile INP was 555 ms under 4× CPU slowdown | Profile on a physical phone and investigate marker rendering and panel layout |
| Risk-factor contribution ranking and area-specific summary incomplete | #3, #5 | Users cannot consistently see the most influential factors in a ranked explanation | Implement and verify contribution ranking and the top-three factor summary |
| Some data/service failure scenarios lack recorded deployed verification | #4 | Automated handling exists, but deployed failure simulations are not recorded for every criterion | Exercise API, database and data-provider failure scenarios and document recovery |
| Report location accuracy fallback is incomplete | #13 | Geolocation accuracy worse than 1 km is not checked | Check `coords.accuracy` and fall back to map selection |
| Supported-region validation is incomplete | #13 | Report validation checks coordinate ranges but does not enforce the supported Canadian region | Add supported-region validation |
| Report rate-limit policy differs from the stated requirement | #13 | Implementation uses a configurable per-IP limit of 5 per 10 minutes, not the specified per-device and per-IP hourly limits | Reconcile the requirement with the implementation |
| Simultaneous duplicate reports from different senders may not be linked | #13 | Duplicate locking is per sender, so concurrent cross-sender reports may both be saved | Add cross-sender concurrency protection and tests |
| HTML/script input lacks a dedicated regression test | #13 | Safe text rendering is used, but the requested malicious-input scenario has not been explicitly tested | Add tests for HTML, script and link-like descriptions |
| Historical report lifecycle criteria need reconciliation with the newer implementation | #13 | PR #117 adds combined satellite/community history and exposes current review status and `ended_at`; detailed status-transition audit history remains staff-only | Reconcile criteria #13.21–13.22 against PR #117 and verify public date/area filtering and Out-report history behavior |
| Confirmed reports are not included in risk-model historical activity | #13 | Confirmed community reports do not currently contribute to the risk model | Implement and validate the intended confirmed-report integration |
| Some API/interface documentation and CI enforcement details remain incomplete | #12 | `POST /api/ash-detective` documentation and branch-protection enforcement are not confirmed | Document the endpoint and confirm required CI checks with a repository administrator |

Story #11 is intentionally excluded from this verification because it was rejected during selection.

The limitations above do not imply that all functionality in the affected stories is missing. Refer to `docs/acceptance-traceability.md` for criterion-level implementation and test evidence. The traceability matrix should be reconciled with later merged implementation work before final acceptance.

## 9. Final Acceptance Summary

| Category | Status |
|---|---|
| Automated tests | Pending |
| Selected story verification | Pending |
| Desktop usability | Pending |
| Mobile usability | Pending |
| Performance verification | Pending |
| Failure and recovery verification | Pending |
| Documentation updated | Pending |

## 10. Verification Conclusion

Final conclusion will be recorded after the selected stories and required acceptance scenarios have been tested. Issue #60 should remain open until its acceptance criteria and definition of done have been demonstrated.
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

Story #8 was subsequently formally deferred through an approved requirements scope change and is treated as an accepted scope exclusion for final acceptance. Rejected story #11 is explicitly excluded.

The canonical acceptance criteria and their implementation references are maintained in `docs/acceptance-traceability.md`. This document records the Sprint 7 automated verification, manual desktop walkthrough, responsive-layout checks, observed failure scenarios, and remaining acceptance gaps.

## 2. Verification Baseline

| Item | Value |
|---|---|
| Verification branch | `test/60-final-tests-for-selected-stories` |
| Original verification baseline | `860b3df` |
| Application verification commit | `0beb3e9` |
| Verification date | 2026-11-29 |
| Target environment | Deployed EmberWatch application, with Docker Linux containers for automated backend and data-processing tests |
| Frontend test environment | Node.js 22, Vitest 5.0.5 |
| Desktop verification | Browser-based manual walkthrough |
| Responsive-layout verification | Desktop browser device emulation at 390 × 844 px |
| Deployed application | `https://ember-watch-xi.vercel.app/` |

The automated test results below were executed against the application and test code present at the verification baseline. The latest documentation-only changes do not alter those results.

Only results actually executed are recorded as passing. Historical measurements, maintainer-reported production checks, and manual observations are distinguished from newly executed verification.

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

The frontend test suite exercised map rendering with 200- and 1,000-detection fixtures.

- Search and area-selection interactions recorded zero marker renders and zero icon swaps in the tested fixtures.
- Zoom-level regression tests checked marker additions and preservation of existing markers.
- These are automated component-level regression measurements using Vitest/jsdom. They are not real-browser performance measurements or deployed-site p95 results.

### Environment-specific backend test issue

An initial attempt to run backend tests directly on Windows failed during test collection because Windows Application Control blocked the `psycopg` binary DLL. The backend suite was subsequently executed in a Linux Docker container to avoid this environment-specific issue. The Windows collection failure was not an application test failure.

## 4. Selected Story Acceptance Results

The following table summarizes the evidence gathered during this verification pass. A partial result means that some relevant functionality was observed working, but not every acceptance criterion was demonstrated.

| Story | Verification performed | Result | Evidence / limitations |
|---|---|---|---|
| #2 | Explore map, monitored-area risk information, satellite observations, and four-day AI forecast | Partial | Map and forecast loaded after retry. Forecast exposed weather inputs, model information, and limitations. Experimental forecast is explicitly not an emergency forecast or calibrated wildfire probability. |
| #3 | Monitored-area risk assessment and environmental-factor details | Partial | Hay River and Kelowna risk assessments displayed scores, environmental inputs, and missing-data warnings. Risk-factor contribution ranking and complete area-specific explanations remain incomplete. |
| #4 | Deployed data loading, retry behavior, and staff authorization | Partial | Initial risk and detection requests timed out; retry recovered successfully. Staff moderation was successfully retested after the testing account was authorized through Render configuration. Staff could access reports and successfully approve and reject community reports. |
| #5 | Area comparison, weather simulation, and forecast exploration | Partial | Kelowna and Kamloops comparison worked. Weather simulation updated with changed inputs. The meaning of its similarity score was not sufficiently clear, and factor-ranking limitations remain. |
| #6 | Desktop walkthrough, risk/confidence explanations, and responsive layout | Partial | Satellite confidence and area risk were visibly distinguished. Desktop tasks and responsive layouts were checked, but no new five-participant usability study was conducted. |
| #8 | Historical early-warning simulation | Accepted scope exclusion | Formally deferred through the approved requirements scope change. This is not an outstanding Sprint 7 implementation requirement. |
| #9 | Historical map-performance evidence and responsive-layout checks | Partial | Desktop and mobile layouts worked in manual checks. Historical desktop INP was 125 ms and mobile INP was 555 ms. Required deployed p95 and load-test targets remain unverified. |
| #10 | Automated coverage and available application workflows | Partial | Automated frontend, backend, and data-processing suites passed. No separate complete manual demonstration of every #10 criterion was conducted in this pass. |
| #12 | Automated tests, lint, build, and documentation review | Partial | Automated suites and production build passed. Lint reported 18 warnings. API documentation and branch-protection enforcement still require confirmation. |
| #13 | Public reporting form, public report display, historical community-report records, and staff moderation | Partial | Public reporting, historical community-report case studies, and staff moderation (including approving and rejecting reports) were verified. Intentional public privacy restrictions remain; supported-region validation and some usability improvements remain outstanding. |

The table is a verification summary, not a replacement for the criterion-level traceability matrix.

## 5. Desktop and Mobile Usability Verification

### 5.1 Desktop manual verification

The deployed application was manually exercised in a desktop browser on November 29, 2026.

| Story / task | Expected outcome | Actual outcome | Result |
|---|---|---|---|
| Initial Explore load | Risk data and satellite detections load | Initial requests timed out with separate risk-data and detection errors. Both retry actions subsequently loaded the data. | Partial |
| Explore map and monitored risk areas | Map displays monitored areas and modeled risk | Map and risk circles displayed. Selecting Hay River showed LOW risk, 39.8/100, environmental inputs, missing vegetation data, and an incomplete-assessment warning. | Pass |
| Satellite detection details | Selecting a marker identifies the observation and explains confidence | Marker details displayed observation time, coordinates, and confidence. The interface clarified that confidence is not wildfire probability. | Pass |
| Map layers and filters | Users can change visible map information | Satellite markers could be toggled, heatmap/density displayed, and detection time filters worked. | Pass |
| Location search | Search result moves the map to the selected area | Searching for Kelowna and selecting the result moved the map correctly. | Pass |
| Area comparison | Users can compare two monitored areas | Kelowna and Kamloops comparison displayed scores, weather inputs, and missing-input information. | Pass |
| Compare navigation handoff | Selected area context is preserved when opening comparison | Selecting Compare areas opened Investigation Lab, but defaulted to Weather Lab. The user had to select Compare and choose areas again. | Partial |
| Historical Fire Records | Historical observations can be searched and inspected | Western Canada/date-range search returned historical satellite observations with timestamps, source, coordinates, and confidence. | Pass |
| Historical Playback | Historical observations can be played over time | Playback displayed observations across November 18–28, 2026. Direct selection of an individual date or event was unavailable. | Partial |
| Weather Lab | Changing inputs updates the simulation | Weather sliders updated the result. The interface clearly labelled the result as a simulation, not a forecast or wildfire probability. The meaning of the similarity score was unclear. | Partial |
| AI Forecast | Forecast outlook and hourly explorer load | Four-day outlook and hourly explorer loaded. Model limitations and non-emergency disclaimers were displayed. | Pass |
| Public reporting form | User can complete the form and review a report without submitting | Form validation prevented proceeding without an observation type. Location, report type, time, and optional details appeared in the review step. | Pass |
| Report location validation | Unsupported locations should be rejected | Selecting a point in the ocean was not blocked by the form. Supported-region validation remains incomplete. No report was submitted. | Fail |
| Public community report display | Community reports are distinguishable from satellite detections | Public card displayed "Public report — Unverified", report type, approximate-location disclosure, timestamp, and community-report disclaimer. Description was hidden pending review. | Pass |
| Historical community-report case study | Community reports can be investigated as historical evidence | A `public_report` case study displayed source, timestamp, coordinates, current status `Out`, and unknown confidence/end time. | Pass |
| Public report history navigation | Community reports are discoverable from historical records | The user had to return to Explore, find the community report in the historical-record list, and select Use as case study. | Partial |
| Public lifecycle information | Public view exposes appropriate report status while protecting staff-only audit information | Public report card displayed the current Unverified status. Detailed staff review and status-transition audit information remained restricted to staff, as intended. | Pass |
| Staff moderation | Authorized staff can access moderation functions and manage community reports | Staff authentication succeeded, reports loaded, and both approving and rejecting community reports worked successfully after the testing account was authorized in Render. | Pass |
| Desktop responsive layout | Map, sidebar, controls, and report cards remain usable | At approximately 1280 px, the layout remained visible without overlapping or horizontal scrolling. | Pass |

### 5.2 Community-report history observations

The historical case-study view displayed the following community report:

- Source: `public_report`
- Observed: November 26, 2026, 1:51:04 PM
- Location: 62.020, -108.530
- Confidence: Not provided
- Review status: Out
- End time: Unknown

The case study explained that the record originated from a community report. It retained the record despite missing confidence and end-time metadata.

The public Explore card for a separate unverified report displayed:

- Report type: flames
- Approximate location disclosure
- Reported: November 29, 2026, 7:30:11 PM
- Review status: Unverified
- Description hidden pending review
- Explicit disclaimer that the record is a community report, not a satellite detection or official emergency alert

This confirms that community reports can appear as historical investigation evidence alongside satellite observations.

The public interface intentionally limits information to protect reporter privacy and support moderation:
- Exact report locations are approximated.
- Report descriptions are hidden pending review.
- Detailed staff review and status-transition audit information remains restricted to staff.

These are intentional public-information restrictions, not missing public functionality.

The historical discovery workflow could still be improved: accessing a community report as a case study currently requires returning to Explore and selecting Use as case study.

Approved and rejected report moderation was successfully verified through the authorized staff interface.

### 5.3 Mobile responsive-layout verification

The deployed application was inspected using browser device emulation at approximately 390 × 844 px, representing an iPhone-sized viewport.

| Check | Actual outcome | Result |
|---|---|---|
| Explore map fits viewport | Map remained visible | Pass |
| Navigation and map controls | Controls remained accessible | Pass |
| Panels and sidebar | Layout adapted without obvious overlap | Pass |
| Horizontal overflow | No unwanted horizontal scrolling observed | Pass |
| Community reporting form | Form fit the viewport and its steps were readable | Pass |
| Report review screen | Review information remained readable | Pass |

The mobile layout and community-report form were manually inspected. Individual mobile workflows were not independently repeated for every feature. Per the verification approach, other mobile interactions are assumed to behave equivalently to the desktop web application; they are not claimed as separately tested.

### 5.4 Participant usability study

| Metric | Result |
|---|---|
| New participants tested in this Sprint 7 pass | Not conducted |
| Tasks completed successfully by study participants | Not measured |
| Participants identifying risk correctly | Not measured |
| Participants explaining confidence correctly | Not measured |
| New participant observations | Not recorded |

Previous usability studies are not counted as new Sprint 7 participants. The five-participant study remains outstanding.

## 6. Performance Verification

### 6.1 Existing browser measurements (historical)

The following measurements were recorded in `docs/map-performance.md` during the November 2026 map-performance work (#48, PR #105). They were not independently repeated during this Sprint 7 verification pass.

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
| Initial risk-data request timeout | Show an understandable error and allow recovery | Initial Explore load displayed "Risk data unavailable: The server took too long to respond. Try again." Retry subsequently loaded the risk data. | Partial |
| Initial detection request timeout | Show an understandable error and allow recovery | Initial Explore load displayed "Detections unavailable: The server took too long to respond. Try again." Retry subsequently loaded detections. | Partial |
| Repeated first-load timeout | Initial requests should load reliably | The user observed this timeout behavior on repeated first openings of the deployed application. Retry recovered successfully. Render cold starts may explain the delays, but this has not been confirmed. | Partial |
| Missing vegetation input | Do not present an incomplete assessment as complete | Risk assessment displayed missing vegetation information and an incomplete-assessment warning. | Pass |
| Unsupported report location | Reject locations outside supported regions | A point in the ocean was selectable and was not rejected by the form. No report was submitted. | Fail |
| Authorized staff moderation | Allow authorized staff to review and change community-report statuses | Staff authorization was configured in Render. The authorized staff account subsequently accessed moderation reports and successfully approved and rejected community reports. | Pass |
| Public report description pending review | Hide description until review | Public card stated that the description was hidden pending review. This is an intentional privacy and moderation restriction. | Pass |
| Database unavailable | Avoid partial or misleading success | No new deployed database-failure simulation was performed in this pass. | Not tested |
| Geolocation denied | Preserve manual location selection | Not independently exercised in this pass. | Not tested |
| Malicious report input | Safely render or reject unsafe content | No new deployed malicious-input submission was performed. | Not tested |

## 8. Outstanding Limitations and Follow-ups

The following gaps are drawn from the canonical acceptance traceability matrix and subsequent implementation evidence. They remain open unless the relevant criterion has been reverified.

| Limitation | Affected story | Impact | Follow-up |
|---|---|---|---|
| Five-participant usability study not completed | #6 | Existing usability evidence covers only three participants; risk versus confidence remains difficult for first-time users | Conduct the five-participant study using the defined desktop and mobile tasks |
| Confidence-versus-risk explanation and missing-data comprehension need further validation | #6 | Existing participants did not consistently distinguish satellite detection confidence from area wildfire risk | Re-test the explanations and empty states with new participants |
| Deployed map load and interaction p95 measurements missing | #9 | Desktop/mobile acceptance targets have not been demonstrated using the required repeated browser measurements | Run the 30-load Playwright/Lighthouse protocol on the deployed site |
| 20-user API load test and API p95 measurements missing | #9 | API latency and error-rate targets have not been demonstrated under load | Run a reproducible k6 or Locust test |
| Mobile map interaction remains relatively slow | #9 | Historical mobile INP was 555 ms under 4× CPU slowdown | Profile on a physical phone and investigate marker rendering and panel layout |
| Repeated initial data timeouts | #4, #9 | Risk and detection requests timed out on initial page openings; retry recovered. Render cold starts are a possible but unconfirmed explanation. | Investigate deployed API cold-start, availability, and timeout behavior; repeat the initial-load test |
| Risk-factor contribution ranking and area-specific summary incomplete | #3, #5 | Users cannot consistently see the most influential factors in a ranked explanation | Implement and verify contribution ranking and the top-three factor summary |
| Compare navigation does not preserve selected area | #5 | Users must manually reselect areas after opening Compare areas | Preserve selected-area context when navigating to comparison |
| Weather simulation similarity score is unclear | #5, #6 | Users may not understand what the similarity score compares | Explain the reference conditions and interpretation of the score |
| Some data/service failure scenarios lack recorded deployed verification | #4 | Automated handling exists, but deployed failure simulations are not recorded for every criterion | Exercise API, database, and data-provider failure scenarios and document recovery |
| Report location accuracy fallback is incomplete | #13 | Geolocation accuracy worse than 1 km is not checked | Check `coords.accuracy` and fall back to map selection |
| Supported-region validation is incomplete | #13 | Report validation checks coordinate ranges but does not enforce the supported Canadian region | Add supported-region validation |
| Report rate-limit policy differs from the stated requirement | #13 | Implementation uses a configurable per-IP limit of 5 per 10 minutes, not the specified per-device and per-IP hourly limits | Reconcile the requirement with the implementation |
| Simultaneous duplicate reports from different senders may not be linked | #13 | Duplicate locking is per sender, so concurrent cross-sender reports may both be saved | Add cross-sender concurrency protection and tests |
| HTML/script input lacks a dedicated regression test | #13 | Safe text rendering is used, but the requested malicious-input scenario has not been explicitly tested | Add tests for HTML, script, and link-like descriptions |
| Public approved/rejected report presentation | #13 | Staff approval and rejection actions were successfully verified. The corresponding public presentation of each status was not independently inspected. | Verify that public status presentation follows the intended privacy and moderation rules without exposing staff-only information |
| Detailed report status-transition audit history | #13 | Detailed review history and status-transition audit information are intentionally restricted to staff. The public interface exposes limited report information, including current status where appropriate. | No public audit-history implementation is required unless explicitly specified by the accepted requirements |
| Historical report navigation is indirect | #13 | Community report case studies can be opened from Explore, but users must return to the map and select Use as case study | Improve discoverability and navigation between historical records and case studies |
| Historical report lifecycle criteria need reconciliation with newer implementation | #13 | PR #117 adds combined satellite/community history and exposes current review status and `ended_at`. Detailed status-transition audit history remains staff-only. | Reconcile criteria #13.21–13.22 against PR #117 and verify public date/area filtering and Out-report history behavior |
| Confirmed reports are not included in risk-model historical activity | #13 | Confirmed community reports do not currently contribute to the risk model | Implement and validate the intended confirmed-report integration |
| Some API/interface documentation and CI enforcement details remain incomplete | #12 | `POST /api/ash-detective` documentation and branch-protection enforcement are not confirmed | Document the endpoint and confirm required CI checks with a repository administrator |

### Accepted Scope Exclusions

- **Story #8 — Early-Warning Alert Simulation:** Formally deferred through the approved requirements scope change. This is an accepted scope exclusion and does not require implementation within the current accepted scope.
- **Story #11:** Rejected during story selection and excluded from Sprint 7 verification.

The limitations above do not imply that all functionality in the affected stories is missing. Refer to `docs/acceptance-traceability.md` for criterion-level implementation and test evidence. The traceability matrix should be reconciled with later merged implementation work before final acceptance.

## 9. Final Acceptance Summary

| Category | Status | Evidence / remaining work |
|---|---|---|
| Automated tests | Pass with warnings | Backend, data-processing, and frontend suites passed. Frontend lint has 18 warnings. CI status still needs confirmation. |
| Selected story verification | Partial | Relevant workflows were exercised, but multiple criteria remain incomplete or deferred. |
| Desktop usability | Partial | Explore, risk, detection, comparison, history, forecast, and reporting workflows were exercised. Navigation and explanation issues remain. |
| Mobile responsive layout | Pass | Layout and report form checked at 390 × 844 px without obvious overlap or horizontal overflow. |
| Mobile functional verification | Assumed equivalent | Individual mobile workflows were not independently repeated; equivalence to desktop behavior is an explicit testing assumption. |
| Performance verification | Partial | Historical browser measurements and fresh component regression fixtures exist; required deployed p95 and load tests remain outstanding. |
| Failure and recovery verification | Partial | Initial risk/detection timeouts recovered through retry. Render cold starts are a possible but unconfirmed explanation. Staff moderation authorization and report approval/rejection were successfully verified. |
| Documentation updated | In progress | This report records the manual verification and outstanding limitations; final review and commit remain. |
| Definition of done | Not yet demonstrated | Outstanding acceptance gaps, required CI/review checks, and remaining performance and usability measurements require follow-up. |

## 10. Verification Conclusion

The Sprint 7 verification pass demonstrated that the main Explore, risk assessment, satellite detection, area comparison, historical records, forecast, and public reporting workflows are usable in the deployed desktop application. Public community reports are distinguishable from satellite observations and can be opened as historical case studies. Responsive desktop and mobile layouts were also checked.

However, this verification did not demonstrate every selected story's acceptance criteria. In particular:

- Story #8's early-warning simulation was formally deferred through the approved requirements scope change and is an accepted scope exclusion.
- Story #9's required deployed performance and concurrent-user measurements remain outstanding.
- Story #6's five-participant usability study remains outstanding.
- Story #13 has incomplete supported-region validation and several reporting-hardening requirements that need follow-up.
- Initial risk and detection requests repeatedly timed out before succeeding on retry. Render cold starts are a possible explanation, but the cause remains unconfirmed.
- Staff moderation authorization was resolved through Render configuration, and approving and rejecting community reports were successfully verified.
- Public reporting privacy restrictions are intentional and should not be recorded as missing functionality.
- Additional story-specific limitations remain documented above.

Issue #60 should remain open until the outstanding acceptance criteria are reconciled, the required checks are completed or formally accepted as limitations, the documentation is reviewed, and the implementation is merged into `main` after review.

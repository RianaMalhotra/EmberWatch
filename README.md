<div align="center">

# 🔥 EmberWatch
### See the signals. Understand the risk.

**An interactive wildfire monitoring and risk-exploration platform**

*ECE444 Software Engineering · University of Toronto · Team Ash Detectives*

[**🌐 Launch Live App**](https://ember-watch-xi.vercel.app/) · [**🗺️ Explore the Project Board**](https://github.com/users/RianaMalhotra/projects/1) · [**📋 User Stories**](docs/requirements.md) · [**🎬 Final Demo & Handoff**](docs/final-demo-handoff.md)

![EmberWatch homepage](docs/homepage.webp)

</div>

> [!IMPORTANT]
> **Educational prototype—not an emergency alert or fire-spread prediction service.** Satellite thermal detections may be delayed, incomplete, or unrelated to wildfires. Risk scores are experimental. Do not use EmberWatch for evacuation, firefighting, or safety-critical decisions.

## ✨ At a glance

**The problem.** Understanding wildfire conditions often requires piecing together satellite thermal detections, weather, terrain, historical observations, and reports from different sources. These signals have different timestamps, meanings, and uncertainties; a hotspot is not proof of an active wildfire, and a weather-derived risk score is not a fire prediction.

**Our response.** EmberWatch brings those signals into a single map-based experience. Visitors can inspect monitored areas, explore historical and recent detections, understand the inputs behind a risk score, run educational scenario experiments, and submit community reports for staff review. The prototype is designed for **exploration and situational awareness**, not operational emergency decision-making.

**What makes it useful:** interpretable risk factors · satellite context and history · map layers and filtering · transparent missing-data states · moderated community reports · repeatable engineering evidence.

### Jump to

[Product tour](#-product-tour) · [Features](#-implemented-features) · [Problem & gap](#-problem-and-gap) · [User stories](#-user-stories-and-scope) · [Milestones](#-evolution-across-milestones) · [Architecture](#architecture) · [Kanban](#-kanban-and-team-workflow) · [Software practices](#-software-engineering-practices) · [Run locally](#run-locally) · [Tests](#tests-and-verification)

## 📸 Product tour

<table>
<tr>
<td width="50%"><a href="docs/wildfire-map.webp"><img alt="Interactive map with satellite detections and monitored risk areas" src="docs/wildfire-map.webp"/></a><br/><b>Wildfire Explorer</b><br/>Inspect recent and historical satellite observations, selectable regions, layers and density visualization.</td>
<td width="50%"><a href="docs/understand-risk.webp"><img alt="Understand Risk explanation screen" src="docs/understand-risk.webp"/></a><br/><b>Understand Risk</b><br/>Interpret the difference between an area-level experimental risk score and a satellite observation's confidence.</td>
</tr>
<tr>
<td><a href="docs/investigation-lab.webp"><img alt="Investigation Lab with scenario controls" src="docs/investigation-lab.webp"/></a><br/><b>Investigation Lab</b><br/>Experiment with simulated conditions and historical playback; not a live alert simulator.</td>
<td><a href="docs/ai-forecast.webp"><img alt="Experimental AI Forecast screen" src="docs/ai-forecast.webp"/></a><br/><b>AI Forecast</b><br/>Explore a four-day weather outlook and similarities to selected historical conditions—not wildfire probability.</td>
</tr>
</table>

**Try a 2-minute walkthrough:** [Open the live app](https://ember-watch-xi.vercel.app/) → Explore → select a monitored region → inspect factor coverage → toggle satellite detections / heatmap → visit Understand Risk. For a full team presentation, follow the [final demo script](docs/final-demo-handoff.md).

## 🚀 Implemented features

| Experience | What visitors can do | Important qualification |
| --- | --- | --- |
| **Interactive wildfire map** | Explore monitored areas; inspect satellite markers, timestamps and details; search locations and change layers | Detections are observations, not verified fires |
| **Environmental risk assessment** | View a 0–100 weighted risk index, LOW / MODERATE / HIGH levels, contributing factors, and input coverage | Model is heuristic, and incomplete inputs are explicitly marked |
| **Risk-zone overlay** | Toggle 50 km circular area assessments | These are illustrative assessment footprints, not a fire-spread forecast |
| **Detection heatmap & history** | Switch between detection markers and density, filter by age, and inspect historical records | Density is not fire severity; historical data is not current activity |
| **Understand Risk & Investigation Lab** | Learn the meaning of model outputs; adjust simulated conditions and review historical observations | Educational exploration only |
| **Experimental forecast** | Inspect weather outlook and selected historical-condition similarity | Not calibrated wildfire probability |
| **Community reporting & moderation** | Submit unverified reports; authorized staff can review, publish/reject and inspect audit history | Not an emergency-response channel; final deployment should be reverified |
| **Data integrity & usability** | See loading, empty, stale and failure states; use retry behavior and mobile-aware interfaces | External feeds and services may be unavailable |

Implementation evidence: [acceptance criteria](docs/acceptance-traceability.md) · [Sprint 6 verification](docs/sprint6-integration-verification.md) · [demo checklist](docs/final-demo-handoff.md). Features in open PRs should **not** be assumed deployed until reviewed, merged and smoke-tested.

## 🎯 Problem and gap

| Existing challenge | Gap we targeted | EmberWatch's response |
| --- | --- | --- |
| Satellite, weather and historical data are spread across different interfaces | Hard to interpret signals together | Integrated map with observation details, environmental context and history |
| A satellite hotspot can be mistaken for a confirmed fire | Confusion between **detection confidence** and **environmental risk** | Separate labels, explanations, timestamps, and source provenance |
| Raw risk numbers conceal assumptions and data gaps | Users cannot easily assess what drives a score | Weighted factor breakdown, coverage information, missing-data warnings |
| Historical trends and changes are cumbersome to inspect | Limited accessible exploratory workflows | Time/region filters, historical records, density layer, simulated scenarios |
| Community observations are difficult to contextualize responsibly | Unverified reports need moderation and provenance | Submission, staff authorization, review status and audit trail |
| Prototypes often work only for ideal requests | Failures and slow maps undermine comprehension | Automated tests, error/empty states, retry flows and map-performance work |

**Scope boundary:** We do **not** claim to outperform NASA FIRMS, provide validated earlier warning, detect every fire, or predict fire spread. The value demonstrated here is an integrated, explainable exploration workflow; quantitative effectiveness remains a research question.

## 👥 User stories and scope

The [requirements catalogue](docs/requirements.md) and [criterion-by-criterion acceptance matrix](docs/acceptance-traceability.md) are the sources of truth. Selected stories include:

| User need / story | GitHub issue | Project response |
| --- | --- | --- |
| Explore fire and risk information in a single dashboard | [#2](https://github.com/RianaMalhotra/EmberWatch/issues/2) | Map, region and observation inspection |
| Visualize geographic risk | [#3](https://github.com/RianaMalhotra/EmberWatch/issues/3) | Risk overlays and detection-density option (different measures) |
| Recover gracefully from missing data or service errors | [#4](https://github.com/RianaMalhotra/EmberWatch/issues/4) | Error, loading, retry and incomplete-data states |
| Understand why an area has its score | [#5](https://github.com/RianaMalhotra/EmberWatch/issues/5) | Environmental-factor explanation and missing inputs |
| Navigate and interpret the interface | [#6](https://github.com/RianaMalhotra/EmberWatch/issues/6) | Clearer UX, labels, accessibility and mobile refinements; usability study gaps remain |
| Keep the map responsive with many detections | [#9](https://github.com/RianaMalhotra/EmberWatch/issues/9) | Layer optimizations and performance checks; not every original target is verified |
| Differentiate satellite confidence from risk | [#10](https://github.com/RianaMalhotra/EmberWatch/issues/10) | Detection classification and explicit confidence semantics |
| Keep implementation modular and maintainable | [#12](https://github.com/RianaMalhotra/EmberWatch/issues/12) | Frontend components, backend services, API contracts and tests |
| Submit and review a reported fire | [#13](https://github.com/RianaMalhotra/EmberWatch/issues/13) | Community reporting, moderated publication and audit history; some criteria remain partial |
| Simulate historical **early-warning alerts** | [#8](https://github.com/RianaMalhotra/EmberWatch/issues/8) | **Deferred** to optional stretch scope ([#55](https://github.com/RianaMalhotra/EmberWatch/issues/55)); historical playback is not this feature |

The acceptance matrix is a **dated snapshot**, not a certification of current production. It identifies met, partial, unmet and deferred criteria and links supporting PRs and tests.

## 🗓️ Evolution across milestones

These are **development phases mapped to the course milestone evidence**, not a claim that milestone numbers and sprint numbers are interchangeable.

| Stage | What improved | Evidence |
| --- | --- | --- |
| **Milestones 1–2 · Discovery and requirements** | Defined stakeholders, the wildfire-monitoring gap, initial candidate user stories, acceptance criteria and system boundaries | [Requirements](docs/requirements.md), [milestone submissions](milestone-submissions/) |
| **Milestone 3 · Architecture and prototype foundation** | Turned the concept into a modular React/Flask design, API and data-model planning, and initial interface flows | [Architecture and interfaces](docs/component-interfaces.md), [architecture PDF](docs/ECE444%20PRA5%20%E2%80%93%20Architecture%20Design%20-%20Riana%20Malhotra.pdf) |
| **Milestone 4 · Working integration** | Connected map interactions, risk services, satellite detections, and initial automated verification; moved beyond mock-only data | [Sprint 2 report](milestone-submissions/), [integration contracts](docs/sprint4-integration-contracts.md) |
| **Milestone 5 · Feature depth and validation** | Expanded history, data ingestion and explainable assessment; added model/threshold evaluation and stronger integration checks | [Sprint 3 report](milestone-submissions/), [model notes](docs/risk-model.md), [threshold backtest](docs/threshold-backtest.md) |
| **Milestone 6 · Hardening and release preparation** | Added reporting and moderation verification, usability and map optimization, acceptance traceability, CI evidence and a reproducible demo/handoff guide | [Sprint 6 verification](docs/sprint6-integration-verification.md), [traceability](docs/acceptance-traceability.md), [final handoff](docs/final-demo-handoff.md) |

**Key progression:** requirements and mockups → functioning data-backed map and APIs → richer historical/risk workflows → reliability, performance, security and release evidence. See the linked reports for the exact milestone dates and graded deliverables.

## 🗂️ Kanban and team workflow

**[View the live GitHub Projects Kanban board →](https://github.com/users/RianaMalhotra/projects/1)**

![Ash Detectives GitHub Projects Kanban board](docs/kanban-board.png)

*Board snapshot, November 29, 2026: Backlog, Ready, In progress, In review and Done, with 37 items in Done. The live board reflects subsequent changes.*

Work is tracked as [GitHub issues](https://github.com/RianaMalhotra/EmberWatch/issues) (user stories, acceptance criteria, implementation tasks, bugs), connected to [pull requests](https://github.com/RianaMalhotra/EmberWatch/pulls) and [GitHub Actions](https://github.com/RianaMalhotra/EmberWatch/actions). During planning and review, the board helps the team prioritize, assign and move work through its workflow. Its live status is authoritative; a screenshot captures only one point in time.

```mermaid
flowchart LR
 A[Backlog / proposed] --> B[Prioritized / ready]
 B --> C[In progress]
 C --> D[PR review and CI]
 D --> E[Verified and done]
 D -->|Changes requested| C
```

The flow above is a **high-level representation** of our engineering process, not a guarantee of the board's exact column names. [Team workflow and roles](team_workflow.md) · [Contributor guide](CONTRIBUTING.md).

## 🛠️ Software engineering practices

| Practice | How it appears in EmberWatch | Evidence |
| --- | --- | --- |
| **Agile planning and issue traceability** | User stories, acceptance criteria, sprint prioritization and milestone reviews | [Board](https://github.com/users/RianaMalhotra/projects/1), [issues](https://github.com/RianaMalhotra/EmberWatch/issues), [traceability matrix](docs/acceptance-traceability.md) |
| **Branch-based collaboration and peer review** | Feature branches, scoped PR descriptions, review and integration before merge | [PR history](https://github.com/RianaMalhotra/EmberWatch/pulls), [workflow](team_workflow.md) |
| **Continuous integration** | GitHub Actions automatically checks backend, frontend, lint/build and data processing | [CI runs](https://github.com/RianaMalhotra/EmberWatch/actions), [workflow](.github/workflows/tests.yml) |
| **Automated regression and coverage** | Pytest, Vitest/Testing Library, data-processing tests, API contracts, an 80% critical-backend coverage gate | [Testing](docs/testing-ci.md), [acceptance evidence](docs/acceptance-traceability.md) |
| **Modular architecture and interface contracts** | Separated React UI, Flask services, versioned PostGIS schema, structured API handling | [Interfaces](docs/component-interfaces.md), [API contracts](docs/sprint4-integration-contracts.md) |
| **Continuous delivery and operational checks** | Vercel/Render deployments, migration checks, smoke-check scripts, scheduled ingestion/monitoring | [Deployment runbook](docs/deployment-vercel-render.md), [operations](docs/monitoring-and-security.md) |
| **Security and privacy** | Supabase staff authentication, protected endpoints, audit trail, environment-variable secrets and hardening review | [Reporting](docs/reports.md), [moderation auth](docs/sprint5-moderation-auth.md) |
| **Testing beyond happy paths** | Empty/error states, degraded-data behavior, historical backtests, load-oriented map checks and limitations | [Failure handling](docs/failure-handling.md), [map performance](docs/map-performance.md), [model validation](docs/risk-model.md) |

### Automated security checks

![Successful GitHub Actions security workflow on PR 115](docs/security-ci.png)

*Security workflow #197 on PR [#115](https://github.com/RianaMalhotra/EmberWatch/pull/115): all five jobs passed — Python audit, npm audit, secret scanning, staff authorization regression and Ask Ash session isolation. This is a point-in-time security CI result, not the full application test suite.*

**Engineering evidence is not a release sign-off:** successful mocked tests do not establish a healthy live database or fresh data. Final deployment SHA, smoke checks, outstanding acceptance gaps and team sign-off are captured in the [handoff checklist](docs/final-demo-handoff.md).

## 🧱 Technology stack

| Layer | Technologies |
| --- | --- |
| Client | React, Vite, JavaScript, Leaflet |
| API & domain services | Python, Flask, REST APIs |
| Geospatial persistence | Supabase PostgreSQL + PostGIS |
| Identity | Supabase Auth (staff workflows) |
| Data | NASA FIRMS thermal observations, Open-Meteo weather/elevation |
| Evaluation | Python model scripts and backtests |
| Quality | Pytest, Vitest, Testing Library, GitHub Actions |
| Hosting | Vercel (frontend), Render (API) |

---

## Risk model and data provenance

The `weighted-index-v1` model combines temperature (15%), relative humidity (20%), wind (15%), precipitation (10%), vegetation/NDVI (10%), terrain slope (5%), and nearby historical detections (25%). Scores are computed from available inputs, with weights renormalized. If available coverage is **below 50%**, no risk score or level is returned. Missing and non-finite measurements are never fabricated.

| Score | Category |
| --- | --- |
| 0–39.9 | LOW |
| 40–69.9 | MODERATE |
| 70–100 | HIGH |

Weather is sourced from **Open-Meteo**; elevation/slope from the Open-Meteo Elevation API; fire observations from **NASA FIRMS**. Stored observations include timestamps and provenance. **NDVI is not yet connected**, so assessments are ordinarily marked incomplete. Risk weights and thresholds are provisional, not statistically calibrated.

### Detection confidence is not environmental risk

These are separate measurements:

- **Detection confidence** (`confidence`, 0–100) describes the confidence associated with an individual NASA FIRMS satellite observation. It is not a probability that a wildfire exists, confirmation of an active fire, or an environmental risk score.
- **Environmental risk** (`risk_score`, 0–100, and `risk_level`) is a weighted estimate for a monitored geographic area. It combines available environmental factors with nearby historical satellite detections.

The default detection confidence threshold is **20** (`DEFAULT_MIN_DETECTION_CONFIDENCE` in `backend/config.py`). It can be overridden with `MIN_DETECTION_CONFIDENCE`.

In the detection pipeline, this threshold is a **classification boundary**, not a blanket filter:

- Valid observations meeting the threshold are classified as `potential_wildfire`.
- Valid observations below the threshold are retained and classified as `low_confidence`.
- Invalid or unavailable observations are handled separately.

The risk model does not use an individual observation's confidence as a scoring factor. Instead, its nearby-detection factor counts stored detections within 50 km that meet the configured confidence threshold.

The threshold is provisional. The persistence-based and burned-area backtests found little evidence that a threshold of 20 improves detection quality. See [Threshold backtest](docs/threshold-backtest.md) for the methodology, results, reproducible commands, and limitations.

See [Risk model, historical validation, and limitations](docs/risk-model.md), [Environmental data](docs/environmental-data.md), [Detection provenance](docs/detection-data-provenance.md), and [Threshold backtest](docs/threshold-backtest.md).

## Architecture

```mermaid
flowchart LR
  FIRMS[NASA FIRMS] --> INGEST[Cleaning and ingestion]
  METEO[Open-Meteo weather and elevation] --> INGEST
  INGEST --> DB[(Supabase PostgreSQL / PostGIS)]
  DB --> API[Flask API on Render]
  API --> UI[React / Vite on Vercel]
  UI --> MAP[Leaflet dashboard and detection density]
  UI -->|Public reports and staff bearer tokens| API
  UI -->|Staff sign-in| AUTH[Supabase Auth]
  API -->|Staff token validation| AUTH
  API --> MODEL[Weighted risk scoring]
  MODEL --> API
```

The diagram represents the implemented components, **not** a guarantee that scheduled jobs, external sources, or the live deployment are healthy at any given time.

## API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Flask service health |
| GET | `/api/health/db` | Database connectivity; 503 when unavailable |
| GET | `/api/risk-areas` | Database-backed monitored areas with scores, factors, coverage, timestamps, and possible warnings |
| POST | `/api/risk-score` | Score supplied environmental inputs; optional location-based history lookup |
| GET | `/api/detections?limit=200` | Classified detections, confidence, counts, and gaps |
| GET | `/api/detections/history` | Historical detections with bounding-box/time filters; the advanced analytics UI supports UTC date and approximate region selection |
| GET | `/api/fires/history` | Unified historical records from NASA FIRMS detections and eligible community reports, with area and date filtering |
| POST | `/api/reports` | Submit an unverified community report |
| GET | `/api/reports` | Public report feed |
| GET | `/api/reports/verified` | Staff-reviewed report feed |
| GET | `/api/staff/reports` | Protected staff report list |
| PATCH | `/api/reports/{id}/status` | Protected status update |
| GET | `/api/reports/{id}/audit` | Protected audit history |

The current response shapes and client validation are documented in [Sprint 4 integration contracts](docs/sprint4-integration-contracts.md). `GET /api/risk-areas` requires a reachable database; the original mock response examples are no longer the current contract.

## Run locally

**Prerequisites:** Git, Python 3, Node.js/npm, and a Supabase database connection for database-backed endpoints.

```bash
git clone https://github.com/RianaMalhotra/EmberWatch.git
cd EmberWatch
cd backend
python -m venv .venv
# Activate .venv for your shell:
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
# Copy .env.example to .env and set DATABASE_URL
python app.py
```

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
# Set VITE_API_BASE_URL to the Flask origin, e.g. http://127.0.0.1:5000
npm run dev
```

Open the URL printed by Vite (typically `http://localhost:5173`). If `VITE_API_BASE_URL` is unset, the frontend uses same-origin API paths and needs an appropriate reverse proxy. Configure `CORS_ORIGINS` on the backend to allow the frontend origin. Keep `DATABASE_URL`, API keys, and other secrets in ignored local environment files or deployment secrets, **never** in frontend `VITE_*` variables or committed files.

For reporting, apply `20261112000000_fire_reports.sql` and configure backend `REPORT_HASH_SALT`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `REPORTS_STAFF_USER_IDS` (authorized Supabase Auth UUIDs). Set `TRUSTED_PROXY_COUNT=1` only for the verified single-proxy Render deployment. Set frontend `VITE_ENABLE_REPORTS=true`, `VITE_SUPABASE_URL` (project base URL, without /rest/v1), and `VITE_SUPABASE_ANON_KEY` (public/publishable key only). Never expose service-role keys or the report hash salt.

Apply the relevant migrations in `supabase/migrations/` before running loaders. Use the Supabase **session pooler** connection string. See [Database setup](docs/database.md), [Deployment guide](docs/deployment-vercel-render.md), and [Integration contracts](docs/sprint4-integration-contracts.md).

## Final demo and handoff

See the [final demo and handoff guide](docs/final-demo-handoff.md) for a reproducible walkthrough, documentation index, known limitations and release sign-off checklist (#62).

## Tests and verification

**Acceptance traceability:** [docs/acceptance-traceability.md](docs/acceptance-traceability.md) maps every acceptance criterion of the selected user stories (#2, #3, #4, #5, #6, #8, #9, #10, #12, #13) to its issue, pull request, test result and demo step, and lists the remaining gaps (#66).

Run the following commands from the indicated directories.

**Backend tests and coverage** (from `backend/`):

```bash
python -m pytest -q
python -m pytest -q \
  --cov=services.detection_pipeline \
  --cov=services.detection_validation \
  --cov=services.detection_filter \
  --cov=services.risk_scoring \
  --cov=services.report_validation \
  --cov=services.report_store \
  --cov=services.client_ip \
  --cov-report=term-missing \
  --cov-fail-under=80
```

The CI coverage gate requires at least **80% statement coverage** across these seven critical backend modules.

**Data-processing tests** (from the repository root):

```bash
python -m pytest tests -q
```

**Frontend tests, linting, and production build** (from `frontend/`):

```bash
npm test -- --run
npm run lint
npm run build
```

**Historical model validation** (from the repository root; requires internet):

```bash
python ml/validate_risk_model.py
```
**Detection confidence threshold evaluation** (from the repository root):

The committed result files allow the held-out evaluation to be reproduced without downloading the original FIRMS datasets:

```bash
python ml/evaluate_threshold_split.py
python ml/evaluate_threshold_split.py --train 2023 2024 --test 2025
python -m pytest tests/test_backtest_threshold.py tests/test_evaluate_threshold_split.py tests/test_evaluate_against_nbac.py tests/test_evaluate_against_nbac_maps.py tests/test_export_detections.py
```

GitHub Actions runs backend, data-processing, and frontend checks on pull requests targeting `main`. See [GitHub Actions](https://github.com/RianaMalhotra/EmberWatch/actions) for current CI status.

Unit tests and mocked service tests **do not** prove live Supabase connectivity or deployed data freshness. For a deployment smoke check, run `python scripts/smoke_check.py https://<backend-host> --frontend-origin https://<frontend-host>` (it checks `/api/health`, `/api/health/db`, populated `/api/risk-areas`, `/api/detections` and CORS; see the [Deployment guide](docs/deployment-vercel-render.md)), then confirm the map handles successful, empty, and failed responses. Data loader instructions are in [Environmental data](https://github.com/RianaMalhotra/EmberWatch/blob/main/docs/environmental-data.md) and [Detection provenance](https://github.com/RianaMalhotra/EmberWatch/blob/main/docs/detection-data-provenance.md).

## Repository layout

```text
backend/          Flask API, database helpers, scoring and detection services, tests
frontend/         React/Vite dashboard, Leaflet components, API clients, Vitest tests
data-processing/  FIRMS cleaning/loading and environmental data scripts
ml/               Historical risk validation script, selected events, results
supabase/         Versioned PostgreSQL/PostGIS migrations
docs/             API contracts, architecture, data provenance, setup and verification
tests/            Cross-component and data-processing tests
.github/workflows/ CI and scheduled ingestion/refresh jobs
```

## Known limitations and next steps

- Model weights, risk levels, and the 50 km zone footprint are **heuristics**; historical validation on seven selected events is a sanity check, not an estimate of predictive performance.
- Satellite detections can include non-wildfire heat sources and may be delayed; historical records must not be presented as confirmed current fires.
- NDVI remains unavailable. Missing environmental values lower coverage, and stale observations may make risk estimates unrepresentative of present conditions.
- Scheduled data refresh, live database connectivity, and deployment health require ongoing verification.
- Further model calibration, broader unbiased evaluation, additional report workflow regression coverage, and reliability hardening remain follow-up work.

## Delivery status and engineering evidence

The project progressed from a mock dashboard to a database-backed wildfire monitoring prototype. Original sprint labels are retained for traceability; course milestone planning and development sprint numbering are separate.

| Workstream | Evidence |
| --- | --- |
| Detection ingestion, classification and history | [Detection provenance](docs/detection-data-provenance.md), [history API](docs/detection-history-api.md) |
| Explainable risk and model evaluation | [Risk model](docs/risk-model.md), [threshold backtest](docs/threshold-backtest.md) |
| Public reporting and staff moderation | [Reporting](docs/reports.md), [authorization verification](docs/sprint5-moderation-auth.md) |
| Reliability and performance | [Failure handling](docs/failure-handling.md), [map performance](docs/map-performance.md), [engineering hardening](docs/engineering-hardening.md) |
| Automated quality checks and operations | [Testing and CI](docs/testing-ci.md), [monitoring and security](docs/monitoring-and-security.md), [GitHub Actions](https://github.com/RianaMalhotra/EmberWatch/actions) |
| Final acceptance and demonstration | [Acceptance matrix](docs/acceptance-traceability.md), [final demo and handoff](docs/final-demo-handoff.md) |

### Final review and release

As of November 28, 2026, the following changes are tracked separately. Review their current GitHub status before treating them as part of the deployed release.

| Pull request | Scope | Status at this documentation update |
| --- | --- | --- |
| [#115](https://github.com/RianaMalhotra/EmberWatch/pull/115) | End-user usability and accessibility | Open; pending integration |
| [#119](https://github.com/RianaMalhotra/EmberWatch/pull/119) | Security and privacy hardening | Open; pending integration |
| [#120](https://github.com/RianaMalhotra/EmberWatch/pull/120) | Requirements scope-change traceability | Open; pending integration |

The final release requires reviewed changes, passing CI, recorded deployed revisions, smoke checks and demo evidence. The acceptance matrix contains a historical snapshot and must be reconciled with the final deployment evidence. Early-warning alert simulation remains deferred; it is not the Investigation Lab's historical playback.

## Project tools and links

| Tool / platform | How we use it | URL |
| --- | --- | --- |
| GitHub repository | Source code, branches, version history, and collaboration | [EmberWatch repository](https://github.com/RianaMalhotra/EmberWatch) |
| GitHub Projects | **Project management tool** for the prioritized product backlog, sprint planning, task ownership, and Kanban workflow | [Project board](https://github.com/users/RianaMalhotra/projects/1) |
| GitHub Issues | User stories, acceptance criteria, defects, and task tracking | [Issues](https://github.com/RianaMalhotra/EmberWatch/issues) |
| GitHub Pull Requests | Code review and feature integration | [Pull requests](https://github.com/RianaMalhotra/EmberWatch/pulls) |
| GitHub Actions | CI, automated tests, and scheduled data workflows | [Actions](https://github.com/RianaMalhotra/EmberWatch/actions) |
| Vercel | Hosted React/Vite frontend | [Live dashboard](https://ember-watch-xi.vercel.app/) |
| Render | Hosting for the Flask backend | [Render](https://render.com/) |
| Supabase | Hosted PostgreSQL/PostGIS database | [Supabase](https://supabase.com/) |
| NASA FIRMS | Satellite active-fire observation source | [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/) |
| Open-Meteo | Weather and elevation data source | [Open-Meteo](https://open-meteo.com/) |

## Team and collaboration

Developed by **Team Ash Detectives** for the University of Toronto ECE444 course. See [Team members](team_members.md), [Team workflow](team_workflow.md), [Requirements](docs/requirements.md), [Contributing](CONTRIBUTING.md), and [Code of conduct](CODE_OF_CONDUCT.md).

---

**Disclaimer:** EmberWatch is a student software engineering project. It does not provide official wildfire forecasts, alerts, or evacuation guidance.

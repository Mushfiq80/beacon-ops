# Beacon Ops — Business Requirements Document (BRD)

Team: Late Light Labs · Prepared for CloudCamp Bangladesh International AI Builders Congress 2026 · Nov 20, 2026 · @Mush80

## 1. Executive Summary

Beacon Ops is an AI operations agent that guides infrastructure operators and response teams through the whole life of a disaster: cyclones, floods, heatwaves, landslides, cold waves and earthquakes: **Prepare** before landfall, **Respond** during the event, **Recover** after it.

**Product name:** Beacon Ops: AI for Disaster Operations is the international name. It is the single product name used in every country, including the Bangladesh pilot.

Before a storm, Beacon Ops turns an operator's own SOPs into site-by-site action plans for telecom towers, power substations, ports and industrial zones, and dispatches tasks to field teams with human approval. During the storm, it updates those plans from verified ground reports and satellite data. After the storm, an open-source catastrophe-model engine forecasts damage by union or upazila, with uncertainty ranges, and tells response teams where to go first, what to send and which infrastructure to restore first.

- **Users:** infrastructure operators (telecom, power, ports, industrial zones), disaster-management agencies, relief organisations and their field teams.
- **Buyers:** commercial operators pay per site; public agencies and relief organisations use the response module through donor-funded licences.
- **Differentiator:** one loop across all three phases, built on the operator's own procedures and a verified ground-truth layer (the Durjog evidence pipeline), not a generic dashboard.
- **Start:** Global by design. Bangladesh is the pilot market; the product is built to sell to operators and agencies in every country with cyclone or flood exposure.

Team Late Light Labs ("Steady light for uncertain hours") submits this BRD with the Beacon Ops concept to the *Idea to Unicorn* competition of the International AI Builders Congress 2026.

## 2. Business Problem and Opportunity

Operators and responders in cyclone and flood zones act on slow, fragmented information, so recovery starts late and effort goes to the wrong places.

**Before the storm.** Operators hold detailed SOPs (generator fuel, tower securing, evacuation of site staff, spares), but turning them into a site-specific, time-ordered task list for hundreds of sites is manual. Warnings are generic; tasks are not tracked.

**During the storm.** Ground truth is scarce. Reports arrive as unverified WhatsApp photos and calls, with no location check, no flood depth and no way to tell a real report from a recycled one.

**After the storm.** Response teams (disaster management, fire service, Red Crescent, NGOs, operator crews) decide where to go first from partial reports. Damage assessment takes days. Restoration order is set by habit, not by how many people each repaired site brings back online.

**Opportunity.**

- Bangladesh is the pilot market, but cyclones and floods repeat every season across South Asia, Southeast Asia, East Africa, the Pacific and the Caribbean, and each place needs the same planning, verification and recovery work.
- Operators already pay for resilience (backup power, redundancy, insurance). Beacon Ops sells the operational layer on top.
- Open tools now make a credible damage-forecast engine feasible without a proprietary catastrophe model: an open-source risk framework, open building footprints, free Sentinel imagery and open flood forecasts.
- The same loop works wherever tropical cyclones and river floods occur, so the product is not tied to one country.

*Note: market-size figures are deliberately left out of this draft until sourced; see open items in section 13.*

## 3. Vision, Objectives and Success KPIs

**Vision:** every operator and response team in any cyclone or flood zone in the world has a clear, verified, step-by-step plan before, during and after the event.

The targets below are proposed for the pilot and must be validated with the first operator; they are not claims of current performance.

| ID | Business objective | KPI | Proposed pilot target |
| --- | --- | --- | --- |
| O1 | Cut planning effort before a storm | Time from forecast alert to approved site plans for all sites | Hours, not days; measured against the operator's manual baseline |
| O2 | Raise task completion before landfall | Share of dispatched tasks confirmed done by field teams | Measured per storm; target agreed with operator |
| O3 | Trustworthy ground truth | Share of field reports verified and geolocated; false-report rate | Reported with calibrated confidence |
| O4 | Useful damage forecast | Area-level error against official post-event damage reports (backtest on past cyclones) | Stated as a range per union; reported honestly, including misses |
| O5 | Faster, better-ordered recovery | Time to first response-team dispatch; share of affected people reached by the first restoration batch | Compared with the previous storm |
| O6 | Commercial traction | Sites under contract; paying operators; renewals | Defined in the go-to-market plan (section 12) |
| O7 | Responsible AI | Share of AI-initiated actions approved by a human; audit-log coverage | 100% of outbound dispatches human-approved in the pilot |

## 4. Scope, Assumptions and Constraints

Beacon Ops is a global product with a Bangladesh pilot. The platform covers six hazards: cyclones, floods, heatwaves, landslides, cold waves and earthquakes. The first release is deepest and validated for Bangladesh cyclones and river or coastal floods, but its design, pricing and sales target every country with this exposure, for infrastructure operators and the response teams that work with them.

**In scope**

- Site and SOP onboarding; site-level risk scoring; time-ordered action plans.
- Human-approved task dispatch by WhatsApp and SMS, with confirmation tracking.
- Ingestion of verified ground reports and satellite or forecast data to update plans.
- Area-level damage and impact forecast (union or upazila) with uncertainty ranges.
- Response-team advice: dispatch priority, resource allocation, route and restoration order.
- Automatic after-action report; audit log; Bangla and English interface.

**Out of scope for the first release**

- Building-level damage prediction.
- Fully autonomous action without human approval.
- Weather forecasting itself: Beacon Ops consumes official and open forecasts, it does not replace them.
- Insurance, lending or claims products.
- Drought, wildfire, tsunami and other hazards (later phases).

**Assumptions**

- Operators will share site lists and SOPs for the pilot.
- Official forecasts and open satellite and building-footprint data stay accessible.
- Field teams can use WhatsApp or SMS; connectivity may fail, so offline fallbacks are needed.

**Constraints**

- Small founding team and a short build window before the Congress.
- Damage-model accuracy depends on available local damage records and vulnerability curves, which are still unverified for Bangladesh.

### Hazard coverage

Cyclones and floods are built in full. The other four hazards reuse the same platform (sites, SOP agent, dispatch, evidence, response advice) and add their own hazard layer. Each needs its own data and validation before it is offered to customers.

| Hazard | Prepare | Respond | Recover | Depth in the first release | Main caveat |
| --- | --- | --- | --- | --- | --- |
| Cyclone | Track and wind forecast; site risk; SOP tasks | Verified reports; plan updates | Damage forecast by area; response and restoration advice | Full | Local damage data and vulnerability curves unverified |
| Flood | Flood forecast; site risk; SOP tasks | Flood depth from photos; satellite water mapping | Damage forecast; open and blocked routes | Full | Satellite revisit time and cloud cover limit timing |
| Heatwave | Heat forecast; tasks for cooling, staffing and load; at-risk site list | Heat-stress and outage reports | Service-impact review; after-action report | Plan and risk layer only | Harm is mostly to people and services, not structures, so the damage model does not apply as is |
| Landslide | Rainfall-triggered susceptibility from terrain and rain; road and site closure tasks | Verified reports of slope failure and blocked roads | Priority and route advice for affected areas | Preliminary susceptibility layer | Needs slope, soil and past-event data, which are unverified |
| Cold wave | Cold forecast; tasks for fuel, power and shelter; vulnerable-area list | Outage and cold-stress reports | After-action report | Plan and alert layer only | Impact is mainly on people; infrastructure damage is small |
| Earthquake | No reliable advance forecast: preparedness plans, site inspection checklists, drills | Shaking reports from official sources and field reports | Building-damage forecast with the Open Cat Model; response and restoration advice | Post-event scenario only | Prepare is about readiness, not warning; needs shaking data and building vulnerability curves |

Cyclone and flood are the only hazards promised for the Congress demo. The others are shown as configuration and plan templates, not as validated forecasts.

## 5. Stakeholders and User Roles

Beacon Ops has seven user roles; the first four use it daily in a storm season, the last three use its outputs.

| Role | Who they are | What they need from Beacon Ops | Main modules |
| --- | --- | --- | --- |
| Operations Manager | Head of network, grid or port operations at a customer | Site-by-site plan, live status, a single view of risk and progress | Plan, Live board, Reports |
| Field Team Member | Technician, site guard, crew leader | Short Bangla task on WhatsApp or SMS; one-tap confirm; a way to send a photo | Dispatch, Report channel |
| Command Centre Analyst | Control-room staff at an operator or agency | Verified reports, flood-depth readings, conflicting-report flags | Evidence board |
| Response Coordinator | Disaster-management, fire-service, Red Crescent or NGO coordinator | Damage forecast by area, where to send teams first, what to send, open routes | Damage map, Response plan |
| Platform Admin | Beacon Ops customer admin | Users, sites, SOP library, approvals, audit trail | Admin, Audit |
| Executive / Donor | Management, ministry official, donor programme officer | Plain-language situation brief and after-action report | Reports |
| Community Reporter | Local volunteer or resident | A simple way to report water depth or damage by WhatsApp or voice | Report channel |

**Other stakeholders:** national forecasting and flood-warning agencies (data providers, not customers), local government, telecom and power regulators, and university or research partners for model validation.

## 6. How the Software Is Used

One storm runs through three phases, and each phase hands its output to the next.

### 6.1 Set-up (once, before the season)

1. The Platform Admin uploads the site list (name, type, coordinates, criticality, backup power) and the operator's SOPs.
2. Beacon Ops reads the SOPs, breaks them into tasks and links each task to a site type and a trigger (for example "wind forecast above a threshold at the site").
3. The admin reviews the task library, assigns roles and sets who must approve outbound messages.

### 6.2 Prepare (about 72 hours to landfall)

1. A cyclone or flood forecast crosses a configured threshold; Beacon Ops raises an alert to the Operations Manager.
2. It scores every site for wind, surge and flood risk and sorts them.
3. For each site it drafts a time-ordered plan (secure equipment, refuel generators, move spares, shut down or evacuate).
4. The manager reviews and approves; Beacon Ops sends each task in Bangla by WhatsApp or SMS to the right Field Team Member.
5. Field teams confirm with one tap or reply with a photo; the live board shows what is done and what is late.

### 6.3 Respond (during the event)

1. Community Reporters and field teams send photos, voice notes or text to the report channel.
2. The evidence pipeline checks each report (real, recent, in the claimed place), estimates flood depth from the photo where possible, and marks confidence, including "unsure".
3. Verified reports and new satellite or forecast data update site status and the plan.
4. The Command Centre Analyst sees conflicts and gaps; Beacon Ops proposes updated tasks, which a human approves.

### 6.4 Recover (after the event)

1. Beacon Ops produces an area-level damage and impact forecast (union or upazila) with ranges, and refines it as satellite passes and verified reports arrive.
2. The Response Coordinator opens the response plan: which areas first, how many boats, relief packs and medical teams each needs, which routes are open.
3. The operator side gets a restoration order: which tower or substation to bring back first to restore service to the most people.
4. After operations settle, Beacon Ops writes the after-action report: what was planned, what happened, what the forecast got right and wrong. Results flow back into the model calibration and the SOP library.

**Worked scenario.** A cyclone is forecast to cross the coast in 72 hours. A telecom operator's manager approves 300 site plans in one sitting; field crews confirm generator refuelling by WhatsApp. After landfall, 40 verified photos show flooding along one upazila's main road. Beacon Ops lowers the access score for that area, reroutes two crews, and the damage map shows that upazila ranked first for relief. Two days later the after-action report compares forecast with official damage counts. *(Illustrative scenario, not data.)*

## 7. Business and Functional Requirements

Priority: **M** = must have for the MVP, **S** = should have for the pilot, **C** = could have later.

### 7.1 Site and SOP management (Prepare)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-01 | Import sites by CSV, form or map pin, with type, criticality and backup-power details | M |
| FR-02 | Upload SOPs (PDF, Word, text); the system extracts tasks and links them to site types and triggers | M |
| FR-03 | Task library editable by an admin; every AI-extracted task needs human confirmation | M |
| FR-04 | Site-level risk score for wind, surge and flood, with the inputs shown | M |
| FR-05 | Time-ordered action plan per site, generated from the SOP, the forecast and the risk score | M |
| FR-06 | Dispatch tasks by WhatsApp and SMS in Bangla or English, only after human approval | M |
| FR-07 | Task confirmation tracking (done, late, blocked) on a live board | M |
| FR-08 | Escalation when a task is late or blocked | S |

### 7.2 Live situation and evidence (Respond)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-09 | Report intake by WhatsApp (photo, voice, text) and web form | M |
| FR-10 | Automatic checks: relevance, duplicate or recycled image, claimed location versus image evidence | M |
| FR-11 | Flood depth estimate from photos using reference objects, with an uncertainty range | S |
| FR-12 | Every report labelled with a confidence level, including "unsure" | M |
| FR-13 | Evidence board with map, timeline and conflict flags for analysts | M |
| FR-14 | Plan updates triggered by verified evidence, proposed to a human for approval | M |
| FR-15 | Warning-receipt loop: confirm that a warning reached the people at risk | C |

### 7.3 Damage forecast and response advice (Recover)

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-16 | Hazard layer: cyclone wind and surge, flood extent and depth from forecasts and satellite data | M |
| FR-17 | Exposure layer: buildings, roads, towers, substations, population by area | M |
| FR-18 | Area-level damage and impact forecast (union or upazila) with low, expected and high values | M |
| FR-19 | Backtest and calibration on past cyclones; error against official damage reports shown to the user | M |
| FR-20 | Forecast refreshed as new satellite passes and verified reports arrive | S |
| FR-21 | Response plan: priority areas, resource allocation (boats, relief, medical teams), open and blocked routes | M |
| FR-22 | Restoration order for infrastructure by population restored per repair | S |
| FR-23 | Plain-language advice for each team in Bangla, with the reasoning and data shown | M |

### 7.4 Platform

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-24 | Role-based access, per-customer data isolation, single sign-on option | M |
| FR-25 | Full audit log of AI suggestions, human approvals and messages sent | M |
| FR-26 | After-action report generated automatically (PDF and web) | M |
| FR-27 | Exports: CSV, GeoJSON and PDF; a read-only API for partners | S |
| FR-28 | Simulation mode: replay a past cyclone to train staff and demonstrate the product | S |
| FR-29 | Admin dashboard for usage, message delivery and system health | S |

## 8. AI Approach

Beacon Ops uses language-model agents where the work is reading, planning and writing, and numerical models where the work is forecasting and optimising. A human approves every action that leaves the system.

| Component | What it does | Method |
| --- | --- | --- |
| SOP-to-plan agent | Reads SOPs, extracts tasks and triggers, drafts site plans and Bangla messages | LLM with retrieval over the operator's SOPs and site data; structured output; human confirmation |
| Tool layer | Lets agents call risk, map, dispatch and report functions in a controlled way | Tool-calling through MCP servers with scoped permissions |
| Report triage | Classifies incoming Bangla and English reports and filters noise cheaply first | Small classifier cascade, then LLM only for unclear cases |
| Verification agent | Checks image reuse, location and consistency; returns a calibrated confidence including "unsure" | Image and metadata checks, geospatial cross-checks, LLM reasoning |
| Flood-depth reader | Estimates water depth from a photo using reference objects of known size | Vision-language model plus reference-object sizes; reported with a range |
| Open Cat Model | Forecasts damage by union or upazila with low, expected and high values | Open-source catastrophe-risk framework (CLIMADA) for hazard, exposure and vulnerability; gradient-boosting calibration on past cyclones |
| Response optimiser | Chooses which areas get which teams and supplies first, and the restoration order | Constraint and routing optimisation (Google OR-Tools) |
| Advice writer | Turns the optimiser output into short Bangla instructions with reasons | LLM constrained to the computed result; no new numbers invented |

### 8.1 Open Cat Model: how the damage forecast is built

1. **Hazard:** cyclone track and wind (IBTrACS history and live forecasts), storm surge, flood depth and extent (GloFAS forecasts, Sentinel-1 water mapping, verified ground points).
2. **Exposure:** buildings (Google Open Buildings, Microsoft footprints, OpenStreetMap), roads, towers, substations, population.
3. **Vulnerability:** how much damage each structure type takes at a given wind speed or water depth, from published curves, adjusted locally.
4. **Loss:** hazard × exposure × vulnerability, aggregated to union or upazila.
5. **Local calibration:** gradient boosting is trained on past Bangladesh cyclones against official damage reports, so the physics-based result is corrected to local reality.
6. **Update:** as new satellite passes and verified reports arrive, the forecast is re-run and the range narrows.

### 8.2 Honest limits

- Ten-metre Sentinel imagery cannot see building-level damage, so results are shown by area with ranges, never as a single number.
- Bangladesh vulnerability curves and damage records may be thin. If they are, the first release is labelled a preliminary model with imported curves.
- High-resolution imagery from open-data programmes after a disaster is not guaranteed and is treated as a bonus.
- The product speaks of scenarios and forecasts, not certainties.

## 9. System Architecture and Technology Stack

Beacon Ops is a web platform with a thin web and mobile front end, an API layer, an agent and model layer, and a geospatial data layer. The choices below favour tools the team already ships with and open components that avoid licence cost.

| Layer | Choice | Why |
| --- | --- | --- |
| Web front end | Next.js and React with TypeScript; Tailwind CSS; MapLibre GL for maps | Fast to build; team experience; open map stack with no per-load fee |
| Field channel | WhatsApp Business Cloud API and a local SMS gateway; optional Flutter app later | Field teams already use WhatsApp; SMS is the fallback when data fails |
| API and orchestration | Python FastAPI services; background workers with a queue (Redis) | Python is where the geospatial and ML libraries live |
| Agent layer | LLM through a provider-neutral client; tool calling through MCP servers; retrieval over SOPs | Keeps the model swappable; controlled, auditable tool access |
| Database | PostgreSQL with PostGIS and pgvector | One store for sites, tasks, geometries and SOP embeddings |
| Geospatial and ML | GeoPandas, Rasterio, CLIMADA, XGBoost, Google OR-Tools, Sentinel Hub or open Sentinel archives | Open tools for hazard, exposure, calibration and optimisation |
| Data ingestion | Scheduled jobs for forecasts, tracks, satellite passes and footprints | Repeatable pipelines, logged and replayable |
| File storage | S3-compatible object storage | Photos, SOPs, rasters and reports |
| Security | OIDC single sign-on, role-based access, row-level isolation per customer, encrypted storage, audit log | Operators will not onboard without it |
| Deployment | Docker containers; GitHub Actions CI; cloud VPS for the pilot, managed Kubernetes at scale | Cheap to start, portable to a customer's cloud |
| Observability | Structured logs, metrics and alerts for pipelines, messages and model runs | Storm-time failures must be seen at once |

&#91;embedded content: architecture · 4 layers, 3 core engines\]

Users reach Beacon Ops through the web app or WhatsApp and SMS. Every request passes one API that enforces approvals and logs actions before the agents, the evidence checks or the damage model run.

## 10. Data Requirements

Beacon Ops needs four kinds of data: what is coming, what is exposed, what the customer owns, and what is reported from the ground. Access terms and licences for each source must be confirmed before the pilot; this table lists intended sources, not confirmed agreements.

| Data | Intended source | Used for | Status to confirm |
| --- | --- | --- | --- |
| Cyclone tracks (history) | IBTrACS | Hazard calibration, backtests | Open; confirm licence terms |
| Cyclone and weather forecasts | Official national forecasts and open global models | Alerts, risk scores, hazard layer | Agreement and API access needed |
| River and flood forecasts | GloFAS and national flood-warning data | Flood hazard and lead time | Confirm access and resolution |
| Satellite imagery | Sentinel-1 (radar water mapping), Sentinel-2 (optical) | Flood extent, change detection | Free and open |
| Building footprints | Google Open Buildings, Microsoft footprints, OpenStreetMap | Exposure | Open; check coverage and licence |
| Roads, admin boundaries, population | OpenStreetMap, national census boundaries, open population grids | Exposure, routing, area aggregation | Confirm boundary version and licence |
| Damage records from past cyclones | Official post-event assessments and published studies | Model calibration and backtest | Availability unverified |
| Vulnerability curves | Published literature and CLIMADA defaults, adjusted locally | Damage model | Local fit unverified |
| Customer sites and SOPs | Operator, under a data agreement | Plans, dispatch, risk scoring | Pilot agreement |
| Field and community reports | Own WhatsApp and web channel | Ground truth, depth, damage checks | Consent and privacy notice required |

**Data rules**

- Customer data is isolated per customer and is never used to train another customer's model without written consent.
- Photos and locations from community reporters are used with consent, stored securely and minimised; faces and personal identifiers are not stored in the evidence record.
- Every model output keeps a link to the inputs and versions that produced it.

## 11. Non-Functional Requirements

| ID | Area | Requirement |
| --- | --- | --- |
| NFR-01 | Localization | Bangla-first interface and messages (Bangla script), English second; Bangla voice-note and text intake; dates, numbers and place names in local form |
| NFR-02 | Low connectivity | Field tasks work over SMS; the web app caches the last plan and syncs when the connection returns |
| NFR-03 | Availability | Core services designed for high availability during storm windows, with a tested failover and a read-only fallback |
| NFR-04 | Performance | Plan generation for a few hundred sites and map views must load within seconds under storm-time load; exact targets set in the pilot |
| NFR-05 | Security | Encryption in transit and at rest; role-based access; per-customer isolation; secrets managed outside code |
| NFR-06 | Auditability | Every AI suggestion, approval, message and model run is logged with inputs, versions and the approving person |
| NFR-07 | Human oversight | No outbound dispatch, public message or resource order is sent without a named human approval |
| NFR-08 | Explainability | Every risk score, damage range and priority shows its main drivers and data sources in plain language |
| NFR-09 | Uncertainty | Forecasts show ranges and confidence, never a single unqualified number; "unsure" is an allowed answer |
| NFR-10 | Privacy | Consent for community reporters; data minimisation; retention limits; compliance with applicable Bangladesh data rules and customer policies |
| NFR-11 | Fairness | Response advice is checked so that remote or low-connectivity areas are not ranked lower only because they report less |
| NFR-12 | Portability | Containerised; deployable in a customer's own cloud or on-premise environment |
| NFR-13 | Accessibility | Readable on low-end phones; large touch targets; high-contrast map mode |

**Responsible-AI note.** Beacon Ops advises; people decide. Where the model is unsure, it says so, and the interface keeps the evidence one tap away. Reports from the ground are the correction signal for the forecast, not the other way round.

### Global design requirements

The Bangladesh pilot must not hard-wire anything that blocks the next country.

| ID | Requirement |
| --- | --- |
| GR-01 | Multi-country configuration: each country has its own sites, admin areas, hazard sources, data sources and rules, switched on by configuration, not code changes |
| GR-02 | Multi-language by design: all interface text and AI messages come from language packs; Bangla and English first, then new languages added without a rebuild |
| GR-03 | Pluggable data sources: forecast, track, flood and footprint providers sit behind adapters, so a country's official source replaces a global open one |
| GR-04 | Per-country model calibration: the Open Cat Model is calibrated and backtested on each country's past events before it is offered there; uncalibrated countries are labelled preliminary |
| GR-05 | Configurable messaging channels: WhatsApp, SMS and other local channels per country, with local gateways |
| GR-06 | Local units, time zones, calendars and administrative levels (for example union and upazila in Bangladesh, district or municipality elsewhere) |
| GR-07 | Data residency options: customer data can be hosted in-country or in the customer's own cloud where law or policy requires |
| GR-08 | Country SOP libraries: reusable templates per hazard and site type that customers adapt, improving with each deployment |
| GR-09 | Local compliance review before launch in each country: data protection, telecom and disaster-management rules |

## 12. Business Model, Customers and Path to Scale

Beacon Ops earns from operators who must protect assets, and extends to public and relief users whose work depends on the same data. Prices are not set in this draft; they will be fixed after the first customer conversations.

| Segment | Who pays | What they buy | Model |
| --- | --- | --- | --- |
| Infrastructure operators | Telecom, power, port and industrial-zone operators | Prepare and Respond modules; Recover advice for their own restoration | Annual subscription per site, with tiers by number of sites |
| Public agencies | Disaster-management, city and local government bodies | Response plan, damage map, after-action reports | Licence funded by government or donor programmes |
| Relief organisations | UN agencies, NGOs, Red Crescent | Response module and damage forecast for their operations | Programme-funded licence; per-event access |
| Data and services | Insurers, researchers, development banks | Aggregated, anonymised after-action datasets; model validation studies | Project-based; only with customer consent |

**Go-to-market**

1. **Pilot** with one telecom or power operator in one coastal region: a single storm season, free or low-cost, in exchange for data access and a case study.
2. **Land and expand** across the operator's regions, then to other operators in the same country.
3. **Public and donor channel:** use the commercial operators' pilot results to win response-module licences with disaster-management bodies and relief organisations.
4. **Region by region:** enter other countries with similar exposure, using local partners, and adding each country's SOP library, language, data sources and damage-model calibration. Bangladesh is the reference case that proves the product.

**Why this can grow into a large company**

- **Recurring revenue per asset:** each site is billed every year, not once.
- **Data flywheel:** every storm adds SOPs, verified reports and after-action results that improve the plans and the damage model for the next customer.
- **Three buyer types, one platform:** operators fund the product; agencies and relief bodies add scale and credibility.
- **Repeatable geography:** the loop and the stack travel; only data layers and language change.

This is a hypothesis for the Congress judges and for the pilot to test; it is not a revenue forecast.

## 13. Risks, Limitations and Open Items

| Risk | Why it matters | Mitigation |
| --- | --- | --- |
| Damage data or vulnerability curves are thin for Bangladesh | Forecast could be wrong or unconvincing | Label the first release as preliminary; start from published curves; backtest openly and show error; seek partners for damage records |
| Forecast read as certainty | Poor decisions, loss of trust | Ranges everywhere; "scenario" wording; confidence shown; "unsure" allowed |
| False or recycled field reports | Plans updated on bad evidence | Verification pipeline; human approval before any plan change; conflict flags |
| LLM errors in plans or Bangla messages | Wrong task sent to a field team | Human approval on every dispatch; templates for critical safety steps; tests on Bangla wording with real staff |
| Connectivity fails in a storm | Messages do not arrive | SMS fallback; offline cache; delivery tracking and escalation |
| Data access (forecasts, imagery) is delayed or restricted | Core layers missing | Use open sources first; start access talks early; design the hazard layer to swap sources |
| Customer SOPs and site data are sensitive | Operators refuse to share | Per-customer isolation; on-premise or customer-cloud option; clear data agreement |
| Small team and short timeline | MVP too thin | Build one end-to-end storm replay first; cut features by the priorities in section 7 |
| Unfair ranking of hard-to-reach areas | Aid goes to better-connected places | Fairness check (NFR-11); coordinators can override with a reason |
| Reliance on a single LLM vendor | Cost, outage or policy change | Provider-neutral client; keep critical logic in deterministic code |

**Open items to close before the pilot**

- Confirm the exact Idea to Unicorn submission deadline with the organisers (website says 20 November 2026; the guide and the form differ).
- Check name and domain availability for "Beacon Ops" and "Late Light Labs".
- Source market-size figures (number of sites, operators and exposed population) from public documents.
- Confirm licences for every data source in section 10.
- Find one operator or agency willing to review the SOP-to-plan flow.

## 14. MVP, Roadmap and Acceptance Criteria

The MVP for the Congress is one end-to-end storm replay: a past Bangladesh cyclone played through Prepare, Respond and Recover with sample operator data. It proves the loop, not the full product.

The replay covers a cyclone with flooding. Heatwave, landslide, cold-wave and earthquake appear as selectable hazards with their plan templates and risk layers, clearly marked as preliminary (see the hazard coverage table in section 4).

**MVP scope (must-have requirements from section 7)**

1. Upload a sample SOP and site list; see the extracted tasks and a site risk map (FR-01 to FR-05).
2. Approve and "dispatch" tasks to a simulated WhatsApp thread, with confirmations on a live board (FR-06, FR-07).
3. Feed in sample field reports; see verification, confidence and a plan update (FR-09 to FR-14).
4. View the area-level damage forecast with ranges for the replayed cyclone, compared with the official record where available (FR-16 to FR-19).
5. Open the response plan and restoration order, then the generated after-action report (FR-21, FR-23, FR-26).

**Acceptance criteria**

- A new user completes steps 1 to 5 in the Bangla interface without help.
- Every dispatch in the demo needs a human approval, and the audit log shows it.
- The damage forecast shows low, expected and high values for each area and states its error against past data honestly, including where it is weak.
- Each response recommendation can be opened to show its reasoning and data sources.
- The system recovers from a failed message or missing data source without losing the plan.

**Roadmap**

&#91;embedded content: roadmap · 4 phases, 3 gates\]

Phase 1 and 2 dates come from the Congress timetable; phases 3 and 4 depend on gate 2, which depends on finding a pilot operator.

## 15. Appendix: Glossary and Sources

| Term | Meaning |
| --- | --- |
| BRD | Business Requirements Document |
| SOP | Standard operating procedure: an operator's written steps for an event |
| Hazard, exposure, vulnerability | The three inputs to a catastrophe model: what hits, what is in the way, how badly it breaks |
| Open Cat Model | Beacon Ops' damage-forecast engine, built on open-source tools and calibrated on local cyclones |
| RAG | Retrieval-augmented generation: the language model answers from retrieved documents |
| MCP | Model Context Protocol: a standard way for agents to call tools |
| Union, upazila | Local administrative areas in Bangladesh, used as forecast units |
| Durjog evidence pipeline | Team's verified ground-report layer: classification, verification, flood-depth reading, confidence |
| IBTrACS, GloFAS, Sentinel | Open cyclone-track archive, global flood forecasting system, and the European Earth-observation satellites |

**Sources and basis**

- Competition format and judging weights: International AI Builders Congress 2026 participants' guide (CloudCamp Bangladesh), as read earlier in this project.
- Damage-model framework: [CLIMADA](https://github.com/CLIMADA-project/climada_python), open-source climate-risk framework.
- Other data and tools named in sections 8 to 10 are from the team's working knowledge. Their availability, resolution and licences have not been re-verified for this draft and are listed as open items in section 13.
- Scenario, KPI targets and business model are proposals to test in the pilot, not measured results.

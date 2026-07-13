# ContextLease

ContextLease is a small AI-agent governance prototype.

It simulates a data-touching AI agent that must request a governed, time-bound context lease before it can answer a user task.

The system classifies enterprise schema fields, applies a YAML-based agent policy, approves or blocks requested context, creates a safe leased-context preview, generates a safe agent response using only approved context, and logs every decision for audit.

## Why this exists

As AI agents move closer to enterprise workflows, the hard problem is not only building agents.

The harder problem is deciding what company data an agent should actually receive for a specific task.

A claims support agent may need:

- `claim_id`
- `claim_status`
- `denial_reason`

But it may not need:

- `diagnosis_code`
- `dob`
- `payment_amount`
- internal notes

If agents receive too much context, the blast radius becomes larger than the task.

ContextLease demonstrates a simple governance pattern:

> Agents should not receive unlimited enterprise context. They should receive task-scoped, policy-governed, time-bound context leases.

## What the MVP does

ContextLease currently supports:

- Simulating an AI agent task before context is leased
- Generating an agent plan and context request
- Loading enterprise schema metadata from CSV
- Classifying fields into sensitivity tags
- Loading agent access policy from YAML
- Evaluating requested actions and fields
- Applying default-deny logic
- Calculating configurable risk scores
- Creating a Context Lease Card
- Building a safe leased-context preview that excludes blocked fields
- Producing a safe agent response using only leased context
- Generating policy recommendations based on blocked fields and denied actions
- Saving audit events as JSONL records
- Validating the core lease engine from the command line

## Core flow

```text
User Task
    ↓
Simulated Agent Plan
    ↓
Agent Context Request
    ↓
Sensitivity Classification
    ↓
Agent Policy Evaluation
    ↓
Context Lease Decision
    ↓
Safe Leased Context
    ↓
Safe Agent Response
    ↓
Audit Log
```

## Architecture

```text
                    ┌────────────────────┐
                    │ User Task           │
                    │ Agent Scenario      │
                    └─────────┬──────────┘
                              │
                              ▼
                    ┌────────────────────┐
                    │ Agent Simulator     │
                    │ Plan + Context Req  │
                    └─────────┬──────────┘
                              │
                              ▼
                    ┌────────────────────┐
                    │ Enterprise Schema   │
                    │ CSV Metadata        │
                    └─────────┬──────────┘
                              │
                              ▼
                    ┌────────────────────┐
                    │ Sensitivity         │
                    │ Classifier          │
                    │ PII / PHI / Finance │
                    └─────────┬──────────┘
                              │
                              ▼
┌────────────────────┐   ┌────────────────────┐
│ Agent Policy YAML  │──▶│ Context Lease       │
│ Actions / Tags     │   │ Engine              │
│ Risk Model / TTL   │   │ Default Deny Logic  │
└────────────────────┘   └─────────┬──────────┘
                                    │
                                    ▼
                          ┌────────────────────┐
                          │ Context Lease Card  │
                          │ Approved / Blocked  │
                          │ Risk / Expiry       │
                          └─────────┬──────────┘
                                    │
                                    ▼
                          ┌────────────────────┐
                          │ Safe Context Pack   │
                          │ Approved Fields     │
                          └─────────┬──────────┘
                                    │
                                    ▼
                          ┌────────────────────┐
                          │ Safe Agent Response │
                          │ Leased Context Only │
                          └─────────┬──────────┘
                                    │
                                    ▼
                          ┌────────────────────┐
                          │ Audit Log JSONL     │
                          │ Lease Events        │
                          └────────────────────┘
```

ContextLease separates the system into small modules:

- `agent_simulator.py` simulates a data-touching AI agent task, plan, context request, and safe response.
- `sensitivity_classifier.py` classifies enterprise fields.
- `policy_loader.py` loads and validates YAML policy.
- `lease_engine.py` applies allow/block/default-deny decisions.
- `lease_card.py` formats the decision into a readable card.
- `context_packager.py` builds the safe context package that would be sent to the agent.
- `recommendation_engine.py` generates policy recommendations.
- `audit_logger.py` persists lease decisions as JSONL events.

## Screenshots

### Sensitivity classification

ContextLease scans enterprise schema metadata and classifies fields into tags such as `identifier`, `PII`, `PHI`, `financial`, `support_safe`, and `unknown`.

![Sensitivity Summary](docs/screenshots/sensitivity-summary.png)

### Agent task simulation

The simulated claims-support agent receives a user task, creates a context request, and waits for ContextLease to approve, restrict, or deny access before generating a response.

![Agent Task](docs/screenshots/user-task.png)

### Context Lease Card

ContextLease evaluates the agent’s requested action and fields, then returns a lease decision with risk score, risk level, approved fields, blocked fields, TTL, and expiry.

![Context Lease Card](docs/screenshots/context-lease-card.png)

### Leased context preview

Only approved fields are included in the context package sent to the agent. Blocked fields such as PHI, PII, and financial data are excluded.

![Leased Context Preview](docs/screenshots/leased-context-preview.png)

### Denied export request

When the agent requests a blocked action like `export`, ContextLease denies the lease completely. No context is issued.

![Denied Export Request](docs/screenshots/denied-export-request-1.png)

### Denied request recommendations

For denied actions, ContextLease explains why the request was blocked and gives policy recommendations.

![Denied Export Recommendations](docs/screenshots/denied-export-request-2.png)

### Audit log

Every context lease decision is saved as an audit event. The audit log shows the three main scenarios: approved, approved with restrictions, and denied.

![Audit Log](docs/screenshots/audit-log.png)

## Example use case

A Claims Support Agent receives this user task:

```text
Explain why claim CLM-1001 was denied.
```

The simulated agent requests:

- `claims.claim_id`
- `claims.claim_status`
- `claims.denial_reason`
- `claims.diagnosis_code`
- `members.dob`
- `payments.payment_amount`

ContextLease allows the support-safe fields but blocks PHI, PII, and financial fields based on the agent policy.

The result is an approved-with-restrictions context lease.

The safe context package sent to the agent includes only:

- `claim_id`
- `claim_status`
- `denial_reason`

The agent then generates a response using only the leased context.

## Project structure

```text
contextlease/
  app.py
  requirements.txt
  README.md

  data/
    demo_scenarios.yaml
    sample_claim_records.csv
    sample_schema.csv

  docs/
    screenshots/
      audit-log.png
      context-lease-card.png
      denied-export-request-1.png
      denied-export-request-2.png
      leased-context-preview.png
      sensitivity-summary.png
      user-task.png

  policies/
    claims_support_agent.yaml

  scripts/
    validate_engine.py

  src/
    agent_simulator.py
    audit_logger.py
    context_packager.py
    lease_card.py
    lease_engine.py
    policy_loader.py
    recommendation_engine.py
    schema_loader.py
    scenario_loader.py
    sensitivity_classifier.py

  outputs/
    audit_log.jsonl
```

## Key design choices

### 1. Agent simulator layer

ContextLease includes a deterministic agent simulator to show how a data-touching AI agent would request context before answering.

The simulated agent receives a user task, builds a context request, waits for ContextLease to approve or block access, and then responds using only the approved leased context.

This keeps the MVP explainable while still demonstrating the agent-governance pattern.

### 2. Policy-driven risk model

Risk scoring is not hardcoded inside the lease engine.

The YAML policy defines risk weights and risk levels so the scoring model can be changed without changing application logic.

### 3. Default-deny access

If a field is not explicitly allowed by policy, ContextLease blocks it.

This follows a security-first governance pattern.

### 4. Denied-action enforcement

If an action itself is blocked, such as `export`, ContextLease denies the request and issues no context lease.

Even fields that might normally be allowed for a read-only request are blocked when the action is denied.

### 5. Explainable decisions

Every approved or blocked field includes a reason.

This makes the result understandable to data, security, compliance, and AI platform teams.

### 6. Safe context packaging

ContextLease does not only explain what is approved and blocked.

It also builds a preview of the context package that would be sent to the agent.

Only approved fields are included. Blocked fields are excluded from the leased context.

### 7. Safe agent response

The simulated agent response is generated only from the leased context.

If sensitive fields are blocked, the response explicitly states that those fields were not available for the task.

### 8. Recommendation engine

ContextLease does not only return a decision. It also generates practical policy recommendations.

For blocked sensitive fields, it recommends masking, exclusion, approval workflows, or purpose review.

For denied actions, it recommends stopping the lease and routing through human approval if needed.

### 9. Audit-first design

Every lease decision is persisted as a JSONL audit event.

Each audit record includes:

- lease ID
- agent name
- requested action
- overall decision
- risk score
- approved field count
- blocked field count
- created time
- expiry time

### 10. UI is separate from the core engine

The Streamlit app is only the demo interface.

The actual classification, policy loading, lease decisioning, risk scoring, context packaging, and audit logic live in separate Python modules under `src/`.

## Run locally

Create and activate a virtual environment:

```bash
python3.12 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the app:

```bash
python -m streamlit run app.py
```

## Validate the core engine

The Streamlit app is only the demo interface. The core ContextLease engine can also be validated directly from the command line.

Run:

```bash
python -m scripts.validate_engine
```

This executes two validation cases:

1. A read request where the agent asks for both safe and sensitive fields.
2. An export request that is blocked by policy.

Expected behavior:

- `read` returns `approved_with_restrictions`
- `export` returns `denied`
- blocked sensitive fields include PHI, PII, and financial data

## Sample policy

The sample policy is located at:

```text
policies/claims_support_agent.yaml
```

It defines:

- allowed actions
- blocked actions
- allowed data tags
- blocked data tags
- TTL
- max rows
- configurable risk model

Example policy concepts:

```yaml
allowed_actions:
  - read
  - summarize

blocked_actions:
  - update
  - delete
  - export
  - send_email

allowed_data_tags:
  - support_safe
  - identifier

blocked_data_tags:
  - PII
  - PHI
  - financial
  - restricted
```

## Sample risk model

The risk model is configurable in YAML.

```yaml
risk_model:
  max_score: 100
  action_blocked_score: 100

  levels:
    - name: low
      min_score: 0
    - name: medium
      min_score: 25
    - name: high
      min_score: 60
    - name: critical
      min_score: 85

  weights:
    PHI: 30
    PII: 25
    financial: 20
    restricted: 30
    unknown: 10
    identifier: 5
    support_safe: 0
```

This keeps risk scoring configurable without changing the Python engine.

## Example decision

If a Claims Support Agent requests:

```text
claims.claim_status
claims.denial_reason
claims.diagnosis_code
members.dob
payments.payment_amount
```

ContextLease returns:

```text
Decision: Approved with Restrictions
Approved:
- claims.claim_status
- claims.denial_reason

Blocked:
- claims.diagnosis_code
- members.dob
- payments.payment_amount
```

If the same agent requests an action like `export`, ContextLease returns:

```text
Decision: Denied
Risk Score: 100
Reason: Action 'export' is blocked by policy.
```

## Current status

This is an MVP prototype focused on the core agent-governance flow.

Current scope:

- Synthetic schema metadata
- Synthetic claims records
- Deterministic agent simulation
- Rule-based sensitivity classification
- YAML-based agent policy
- Streamlit demo UI
- Safe leased-context preview
- Safe agent response
- JSONL audit log
- CLI validation script

## Next possible extensions

- Snowflake / Databricks / Redshift metadata integration
- AWS Glue Data Catalog integration
- role-based policies
- human approval workflow
- policy simulator for multiple agents
- richer audit dashboard
- API mode for agent frameworks
- sensitive-data classification using metadata and sample-value inspection
- least-privilege policy recommendation
- context lease expiration enforcement
- LLM-based response generation constrained to leased context
- integration with MCP or tool-calling agent frameworks

## Positioning

ContextLease explores a practical pattern for production AI agents:

> Data-touching agents should not receive unlimited enterprise context. They should request task-scoped, policy-governed, time-bound context leases before answering.

## Disclaimer

This project uses synthetic sample metadata and synthetic claims records only.

It is an MVP prototype and is not intended to replace enterprise security, compliance, privacy, or access-control systems.
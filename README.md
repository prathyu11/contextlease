# ContextLease

ContextLease is a governed context broker for AI agents before they touch enterprise data.

It scans enterprise schema metadata, classifies sensitive fields, applies an agent-specific access policy, and generates a time-bound context lease showing what data is approved, blocked, and audited.

## Why this exists

As AI agents move from sandbox demos to production workflows, the hard problem is no longer just building agents.

The hard problem is controlling what enterprise context they receive.

An agent may only need claim status, but if it has access to diagnosis codes, member identity, payment details, or internal notes, the blast radius becomes much larger than the actual task.

ContextLease demonstrates a simple governance pattern:

> Give agents only the minimum safe context needed for the task, for a limited time, with an audit trail.

## What the MVP does

ContextLease currently supports:

- Loading enterprise schema metadata from CSV
- Classifying fields into sensitivity tags
- Loading agent access policy from YAML
- Evaluating agent context requests
- Applying default-deny logic
- Calculating configurable risk scores
- Creating a Context Lease Card
- Saving audit events as JSONL records
- Validating the core lease engine from the command line
- Building a safe leased-context preview that excludes blocked fields
- Generating policy recommendations based on blocked fields and denied actions
- Simulating an AI agent task before the context lease is created
- Generating an agent plan and context request
- Producing a safe agent response using only leased context

## Core flow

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
                          │ Audit Log JSONL     │
                          │ Lease Events        │
                          └────────────────────┘
```

ContextLease separates the system into small modules:

- `sensitivity_classifier.py` classifies enterprise fields.
- `policy_loader.py` loads and validates YAML policy.
- `lease_engine.py` applies allow/block/default-deny decisions.
- `lease_card.py` formats the decision into a readable card.
- `audit_logger.py` persists lease decisions as JSONL events.

## Example use case

A Claims Support Agent wants to answer a basic claim-status question.

The agent requests:

- `claims.claim_status`
- `claims.denial_reason`
- `claims.diagnosis_code`
- `members.dob`
- `payments.payment_amount`

ContextLease allows claim-status fields but blocks PHI, PII, and financial fields based on the agent policy.

The result is an approved-with-restrictions context lease.

## Project structure

```text
contextlease/
  app.py
  requirements.txt
  README.md

  data/
    sample_schema.csv

  policies/
    claims_support_agent.yaml

  scripts/
    validate_engine.py

  src/
    audit_logger.py
    lease_card.py
    lease_engine.py
    policy_loader.py
    schema_loader.py
    sensitivity_classifier.py

  outputs/
    audit_log.jsonl
```

## Key design choices

### 1. Policy-driven risk model

Risk scoring is not hardcoded inside the lease engine.

The YAML policy defines risk weights and risk levels so the scoring model can be changed without changing application logic.

### 2. Default-deny access

If a field is not explicitly allowed by policy, ContextLease blocks it.

This follows a security-first governance pattern.

### 3. Explainable decisions

Every approved or blocked field includes a reason.

This makes the result understandable to data, security, compliance, and AI platform teams.

### 4. Audit-first design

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

### 5. UI is separate from the core engine

The Streamlit app is only the demo interface.

The actual classification, policy loading, lease decisioning, and risk scoring logic live in separate Python modules under `src/`.

### 6. Safe context packaging

ContextLease does not only explain what is approved and blocked. It also builds a preview of the context package that would be sent to the agent.

Only approved fields are included. Blocked fields are excluded from the leased context.

### 7. Recommendation engine

ContextLease does not only return a decision. It also generates practical policy recommendations.

For blocked sensitive fields, it recommends masking, exclusion, approval workflows, or purpose review.

For denied actions, it recommends stopping the lease and routing through human approval if needed.

### 8. Agent simulator layer

ContextLease includes a deterministic agent simulator to show how a data-touching AI agent would request context before answering.

The simulated agent receives a user task, builds a context request, waits for ContextLease to approve or block access, and then responds using only the approved leased context.

This keeps the MVP explainable while still demonstrating the agent-governance pattern.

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

This is an MVP prototype focused on the core governance flow.

Current scope:

- Synthetic schema metadata
- Rule-based sensitivity classification
- YAML-based agent policy
- Streamlit demo UI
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

## Positioning

ContextLease explores a practical pattern for production AI agents:

> Agents should not receive unlimited enterprise context. They should receive task-scoped, policy-governed, time-bound context leases.

## Disclaimer

This project uses synthetic sample metadata only.

It is an MVP prototype and is not intended to replace enterprise security, compliance, privacy, or access-control systems.

## Screenshots

### Sensitivity Classification

Shows how ContextLease classifies schema fields into tags such as PHI, PII, financial, identifier, and support-safe.

![Sensitivity Summary](docs/screenshots/sensitivity-summary.png)

### Context Lease Card

Shows the lease decision, risk score, risk level, approved fields, blocked fields, and expiry time.

![Context Lease Card](docs/screenshots/context-lease-card.png)

### Leased Context Preview

Shows the safe context package that would be sent to the AI agent. Blocked fields are excluded.

![Leased Context Preview](docs/screenshots/leased-context-preview.png)

### Audit Log

Shows persisted lease decisions for audit and review.

![Audit Log](docs/screenshots/audit-log.png)

### Denied Export Request

Shows how ContextLease blocks a denied action and issues no context lease.

![Denied Export Request](docs/screenshots/denied-export-request-1.png)(docs/screenshots/denied-export-request-2.png)
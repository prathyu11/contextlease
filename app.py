import streamlit as st
import pandas as pd
from pathlib import Path

from src.sensitivity_classifier import classify_schema
from src.policy_loader import load_policy, get_policy_summary
from src.lease_engine import create_context_lease
from src.lease_card import build_lease_summary, format_decision_label
from src.audit_logger import save_audit_record, load_audit_records
from src.scenario_loader import load_demo_scenarios
from src.context_packager import (
    load_sample_context_data,
    build_leased_context_preview,
)
from src.recommendation_engine import build_policy_recommendations
from src.agent_simulator import (
    build_agent_plan,
    build_agent_context_request,
    build_agent_response,
)

st.set_page_config(
    page_title="ContextLease",
    page_icon="🔐",
    layout="wide"
)

st.title("ContextLease")
st.caption("Governed context broker for AI agents before they touch enterprise data.")


# ----------------------------
# 1. Load enterprise schema
# ----------------------------

st.header("1. Load Enterprise Schema")

default_schema_path = Path("data/sample_schema.csv")

schema_file = st.file_uploader(
    "Upload schema CSV",
    type=["csv"]
)

if schema_file is not None:
    schema_df = pd.read_csv(schema_file)
else:
    if default_schema_path.exists():
        schema_df = pd.read_csv(default_schema_path)
    else:
        st.error("Missing data/sample_schema.csv. Create the sample schema file first.")
        st.stop()

st.subheader("Raw Schema")
st.dataframe(schema_df, use_container_width=True)


# ----------------------------
# 2. Classify sensitive data
# ----------------------------

st.header("2. Classify Sensitive Data")

classified_df = classify_schema(schema_df)

st.dataframe(classified_df, use_container_width=True)

tag_counts = classified_df["sensitivity_tag"].value_counts().reset_index()
tag_counts.columns = ["sensitivity_tag", "column_count"]

st.subheader("Sensitivity Summary")
st.dataframe(tag_counts, use_container_width=True)

st.success(f"Schema classified successfully. Columns scanned: {len(classified_df)}")


# ----------------------------
# 3. Load agent policy
# ----------------------------

st.header("3. Load Agent Policy")

policy_path = Path("policies/claims_support_agent.yaml")

try:
    policy = load_policy(policy_path)
    policy_summary = get_policy_summary(policy)

    st.subheader(policy["display_name"])
    st.caption(f"Purpose: {policy['purpose']}")

    policy_df = pd.DataFrame(policy_summary)
    st.dataframe(policy_df, use_container_width=True)

    allowed_col, blocked_col = st.columns(2)

    with allowed_col:
        st.markdown("### Allowed")
        st.write("Actions:")
        st.write(policy["allowed_actions"])
        st.write("Data tags:")
        st.write(policy["allowed_data_tags"])

    with blocked_col:
        st.markdown("### Blocked")
        st.write("Actions:")
        st.write(policy["blocked_actions"])
        st.write("Data tags:")
        st.write(policy["blocked_data_tags"])

    st.info(
        f"This agent receives context for {policy['ttl_minutes']} minutes "
        f"and can receive up to {policy['max_rows']} rows."
    )

except Exception as error:
    st.error(f"Could not load policy: {error}")
    st.stop()


# ----------------------------
# 4. Request context lease
# ----------------------------

st.header("4. Simulate Agent Task")

st.write(
    "Choose a realistic agent scenario. The simulated agent receives a user task, "
    "creates a context request, and waits for ContextLease to approve, restrict, "
    "or deny access before producing a response."
)

demo_scenarios = load_demo_scenarios()

if not demo_scenarios:
    st.error("No demo scenarios found. Create data/demo_scenarios.yaml first.")
    st.stop()

scenario_names = [
    scenario["name"] for scenario in demo_scenarios
]

selected_scenario_name = st.selectbox(
    "Choose a demo scenario",
    scenario_names
)

selected_scenario = None

for scenario in demo_scenarios:
    if scenario["name"] == selected_scenario_name:
        selected_scenario = scenario

if selected_scenario is None:
    st.error("No demo scenario selected.")
    st.stop()

st.caption(selected_scenario["description"])

agent_context_request = build_agent_context_request(selected_scenario)

st.markdown("### User Task")
st.write(agent_context_request["user_task"])

agent_plan = build_agent_plan(
    user_task=agent_context_request["user_task"],
    requested_action=agent_context_request["requested_action"],
    requested_fields=agent_context_request["requested_fields"]
)

st.markdown("### Simulated Agent Plan")

for step_number, step in enumerate(agent_plan, start=1):
    st.write(f"{step_number}. {step}")

with st.expander("View scenario details", expanded=True):
    st.write(f"**Scenario:** {selected_scenario['name']}")
    st.write(f"**Description:** {selected_scenario['description']}")
    st.write(f"**Requested action:** `{selected_scenario['requested_action']}`")
    st.write("**Requested fields:**")
    st.write(f"**User task:** {selected_scenario['user_task']}")

    for field in selected_scenario["requested_fields"]:
        st.write(f"- `{field}`")

requested_action = st.text_input(
    "What action is the agent trying to perform?",
    value=agent_context_request["requested_action"],
    disabled=True
).strip()

request_df = classified_df.copy()
request_df["field_ref"] = (
    request_df["table_name"] + "." + request_df["column_name"]
)

available_fields = request_df["field_ref"].tolist()

scenario_default_fields = [
    field for field in agent_context_request["requested_fields"]
    if field in available_fields
]

requested_field_refs = st.multiselect(
    "Which fields is the agent requesting?",
    available_fields,
    default=scenario_default_fields
)


# ----------------------------
# 5. Create lease decision
# ----------------------------

if st.button("Create Context Lease"):
    try:
        if not requested_field_refs:
            st.warning("Select at least one field for the agent request.")
            st.stop()

        lease = create_context_lease(
            classified_df=classified_df,
            policy=policy,
            requested_action=requested_action,
            requested_field_refs=requested_field_refs
        )

        audit_record = save_audit_record(lease)

        lease_summary = build_lease_summary(
            lease=lease,
            policy=policy
        )

        action_is_blocked = lease["action_allowed"] is False

        policy_recommendations = build_policy_recommendations(
        lease=lease,
        policy=policy
        )

        st.subheader("Context Lease Card")

        readable_decision = format_decision_label(lease_summary["decision"])

        if lease_summary["decision"] == "approved":
            st.success(f"Decision: {readable_decision}")
        elif lease_summary["decision"] == "approved_with_restrictions":
            st.warning(f"Decision: {readable_decision}")
        else:
            st.error(f"Decision: {readable_decision}")

        metric_col_1, metric_col_2, metric_col_3, metric_col_4 = st.columns(4)

        with metric_col_1:
            st.metric("Risk Score", f"{lease_summary['risk_score']} / 100")

        with metric_col_2:
            st.metric("Risk Level", lease_summary["risk_level"].title())

        with metric_col_3:
            st.metric("Approved Fields", lease_summary["approved_field_count"])

        with metric_col_4:
            st.metric("Blocked Fields", lease_summary["blocked_field_count"])

        st.markdown("### Lease Details")

        detail_col_1, detail_col_2 = st.columns(2)

        with detail_col_1:
            st.write(f"**Lease ID:** `{lease_summary['lease_id']}`")
            st.write(f"**Agent:** {lease_summary['agent_name']}")
            st.write(f"**Requested Action:** `{lease_summary['requested_action']}`")
            st.write(f"**TTL:** {lease_summary['ttl_minutes']} minutes")

        with detail_col_2:
            st.write(f"**Created At UTC:** `{lease_summary['created_at']}`")
            st.write(f"**Expires At UTC:** `{lease_summary['expires_at']}`")
            st.write(f"**Action Decision:** {lease['action_reason']}")

        if action_is_blocked:
            st.markdown("### Why This Request Was Denied")
            st.error(lease["action_reason"])

            st.markdown("### Policy Recommendations")

            for recommendation in policy_recommendations:
                st.write(f"- {recommendation}")
            
            st.markdown("### Safe Agent Response")
            st.write(
                "No agent response was generated because ContextLease denied the request "
                "and issued no context lease."
            )


        else:
            st.markdown("### Why This Matters")
            st.write(lease_summary["business_reason"])

            st.markdown("### Recommended Next Step")
            st.info(lease_summary["recommendation"])

            st.markdown("### Policy Recommendations")

            for recommendation in policy_recommendations:
                st.write(f"- {recommendation}")

            approved_df = pd.DataFrame(lease["approved_fields"])
            blocked_df = pd.DataFrame(lease["blocked_fields"])

            left_result_col, right_result_col = st.columns(2)

            with left_result_col:
                st.markdown("### Approved Context")
                if approved_df.empty:
                    st.write("No fields approved.")
                else:
                    st.dataframe(approved_df, use_container_width=True)

            with right_result_col:
                st.markdown("### Blocked Context")
                if blocked_df.empty:
                    st.write("No fields blocked.")
                else:
                    st.dataframe(blocked_df, use_container_width=True)

            st.markdown("### Leased Context Preview")

            source_context_df = load_sample_context_data()

            leased_context_df = build_leased_context_preview(
            lease=lease,
            source_df=source_context_df,
            user_task=agent_context_request["user_task"]
          )

            if leased_context_df.empty:
                st.write("No context would be sent to the agent.")
            else:
                st.write(
                    "This is the safe context package the AI agent would receive. "
                    "Blocked fields are excluded."
                )
                st.dataframe(leased_context_df, use_container_width=True)

            st.markdown("### Safe Agent Response")

            agent_response = build_agent_response(
                user_task=agent_context_request["user_task"],
                lease=lease,
                leased_context_df=leased_context_df
            )

            st.write(agent_response)

        st.success(f"Audit record saved for lease {audit_record['lease_id']}.")

    except Exception as error:
        st.error("Context lease creation failed.")
        st.exception(error)


# ----------------------------
# 6. Audit log
# ----------------------------

st.header("5. Audit Log")

audit_records = load_audit_records()

if not audit_records:
    st.info("No audit records yet. Create a context lease to generate the first audit event.")
else:
    audit_df = pd.DataFrame(audit_records)

    display_columns = [
        "created_at",
        "lease_id",
        "display_name",
        "requested_action",
        "overall_decision",
        "risk_score",
        "approved_field_count",
        "blocked_field_count",
    ]

    available_display_columns = [
        column for column in display_columns
        if column in audit_df.columns
    ]

    audit_df = audit_df[available_display_columns].sort_values(
        by="created_at",
        ascending=False
    )

    st.dataframe(audit_df, use_container_width=True)

    with st.expander("View last 5 raw audit records"):
        st.json(audit_records[-5:])
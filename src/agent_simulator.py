import re


def extract_claim_id(user_task):
    """
    Extract a claim ID like CLM-1001 from the user task.
    """

    match = re.search(r"CLM-\d+", user_task)

    if match:
        return match.group(0)

    return None


def build_agent_plan(user_task, requested_action, requested_fields):
    """
    Build a simple, explainable agent plan.

    This is intentionally deterministic for the MVP so the behavior is easy
    to understand and demo.
    """

    return [
        f"Understand the user task: {user_task}",
        f"Request permission to perform action: {requested_action}",
        "Request only the fields the agent thinks are needed for the task.",
        "Wait for ContextLease to approve, restrict, or deny the context request.",
        "Generate a response using only the leased context."
    ]


def build_agent_context_request(selected_scenario):
    """
    Convert a demo scenario into an agent context request.
    """

    return {
        "user_task": selected_scenario["user_task"],
        "requested_action": selected_scenario["requested_action"],
        "requested_fields": selected_scenario["requested_fields"],
    }


def build_agent_response(user_task, lease, leased_context_df):
    """
    Build the simulated agent response using only leased context.

    The agent should not use blocked fields.
    """

    if lease["overall_decision"] == "denied":
        return (
            "I cannot answer this request because no context lease was issued. "
            "The requested action was blocked by policy."
        )

    if leased_context_df.empty:
        return (
            "I cannot answer this request because no approved context was leased."
        )

    claim_id = extract_claim_id(user_task)

    response_df = leased_context_df.copy()

    if claim_id and "claim_id" in response_df.columns:
        matching_rows = response_df[response_df["claim_id"] == claim_id]

        if not matching_rows.empty:
            response_df = matching_rows

    first_row = response_df.iloc[0].to_dict()

    response_parts = []

    if "claim_id" in first_row:
        response_parts.append(f"Claim {first_row['claim_id']}")

    if "claim_status" in first_row:
        response_parts.append(f"is currently {str(first_row['claim_status']).lower()}")

    if "denial_reason" in first_row:
        response_parts.append(f"because of: {first_row['denial_reason']}")

    if response_parts:
        answer = " ".join(response_parts) + "."
    else:
        visible_fields = ", ".join(first_row.keys())
        answer = (
            "I can answer only from the leased context. "
            f"The approved fields available are: {visible_fields}."
        )

    blocked_field_refs = [
        field["field_ref"] for field in lease["blocked_fields"]
    ]

    if blocked_field_refs:
        blocked_summary = ", ".join(blocked_field_refs)
        answer += (
            f" I do not have access to blocked fields for this task: {blocked_summary}."
        )

    return answer
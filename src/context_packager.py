import pandas as pd


def load_sample_context_data(data_path="data/sample_claim_records.csv"):
    """
    Load synthetic sample context records.

    This represents the business data an AI agent might request.
    """

    return pd.read_csv(data_path)


def extract_column_from_field_ref(field_ref):
    """
    Convert table.column into column.

    Example:
    claims.claim_status -> claim_status
    """

    return field_ref.split(".")[-1]


def build_leased_context_preview(lease, source_df):
    """
    Build the safe context package that would be sent to the AI agent.

    Only approved fields are included.
    Blocked fields are excluded.
    """

    approved_columns = []

    for field in lease["approved_fields"]:
        column_name = extract_column_from_field_ref(field["field_ref"])

        if column_name in source_df.columns:
            approved_columns.append(column_name)

    if not approved_columns:
        return pd.DataFrame()

    leased_context_df = source_df[approved_columns].copy()

    return leased_context_df
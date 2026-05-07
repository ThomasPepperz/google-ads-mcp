"""
Google Ads MCP Server — Campaign Reporting & Performance
Stack: FastMCP + google-ads Python client + Railway

Env vars required:
  GOOGLE_ADS_DEVELOPER_TOKEN
  GOOGLE_ADS_CLIENT_ID
  GOOGLE_ADS_CLIENT_SECRET
  GOOGLE_ADS_REFRESH_TOKEN
  GOOGLE_ADS_LOGIN_CUSTOMER_ID  (manager/MCC account ID, no hyphens)
  GOOGLE_ADS_CUSTOMER_ID        (default client account ID, no hyphens)
"""

import os
from typing import Optional
from mcp.server.fastmcp import FastMCP
from google.ads.googleads.client import GoogleAdsClient

# ── Config ──────────────────────────────────────────────────────────────────

mcp = FastMCP(
    "Google Ads MCP",
    description="Google Ads reporting — campaign performance, keywords, spend analysis via GAQL",
)

DEFAULT_CUSTOMER_ID = os.environ.get("GOOGLE_ADS_CUSTOMER_ID", "")


def get_ads_client() -> GoogleAdsClient:
    """Build authenticated Google Ads client from env vars."""
    config = {
        "developer_token": os.environ["GOOGLE_ADS_DEVELOPER_TOKEN"],
        "client_id": os.environ["GOOGLE_ADS_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_ADS_CLIENT_SECRET"],
        "refresh_token": os.environ["GOOGLE_ADS_REFRESH_TOKEN"],
        "use_proto_plus": True,
    }
    login_customer_id = os.environ.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID")
    if login_customer_id:
        config["login_customer_id"] = login_customer_id.replace("-", "")
    return GoogleAdsClient.load_from_dict(config)


def _clean_customer_id(cid: Optional[str]) -> str:
    """Strip hyphens from customer ID, fall back to default."""
    cid = cid or DEFAULT_CUSTOMER_ID
    return cid.replace("-", "")


def _micros_to_currency(micros: int) -> float:
    """Convert Google Ads micros to currency float."""
    return micros / 1_000_000


def _run_query(query: str, customer_id: Optional[str] = None, page_size: int = 10000) -> list[dict]:
    """Execute a GAQL query and return results as list of dicts."""
    client = get_ads_client()
    service = client.get_service("GoogleAdsService")
    cid = _clean_customer_id(customer_id)

    rows = []
    try:
        stream = service.search_stream(customer_id=cid, query=query)
        for batch in stream:
            for row in batch.results:
                rows.append(_proto_to_dict(row))
    except Exception as e:
        return [{"error": str(e)}]
    return rows


def _proto_to_dict(row) -> dict:
    """Convert a protobuf row to a flat dict. Handles common fields."""
    result = {}

    # Campaign fields
    if hasattr(row, "campaign") and row.campaign.id:
        result["campaign_id"] = row.campaign.id
        result["campaign_name"] = row.campaign.name
        if row.campaign.status:
            result["campaign_status"] = row.campaign.status.name

    # Ad group fields
    if hasattr(row, "ad_group") and row.ad_group.id:
        result["ad_group_id"] = row.ad_group.id
        result["ad_group_name"] = row.ad_group.name

    # Keyword fields
    if hasattr(row, "ad_group_criterion"):
        criterion = row.ad_group_criterion
        if hasattr(criterion, "keyword") and criterion.keyword.text:
            result["keyword"] = criterion.keyword.text
            result["match_type"] = criterion.keyword.match_type.name

    # Metrics
    if hasattr(row, "metrics"):
        m = row.metrics
        if m.impressions:
            result["impressions"] = m.impressions
        if m.clicks:
            result["clicks"] = m.clicks
        if m.cost_micros:
            result["cost"] = _micros_to_currency(m.cost_micros)
            result["cost_micros"] = m.cost_micros
        if m.conversions:
            result["conversions"] = round(m.conversions, 2)
        if m.average_cpc:
            result["avg_cpc"] = _micros_to_currency(m.average_cpc)
        if m.ctr:
            result["ctr"] = round(m.ctr * 100, 2)  # as percentage
        if m.conversion_rate:
            result["conversion_rate"] = round(m.conversion_rate * 100, 2)

    # Segments
    if hasattr(row, "segments"):
        if row.segments.date:
            result["date"] = row.segments.date

    # Customer fields
    if hasattr(row, "customer") and row.customer.id:
        result["customer_id"] = row.customer.id
        result["customer_name"] = row.customer.descriptive_name

    return result


# ── Tools ───────────────────────────────────────────────────────────────────

@mcp.tool()
def query_ads(gaql: str, customer_id: Optional[str] = None) -> dict:
    """
    Run any GAQL (Google Ads Query Language) query.
    THE workhorse tool — use for any custom reporting need.

    GAQL is NOT SQL: no JOINs, no subqueries. Each query targets one resource (FROM clause).
    Monetary values are auto-converted from micros.

    Example: SELECT campaign.name, metrics.cost_micros FROM campaign WHERE segments.date DURING LAST_30_DAYS
    """
    rows = _run_query(gaql, customer_id)
    return {"results": rows, "count": len(rows), "query": gaql}


@mcp.tool()
def list_campaigns(customer_id: Optional[str] = None, status_filter: Optional[str] = None) -> dict:
    """
    List all campaigns with status, type, and budget info.
    status_filter: ENABLED, PAUSED, REMOVED (optional)
    """
    query = """
        SELECT campaign.id, campaign.name, campaign.status,
               campaign.advertising_channel_type,
               campaign_budget.amount_micros
        FROM campaign
    """
    if status_filter:
        query += f" WHERE campaign.status = '{status_filter.upper()}'"
    query += " ORDER BY campaign.name"

    rows = _run_query(query, customer_id)

    # Post-process budget
    for row in rows:
        if "campaign_budget_amount_micros" in row:
            row["daily_budget"] = _micros_to_currency(row.pop("campaign_budget_amount_micros"))

    return {"campaigns": rows, "count": len(rows)}


@mcp.tool()
def campaign_performance(
    days: int = 30,
    customer_id: Optional[str] = None,
    campaign_name_contains: Optional[str] = None,
) -> dict:
    """
    Campaign performance summary for the last N days.
    Returns: spend, clicks, impressions, conversions, CPC, CTR per campaign.
    """
    date_range = f"LAST_{days}_DAYS" if days in [7, 14, 30, 90] else "LAST_30_DAYS"

    query = f"""
        SELECT campaign.id, campaign.name, campaign.status,
               metrics.cost_micros, metrics.clicks, metrics.impressions,
               metrics.conversions, metrics.average_cpc, metrics.ctr,
               metrics.conversion_rate
        FROM campaign
        WHERE segments.date DURING {date_range}
          AND campaign.status = 'ENABLED'
    """
    if campaign_name_contains:
        query += f" AND campaign.name CONTAINS '{campaign_name_contains}'"
    query += " ORDER BY metrics.cost_micros DESC"

    rows = _run_query(query, customer_id)
    total_spend = sum(r.get("cost", 0) for r in rows)
    total_clicks = sum(r.get("clicks", 0) for r in rows)
    total_conversions = sum(r.get("conversions", 0) for r in rows)

    return {
        "campaigns": rows,
        "count": len(rows),
        "period": date_range,
        "totals": {
            "spend": round(total_spend, 2),
            "clicks": total_clicks,
            "conversions": round(total_conversions, 2),
        },
    }


@mcp.tool()
def keyword_performance(
    days: int = 30,
    limit: int = 50,
    sort_by: str = "conversions",
    customer_id: Optional[str] = None,
) -> dict:
    """
    Top keywords by conversions or spend.
    sort_by: 'conversions' or 'cost'
    """
    date_range = f"LAST_{days}_DAYS" if days in [7, 14, 30, 90] else "LAST_30_DAYS"
    order_field = "metrics.conversions" if sort_by == "conversions" else "metrics.cost_micros"

    query = f"""
        SELECT ad_group_criterion.keyword.text,
               ad_group_criterion.keyword.match_type,
               campaign.name,
               metrics.impressions, metrics.clicks, metrics.cost_micros,
               metrics.conversions, metrics.average_cpc, metrics.ctr
        FROM keyword_view
        WHERE segments.date DURING {date_range}
        ORDER BY {order_field} DESC
        LIMIT {limit}
    """
    rows = _run_query(query, customer_id)
    return {"keywords": rows, "count": len(rows), "period": date_range, "sorted_by": sort_by}


@mcp.tool()
def ad_group_performance(
    days: int = 30,
    customer_id: Optional[str] = None,
    campaign_id: Optional[str] = None,
) -> dict:
    """Ad group level performance for the last N days."""
    date_range = f"LAST_{days}_DAYS" if days in [7, 14, 30, 90] else "LAST_30_DAYS"

    query = f"""
        SELECT ad_group.id, ad_group.name, campaign.name,
               metrics.cost_micros, metrics.clicks, metrics.impressions,
               metrics.conversions, metrics.ctr
        FROM ad_group
        WHERE segments.date DURING {date_range}
    """
    if campaign_id:
        query += f" AND campaign.id = {campaign_id}"
    query += " ORDER BY metrics.cost_micros DESC"

    rows = _run_query(query, customer_id)
    return {"ad_groups": rows, "count": len(rows), "period": date_range}


@mcp.tool()
def account_info(customer_id: Optional[str] = None) -> dict:
    """Get account metadata — name, currency, timezone."""
    query = """
        SELECT customer.id, customer.descriptive_name,
               customer.currency_code, customer.time_zone,
               customer.auto_tagging_enabled,
               customer.manager
        FROM customer
        LIMIT 1
    """
    rows = _run_query(query, customer_id)
    return {"account": rows[0] if rows else {}}


@mcp.tool()
def list_accessible_accounts() -> dict:
    """List all Google Ads accounts accessible via this credential."""
    client = get_ads_client()
    service = client.get_service("CustomerService")
    try:
        response = service.list_accessible_customers()
        account_ids = [r.split("/")[-1] for r in response.resource_names]
        return {"accounts": account_ids, "count": len(account_ids)}
    except Exception as e:
        return {"error": str(e)}


# ── Entry Point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")

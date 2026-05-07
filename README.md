# google-ads-mcp

Google Ads MCP Server — Campaign reporting & performance analysis for Claude.

## Tools

| Tool | Description |
|------|-------------|
| `query_ads` | Run any GAQL query (the workhorse) |
| `list_campaigns` | List campaigns with status & budget |
| `campaign_performance` | Spend/clicks/conversions for last N days |
| `keyword_performance` | Top keywords by conversions or spend |
| `ad_group_performance` | Ad group level metrics |
| `account_info` | Account metadata (currency, timezone) |
| `list_accessible_accounts` | All accounts accessible via this credential |

## Prerequisites

1. **Google Ads Manager Account** with API access
2. **Developer Token** — apply at Google Ads → API Center
   - Start with Explorer tier (2,880 ops/day, instant approval, production data)
   - Upgrade to Basic (15,000/day) once you need more volume
3. **OAuth2 credentials** — same Google Cloud project as other Google MCPs
4. **OAuth consent screen** set to "In production" (Testing = tokens expire in 7 days)

## Setup

```
GOOGLE_ADS_DEVELOPER_TOKEN=your_dev_token
GOOGLE_ADS_CLIENT_ID=your_client_id
GOOGLE_ADS_CLIENT_SECRET=your_client_secret
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token
GOOGLE_ADS_LOGIN_CUSTOMER_ID=1234567890  # MCC account, no hyphens
GOOGLE_ADS_CUSTOMER_ID=9876543210        # default client account
```

## GAQL Quick Reference

GAQL is NOT SQL — no JOINs, no subqueries. Each query targets one resource.

```sql
-- Spend by campaign
SELECT campaign.name, metrics.cost_micros
FROM campaign WHERE segments.date DURING LAST_30_DAYS

-- Top keywords
SELECT ad_group_criterion.keyword.text, metrics.conversions
FROM keyword_view ORDER BY metrics.conversions DESC LIMIT 20
```

All monetary values auto-convert from micros (÷ 1,000,000).

## Deploy

```bash
railway up
```

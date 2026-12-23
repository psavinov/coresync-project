# AI coach cost and fallbacks

Alerts: `AiFallbackRatioHigh`, `AiCostBudgetBurn`, `AiProviderSlow`. Cost comes from the provider's reported usage (`coresync_ai_cost_usd_total`); the alert uses a placeholder cap of USD 10 per day until the owner sets the budget (BR-13).

1. **Cost:** Grafana *AI coach* (cost per day, tokens by direction). A spike usually means one use case in a loop or a cache that stopped hitting (`cache_hit` share).
2. **Stop the spend now:** kill-switch flag for the AI coach ([ai access](../ai/README.md) and `ai/access.py`): the rules provider keeps answering at no cost.
3. **Fallbacks / slow provider:** check the provider's status page, the API key and the quota (`outcome="quota"`). Users get rule-based answers meanwhile; nothing is lost.
4. Re-tune the cap in `monitoring/alerts.yml` (`AiCostBudgetBurn`) after the budget decision.

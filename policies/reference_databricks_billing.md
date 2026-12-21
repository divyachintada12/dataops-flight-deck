# Databricks billing system tables reference
## Usage records
- The Databricks billable usage system table is system.billing.usage. Authorized users can query it to investigate account usage across workspaces.
- Databricks billing usage metadata identifies resources, while identity metadata identifies the user or service principal responsible for consumption. Custom tags can support usage attribution.
## Monitoring costs
- To analyze Databricks usage costs, join system.billing.usage with system.billing.list_prices for applicable SKU pricing.

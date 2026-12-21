# Data Schema Change Policy
## Breaking changes
- A breaking schema change requires 14 calendar days of advance notice to all registered downstream consumers and approval from the data product owner.
- A backward-compatible schema change may be deployed after automated contract tests pass.
## Deployment and rollback
- Production schema deployments require a tested rollback plan and a documented owner.
- After deployment, validate downstream contracts and monitor critical data quality checks.

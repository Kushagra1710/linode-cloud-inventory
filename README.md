# Linode Cloud Inventory CLI

A read-only Python CLI for listing Linode instances, filtering inventory by region or status, and exporting JSON. It uses the official Linode Python SDK. The separate Terraform example defines one tagged instance whose label can be found in the CLI.

## Run the offline demo

Requires Python 3.10 or newer. From the project directory:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
linode-inventory list --from-file examples/inventory.json
linode-inventory list --from-file examples/inventory.json --region in-maa --status running
linode-inventory list --from-file examples/inventory.json --format json > inventory-export.json
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. The sample inventory is synthetic. Both filters use exact case-insensitive matches and combine with AND. Results are sorted by instance ID. An empty JSON result is `[]`.

## Read your own Linode inventory

Set the `LINODE_TOKEN` environment variable in your shell with a personal access token that has read-only **Linodes** permissions. Keep the token out of source control.

```bash
linode-inventory list
linode-inventory list --region in-maa --status running --format json > inventory-export.json
```

The CLI uses the SDK's paginated instance listing and returns only ID, label, region, status, and plan. Its live mode does not create, update, or delete resources. Errors go to stderr so they do not appear in redirected JSON.

## Terraform example

Terraform 1.7 or newer is required. No Linode credentials or account are needed for the mocked Terraform tests. The first initialization downloads the Linode provider.

```bash
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform validate
terraform -chdir=terraform test
```

For a live plan, use a separate Linode token with the required permissions and set `TF_VAR_ssh_public_key` to the contents of your SSH **public** key. Run `terraform -chdir=terraform plan` to review the changes. Applying the plan provisions a billable instance. If you decide to apply it in your own account, destroy the example instance when finished to stop ongoing charges.

## Test coverage

Run `python -m pytest -q`. Tests cover offline filtering and JSON output, missing credentials, API error handling, and two-page inventory with the real SDK and mocked HTTP responses. Terraform tests use a mock provider to check the plan and SSH-key validation. GitHub Actions runs both suites.

## References

- [Official Linode Python SDK](https://github.com/linode/linode_api4-python)
- [List Linodes API reference](https://techdocs.akamai.com/linode-api/reference/get-linode-instances)
- [Linode Terraform provider](https://registry.terraform.io/providers/linode/linode/latest/docs)

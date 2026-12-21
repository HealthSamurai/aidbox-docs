---
description: Run Aidbox on managed PostgreSQL services like AWS Aurora, Azure Database, GCP Cloud SQL, and Databricks Lakebase. Setup guide for extensions and user configuration.
---

# Run Aidbox on managed PostgreSQL

This guide explains how to run Aidbox on a managed PostgreSQL instance (AWS Aurora, Azure Database for PostgreSQL, GCP Cloud SQL, Databricks Lakebase, etc.).

Compared to a self-hosted PostgreSQL where Aidbox connects as superuser and provisions everything itself, managed services impose constraints that require extra configuration:

* **No superuser access.** The DB user Aidbox connects with usually cannot `CREATE EXTENSION` for restricted extensions. Either pre-install the [required extensions](../../database/postgresql-extensions.md) manually and set [`BOX_DB_INSTALL_PG_EXTENSIONS`](../../reference/all-settings.md#db.install-pg-extensions) to `false`, or grant the role enough privileges to install them on startup.
* **Extensions may live outside `public`.** Some providers install extensions into a dedicated schema that is not on the default `search_path`. Set [`BOX_DB_EXTENSION_SCHEMA`](../../reference/all-settings.md#db.extension-schema) to the schema where extensions are installed — otherwise Aidbox won't find them and will fail to start.
* **Non-password authentication.** Some providers (e.g. Databricks Lakebase) use short-lived OAuth tokens instead of static passwords. Configure [`BOX_DB_AUTH_METHOD`](../../reference/all-settings.md#db.auth-method) and the provider-specific credentials — see the [Databricks Lakebase](#databricks-lakebase) section.
* **Database is not auto-created.** With some providers (e.g. Databricks) the database must already exist before Aidbox starts.
* **SSL is usually enforced** by the provider; Aidbox enables it automatically where required.

## Aidbox configuration

### Database connection

Set the following environment variables so Aidbox can connect to the database. Make sure the role has `CREATE` privilege on the database — otherwise Aidbox won't be able to install most of the extensions.

```shell
BOX_DB_HOST=<host>
BOX_DB_PORT=5432
BOX_DB_DATABASE=aidbox
BOX_DB_USER=aidbox
BOX_DB_PASSWORD=aidboxpass
```

{% hint style="info" %}
Deprecated names `PGUSER`, `PGPASSWORD`, and `PGDATABASE` are still accepted but [`BOX_DB_USER`](../../reference/all-settings.md#db.user) / [`BOX_DB_PASSWORD`](../../reference/all-settings.md#db.password) / [`BOX_DB_DATABASE`](../../reference/all-settings.md#db.database) are recommended.
{% endhint %}

### PostgreSQL extensions

Aidbox needs a set of PostgreSQL extensions — see [PostgreSQL Extensions](../../database/postgresql-extensions.md) for the full list of required and optional ones.

If the Aidbox role does not have privileges to install extensions, set [`BOX_DB_INSTALL_PG_EXTENSIONS`](../../reference/all-settings.md#db.install-pg-extensions) to `false` and install required extensions manually. With this flag set Aidbox still refuses to start unless all required extensions are present.

```shell
BOX_DB_INSTALL_PG_EXTENSIONS=false
```

{% hint style="warning" %}
Aidbox expects extensions to be installed in the [`BOX_DB_EXTENSION_SCHEMA`](../../reference/all-settings.md#db.extension-schema) schema (`public` by default). If extensions live not in a `BOX_DB_EXTENSION_SCHEMA` schema, Aidbox won't start.

```shell
BOX_DB_EXTENSION_SCHEMA=public
```
{% endhint %}

{% hint style="info" %}
You may hit a `permission denied` error when Aidbox tries to create extensions. Connect to PostgreSQL as a user that can create extensions (usually the admin user created with the server) and create the failing extension manually.
{% endhint %}

## Provider-specific setup

### Aurora PostgreSQL

#### Prerequisites

* aws CLI
* psql

#### Connect to db cluster

Follow [AWS documentation](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/UsingWithRDS.IAMDBAuth.Connecting.AWSCLI.PostgreSQL.html) to connect to cluster using aws-cli and psql.

#### Create role

Execute the following SQL in psql:

```sql
CREATE USER aidbox WITH CREATEDB ENCRYPTED PASSWORD 'aidboxpass';
```

### Azure Database for PostgreSQL flexible server

#### Prerequisites

* azure CLI

#### Create role

Follow [Azure documentation](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/connect-azure-cli) and execute the following SQL to create a role:

```sql
CREATE USER aidbox WITH CREATEDB ENCRYPTED PASSWORD 'aidboxpass';
```

To connect with a managed identity and Microsoft Entra ID tokens instead of a password, see [How to run Aidbox with Azure PostgreSQL managed identity](../../tutorials/other-tutorials/how-to-run-aidbox-with-azure-postgresql-managed-identity.md).

### Databricks Lakebase

#### Prerequisites

* A Databricks workspace with [Lakebase Postgres](https://docs.databricks.com/aws/en/oltp/) enabled
* A [service principal](https://docs.databricks.com/aws/en/admin/users-groups/service-principals) with a generated OAuth secret, [added to the workspace](https://docs.databricks.com/aws/en/admin/users-groups/service-principals#add-a-service-principal-to-a-workspace). On Azure Databricks, you can use an Azure managed identity instead, with no secret to store: see [Use an Azure managed identity](#use-an-azure-managed-identity).
* Follow [Databricks documentation](https://docs.databricks.com/aws/en/oltp/instances/pg-roles?language=PostgreSQL) to create a PostgreSQL role for the service principal
* The database must already exist before starting Aidbox — Aidbox will not create it automatically when using Databricks authentication

#### Configure Aidbox

Lakebase uses OAuth token-based authentication. Aidbox supports both Lakebase deployment modes: [Provisioned](https://docs.databricks.com/aws/en/oltp/instances/) (fixed-capacity instances) and [Autoscaling](https://docs.databricks.com/aws/en/oltp/projects/about) (scale-to-zero projects).

Aidbox fetches short-lived tokens (1 hour expiry) from Databricks and caches them for 45 minutes (configurable via [`BOX_DB_CREDENTIAL_REFRESH_INTERVAL`](../../reference/all-settings.md#db.credential-refresh-interval)). When the cache expires, a fresh token is fetched on the next connection. HikariCP `max-lifetime` is set to match the cache TTL so existing connections rotate before tokens expire. SSL is enforced automatically.

{% tabs %}
{% tab title="Provisioned" %}
```shell
BOX_DB_HOST=<instance-id>.database.cloud.databricks.com
BOX_DB_PORT=5432
BOX_DB_DATABASE=databricks_postgres
BOX_DB_USER=<client-id>
BOX_DB_PASSWORD=placeholder

BOX_DB_AUTH_METHOD=databricks-provisioned
BOX_DB_DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
BOX_DB_DATABRICKS_PROVISIONED_INSTANCE_NAME=<instance-name>
BOX_DB_DATABRICKS_CLIENT_ID=<client-id>
BOX_DB_DATABRICKS_CLIENT_SECRET=<client-secret>
BOX_DB_DATABRICKS_SCOPE=all-apis
```
{% endtab %}
{% tab title="Autoscaling" %}
```shell
# Endpoint host: databricks postgres get-endpoint <endpoint> -o json | jq -r .status.hosts.host
BOX_DB_HOST=ep-<name>.database.<region>.cloud.databricks.com
BOX_DB_PORT=5432
BOX_DB_DATABASE=databricks_postgres
BOX_DB_USER=<client-id>
BOX_DB_PASSWORD=placeholder

BOX_DB_AUTH_METHOD=databricks-autoscale
BOX_DB_DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
BOX_DB_DATABRICKS_AUTOSCALE_ENDPOINT=projects/<project-id>/branches/<branch-id>/endpoints/<endpoint-id>
BOX_DB_DATABRICKS_CLIENT_ID=<client-id>
BOX_DB_DATABRICKS_CLIENT_SECRET=<client-secret>
BOX_DB_DATABRICKS_SCOPE=all-apis
```
{% endtab %}
{% endtabs %}

{% hint style="info" %}
[`BOX_DB_USER`](../../reference/all-settings.md#db.user) and [`BOX_DB_DATABRICKS_CLIENT_ID`](../../reference/all-settings.md#db.databricks-client-id) are both the service principal's application ID.
[`BOX_DB_PASSWORD`](../../reference/all-settings.md#db.password) is a placeholder — the credentials provider overrides it.
[`BOX_DB_DATABRICKS_HOST`](../../reference/all-settings.md#db.databricks-host) is the workspace URL (from your browser), not the database hostname.
[`BOX_DB_DATABRICKS_SCOPE`](../../reference/all-settings.md#db.databricks-scope) defaults to `all-apis`. Do not change unless you know your workspace requires a different scope.
The same auth settings are available for the read-only replica with the `BOX_DB_RO_REPLICA_*` prefix (e.g. `BOX_DB_RO_REPLICA_AUTH_METHOD`, `BOX_DB_RO_REPLICA_DATABRICKS_HOST`, etc.).
{% endhint %}

#### Use an Azure managed identity

On Azure Databricks, Aidbox can call the Databricks API as an Azure managed identity instead of a service principal with an OAuth secret. This works with [AKS workload identity](https://learn.microsoft.com/en-us/azure/aks/workload-identity-overview) and with managed identities on Azure compute such as virtual machines. Requires Aidbox 2611 or later.

Set `BOX_DB_DATABRICKS_IDENTITY=azure-managed-identity`. Aidbox gets a Microsoft Entra ID access token for Azure Databricks through the [`DefaultAzureCredential`](https://learn.microsoft.com/en-us/java/api/overview/azure/identity-readme) chain and exchanges it for the Lakebase database credential. Token caching and rotation work the same way as with a client secret. Aidbox ignores `BOX_DB_DATABRICKS_CLIENT_ID`, `BOX_DB_DATABRICKS_CLIENT_SECRET` and `BOX_DB_DATABRICKS_SCOPE` in this mode.

{% stepper %}
{% step %}
**Create a user-assigned managed identity** and give it to Aidbox. On AKS, federate it with the Kubernetes service account of the Aidbox pod. On a virtual machine, assign the identity to the VM. Note the identity's client ID.
{% endstep %}
{% step %}
**Add the identity to the Databricks workspace** as a [Microsoft Entra ID managed service principal](https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/service-principals), with the identity's client ID as the application ID. See [Authenticate with Azure managed identities](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/azure-mi).
{% endstep %}
{% step %}
**Create a PostgreSQL role** for this service principal in [Lakebase](https://learn.microsoft.com/en-us/azure/databricks/oltp/) and grant it access to the database, the same way as for a service principal with a secret. The role name is the identity's client ID.
{% endstep %}
{% step %}
**Configure Aidbox.**

```shell
# Endpoint host: databricks postgres get-endpoint <endpoint> -o json | jq -r .status.hosts.host
BOX_DB_HOST=<endpoint-host>
BOX_DB_PORT=5432
BOX_DB_DATABASE=databricks_postgres
BOX_DB_USER=<managed-identity-client-id>
BOX_DB_PASSWORD=placeholder

BOX_DB_AUTH_METHOD=databricks-autoscale
BOX_DB_DATABRICKS_HOST=https://adb-<workspace-id>.<n>.azuredatabricks.net
BOX_DB_DATABRICKS_AUTOSCALE_ENDPOINT=projects/<project-id>/branches/<branch-id>/endpoints/<endpoint-id>
BOX_DB_DATABRICKS_IDENTITY=azure-managed-identity

# Selects the user-assigned identity. On AKS, the workload identity webhook sets it.
AZURE_CLIENT_ID=<managed-identity-client-id>
```

For a Provisioned instance, use `BOX_DB_AUTH_METHOD=databricks-provisioned` and `BOX_DB_DATABRICKS_PROVISIONED_INSTANCE_NAME` as in the tabs above.
{% endstep %}
{% endstepper %}

On AKS, the pod needs the workload identity label, and its service account names the identity:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: aidbox
  annotations:
    azure.workload.identity/client-id: <managed-identity-client-id>
---
# In the Aidbox pod template
metadata:
  labels:
    azure.workload.identity/use: "true"
spec:
  serviceAccountName: aidbox
```

For the read-only replica, set `BOX_DB_RO_REPLICA_DATABRICKS_IDENTITY=azure-managed-identity` together with the other `BOX_DB_RO_REPLICA_*` settings.

To move an existing Aidbox database to Lakebase, see [Migrate from PostgreSQL to Databricks Lakebase](../../tutorials/other-tutorials/migrate-from-postgresql-to-databricks-lakebase.md).

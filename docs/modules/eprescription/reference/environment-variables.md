---
description: Configure Aidbox ePrescribing module with environment variables for Surescripts integration.
---

# Environment Variables

Here is a full list of environment variables used by the module:

* `E_PRESCRIPTION_PORT` – HTTP port of the module
* `LOG_LEVEL` – Level of logs severity. Available values: trace, debug, info, warn, error, fatal, report, default is - **info.**
* `LOG_FORMAT` – Output format for logs. Available values: json, text, default is - **text**.
* `DISABLE_SCHEDULER` - boolean variable for disabling internal task scheduler, by default scheduler is on
* `REPORTS_TIMEZONE` – zone id that Java supports, such as `America/New_York`, of the timezone whose calendar days define report periods and dates. Default: `UTC`, also for a blank value. The module does not start with a nonblank value that is not a zone id that Java supports, such as the old IANA name `EST`. See [Reports Timezone](../epcs/practitioner-log.md#reports-timezone).
* `JAVA_OPTS` – allows to pass additional JVM options



* `AIDBOX_BASE_URL` – Aidbox base URL (without trailing slash)
* `AIDBOX_CREDENTIALS` – Aidbox Client secret for module access; **base64-encoded** client name and secret from App resource definition: `base64("client_name:client_secret")`
* `AIDBOX_RPC_CREDENTIALS`: Required base64-encoded `ePrescription-app:<endpoint.secret>` from the App resource definition
* `TENANT_ORGANIZATION_ID` - top level organization ID for multi-tenant setup



* `EPCS_MODE` – Accepts `disabled` (default) or `full`. Set to `full` to enable controlled-substance prescribing. See [Enable EPCS](../epcs/enable-epcs.md).
* `EPCS_PROOF_SECRET` – Required when `EPCS_MODE` is `full`.



* `QUEUE_DB_SERVER` - Queue database server address
* `QUEUE_DB_PORT` - Queue database server port
* `QUEUE_DB_NAME` - Queue database name
* `QUEUE_DB_SCHEMA` - Queue database schema
* `QUEUE_DB_USERNAME` - Queue database username
* `QUEUE_DB_PASSWORD` - Queue database password



* `SURESCRIPTS_E_PRESCRIBING_VERSION` <sub>_(since 2.0)_</sub> - Surescripts version for prescribing: v6\_1, v6\_2 or v7\_0
* `SURESCRIPTS_DIRECTORY_MESSAGING_VERSION` <sub>_(since 2.0)_</sub> - Surescripts version for directories: v6\_1 or v6\_2
* `SURESCRIPTS_ENV` – Surescripts environment (`staging` or `production`)
* `SURESCRIPTS_PORTAL_NAME` – Surescripts provided portal name
* `SURESCRIPTS_PORTAL_ID` – Surescripts provided portal ID
* `SURESCRIPTS_ACCOUNT_ID` – Surescripts provided account ID
* `SURESCRIPTS_SYSTEM_ID` – Surescripts provided system ID (Directory sender ID)
* `SURESCRIPTS_CA` or `SURESCRIPTS_CA_PATH` – mTLS Surescripts Certificate Authority (certificate or path)
* `SURESCRIPTS_CERT` or `SURESCRIPTS_CERT_PATH` – mTLS Surescripts Certificate (certificate or path)
* `SURESCRIPTS_PRIVATE_KEY` or `SURESCRIPTS_PRIVATE_KEY_PATH` – mTLS Surescripts Private Key (key or path)



* `SDB_UCI`: Scholz DataBank UCI
* `FDB_KEY`: FDB API key
* `TERMBOX_BASE_URL`: Overrides the default Termbox server URL for RxNorm
* `TERMBOX_API_KEY`: Optional API key for a Termbox server that requires authentication

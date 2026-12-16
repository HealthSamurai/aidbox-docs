---
description: This article describes how to manage Aidbox licenses
---

# Licenses

The portal lists the licenses of an organization on the **Resources** tab. A resource is a license, together with its hosted instance when Health Samurai runs the instance for you.

## Create license

### Create self-hosted license

1. Open the [portal](https://portal.health-samurai.io) and select the organization in the switcher at the top of the page
2. On the **Resources** tab, click **New resource**
3. In **Product**, select **Aidbox**
4. In **Usage**, select **Development** or **Production**
5. In **Hosting**, select **Self-hosted**. The form leaves this section out when self-hosting is the single option
6. Enter the **Name** of the license
7. Click **Create**

The portal opens the page of the new license:

* **Copy key** copies the license key
* **Run Aidbox locally** lists the commands that start Aidbox with this license in Docker, and the username and password for the first sign-in

[This quickstart guide](../../getting-started/run-aidbox-locally.md) explains how to run Aidbox locally using docker compose

### Create a hosted Aidbox instance

A sandbox is an Aidbox instance that runs on Health Samurai infrastructure. The portal offers it for Aidbox with the **Development** usage.

1. Open the [portal](https://portal.health-samurai.io) and select the organization in the switcher at the top of the page
2. On the **Resources** tab, click **New resource**
3. In **Product**, select **Aidbox**
4. In **Usage**, select **Development**
5. In **Hosting**, select **Sandbox**
6. Enter the **Name** of the instance
7. Select the **FHIR version (**_we recommend using **4.0.1** by default_**)**
8. Click **Create**

The portal prepares the sandbox and opens it when it is ready. To return to the sandbox later, open its page on the **Resources** tab and click **Open**. **Restart instance** on the same page restarts it.

### Create AWS license

{% content-ref url="../../getting-started/run-aidbox-on-aws.md" %}
[run-aidbox-on-aws.md](../../getting-started/run-aidbox-on-aws.md)
{% endcontent-ref %}

## Delete license

1. Open the [portal](https://portal.health-samurai.io) and select the organization in the switcher at the top of the page
2. On the **Resources** tab, click the license in the list
3. At the bottom of the page, click **Delete license**. The page of a hosted instance has **Delete instance** in its place
4. In the confirmation window, type the license name and click **Delete permanently**

{% hint style="warning" %}
Deleting a hosted instance deletes the instance together with its license
{% endhint %}

## Manage Aidbox licenses via API

Licences API on Aidbox portal allows you to issue Aidbox licenses on-premise installation (self-hosted) and automate the process of deploying new Aidbox instances locally or in your infrastructure.

To run queries present below, you can use some tool to run http requests (e.g. Postman).

### Issue token

To access the API, you need the API token of the organization. An owner of the organization issues it in the Aidbox [portal](https://portal.health-samurai.io/):

1. Select the organization and open the **Settings** tab.
2. In **API keys**, click **Manage keys**.
3. In the **API token** row, open the **⋯** menu and click **Issue token**.
4. Copy the token and click **Done**. The portal shows the token once.

**Rotate token** in the same menu replaces the token. The previous token stops working at once.

A key of the **License API** type works in place of the token. Click **Issue key** on the same page to give each script its own key, and revoke one key without touching the others.

### Create license

```yaml
POST https://portal.health-samurai.io/rpc
content-type: text/yaml
accept: text/yaml

method: portal.portal/issue-license
params: 
  token: <your-token>
  name: <license-name>
  product: aidbox 
  # production | development | ci
  type: production
```

### Delete license

There are two options for deleting a license:

by **license id**

```yaml
POST https://portal.health-samurai.io/rpc
content-type: text/yaml
accept: text/yaml

method: portal.portal/remove-license
params: 
  token: <your-token>
  id: <license-id>
```

by **license string**

```yaml
POST https://portal.health-samurai.io/rpc
content-type: text/yaml
accept: text/yaml

method: portal.portal/remove-license
params: 
  token: <your-token>
  license: <license-string>
```

### Get license

Retrieve license:

by **license id**

```yaml
POST https://portal.health-samurai.io/rpc
content-type: text/yaml
accept: text/yaml

method: portal.portal/get-license
params: 
  token: <your-token>
  id: <license-id>
```

by **license string**

```yaml
POST https://portal.health-samurai.io/rpc
content-type: text/yaml
accept: text/yaml

method: portal.portal/get-license
params: 
  token: <your-token>
  license: <license-string>
```

### Get list of licenses

Retrieve all licenses associated with a project.

```yaml
POST https://portal.health-samurai.io/rpc
content-type: text/yaml
accept: text/yaml

method: portal.portal/get-licenses
params: 
  token: <your-token>
```

## References

### Licensing and Support

[This page](../licensing-and-support) covers types of Aidbox licenses and describes Aidbox Support tiers.

### Run Aidbox locally

This [quickstart guide](../../getting-started/run-aidbox-locally.md) explains how to run Aidbox locally using docker compose

### Aidbox as a SaaS on AWS

{% content-ref url="../../getting-started/run-aidbox-on-aws.md" %}
[run-aidbox-on-aws.md](../../getting-started/run-aidbox-on-aws.md)
{% endcontent-ref %}

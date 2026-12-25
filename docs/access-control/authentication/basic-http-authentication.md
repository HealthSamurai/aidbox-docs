---
description: Simple username and password authentication using HTTP Basic Auth for development and internal services.
---

# Basic HTTP Authentication

The simplest way to interact with Aidbox API from your application is to use [the 'Basic' HTTP Authentication](https://datatracker.ietf.org/doc/html/rfc7617). It requires the client to provide credentials in the request header `Authorization: Basic <credentials>`, where `<credentials>` is the base64 encoded Client.id and Client.secret joined by a colon:

```yaml
GET /fhir/Patient
Accept: text/yaml
Authorization: Basic {base64(Client.id + ':' + Client.secret)}
```

{% hint style="warning" %}
The Client resource must include `"basic"` in its `grant_types` array for Basic Auth to work. For example: `"grant_types": ["basic"]`.
{% endhint %}

Basic Auth does not natively provide features such as session invalidation, and the credentials stay constant unless changed. As a result, it is typically used for internal services or quick proofs of concept where heightened security and user management systems are not critical concerns.

See tutorial:

{% content-ref url="../../tutorials/security-access-control-tutorials/basic-auth.md" %}
[basic-auth.md](../../tutorials/security-access-control-tutorials/basic-auth.md)
{% endcontent-ref %}

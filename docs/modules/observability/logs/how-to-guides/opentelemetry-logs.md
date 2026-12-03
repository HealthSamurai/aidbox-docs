---
description: This guide explains how to export Aidbox logs in OpenTelemetry format
---

# OpenTelemetry logs

{% hint style="info" %}
Aidbox supports exporting logs using the Protobuf protocol in line with the OTEL specification. This guide configures Aidbox to export logs to the OpenTelemetry collector, but the setup can also be modified to export to other logs consumers that adhere to this specification.
{% endhint %}

{% hint style="info" %}
This way of enabling OTEL capabilities is available in Aidbox versions 2503 and later. On previous Aidbox versions it was possible to enable OTEL with Aidbox configuration project.
{% endhint %}

## Prerequisites

1. [OTEL collector](https://opentelemetry.io/docs/collector/) should be deployed and [configured](https://opentelemetry.io/docs/collector/configuration/) to receive logs.

## How to enable logs export to the OTEL collector

To enable exporting logs to the OTEL collector set the OTEL collector logs receiver endpoint to the Aidbox setting [observability.otel.logs-url](../../../../reference/all-settings.md#observability.otel.logs-url)

## Correlate logs with traces

Aidbox sets the `trace_id` and `span_id` fields of the log records it writes while it handles a request:

* `trace_id`: the id of the request's trace, the same id its exported spans carry.
* `span_id`: the id of the span that was active when Aidbox wrote the record. For example, a `db/q` record carries the id of its SQL query span, and `w/req` and `w/resp` carry the id of the request's root span.

With both fields, a backend that receives Aidbox logs and [traces](../../traces/how-to-use-tracing.md) can show the logs of a trace or of one span. Aidbox generates span ids whether or not it exports traces, so to look up the span that a `span_id` names, enable trace export too.

Aidbox takes the trace id from the request headers:

| Request header                        | Trace id                                                                        |
| ------------------------------------- | ------------------------------------------------------------------------------- |
| `traceparent`                         | the trace id from the header                                                    |
| `x-request-id` with 32 hex characters | the header value                                                                |
| `x-request-id` with a UUID            | the UUID without hyphens                                                        |
| `x-request-id` with 16 hex characters | the header value followed by 16 zeros                                           |
| `x-request-id` with any other value   | a random id. The log records keep the header value in the `ctx` attribute       |
| none of the above                     | an id that Aidbox generates                                                     |

Records that Aidbox writes outside a request, such as startup, migrations, and background jobs, carry neither field. A record that Aidbox writes on another thread while it handles the request can lack `span_id`.

Other log appenders, such as the JSON stdout appender, get the same ids in the `trace_id` and `span_id` fields of the record. See [Log schema](../technical-reference/log-schema.md).

## How to check the OTEL collector receives logs

### Set up `debug` exporter and `logs` pipeline in the OTEL collector configuration:

```yaml
receivers:
receivers:
  otlp:
    protocols:
      http:
        endpoint: <your-collector-resiever-endpoint>

exporters:
  debug:
    verbosity: detailed

service:
  pipelines:
    logs:
      receivers: [otlp]
      exporters: [debug] # OTEL prints logs to the stdout
```

### See Aidbox logs in the OTEL collector stdout

Open OTEL collector stdout and see the logs.

### Check logs sending status

The common endpoint for checking status of sending metrics process

```yaml
GET /telemetry/main/otel-logs-appender/$status

queue-size: 10
history:
- ts: 1700661071
  processed-count: 34
```

### Force flush OTEL logs

To force flush all the logs Aidbox has in the queue use `$flush` endpoint:

```http
POST /telemetry/main/otel-logs-appender/$flush
```

Check all available Aidbox OTEL logs exporter configuration options are here:

{% content-ref url="../technical-reference/otel-logs-exporter-parameters.md" %}
[otel-logs-exporter-parameters.md](../technical-reference/otel-logs-exporter-parameters.md)
{% endcontent-ref %}

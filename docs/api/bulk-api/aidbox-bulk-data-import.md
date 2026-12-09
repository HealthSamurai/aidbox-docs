---
description: Import FHIR data using aidbox.bulk RPC API with async validation, human-readable errors, and conflict resolution.
---

# Aidbox.bulk data import

## Overview

aidbox.bulk API uses Aidbox JSON [RPC API](../other/rpc-api.md)

Features of the aidbox.bulk API:

* Asynchronous validation of uploaded resources & references
* Human readable validation errors
* Can process Aidbox & FHIR format

## RPC methods

### `aidbox.bulk/import-start`

Starts `aidbox.bulk` import.

{% tabs %}
{% tab title="Parameters" %}
Object with the following structure:

* `format` input resources format, <mark style="color:orange;">`fhir`</mark> or <mark style="color:orange;">`aidbox`</mark> (default: <mark style="color:orange;">`fhir`</mark>)
* `meta` meta data that will be attached to each of the imported resources
* `on-conflict` action to resolve id uniqueness constraint violation, <mark style="color:orange;">`update`</mark> or <mark style="color:orange;">`override`</mark>
* `input` array of objects
  * `url` string with input source url
{% endtab %}

{% tab title="Result" %}
Returns input params object with following attributes added:

* `status` <mark style="color:orange;">`in-progress`</mark>, <mark style="color:orange;">`finished`</mark>, <mark style="color:orange;">`failed`</mark>
* `count` number of resources Aidbox created or updated, when the import is `finished`. Resources identical to the stored version don't count.
* `errors` number of errors, when the import is `failed`
* `time` import execution time
* `input` the import status of each specific input
  * `status` <mark style="color:orange;">`in-progress`</mark>, <mark style="color:orange;">`loaded`</mark>, <mark style="color:orange;">`error`</mark>
  * `count` number of non-blank lines read from the input, including lines with errors
  * `errors` number of lines that failed parsing or validation
  * `error` why Aidbox couldn't read the input, for example `URL not found <url>`
  * `time` input execution time
{% endtab %}

{% tab title="Error" %}
* `message` _"There is running import - wait until it finish or cancel it with aidbox.bulk/import-cancel"_
* `import` object identical to result object
{% endtab %}
{% endtabs %}

#### Resource requirements for `aidbox.bulk/import-start`:

<table><thead><tr><th width="321">Operation</th><th width="195">id</th><th>resourceType</th></tr></thead><tbody><tr><td><code>aidbox.bulk/import-start</code></td><td>Required</td><td>Required</td></tr></tbody></table>

#### Input format and errors

Each input is an NDJSON file with one resource per line. A line must hold one JSON object, with nothing but spaces and tabs around it, and its strings can't contain `\u0000`. Aidbox skips blank lines but counts them, so `line_no` in `aidbox.bulk/import-errors` is the line number in the file, starting from 1.

A line fails the import when:

* it isn't one JSON object (invalid JSON, a value such as `null` or an array, or content after the object), or a string in it contains `\u0000`, which PostgreSQL can't store. Its `import-errors` row has `type` and `id` set to `null` and an `invalid-json` error. The message is the JSON parser's message, `Expected a JSON object`, `Unexpected content after the JSON object`, or `Strings can't contain \u0000`.
* the resource fails validation. The error names the `path` of the invalid element.
* a reference points to a resource that is neither in the import nor in the database. The error message is `Resource not found`.

If any line of any input fails, the import ends `failed`, and Aidbox persists nothing from any input of this call, including inputs without errors. Fix the files and start the import again.

#### Example

{% tabs %}
{% tab title="Request" %}
```yaml
POST /rpc
content-type: text/yaml
accept: text/yaml

method: aidbox.bulk/import-start
params:
  on-conflict: update
  id_prefix: app1
  format: fhir
  meta: {source: app1}
  input:
  - {url: 'https://storage.googleapis.com/aidbox-public/synthea/100/corrupted-patient.ndjson.gz'}
```
{% endtab %}

{% tab title="Response" %}
{% code title="status: 200" %}
```yaml
result:
  on-conflict: update
  id_prefix: app1
  format: fhir
  meta: {source: app1}
  input:
  - {url: 'https://storage.googleapis.com/aidbox-public/synthea/100/corrupted-patient.ndjson.gz', status: loaded, count: 124, errors: 1, time: 157}
  status: failed
  errors: 1
  time: 241
```
{% endcode %}
{% endtab %}
{% endtabs %}

### `aidbox.bulk/import-status`

Returns latest `aidbox.bulk` import info

{% tabs %}
{% tab title="Parameters" %}
_Expects no parameters_
{% endtab %}

{% tab title="Result" %}
Same as `aidbox.bulk/import-start` result
{% endtab %}

{% tab title="Error" %}
`message` _"No active imports"_
{% endtab %}
{% endtabs %}

#### Example

{% tabs %}
{% tab title="Request" %}
```yaml
POST /rpc
content-type: text/yaml
accept: text/yaml

method: aidbox.bulk/import-status
params: {}
```
{% endtab %}

{% tab title="Response" %}
{% code title="Status: 200" %}
```yaml
result:
  on-conflict: update
  id_prefix: app1
  format: fhir
  meta:
    source: app1
  input:
    - url: >-
        https://storage.googleapis.com/aidbox-public/synthea/100/Patient.ndjson.gz
      status: loaded
      count: 124
      errors: 0
      time: 1205
  status: finished
  count: 0
  time: 1452
```
{% endcode %}
{% endtab %}
{% endtabs %}

### `aidbox.bulk/import-errors`

Returns the lines of the latest `aidbox.bulk` import, ordered by `input_no` and `line_no`. After a `failed` import, it returns only the lines with errors. After a `finished` import, it returns every imported line with `errors: null`.

{% tabs %}
{% tab title="Parameters" %}
Object with the following structure:

* `omit-resources?` leave out `resource` (default: `false`)
* `limit` maximum number of lines to return (default: `100`)
* `offset` number of lines to skip (default: `0`)
{% endtab %}

{% tab title="Result" %}
Result is an array of objects with following structure:

* `input_no` index of the input in `input`, starting from 0
* `line_no` line number in the input file, starting from 1
* `type` resource type, `null` for a line that isn't a JSON object
* `id` resource id
* `resource` resource content
* `errors` array of errors, `null` for a line without errors
{% endtab %}

{% tab title="Error" %}
`message` _"No active imports"_
{% endtab %}
{% endtabs %}

#### Example

The input file of a failed import: line 2 is truncated, line 3 is blank, line 4 has an invalid `birthDate`, and line 5 holds two objects.

{% tabs %}
{% tab title="Input file" %}
```text
{"resourceType":"Patient","id":"pt-1","birthDate":"1990-01-01"}
{"resourceType": "Patient",

{"resourceType":"Patient","id":"pt-2","birthDate":"1990-13-01"}
{"resourceType":"Patient","id":"pt-3","birthDate":"1990-01-01"}{"resourceType":"Patient","id":"pt-4","birthDate":"1990-01-01"}
```
{% endtab %}

{% tab title="Request" %}
```yaml
POST /rpc
content-type: text/yaml
accept: text/yaml

method: aidbox.bulk/import-errors
params:
  omit-resources?: true
```
{% endtab %}

{% tab title="Response" %}
{% code title="Status: 200" %}
```yaml
result:
  - input_no: 0
    line_no: 2
    type: null
    id: null
    errors:
      - type: invalid-json
        message: Unexpected end-of-input within/between Object entries
  - input_no: 0
    line_no: 4
    type: Patient
    id: pt-2
    errors:
      - path: birthDate
        type: invalid-type
        context:
          message: Month should be in range [1; 12].
          diagnostics: Month should be in range [1; 12].
        schema-id: Patient
  - input_no: 0
    line_no: 5
    type: null
    id: null
    errors:
      - type: invalid-json
        message: Unexpected content after the JSON object
```
{% endcode %}
{% endtab %}
{% endtabs %}

### `aidbox.bulk/import-cancel`

Cancels latest `aidbox.bulk` import

{% tabs %}
{% tab title="Parameters" %}
_Expects no parameters_
{% endtab %}

{% tab title="Result" %}
Returns object with following structure:

* `message` _"Import canceled"_
* `import` Same as `aidbox.bulk/import-start` result
{% endtab %}

{% tab title="Error" %}
`message` _"No active imports"_
{% endtab %}
{% endtabs %}

#### Example

{% tabs %}
{% tab title="Request" %}
```yaml
POST /rpc
content-type: text/yaml
accept: text/yaml

method: aidbox.bulk/import-cancel
```
{% endtab %}

{% tab title="Response" %}
{% code title="Status: 200" %}
```
result:
  message: "Import Canceled"
  import: <. . .>
```
{% endcode %}
{% endtab %}
{% endtabs %}

## Import local file

Sometimes you want to import local file into local Aidbox. Possible solutions for local development:

#### Add volume to the `aidboxone` container (not `aidboxdb`):

```
volumes:
- ./Encounter.ndjson.gz:/resources/Encounter.ndjson.gz
# url: file:///resources/Encounter.ndjson.gz
```

#### Use tunneling e.g. ngrok:&#x20;

<pre><code>python3 -m http.server 
ngrok http 8000
<strong># url: https://&#x3C;...>.ngrok-free.app/Encounter.ndjson.gz
</strong></code></pre>

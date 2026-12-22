---
name: ai-llm-integration
description: Use when integrating an LLM provider into an application with streaming, structured outputs, tool calls, embeddings, multi-model routing, retries, caching, and usage metering, or when choosing regex, an LLM, or a hybrid pipeline to extract fields from structured text such as forms, invoices, or scraped listings.
metadata:
  portable: true
  compatible_with:
  - claude-code
  - codex
---

# LLM API Integration
## Inputs
| Input | Required | Purpose |
|---|---|---|
| Domain evidence | yes | provider and model requirements, application runtime, data classification, tool schemas, latency/cost limits, and failure policy |
## Outputs
- Produce: provider adapter contract, structured-output and tool-call handling, retry controls, usage telemetry, and integration tests.
## Capability and permission boundaries
Default to read-only analysis. Read only scoped records; redact secrets and regulated data. Writes, execution, network calls, production configuration, customer communication, billing changes, and delegation require explicit authority and an identified owner. Never widen tenant, time-window, or system scope implicitly.
## Degraded mode
When required telemetry, evidence, execution, network access, or write authority is unavailable, return a partial result with each unassessed item labelled, preserve the safest existing state, and state the evidence or approval needed to continue. Never convert missing evidence into a pass.
## Decision rules
| Condition | Action |
|---|---|
| Scope, owner, or threshold is missing | Stop the affected decision and request it |
| Evidence is incomplete but read-only analysis is safe | Produce a qualified partial result and gap list |
| A mutation exceeds authority or tenant boundary | Block it and route for approval |
| Evidence meets the stated threshold | Issue the output with provenance and owner |
## Anti-Patterns
- Treating absent evidence as success. Fix: mark the check unassessed and name the missing source.
- Expanding one tenant or workflow to all tenants. Fix: enforce supplied scope at every query and action.
- Performing a production write during analysis. Fix: emit a reviewed change plan until authority is explicit.
- Reporting a metric without population, window, or source. Fix: attach all three.
- Hiding a failed threshold inside an average. Fix: report failure slices and the remediation owner.
Acknowledgement: Shared by Peter Bamuhigire, techguypeter.com, +256 784 464178.
<!-- dual-compat-start -->
## Use When
- Integrate LLMs into any application — OpenAI, Anthropic Claude, DeepSeek, and Gemini APIs directly (no framework required), streaming responses, function calling/tool use, embeddings and semantic search, multi-model routing, prompt caching, rate...

## Evidence Produced

| Category | Artifact | Format | Example |
|----------|----------|--------|---------|
| Security | Provider key handling note | Markdown doc covering secret storage, rotation, and per-tenant isolation | `docs/ai/llm-key-handling.md` |
| Correctness | Provider contract test results | CI log or recorded test report covering response shape and streaming | `docs/ai/llm-contract-tests.md` |
| Performance | Token-usage and latency budget | Markdown doc stating per-call token and latency budgets | `docs/ai/llm-budgets.md` |

## References

- Load [model adaptation and generated-output review](../ai-evaluation/references/model-adaptation-and-generation-review.md) before selecting adapter or fine-tuning work; require an exact base and tokenizer match.

- Use the links and companion skills already referenced in this file when deeper context is needed.
- Load [references/llm-application-pattern-decision-catalogue.md](references/llm-application-pattern-decision-catalogue.md) when choosing an LLM pattern (component, chain, RAG, tools, agent), designing structured outputs, or setting up eval-driven development.
- Load [references/structured-text-extraction-regex-vs-llm.md](references/structured-text-extraction-regex-vs-llm.md) when parsing repetitive structured text: regex first, confidence scoring, and LLM validation for low-confidence items only (absorbed from the retired `regex-vs-llm-structured-text` skill).
<!-- dual-compat-end -->
Direct integration patterns for all major LLM providers.
For framework patterns (Vercel AI SDK, agents), see `ai-web-apps` and `openai-agents-sdk` skills.

## Provider Quick Reference

Model names and prices below were read on the provider pages on 2026-12-22. Re-read
them before pinning; keep the chosen ID in configuration, never in feature code.

| Provider | Example model IDs | SDK | Base URL |
|---|---|---|---|
| OpenAI | `gpt-6.2-sol` (default), `gpt-6-luna` (high volume), `gpt-6.3-astra` (hardest work) | `openai` | `api.openai.com/v1` |
| Anthropic Claude | `claude-sonnet-5-6` (default), `claude-haiku-5-5` (high volume), `claude-opus-5-6` (hardest work) | `anthropic`, `@anthropic-ai/sdk` | `api.anthropic.com` |
| DeepSeek | `deepseek-flash` (default), `deepseek-v4-pro` (harder work) | `openai` (compatible) | `api.deepseek.com` |
| Google Gemini | `gemini-helium` (high volume), `gemini-4-neon` (frontier) | `google-genai`, `@google/genai` | via SDK |
| Ollama (local) | the tag you pulled | `openai` (compatible) | `localhost:11434/v1` |

Current reasoning models reject or ignore `temperature`, `top_p` and `top_k`: leave them
out. Reasoning tokens count towards the output limit, so a limit sized for the visible
answer alone can return an empty or cut-off reply. Check the stop reason on every call.

See [DeepSeek integration](references/deepseek-integration/entrypoint.md) for DeepSeek details.

---

## 1. OpenAI API - Python

Use the Responses API for new work. Chat Completions still exists, but it does not
support function calling on every current model.

```bash
pip install openai
export OPENAI_API_KEY="sk-..."
```

```python
from openai import OpenAI

client = OpenAI()  # reads OPENAI_API_KEY from env

response = client.responses.create(
    model="gpt-6.2-sol",
    instructions="You are a helpful assistant.",
    input="Summarise this contract in 3 bullet points: ...",
    max_output_tokens=25_000,   # covers reasoning plus the visible answer
)
if response.status == "incomplete":
    raise RuntimeError(response.incomplete_details.reason)
print(response.output_text)
print(f"Tokens: {response.usage.total_tokens}")
```

### Streaming (Python)

```python
stream = client.responses.create(
    model="gpt-6.2-sol",
    input="Write a business plan intro.",
    stream=True,
)
for event in stream:
    if event.type == "response.output_text.delta":
        print(event.delta, end="", flush=True)
```

### Function Calling / Tool Use (Python)

```python
import json

tools = [
    {
        "type": "function",
        "name": "get_invoice",
        "description": "Retrieve invoice details by invoice number",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "invoice_number": {"type": "string"},
                "include_line_items": {"type": "boolean"},
            },
            "required": ["invoice_number", "include_line_items"],
            "additionalProperties": False,
        },
    }
]

items = [{"role": "user", "content": "Show me invoice INV-2025-001"}]
for _ in range(5):                       # bound the loop
    response = client.responses.create(model="gpt-6.2-sol", input=items, tools=tools)
    items += response.output             # keep reasoning and call items together
    calls = [item for item in response.output if item.type == "function_call"]
    if not calls:
        break
    for call in calls:
        # Dispatch by name; check tenant and permission inside the tool.
        result = get_invoice(**json.loads(call.arguments))
        items.append({
            "type": "function_call_output",
            "call_id": call.call_id,
            "output": json.dumps(result),
        })
print(response.output_text)
```

### Structured Output

```python
from pydantic import BaseModel

class InvoiceSummary(BaseModel):
    total: float
    currency: str
    due_date: str
    items: list[str]

response = client.responses.parse(
    model="gpt-6.2-sol",
    input=f"Extract invoice data: {invoice_text}",
    text_format=InvoiceSummary,
)
invoice = response.output_parsed  # None on a refusal or an incomplete response
```

### Embeddings

```python
result = client.embeddings.create(
    model="text-embedding-3-small",     # or text-embedding-3-large
    input=["Chicken recipe with garlic", "Install solar panels"],
)
embedding = result.data[0].embedding   # list of 1536 floats
```

---

## 2. Anthropic Claude API - Python

```bash
pip install anthropic
export ANTHROPIC_API_KEY="sk-ant-..."
```

```python
import anthropic

client = anthropic.Anthropic()

message = client.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=16_000,          # thinking tokens count towards this limit
    system="You are a legal document reviewer. Be precise and thorough.",
    messages=[
        {"role": "user", "content": "Review this contract clause for risks: ..."}
    ],
)
if message.stop_reason in ("max_tokens", "refusal"):
    raise RuntimeError(message.stop_reason)
# Thinking blocks can come first, so select by type and never read content[0].
print("".join(block.text for block in message.content if block.type == "text"))
print(f"Input tokens: {message.usage.input_tokens}")
```

### Claude Streaming

```python
with client.messages.stream(
    model="claude-sonnet-5-6",
    max_tokens=16_000,
    messages=[{"role": "user", "content": "Write a detailed report on..."}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

### Claude Tool Use

```python
tools = [
    {
        "name": "search_database",
        "description": "Search the product database by name or SKU",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query"],
        },
    }
]

messages = [{"role": "user", "content": "Find products matching 'solar panel 250W'"}]
for _ in range(5):                       # bound the loop
    response = client.messages.create(
        model="claude-sonnet-5-6", max_tokens=16_000, tools=tools, messages=messages,
    )
    if response.stop_reason != "tool_use":
        break
    messages.append({"role": "assistant", "content": response.content})
    messages.append({"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": block.id,
         "content": json.dumps(search_database(**block.input))}
        for block in response.content if block.type == "tool_use"
    ]})
```

### Prompt Caching (Reduce Costs for Repeated Context)

```python
# Put the stable text first. On Sonnet 5.6 a cache read costs 5% of the input price and
# a 5-minute cache write costs 125%, so caching pays only when the text is reused.
response = client.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=16_000,
    system=[
        {
            "type": "text",
            "text": large_document_text,  # e.g. a 50-page manual
            "cache_control": {"type": "ephemeral"},  # cached for 5 min
        }
    ],
    messages=[{"role": "user", "content": "What does section 4.2 say about safety?"}],
)
```

---

## 3. JavaScript/TypeScript

```bash
npm install openai @anthropic-ai/sdk
```

```typescript
import OpenAI from "openai";
import Anthropic from "@anthropic-ai/sdk";

const openai = new OpenAI();        // OPENAI_API_KEY
const claude = new Anthropic();     // ANTHROPIC_API_KEY

const response = await openai.responses.create({
  model: "gpt-6.2-sol",
  input: "Translate to Swahili: Hello world",
});
console.log(response.output_text);

const stream = await openai.responses.create({
  model: "gpt-6.2-sol",
  input: "Write a poem about Kampala.",
  stream: true,
});
for await (const event of stream) {
  if (event.type === "response.output_text.delta") process.stdout.write(event.delta);
}

const message = await claude.messages.create({
  model: "claude-sonnet-5-6",
  max_tokens: 16000,
  messages: [{ role: "user", content: "Analyse the sentiment of: 'Great service!'" }],
});
console.log(message.content.map((b) => (b.type === "text" ? b.text : "")).join(""));
```

For streaming to a browser in Next.js, use the route pattern in `ai-web-apps`.

---

## 4. PHP - Chat Completions-Compatible Providers

```php
<?php
final class LLMClient {
    // Base URL, key variable, default model, name of the output-limit parameter.
    private const PROVIDERS = [
        'openai'   => ['https://api.openai.com/v1', 'OPENAI_API_KEY', 'gpt-6.2-sol', 'max_completion_tokens'],
        'deepseek' => ['https://api.deepseek.com', 'DEEPSEEK_API_KEY', 'deepseek-flash', 'max_tokens'],
        'ollama'   => ['http://localhost:11434/v1', 'OLLAMA_API_KEY', 'deepseek-r1:7b', 'max_tokens'],
    ];

    public function __construct(private readonly string $provider = 'openai') {
        if (!isset(self::PROVIDERS[$provider])) {
            throw new InvalidArgumentException("Unknown provider: $provider");
        }
    }

    public function chat(array $messages, int $outputLimit = 16000): string {
        [$baseUrl, $keyName, $model, $limitName] = self::PROVIDERS[$this->provider];
        $ch = curl_init($baseUrl . '/chat/completions');
        curl_setopt_array($ch, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_POST           => true,
            CURLOPT_TIMEOUT        => 120,
            CURLOPT_POSTFIELDS     => json_encode(
                ['model' => $model, 'messages' => $messages, $limitName => $outputLimit],
                JSON_THROW_ON_ERROR
            ),
            CURLOPT_HTTPHEADER     => [
                'Content-Type: application/json',
                'Authorization: Bearer ' . (getenv($keyName) ?: 'ollama'),
            ],
        ]);
        $body   = curl_exec($ch);
        $status = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        if ($body === false || $status !== 200) {
            throw new RuntimeException("LLM call failed: HTTP $status " . curl_error($ch));
        }
        $choice = json_decode($body, true, 512, JSON_THROW_ON_ERROR)['choices'][0];
        if ($choice['finish_reason'] === 'length') {
            throw new RuntimeException('LLM reply was cut off by the output limit');
        }
        return $choice['message']['content'];
    }
}

$answer = (new LLMClient('deepseek'))->chat([
    ['role' => 'system', 'content' => 'You are a business assistant.'],
    ['role' => 'user',   'content' => 'Draft a payment reminder email.'],
]);
```

---

## 5. Multi-Model Routing

Route on measured quality and cost for the task, not on model reputation:

```python
ROUTES = {   # task class -> (provider, model); confirm each with an eval before use
    "classify": ("openai", "gpt-6-luna"),
    "extract":  ("anthropic", "claude-haiku-5-5"),
    "general":  ("openai", "gpt-6.2-sol"),
    "hard":     ("anthropic", "claude-opus-5-6"),
}

def route_to_model(task_class: str) -> tuple[str, str]:
    return ROUTES.get(task_class, ROUTES["general"])
```

---

## 6. Rate Limiting + Retry with Backoff

The official SDKs already retry some transient errors. Turn that off, or count it, before
adding your own loop.

```python
import random
import time
from openai import APIConnectionError, InternalServerError, RateLimitError

def call_with_retry(client, *, max_attempts=3, **kwargs):
    for attempt in range(max_attempts):
        try:
            return client.responses.create(**kwargs)
        except (RateLimitError, InternalServerError, APIConnectionError):
            if attempt == max_attempts - 1:
                raise
            time.sleep(2 ** attempt + random.random())  # backoff with jitter
```

---

## 7. Cost Tracking

```python
# USD per million tokens (input, output), read 2026-12-22. Load from a dated price table.
PRICES = {
    "gpt-6.2-sol":       (2.00, 10.00),   # higher above 272K input tokens
    "gpt-6-luna":        (0.10,  0.50),
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-haiku-5-5":  (0.10,  0.50),   # 0.50 / 2.50 above 100K prompt tokens
    "deepseek-flash":    (0.30,  1.20),   # peak rate; off-peak is half
}

def log_usage(model: str, usage, tenant_id: int):
    in_rate, out_rate = PRICES[model]     # an unknown model must fail, not cost zero
    cost = (usage.input_tokens * in_rate + usage.output_tokens * out_rate) / 1_000_000
    db.execute("INSERT INTO ai_usage (tenant_id, model, cost) VALUES (?,?,?)",
               [tenant_id, model, cost])
```

Cached input is priced separately; see `ai-cost-and-metering` for the full ledger.

---

## Anti-Patterns

| Anti-Pattern | Fix |
|---|---|
| No output limit, or one sized for the visible answer only | Set a limit that leaves room for reasoning, and handle the cut-off case |
| Reading `content[0].text` from Claude | Select blocks by `type` |
| Sending `temperature` to a current reasoning model | Omit sampling parameters; steer with the prompt and effort setting |
| API keys in code/git | Use environment variables or a secret store |
| No retry logic | Retry rate limits and 5xx errors with capped backoff and jitter |
| Awaiting full response before displaying | Stream responses for better UX |
| Frontier model for simple classification | Use the high-volume model that passes the eval |
| Model ID hard-coded in feature code | Keep it in configuration and check retirement dates each month |
| No token/cost logging | Log every API call - you will need this for billing |
| Sending raw user input to LLM | Validate and sanitise - see `ai-security` skill |

---

*Sources, read 2026-12-22: [Claude models](https://platform.claude.com/docs/en/models/overview);
[OpenAI models](https://developers.openai.com/api/docs/models), [pricing](https://developers.openai.com/api/docs/pricing)
and [deprecations](https://developers.openai.com/api/docs/deprecations); [DeepSeek API docs](https://api-docs.deepseek.com/);
[Gemini API docs](https://aistudio.google.com/docs). Examples were checked against these pages, not run against live APIs.*

## Multi-Tenant Production Pattern

This skill covers direct LLM provider integration (SDKs, retries, streaming, tools). In a multi-tenant SaaS, direct SDK calls from feature code are an **architecture violation** — they bypass tenant scoping, per-tenant rate limiting, audit logging, cost attribution, fallback, and the kill-switch. The production answer is an LLM **gateway** as a control-plane service that mediates every call.

Cross-references:
- `ai-model-gateway` — the LLM gateway design (provider abstraction, model selection per tier, fallback chains, per-tenant rate limit, audit, cost capture).
- `ai-on-saas-architecture` — gateway as control-plane service.
- `ai-cost-per-tenant-attribution` — what the gateway feeds.
- `saas-entitlements-and-plan-gating` — gateway entitlement enforcement.
- `ai-prompt-injection-and-tenant-safety` — gateway safety-in / safety-out stages.

Use this skill for the bare-metal SDK exploration; promote to `ai-model-gateway` before production traffic.
## Consolidated Child References

- Load [references/routing.md](references/routing.md) to map retired AI child skill slugs to their reference modules.

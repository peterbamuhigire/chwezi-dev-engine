> Consolidated from skills/deepseek-integration/SKILL.md into ai-llm-integration on 2026-05-13. Load this through skills/ai-llm-integration/SKILL.md, not as an active skill entrypoint.

# DeepSeek Integration
Acknowledgement: Shared by Peter Bamuhigire, techguypeter.com, +256 784 464178.

<!-- dual-compat-start -->
## Use When

- Integrate DeepSeek AI models into apps — DeepSeek Flash and V4 Pro, thinking mode, API setup (OpenAI-compatible), local deployment with Ollama, distilled model selection, cost vs OpenAI comparison, and Python/JavaScript code patterns. Use when...
- The task needs reusable judgment, domain constraints, or a proven workflow rather than ad hoc advice.

## Do Not Use When

- The task is unrelated to `deepseek-integration` or would be better handled by a more specific companion skill.
- The request only needs a trivial answer and none of this skill's constraints or references materially help.

## Required Inputs

- Gather relevant project context, constraints, and the concrete problem to solve.
- Confirm the desired deliverable: design, code, review, migration plan, audit, or documentation.

## Workflow

- Read this `SKILL.md` first, then load only the referenced deep-dive files that are necessary for the task.
- Apply the ordered guidance, checklists, and decision rules in this skill instead of cherry-picking isolated snippets.
- Produce the deliverable with assumptions, risks, and follow-up work made explicit when they matter.

## Quality Standards

- Keep outputs execution-oriented, concise, and aligned with the repository's baseline engineering standards.
- Preserve compatibility with existing project conventions unless the skill explicitly requires a stronger standard.
- Prefer deterministic, reviewable steps over vague advice or tool-specific magic.

## Anti-Patterns

- Treating examples as copy-paste truth without checking fit, constraints, or failure modes.
- Loading every reference file by default instead of using progressive disclosure.

## Outputs

- A concrete result that fits the task: implementation guidance, review findings, architecture decisions, templates, or generated artifacts.
- Clear assumptions, tradeoffs, or unresolved gaps when the task cannot be completed from available context alone.
- References used, companion skills, or follow-up actions when they materially improve execution.

## Evidence Produced

| Category | Artifact | Format | Example |
|----------|----------|--------|---------|
| Correctness | DeepSeek integration test plan | Markdown doc covering Flash and V4 Pro, thinking mode, and OpenAI-compatible API contract tests | `docs/ai/deepseek-tests.md` |
| Security | DeepSeek key handling note | Markdown doc covering API key storage, rotation, and per-environment configuration | `docs/ai/deepseek-key-handling.md` |

## References

- Use the links and companion skills already referenced in this file when deeper context is needed.
<!-- dual-compat-end -->
DeepSeek's cloud API follows the OpenAI Chat Completions format: change the base URL, key and
model name. It is not identical in behaviour, because thinking is on by default. Facts below were
read on [api-docs.deepseek.com](https://api-docs.deepseek.com/) on 2026-12-22.

---

## Model Selection

| Model | Use Case | Context / max output | Notes |
|---|---|---|---|
| `deepseek-flash` | General chat, code, extraction, high volume | 1M / 384K | Default choice |
| `deepseek-v4-pro` | Harder reasoning and long agent work | 1M / 384K | Higher price; justify it with an eval |
| `deepseek-r1:<size>` (Ollama tag) | Local, private reasoning | Depends on the build | Self-hosted; check licence and memory first |

The older cloud names for the chat and reasoner models were discontinued on 2026-07-24. Thinking is
now a request setting, not a separate model.

---

## API Setup — Cloud (api.deepseek.com)

DeepSeek API is OpenAI-compatible. Use the OpenAI SDK with a different base URL.

```bash
pip install openai
export DEEPSEEK_API_KEY="sk-..."
```

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

response = client.chat.completions.create(
    model="deepseek-flash",     # or "deepseek-v4-pro"
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Explain quantum entanglement simply."},
    ],
    max_tokens=8192,            # leaves room for thinking as well as the answer
)
print(response.choices[0].message.content)
```

### Streaming

```python
stream = client.chat.completions.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": "Write a short story about a robot."}],
    stream=True,
    max_tokens=8192,
)
for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
```

### JavaScript/Node.js (OpenAI SDK)

```javascript
import OpenAI from "openai";

const client = new OpenAI({
  apiKey: process.env.DEEPSEEK_API_KEY,
  baseURL: "https://api.deepseek.com",
});

const response = await client.chat.completions.create({
  model: "deepseek-flash",
  messages: [
    { role: "system", content: "You are a helpful assistant." },
    { role: "user", content: "What is the capital of Uganda?" },
  ],
  max_tokens: 4096,
});
console.log(response.choices[0].message.content);
```

### Function Calling (Tool Use)

Uses the OpenAI Chat Completions tool syntax. In thinking mode, send the returned
`reasoning_content` back with the assistant message that made the tool call:

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"},
                },
                "required": ["city"],
            },
        },
    }
]

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": "What's the weather in Kampala?"}],
    tools=tools,
    tool_choice="auto",
)
```

---

## Thinking Mode

Thinking is on by default. Turn it off for short, high-volume tasks where an eval shows no quality
loss; keep it on for mathematics, multi-step logic and debugging. `temperature` has no effect while
thinking is on.

```python
response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": "Solve: If 3x + 7 = 22, what is x?"}],
    reasoning_effort="high",                          # low, high or max
    extra_body={"thinking": {"type": "enabled"}},     # or "disabled"
)
message = response.choices[0].message
print(message.content)
# message.reasoning_content holds the reasoning text. Do not show it as an explanation or
# treat it as evidence, and apply the same retention rules as for the prompt.
```

---

## Local Deployment with Ollama

Run DeepSeek models locally — fully private, no API costs.

```bash
# Install Ollama (Windows/Mac/Linux)
# https://ollama.ai/download

# Pull a DeepSeek model
ollama pull deepseek-r1:7b        # small, fast
ollama pull deepseek-r1:14b       # balanced
ollama pull deepseek-r1:70b       # best quality (requires 48GB+ RAM)
ollama pull deepseek-v2.5         # V2.5 general model

# Verify
ollama list
ollama run deepseek-r1:7b "Explain machine learning in one sentence"
```

### Use Ollama via OpenAI SDK

```python
# Ollama exposes an OpenAI-compatible endpoint at localhost:11434
client = OpenAI(
    api_key="ollama",              # any non-empty string
    base_url="http://localhost:11434/v1",
)

response = client.chat.completions.create(
    model="deepseek-r1:7b",       # match the ollama pull name
    messages=[{"role": "user", "content": "What is 17 × 19?"}],
)
print(response.choices[0].message.content)
```

### Ollama in Node.js

```javascript
const client = new OpenAI({
  apiKey: "ollama",
  baseURL: "http://localhost:11434/v1",
});

const response = await client.chat.completions.create({
  model: "deepseek-r1:7b",
  messages: [{ role: "user", content: "Summarise this text: ..." }],
});
```

---

## Cost

USD per million tokens, read 2026-12-22. Peak hours are 01:00-04:00 and 06:00-10:00 UTC, Monday to
Friday, excluding Chinese public holidays.

| Model | Cache-hit input (off-peak / peak) | Input (off-peak / peak) | Output (off-peak / peak) |
|---|---|---|---|
| `deepseek-flash` | 0.003 / 0.006 | 0.15 / 0.30 | 0.60 / 1.20 |
| `deepseek-v4-pro` | 0.022 / 0.044 | 0.66 / 1.32 | 1.98 / 3.96 |

DeepSeek is no longer the cheapest option by default: `gpt-6-luna` and `claude-haiku-5-5` list at
0.10 input and 0.50 output for normal prompt sizes. Compare cost per accepted result on your own
eval, including thinking tokens, instead of list price.

---

## Provider Abstraction (Use DeepSeek + OpenAI Interchangeably)

```python
import os
from openai import OpenAI

def get_client(provider: str = "deepseek") -> tuple[OpenAI, str]:
    if provider == "deepseek":
        return OpenAI(
            api_key=os.environ["DEEPSEEK_API_KEY"],
            base_url="https://api.deepseek.com",
        ), "deepseek-flash"
    elif provider == "openai":
        return OpenAI(api_key=os.environ["OPENAI_API_KEY"]), "gpt-6.2-sol"
    elif provider == "ollama":
        return OpenAI(
            api_key="ollama",
            base_url="http://localhost:11434/v1",
        ), "deepseek-r1:7b"
    raise ValueError(f"Unknown provider: {provider}")

def chat(message: str, provider: str = "deepseek") -> str:
    client, model = get_client(provider)
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": message}],
        # OpenAI reasoning models use max_completion_tokens instead of max_tokens.
        **{"max_completion_tokens" if provider == "openai" else "max_tokens": 8192},
    )
    return response.choices[0].message.content
```

---

## In Next.js / Vercel AI SDK

```typescript
import { createOpenAICompatible } from "@ai-sdk/openai-compatible";
import { convertToModelMessages, streamText } from "ai";

const deepseek = createOpenAICompatible({
  name: "deepseek",
  apiKey: process.env.DEEPSEEK_API_KEY!,
  baseURL: "https://api.deepseek.com",
});

export async function POST(req: Request) {
  const { messages } = await req.json();
  const result = streamText({
    model: deepseek("deepseek-flash"),
    messages: await convertToModelMessages(messages),
    maxOutputTokens: 8192,
  });
  return result.toUIMessageStreamResponse();
}
```

This uses AI SDK 5 and 6 names; AI SDK 7 deprecates `toUIMessageStreamResponse()`. Check the
[AI SDK migration guides](https://ai-sdk.dev/docs/migration-guides) for the major version you run.

---

## Anti-Patterns

| Anti-Pattern | Fix |
|---|---|
| Leaving thinking on for simple, high-volume tasks | Disable it where the eval shows no quality loss |
| Hardcoding DeepSeek API key | Use environment variables |
| Not handling rate limits | DeepSeek has lower rate limits than OpenAI — add retry with backoff |
| Dropping `reasoning_content` between tool calls | Send it back with the assistant message in thinking mode |
| Using a discontinued cloud model name | Check the DeepSeek change log before each release |
| Running 70B model on inadequate hardware | Check VRAM: 7B needs 6GB, 70B needs 48GB+ |

---

*Sources: Aremu — DeepSeek AI from Beginner to Paid Professional (2025); Chakraborty — DeepSeek AI: A Comprehensive Guide (2025); Kits For Life — Mastering DeepSeek-v3 (2025)*


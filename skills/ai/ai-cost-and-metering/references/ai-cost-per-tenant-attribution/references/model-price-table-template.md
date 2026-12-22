# Model Price Table Template — Reference

The price table is checked into the gateway repo and reviewed like any other production artifact. Pricing changes are PRs.

## Format

```yaml
# pricing/prices.yaml
version: "2026-12-22"                  # date the provider price pages were read
currency: USD
effective_from: 2026-12-22T00:00:00Z   # when this snapshot applies
notes: |
  Updated when providers re-price.
  Append-only by `effective_from`; resolver picks the row valid at request time.

models:
  # Anthropic
  - key: anthropic:claude-sonnet-5-6
    family: anthropic
    model: claude-sonnet-5-6
    context_tokens: 1000000
    input_per_1k:  0.002
    output_per_1k: 0.010
    cache_write_per_1k: 0.0025      # 5-minute cache write
    cache_read_per_1k:  0.0001
    capabilities: [text, vision, tools, streaming, structured-output, prompt-cache]

  - key: anthropic:claude-haiku-5-5
    family: anthropic
    model: claude-haiku-5-5
    context_tokens: 1000000
    input_per_1k:  0.0001
    output_per_1k: 0.0005
    cache_write_per_1k: 0.000125
    cache_read_per_1k:  0.00001
    long_prompt:                    # these rates replace the ones above
      above_input_tokens: 100000
      input_per_1k:  0.0005
      output_per_1k: 0.0025
      cache_write_per_1k: 0.000625
      cache_read_per_1k:  0.00005
    capabilities: [text, vision, tools, streaming, structured-output, prompt-cache]

  # OpenAI
  - key: openai:gpt-6.2-sol
    family: openai
    model: gpt-6.2-sol
    context_tokens: 1050000
    input_per_1k:  0.002
    output_per_1k: 0.010
    cache_write_per_1k: 0.0025
    cache_read_per_1k:  0.0001
    long_prompt:
      above_input_tokens: 272000
      input_per_1k:  0.004
      output_per_1k: 0.015
      cache_write_per_1k: 0.005
      cache_read_per_1k:  0.0002
    capabilities: [text, vision, tools, streaming, structured-output, prompt-cache]

  - key: openai:gpt-6-luna
    family: openai
    model: gpt-6-luna
    context_tokens: 1050000
    input_per_1k:  0.0001
    output_per_1k: 0.0005
    cache_write_per_1k: 0.000125
    cache_read_per_1k:  0.00001
    capabilities: [text, vision, tools, streaming, structured-output, prompt-cache]

  # Cloud-hosted copies (Bedrock, Google Cloud, Azure) need their own rows. Copy the price
  # from that cloud's page for the region you use; do not reuse the first-party price.
  # Add a `regions` list per row from the contract, not from this template.

  # Self-hosted vLLM (cost = infra; treated as a flat per-hour amortised)
  - key: selfhost:llama-3.1-70b-instruct
    family: selfhost
    model: llama-3.1-70b-instruct
    context_tokens: 128000
    amortised_per_1k_in:  0.0002
    amortised_per_1k_out: 0.0008
    regions: [eu-west-1]
    capabilities: [text, streaming, json-mode]
```

## Resolver

```python
class PriceResolver:
    def __init__(self, table_path):
        self.snapshots = self._load_versioned(table_path)

    def cost(self, model_key, ts, tokens_in, tokens_out, **extras):
        # tokens_in is uncached input. The threshold counts the whole prompt.
        row = self._row_at(model_key, ts)
        prompt = tokens_in + extras.get("cache_read_tokens", 0) \
                           + extras.get("cache_write_tokens", 0)
        long = row.get("long_prompt")
        if long and prompt > long["above_input_tokens"]:
            row = {**row, **long}
        c = (tokens_in / 1000) * row["input_per_1k"] \
          + (tokens_out / 1000) * row["output_per_1k"]
        if "cache_read_tokens" in extras and "cache_read_per_1k" in row:
            c += (extras["cache_read_tokens"] / 1000) * row["cache_read_per_1k"]
        if "cache_write_tokens" in extras and "cache_write_per_1k" in row:
            c += (extras["cache_write_tokens"] / 1000) * row["cache_write_per_1k"]
        if "images" in extras and "image_per_image" in row:
            c += extras["images"] * row["image_per_image"]
        return round(c, 6)
```

The resolver uses the latest row whose `effective_from` is not after the request time, so historical
costs never change. Provider APIs differ on whether reported input includes cached tokens; normalise
to uncached, cache-read and cache-write counts in the adapter before calling `cost()`. Output counts
must include reasoning tokens.

## Process

1. Provider announces a price change.
2. PR adds a new entry with the new `effective_from`.
3. CI runs cost-table tests (known token sets → known USD totals on fixed dates).
4. Merge.
5. The price change applies to new requests from `effective_from`; historical reports stay correct.

## Self-hosted models

For self-hosted LLMs (vLLM / TGI / Triton), `amortised_per_1k_*` is derived from:

```
amortised_per_1k = (instance_hourly_cost * 24 * 30) / monthly_tokens_in_or_out
```

Re-derive monthly from observed throughput. Always overestimate by 15% to cover idle time.

## Self-tests

```python
@pytest.mark.parametrize("model,ti,to,expected", [
    ("anthropic:claude-sonnet-5-6",   1_000, 1_000, 0.012),
    ("anthropic:claude-haiku-5-5",    1_000, 1_000, 0.0006),
    ("anthropic:claude-haiku-5-5",  200_000, 1_000, 0.1025),   # long-prompt rate
    ("openai:gpt-6.2-sol",            1_000, 1_000, 0.012),
])
def test_price_table(model, ti, to, expected):
    assert PriceResolver("pricing/prices.yaml").cost(model, NOW, ti, to) == expected
```

Any PR that changes prices must update tests; CI fails on drift.

# AI, Platform, Security, and Framework Source Register

Last reconciled: 2026-12-22 (row-level dates below; rows not re-read are marked NOT_ASSESSED)
Standard/version: Chwezi Dev Engine source-register protocol (July 2026 baseline, December 2026 reconciliation)
Research support: Digital Research Skills Engine `source-evaluation` and `source-verification`

This register is the first stop before writing or modifying skills that depend on fast-moving AI, Apple, cloud, security, or framework facts. Do not hardcode model names, prices, platform limits, preview statuses, or compliance claims in skill logic. Link to the current source, record the access date, and set a review date.

## Source Rules

| Rule | Pass condition |
|---|---|
| Current fact | Source is official vendor, standards body, or primary project documentation |
| Volatile fact | Next review date is no later than 90 days after last verification |
| Benchmark claim | Names a standard, firm, publication, or artifact and links to its source |
| Deprecated feature | Includes replacement path or migration note |
| Research gap | Logged as a gap, not filled by guesswork |

## Register

Each row records what was read on the access date, not a blanket claim about the product. A row
whose page could not be read keeps its old date and is marked `NOT_ASSESSED`. Dated records with
the full evidence fields are in `skills-engine-currentness-2026-09.json`; the machine check is
`scripts/check_source_register.py`.

| Area | Canonical source | Use for | Last verified | Next review | What the page said |
|---|---|---|---:|---:|---|
| OpenAI API and agents | https://developers.openai.com/api/docs/ | Responses API, tools, Agents SDK, prompt caching, deployment checklist, model availability | 2026-12-22 | 2027-01-22 | Navigation lists Using GPT-6.3, Responses and Decisions APIs, Agents API and SDK, prompt caching and the deployment checklist. Assistants API sits under Legacy; the Evals API and dashboard shut down on 2026-11-30. |
| OpenAI Codex | https://learn.chatgpt.com/docs | Codex CLI/app behaviour, local configuration, skills, agents, and current product guidance | 2026-12-22 (skills page only) | 2027-01-22 | The skills page says the initial skill list uses up to 2% of the context window, and that Codex CLI 0.176.0 and later omit descriptions unless `omit_skill_descriptions = false`. The landing page was not re-read. |
| OpenAI changelog | https://developers.openai.com/api/docs/changelog | Current model, API, and deprecation checks before naming OpenAI capabilities | 2026-12-22 | 2026-12-29 | Newest entries: GPT-6.3 Astra (Dec 11), GPT-Live-1.2 (Dec 18), GPT-6.2 Cyber (Dec 21). Read [deprecations](https://developers.openai.com/api/docs/deprecations) with it. |
| Anthropic Claude Platform | https://platform.claude.com/docs/en/models/overview | Tool use, server tools, MCP, prompt caching, context management | 2026-12-22 | 2027-01-22 | Current models: `claude-fable-5-2`, `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`. API version 2026-10-21 rejects `temperature`, `top_p` and `top_k`. The tool-use overview was also re-read. |
| Anthropic Claude Code | https://code.claude.com/docs/en/ | Claude Code installation, CLI, settings, permissions, and agent behaviour | 2026-12-22 | 2027-01-22 | Best-practices page re-read. The marketplace guide moved to `/docs/en/plugins/create-marketplace`. |
| Google Gemini API | https://aistudio.google.com/docs/function-calling | Function calling, tool schemas, Gemini integration behavior | 2026-12-22 | 2027-01-22 | ai.google.dev now redirects here. Examples use the Interactions API with `gemini-helium`. Older 2.x names are shut down or route to another model. |
| Amazon Bedrock Agents | https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html | Bedrock Agents Classic (maintenance mode) and its AgentCore successor | 2026-12-22 | 2027-01-22 | Page now says Bedrock Agents is "Agents Classic", closed to new customers, with Bedrock AgentCore as the successor. Existing customers continue as normal. |
| OWASP Top 10 | https://top10.owasp.org/2025 | Web application risk taxonomy and security-audit baseline | 2026-12-22 | 2027-03-22 | OWASP Top 10:2025, categories A01 to A10 (A01 Broken Access Control, A03 Software Supply Chain Failures, A10 Mishandling of Exceptional Conditions). The old owasp.org/Top10/2025 address answers 308 to this host. No day-level date shown. |
| Kubernetes docs | https://kubernetes.io/docs/home/ | Kubernetes architecture, workloads, services, security, and operations facts | 2026-12-22 | 2027-01-22 | Kubernetes 1.38.0 was released on 2026-12-16. Maintained branches: 1.38, 1.37 and 1.36. |
| Next.js docs | https://nextjs.org/docs | App Router, rendering, caching, deployment, and framework behavior | 2026-12-22 | 2027-01-05 | Latest stable is 16.5.3. The 2026-12-15 security release sets the minimum at 16.5.2 and 15.5.31. |
| React docs | https://react.dev/ | React component, hooks, compiler, and framework guidance | 2026-12-22 | 2027-01-22 | Versions page lists 19.3; GitHub releases show 19.3.1 (2026-10-14) as the latest patch. |
| Apple Developer Documentation | https://developer.apple.com/documentation/ | iOS, Swift, Xcode, App Intents, StoreKit, privacy, and release facts | 2026-07-08 | 2026-09-08 (overdue) | `NOT_ASSESSED`: the pages are script-rendered and returned no version text to the fetch methods available. Re-check with a browser. |
| W3C WCAG | https://www.w3.org/TR/WCAG22/ | Accessibility conformance references when frontend skills touch usability | 2026-12-22 | 2027-03-22 | W3C Recommendation, 12 December 2024. |

## Skills That Must Link Here

- `skills/ai/*` when naming models, agent APIs, evaluation APIs, tool APIs, or provider-specific capabilities.
- `skills/ios/*` and `skills/mobile-cross/*` when naming Apple platform versions, APIs, release rules, or StoreKit behavior.
- `skills/devops-cloud/*` when naming cloud managed services, Kubernetes behavior, CI/CD permissions, or deployment limits.
- `skills/security/*` when naming OWASP, cloud identity, web vulnerability, or privacy-compliance baselines.
- `skills/frontend-ux/nextjs-app-router`, `react-development`, `frontend-performance`, and `tailwind-css` when naming framework behavior or accessibility standards.

## Re-Verification Triggers

Re-run Digital Research Skills Engine `source-verification` and update this file when:

- a vendor announces a new major model, SDK, API, platform version, or deprecation;
- a standard changes version or enforcement status;
- a skill adds provider-specific implementation guidance;
- an exemplar names a benchmark whose current practice may have changed;
- a user asks for latest, current, today, newest, recommended, pricing, availability, or compliance status.

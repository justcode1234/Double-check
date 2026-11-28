# Cloud Agents post-trading discovery

**Label:** post-trading review
**Date:** 28 November 2026
**Discovery session ID:** `316eb263-46a9-544a-ac9d-36bbfcaadb60`
**QCA plugin:** Qoder Cloud Agents 1.3.0
**Result:** QCA reachable; 80 tools discovered. The initial discovery turn mutated nothing. In the user-approved follow-up, only the Forward Environment `env_00wsa5lz3jkzloiuf9x3` was created and read back. No Session or Schedule has been started, no Moomoo tool has been invoked, and no private data, credential, account ID, file content or Vault value has been accessed.

## Inventory

All bounded Forward listings returned empty results with `has_more: false`:

| Resource | Count | Consequence |
|---|---:|---|
| Vaults | 0 | `moomoo-mcp` must be created and authorized by the user. |
| Files | 0 | Redacted trade log, decision log, equity CSV and session performance JSON must be uploaded. |
| Skills | 0 | `two-vote-signal-check` must be uploaded and pinned after Task C. |
| Environments | 1 | `moomoo-post-trading-review` created at 2026-11-27T18:38:11.936059Z; ID `env_00wsa5lz3jkzloiuf9x3`. MCP access is disabled by default and requires an approved network-policy update. |
| Templates | 0 | No reusable multiagent/MCP/Skill/Vault configuration exists. |
| Sessions | 0 | No business `identity_id` is available. |
| Schedules | 0 | No Identity or approved Slack sink exists. |

## Tool-safety boundary

The Moomoo MCP exposes 107 tools. The Cloud researcher must use an explicit Market Data-only allowlist:

- Permit approved read-only `quote_*` market-data tools and `news_search` only.
- Deny `trading_*`, `account_*`, `crypto_account_*` and `sim_trade_*`.
- Deny `quote_modify_user_security`, `quote_user_security` and `quote_user_security_group`.
- Do not bind the Vault to any Agent that lacks the Moomoo MCP toolset.
- The user must approve Market Data scopes only during Moomoo OAuth; trading and account-order scopes are forbidden.

## Live Forward contracts observed

- `create_forward_template` requires `name`, `model`, `environment_id`; supports `mcp_servers`, `vault_ids`, `skills`, File-ID-keyed `files`, and `mcp_toolset`.
- `create_forward_session` requires `identity_id` and `template_id`; child Session Threads are not declared directly in that schema.
- `create_forward_schedule` requires `environment_id`, `identity_id`, `initial_events`, `name`, `template_id`; `initial_events` uses string content; `sinks` is Schedule-only.
- The live `multiagent` field is permissive (`null | boolean | object | array | number | string`) but exposes no nested coordinator/child-agent contract. A configuration must be obtained from the application/backend before a payload is submitted; no shape was guessed.
- A Slack-specific sink payload cannot be confirmed without an application-created approved sink.

## Missing prerequisites before a runnable multiagent Session

1. User-created Forward Identity and real `identity_id`.
2. Forward Environment created (`env_00wsa5lz3jkzloiuf9x3`); MCP host access still requires an approved network-policy update.
3. `moomoo-mcp` Vault with Moomoo MCP OAuth, Market Data only.
4. Uploaded redacted evidence files.
5. Uploaded and pinned `two-vote-signal-check` Skill (Task C).
6. Application/backend-confirmed multiagent coordinator/child-agent configuration and Advisor support.
7. Slack app and approved sink, if Slack delivery is requested.

## Redacted input hashes

| File | SHA-256 |
|---|---|
| `submission_trade_log.csv` | `91a3d93479c7fd2a50e62381e8ae16c849cb0b653b116258f75cd9598a511f72` |
| `submission_decision_log.csv` | `62b6148a339d1f9bd767075987bc563509941d953a78707fc224659f820d0c2b` |
| `submission_equity.csv` | `d224729177a56106b79051994229d125b078fd5d3e71cc2bd8a5c85a35db2958` |
| `session_performance.json` | `5f39a94c08c643dc44cf0b2091381b83635b7008c9555e5366bd2f42d951bb76` |

No `/home/`, Windows user path, `account_id`, token, password or credential marker was found in these four files.

## Next mutation gate

The Environment exists, but its default config has `allow_mcp_servers: false`. The live `update_forward_environment` schema permits only `type`, optional `packages` and `setup_script`; it rejects `networking`. Therefore QCA cannot safely enable MCP access. The user must apply the host policy through the Cloud Agents console/backend for `https://mcp.moomoo.com/mcp` while package managers remain disabled. No Template, Agent, Session or Schedule will be created until the Identity, Vault/OAuth, files, Skill and multiagent contract are resolved.

The local reference template is now [roles.yaml](../../../src/dual_strategy/agents/roles.yaml) with status `DEPLOYING`, the real Environment ID, separate coordinator/researcher/risk-auditor/reporter/Advisor contracts, and an explicit Market Data-only allowlist plus denied trading/account tool prefixes.

## Verified Forward multiagent contract

Official Forward Template documentation confirms:

```json
{
  "multiagent": {
    "type": "coordinator",
    "agents": [
      {"type": "agent", "template_id": "<researcher_template_id>", "name": "Researcher"},
      {"type": "agent", "template_id": "<risk_auditor_template_id>", "name": "Risk auditor"},
      {"type": "agent", "template_id": "<reporter_template_id>", "name": "Reporter"},
      {"type": "advisor", "model": "auto"}
    ]
  }
}
```

Ordinary child entries require `agent_toolset_20260401`. Forward adds that toolset automatically when creating a coordinator Template. Advisor is supported and executes no tools. The reporter Template can be reused directly by the Forward Schedule.

The planned Schedule is `0 9 * * *` in `Asia/Shanghai`, starting 28 Nov 2026 09:00 +08:00 and stopping 30 Nov 2026 23:59 +08:00, with `new_session`, one attempt, one concurrent run and a 600,000 ms timeout. Slack sink remains pending the user-created app; if skipped, the Schedule will be kept without a sink and that limitation will be stated.

## Local skill readiness (Task C)

`two-vote-signal-check` is implemented, installed in Qoder Desktop and listed as an available Skill. It calls the repository's `vote_rules.py`, `vote_live.py`, `intraday.py` and `signals.py`; it never calls broker or order functions. The parity test passes on a 21-session SPY/QQQ fixture at slot 12: SPY has 3 long / 1 short votes and signal `+1`; QQQ has 2 long / 3 short votes and signal `0`. Missing input fails closed with JSON and exit code 2.

Cloud ZIP: `two-vote-signal-check/two-vote-signal-check-cloud.zip`
Size: 446,111 bytes; 78 files; one top-level `two-vote-signal-check/` directory; uncompressed 1,202,608 bytes.
SHA-256: `bd74742fc35b3950d78d843b4800d5d3f92619b6bee562518e39f60d8efb7b6b`.
The ZIP carries repository vote code and config under `repo/moomoo-dual-strategy/`, contains no credentials/private paths, and its extracted script reproduces the expected JSON outside the repo. The independent baseline subagent was rejected by the user and was not retried; deterministic runner parity is the acceptance evidence.

Forward deployment payloads are prepared in `cloud_forward_payloads.json`: researcher, risk auditor, reporter and coordinator Templates, the coordinator Session request and the Asia/Shanghai reporter Schedule. The researcher toolset contains all 107 explicit per-tool policies; resource IDs remain placeholders until the user/Mac setup returns them.

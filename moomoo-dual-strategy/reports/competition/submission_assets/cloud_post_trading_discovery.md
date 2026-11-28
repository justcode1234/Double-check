# Cloud Agents post-trading discovery

**Label:** post-trading review
**Date:** 29 November 2026
**Discovery session ID:** `316eb263-46a9-544a-ac9d-36bbfcaadb60`
**QCA plugin:** Qoder Cloud Agents 1.3.0
**Result:** QCA reachable; 80 tools discovered. The initial discovery turn mutated nothing. In the user-approved follow-up, the Forward Environment `env_00wsa5lz3jkzloiuf9x3` and four read-only Templates were created and read back. On 28 Nov 2026 (UTC) the user completed Moomoo OAuth with Market-Data-only scopes (`quote:read quote:write`; trading and account scopes stripped from the request), the vault credential read back as Active and the console connection test returned "Connection verified: MCP handshake & auth succeeded". The user approved the business identity `justcode1234`, created as Forward Identity `idn_b6c943aea360a5dd29ac2efa` through the official Forward API; the coordinator Session `sess_00wvr5ftm78cghwkrtok` was created and ran the post-trading review, and the reporter Schedule `sched_74fcc62becf3bb792cbd2d67` is active (daily 09:00 Asia/Shanghai, stopping 30 Nov 2026 23:59 +08:00, no sink — Slack skipped by the user). No trading or account-order tool has been invoked and no private data, credential, account ID, file content or Vault value has been accessed.

## Inventory

Initial bounded Forward listings returned empty results with `has_more: false`; the later Template-creation read-back is recorded below:

| Resource | Count | Consequence |
|---|---:|---|
| Vaults | 1 | `moomoo-mcp` (`vault_00wvpleg6wz5t5yceluk`) created 2026-11-28T17:41:57Z and bound to the researcher; Moomoo OAuth (Market Data only) completed by the user 2026-11-28T17:53Z, credential Active with auto-refresh, connection test passed. |
| Files | 5 | Four redacted evidence files uploaded by the user and bound to researcher/risk-auditor/reporter: trade log `file_00wvoj6sgim0xgmmlyl2`, decision log `file_00wvoir9pr56pugiekdx`, equity CSV `file_00wvoizxsip6or164gf0`, session performance `file_00wvoii2hoj5tup8ebnb`; the runnable ZIP is also stored as `file_00wvojdensz5swmui1ah`. |
| Skills | 1 | `two-vote-signal-check` (`skill_00wvoo38qa4n5u027o3z`) uploaded by the user; version `1795887095014422` pinned on the researcher and read back. |
| Environments | 1 | `moomoo-post-trading-review` created at 2026-11-27T18:38:11.936059Z; ID `env_00wsa5lz3jkzloiuf9x3`. MCP access is disabled by default and requires an approved network-policy update. |
| Templates | 4 | Researcher `tmpl_3633d2553085ffea2fc0b523`, Risk Auditor `tmpl_3b2212e5d265af68a23ee422`, Reporter `tmpl_e7993e4b74ad6b0c2843c5d9`, Coordinator `tmpl_0bc04135c77b7fb26329aee7`; all active, none run. |
| Sessions | 1 | Coordinator Session `sess_00wvr5ftm78cghwkrtok` under Identity `idn_b6c943aea360a5dd29ac2efa` (external ID `justcode1234`, user-approved). |
| Schedules | 1 | Reporter Schedule `sched_74fcc62becf3bb792cbd2d67`, active, no sink (Slack skipped by the user). |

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
- The live `multiagent` field accepts the documented coordinator/child-agent/Advisor object. The coordinator Template was created and read back with all three child Template IDs and the Advisor.
- A Slack-specific sink payload cannot be confirmed without an application-created approved sink.

## Prerequisites status

1. Forward Identity: resolved — `idn_b6c943aea360a5dd29ac2efa` (external ID `justcode1234`), created through the official Forward identities API with the user's explicit approval and read back.
2. Moomoo OAuth inside the `moomoo-mcp` Vault: resolved — Market Data scopes only (`quote:read quote:write`); the user approved it and the connection test passed.
3. Cloud network policy for `https://mcp.moomoo.com/mcp`: disclosed limitation — the live environment config reads `networking.type: unrestricted` with `allow_mcp_servers: false`, and the create/update tool schemas expose no host allowlist, so QCA cannot tighten or confirm this setting. Least privilege is enforced at tool level instead: Read/Grep only (no Bash/WebFetch), one declared MCP server, `always_deny` default with nine Market Data `always_allow` configs. If MCP calls are blocked at runtime, the review proceeds from the bound evidence files and says so.
4. Slack app and sink: skipped by the user; the Schedule runs without a sink and this limitation is stated.

Evidence files and the pinned Skill are uploaded and bound (see Inventory).

## Redacted input hashes

| File | SHA-256 |
|---|---|
| `submission_trade_log.csv` | `91a3d93479c7fd2a50e62381e8ae16c849cb0b653b116258f75cd9598a511f72` |
| `submission_decision_log.csv` | `62b6148a339d1f9bd767075987bc563509941d953a78707fc224659f820d0c2b` |
| `submission_equity.csv` | `d224729177a56106b79051994229d125b078fd5d3e71cc2bd8a5c85a35db2958` |
| `session_performance.json` | `5f39a94c08c643dc44cf0b2091381b83635b7008c9555e5366bd2f42d951bb76` |

No `/home/`, Windows user path, `account_id`, token, password or credential marker was found in these four files.

## Mutation gate (closed)

The Environment's default config has `allow_mcp_servers: false` and the live `update_forward_environment` schema permits only `type`, optional `packages` and `setup_script`; it rejects `networking`. That limitation is disclosed above and enforced around with tool-level least privilege. With the user-approved Identity, completed Market-Data-only OAuth and bound Files/Skill/Vault, the coordinator Session `sess_00wvr5ftm78cghwkrtok` was created and the reporter Schedule `sched_74fcc62becf3bb792cbd2d67` is active. No trading or account-order tool is permitted anywhere in the roster.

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

The Schedule is `0 9 * * *` in `Asia/Shanghai`, starting 28 Nov 2026 09:00 +08:00 and stopping 30 Nov 2026 23:59 +08:00, with `new_session`, one attempt, one concurrent run and a 600,000 ms timeout. Slack was skipped by the user; the Schedule is kept without a sink and that limitation is stated.

## Local skill readiness (Task C)

`two-vote-signal-check` is implemented, installed in Qoder Desktop and listed as an available Skill. It calls the repository's `vote_rules.py`, `vote_live.py`, `intraday.py` and `signals.py`; it never calls broker or order functions. The parity test passes on a 21-session SPY/QQQ fixture at slot 12: SPY has 3 long / 1 short votes and signal `+1`; QQQ has 2 long / 3 short votes and signal `0`. Missing input fails closed with JSON and exit code 2.

Cloud ZIP: `two-vote-signal-check/two-vote-signal-check-cloud.zip`
Size: 446,111 bytes; 78 files; one top-level `two-vote-signal-check/` directory; uncompressed 1,202,608 bytes.
SHA-256: `bd74742fc35b3950d78d843b4800d5d3f92619b6bee562518e39f60d8efb7b6b`.
The ZIP carries repository vote code and config under `repo/moomoo-dual-strategy/`, contains no credentials/private paths, and its extracted script reproduces the expected JSON outside the repo. The independent baseline subagent was rejected by the user and was not retried; deterministic runner parity is the acceptance evidence.

Forward deployment payloads are prepared in `cloud_forward_payloads.json`: researcher, risk auditor, reporter and coordinator Templates, the coordinator Session request and the Asia/Shanghai reporter Schedule. The four Templates, the Identity, the coordinator Session and the Schedule have been created and their real IDs recorded. The researcher MCP toolset defaults to `always_deny` and explicitly allows only the nine approved Market Data tools; the full 107-tool allow/deny audit remains in `moomoo_market_data_policy.json`. File, Skill and Vault IDs are real and bound (read back via `get_forward_template`); the Vault OAuth is complete (Market Data only) and the connection test passed. The Session run output is exported to `cloud_post_trading_review.md` with session and thread IDs.

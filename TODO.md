# TODO — DeepSeek V4 Flash on the AMD Ryzen AI Halo

## Goal

Run DeepSeek V4 Flash locally on this machine with the `ds4` engine, expose an
OpenAI-compatible endpoint on `127.0.0.1:8000`, and let the `pi` coding agent use
it as provider `ds4`.

Source: the AMD playbook `https://developer.amd.com/playbooks/deepseek-v4-flash-ds4/`
(last validated by AMD: August 2026).

## Approach

This is one task session, not a project. The deliverable is machine state, not a
code base. So: a session plan, scripts that hold the load-bearing commands, a
runbook, and git — no project scaffolding.

The playbook drives `ai-toolbox-cockpit`, a terminal menu. An agent cannot drive
that menu reliably. Instead the scripts run the exact same commands that
`ai-toolbox-cockpit` builds internally. Those command lines were read from its
source at
`~/.local/share/pipx/venvs/ai-toolbox-cockpit/lib/python3.13/site-packages/ai_toolbox_cockpit/`
(`backends/ds4/server_runner.py`, `runtime/interactive.py`, `runtime/toolboxes.py`,
`assets/toolboxes.json`, `assets/models.json`).

## Machine baseline (measured 2026-11-18)

| Item | Value |
|---|---|
| CPU / GPU | AMD Ryzen AI MAX+ 395, Strix Halo, `gfx1151` |
| RAM | 125.12 GiB |
| OS | AMD Ryzen AI Developer Platform 1 (rex) |
| ROCm | 10.0.0 |
| podman / distrobox / pipx | 5.4.2 rootless / present / present |
| `ai-toolbox-cockpit` | already installed |
| GPU in rootless podman | verified: `gfx1151`, GTT 102,908 MB visible |
| GPU shared memory before | 100.50 GiB (26,344,625 pages) |
| Free disk | 1.7 TB |
| `sudo` | needs a password (human must run the memory step) |

## Stages

### Stage 0 — repo baseline — `[completed]`
- [x] `git init`, `.gitignore`
- [x] `scripts/pull-model.sh`, `create-toolbox.sh`, `start-ds4.sh`, `stop-ds4.sh`, `verify-ds4.sh`, `install-pi-provider.sh`
- [x] `pi/models.ds4.json` provider fragment
- [x] `runbook.md`
- [x] Validate: bash syntax check on every script, JSON parse on the fragment
- [x] Commit `0959f00`. `verify-ds4.sh` dry-run against a dead port fails cleanly;
      `install-pi-provider.sh` tested against a copy of the live config and kept
      `aiand` and `lemonade`.

### Stage 1 — model download — `[completed]`
- [x] `hf download antirez/deepseek-v4-gguf` IQ2_XXS imatrix into `~/ds4`
- [x] Exit check: file is exactly 86,720,111,488 bytes (80.76 GiB), GGUF magic bytes present
- Took 3 h 21 min at 57.5 Mbit/s average.

### Stage 2 — image and toolbox — `[completed]`
- [x] `podman pull docker.io/kyuz0/strix-halo-ds4-toolbox:rocm-10.0` — 6.23 GB on disk
- [x] `distrobox create ds4-rocm-10.0` with the `amd-rocm` profile flags
- [x] Exit check: `ds4-server --help` runs inside the toolbox
- [x] Extra check: `rocminfo` inside the ds4 image lists `gfx1151` with the exact
      flags `start-ds4.sh` uses
- [x] Verified every flag `start-ds4.sh` passes exists in `ds4-server --help`:
      `-m/--model`, `-c/--ctx`, `--host`, `--port`, `--kv-disk-dir`,
      `--kv-disk-space-mb`. `ds4-server` also serves Anthropic and Responses
      APIs, which matches the playbook.

### Stage 3 — GPU shared memory, then reboot — `[blocked: needs human sudo]`
- [ ] Human runs `sudo amd-ttm --set 110`
- [ ] Human answers yes to the reboot prompt
- [ ] Exit check after reboot: `amd-ttm` reports 110.00 GiB
- Why 110: playbook minimum for IQ2_XXS at 126k context. 110 GiB leaves 15.12 GiB
  for the OS. `amd-ttm` warns above 90% of RAM, which is 112.61 GiB, so 110 passes
  without a warning.

### Stage 4 — start server, wire pi — `[not_started, needs new session after reboot]`
- [ ] Confirm Lemonade has no model loaded (`amd-smi metric --mem-usage`)
- [ ] `scripts/start-ds4.sh` (ctx 126000, port 8000, loopback only)
- [ ] `scripts/install-pi-provider.sh`
- [ ] Exit check: `podman logs ds4-server` shows the model loaded and the server listening

### Stage 5 — verification — `[not_started]`
- [ ] `scripts/verify-ds4.sh`: `/v1/models` lists `deepseek-v4-flash`, chat completion returns text
- [ ] `pi` runs one turn with `ds4/deepseek-v4-flash` and a tool call succeeds
- [ ] Record first-token latency and tokens per second

## Decisions

- **Scripts instead of the cockpit menu.** Same commands, reproducible, reviewable.
- **The playbook's model**: plain IQ2_XXS imatrix. `ai-toolbox-cockpit` flags the
  *vision experimental* file as recommended; that is a different checkpoint.
- **pi `contextWindow` is 126000, not the playbook's 131072.** The server runs
  `--ctx 126000`. If pi believes it has more room than the server, it overflows.
- **Lemonade is stopped while ds4 runs.** Both engines share one 125 GiB pool.
- **Web UI skipped.** `pi` plus the existing local tools are enough.
- **Port 8000 bound to loopback only** (`-p 127.0.0.1:8000:8000`), so the server
  is not exposed on the network.

## Out of scope

- Multi-node clustering (needs two Halo devices).
- Q4 / Hybrid Q2/Q4 / MXFP4 quantizations (153 GiB+ or less context room).
- MTP speculative decoding and DSpark support weights.
- KV cache disk offload (script supports it via `KV_CACHE=1`, off by default).
- HuggingFace chat-ui web front end.
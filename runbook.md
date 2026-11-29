# Runbook: DeepSeek V4 Flash on this machine

Plain steps. Run them from this folder.

This follows the AMD playbook
`https://developer.amd.com/playbooks/deepseek-v4-flash-ds4/`, but with scripts
instead of the `ai-toolbox-cockpit` menu.

## What you get

A local model server at `http://127.0.0.1:8000/v1`. It speaks the OpenAI API.
The `pi` coding agent can use it as provider `ds4`.

The model is DeepSeek V4 Flash, IQ2_XXS imatrix, 80.76 GiB, in `~/ds4`.

## One-time setup

### 1. Download the model

```
scripts/pull-model.sh v4-flash
```

Takes hours on a normal home link. Safe to re-run: it resumes.

There are three model profiles. List them with:

```
scripts/pull-model.sh --list
```

| Profile | Size | What it is |
|---|---|---|
| `v4-flash` | 80.76 GiB | DeepSeek V4 Flash 0731, runs resident |
| `glm53-q2` | 89.88 GiB | GLM 5.3 Flash Q2, runs resident, embedded MTP |
| `ds41f-q2` | 340.60 GiB | DeepSeek V4.1 Flash 1017, needs SSD streaming |

### Check whether a download is done

```
scripts/download-status.sh
```

One line, for example:

```
glm53-q2     RUNNING    17.75 / 89.88 GiB =  19.7%   avg  42.6 Mbit/s   eta  4.0 h
```

It ends with `DONE` when the file is complete and the byte count matches, or
`STOPPED` when nothing is running and the file is unfinished.

Two other ways to tell:

- The final file only appears when the download is complete:
  `ls -l ~/ds4/*.gguf`
- The last line of the log says `OK: ... is <bytes> bytes`:
  `tail -3 /tmp/<name>-download.log`

The percentage sits still for minutes and then jumps. That is normal: `hf`
stages chunks in its Xet cache and writes them in batches. Trust the average
rate, not the percentage.

### 2. Pull the image and make the toolbox

```
scripts/create-toolbox.sh
```

Pulls about 1.3 GiB. The toolbox is only for interactive use, for example
`distrobox enter ds4-rocm-10.0 -- ds4 --help`.

### 3. Raise the GPU shared memory, then reboot

The GPU shares system RAM with the CPU. The model needs a bigger share.

```
sudo amd-ttm --set 110
```

The tool writes `/etc/modprobe.d/ttm.conf`, rebuilds the initramfs, then asks
if it should reboot. Say yes.

After the reboot, check it worked:

```
amd-ttm
```

It must print `110.00 GB`. If it prints `100.50 GB`, the change did not apply.

Why 110: the playbook's minimum for this model at 126k context. It leaves
15.12 GiB for the operating system.

### 4. Add the provider to pi

```
scripts/install-pi-provider.sh
```

It backs up `~/.pi/agent/models.json` first, then adds the `ds4` provider.
Other providers are left alone.

## Daily use

### Start the server

```
scripts/start-ds4.sh v4-flash
```

It runs detached. Loading the model takes a few minutes. Watch it:

```
podman logs -f ds4-server
```

Only one model can run at a time. Stop the old one first:

```
scripts/stop-ds4.sh
scripts/start-ds4.sh glm53-q2
```

To see the exact command without running it:

```
DRY_RUN=1 scripts/start-ds4.sh glm53-q2
```

### Check it works

```
scripts/verify-ds4.sh
```

### Stop the server

```
scripts/stop-ds4.sh
```

### Use it from pi

Start `pi`, run `/model`, pick `ds4/deepseek-v4-flash`.

Or from the command line:

```
pi -p --provider ds4 --model deepseek-v4-flash "your prompt"
```

Thinking is on by default. The model reasons for a while before it writes an
answer, which makes a short turn feel slow. For quick work add
`--thinking off` to `pi`, or press the thinking key in the pi interface.

## Measured on this machine (2026-11-19)

| Measurement | Value |
|---|---|
| Model load | 80.76 GiB of tensors prepared in 13.97 s |
| Planned memory | 83.69 GiB = resident 80.76 + KV 1.97 + buffers 0.96 |
| GPU memory used after load | 90,235 MB of a 112,640 MB pool |
| First token | 0.82 s |
| First visible answer token | 32.11 s with thinking on |
| Decode speed | 87.0 chars/s |
| Short pi turn with `--thinking off` | a few seconds |

`/v1/models` lists two ids, `deepseek-v4-flash` and `deepseek-v4-pro`. This
setup serves the Flash weights; the client config uses `deepseek-v4-flash`.

## Settings you can change

`scripts/start-ds4.sh` reads these environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `CTX` | from the profile | context window in tokens |
| `PORT` | 8000 | port on loopback |
| `SSD_STREAMING` | from the profile | 1 forces SSD streaming |
| `SSD_EXPERTS` | empty (automatic) | expert cache budget, e.g. `32GB` |
| `MTP` | from the profile | 1 turns on speculative decoding |
| `KV_CACHE` | 0 | set to 1 to keep the KV cache on disk |
| `MODELS_DIR` | `~/ds4` | where the GGUFs live |

Example: `CTX=65536 scripts/start-ds4.sh v4-flash`

If you change `CTX`, also change `contextWindow` in
`pi/models.ds4.json` to the same number, then re-run
`scripts/install-pi-provider.sh`.

## When something goes wrong

**Out of memory while loading.** Lower `CTX`. Or raise the shared memory pool
with `sudo amd-ttm --set 105` and reboot. Or stop other programs that use the GPU.

**The server does not start by itself after a reboot.** Run
`scripts/start-ds4.sh` again each time. There is no systemd unit; add one if
you want the server always on.

**Port 8000 is taken.** Use another port: `PORT=8010 scripts/start-ds4.sh`.
Then change `baseUrl` in `pi/models.ds4.json` to match.

**`podman logs` says the GPU is missing.** Check that `rocminfo` on the host
lists `gfx1151`. If it does not, the container cannot see the GPU either.

**Lemonade is using the memory.** The Lemonade server (`lemond.service`) shares
the same memory pool. Unload its model before starting ds4, or stop it with
`sudo systemctl stop lemond`.

**A second server is already running.** `ai-toolbox-cockpit` Server Mode starts
its own container named `ds4-cockpit-server` on the same port. Use one or the
other, not both.

## Files in this folder

| Path | Purpose |
|---|---|
| `TODO.md` | plan, stages, current status |
| `runbook.md` | this file |
| `scripts/pull-model.sh` | resumable model download |
| `scripts/download-status.sh` | is a download running, done, or stopped |
| `scripts/create-toolbox.sh` | pull image, create distrobox toolbox |
| `scripts/start-ds4.sh` | start the server detached |
| `scripts/stop-ds4.sh` | stop the server |
| `scripts/verify-ds4.sh` | prove the endpoint answers |
| `scripts/install-pi-provider.sh` | merge the provider into pi config |
| `pi/models.ds4.json` | the pi provider block |

## Where the commands came from

`scripts/start-ds4.sh` holds the same `podman run` line that
`ai-toolbox-cockpit` builds in Server Mode. The command lines and flags were
read from its source, not guessed:

- `backends/ds4/server_runner.py` — `build_server_cmd`, the container and `ds4-server` flags
- `runtime/toolboxes.py` — `upgrade_groups_for_podman`, `--group-add keep-groups`
- `assets/toolboxes.json` — the image name and the `amd-rocm` runtime profile
- `assets/models.json` — the model repo and file name
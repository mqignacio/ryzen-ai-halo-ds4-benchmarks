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

There are six model profiles. List them with:

```
scripts/pull-model.sh --list
```

| Profile | Size | What it is |
|---|---|---|
| `v4-flash` | 80.76 GiB | DeepSeek V4 Flash 0731, runs resident |
| `glm53-q2` | 89.88 GiB | GLM 5.3 Flash Q2, runs resident, embedded MTP |
| `ds41f-q2` | 340.60 GiB | DeepSeek V4.1 Flash 1017, needs SSD streaming |
| `qwen38-q2` | 137.10 GiB | Qwen3.8 Flash Next Q2, only 41.73 GiB resident, has vision |
| `qwen4-q4k` | 61.70 GiB | Qwen4-35B-A3B, 22.70 GiB resident, built-in vision, needs a self-built engine |
| `v4flash-vision` | 80.76 GiB | DeepSeek V4 Flash Vision Exp, has vision |

`qwen4-q4k` (61.70 GiB, Qwen4-35B-A3B) needs its own engine image. No published
toolbox image loads it: they build from a fork branch frozen on 2026-10-31, before
upstream added Qwen4 on 2026-12-05, so every one of them stops with
`ds4: unsupported qwen4exp embedding_length 2048`. Build the engine from upstream
once:

```
scripts/build-ds4-main.sh          # about 11 minutes, needs network
```

It tags `ds4-qwen4:selfbuild` plus a dated tag, and writes a provenance record to
`logs/`. After that, `scripts/start-ds4.sh qwen4-q4k` finds the image on its own.
Any other profile still uses the shipped `rocm-10.0` image. The evidence chain is
in `tasks/20261218-qwen4.md`, Stage 1.

The vision encoder is inside the Qwen4 GGUF, so this profile passes no `--vision`
file and `VISION=1` is refused. Images still work: the server loads the built-in
encoder and advertises `input_modalities: [text, image]`.

Add `--vision` to a pull, or `VISION=1` to a start, to use a profile's image
encoder. `qwen38-q2`, `v4flash-vision` and `glm53-q2` ship with one.

`ds41f-q2` also has an encoder on disk, and the kyuz0 1017 encoder is the one
that works on ROCm; the antirez encoder of the same size is rejected.

`qwen4-q4k` carries its image encoder inside the main GGUF, so it needs no
`--vision` file and `VISION=1` still enables images.

### The V4.1 set

```
scripts/pull-v41-set.sh
```

It fetches the two 0.90 GiB encoders first, then the 340.60 GiB language model,
and checks every finished file against its exact byte count.

#### Verified files, 2026-12-04

Each SHA-256 below equals the Hub's own LFS object id for that file, so the copy
on disk is the file the Hub publishes, not merely a file of the right size.

| File | Bytes | SHA-256 |
|---|---|---|
| `DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf` | 365,713,686,528 | `5296e85ff64b42ecb62c8d0c0c54e1caa07e3df8e93112f2365ebbaed62ce93a` |
| `DeepSeek-V4.1-Flash-Vision.gguf` (antirez encoder) | 970,555,552 | `cc283f032b3e8b8d78aeb5fccaa14e97b859b0c53aae3cd6bffa690ddf0e9e15` |
| `DeepSeek-V4.1-Flash-1017-vision-BF16.gguf` (kyuz0 encoder) | 970,555,552 | `861f1097e8686111fa23dc4a6bf139fd0c4cc114db2f1b4090a267f7683c0dbf` |

All three carry the `GGUF` magic bytes.

The two encoders are the same size and different files, so they are not
interchangeable. The kyuz0 repo also publishes a `DeepSeek-V4.1-Flash-Vision.gguf`
and that one is byte-identical to the antirez encoder (`cc283f03…`); the
`-1017-vision-BF16` file is the one that differs.

#### A 340 GiB download needs the resumable path

`hf download` failed twice on this file and `scripts/fetch-resumable.sh` fixed
both failures:

- The Xet path stopped at about 80% with `CAS Client Error: Request middleware
error` and deleted the partial file.
- The plain `hf` path refuses the file: "The file is too large to be downloaded
using the regular download method."

`scripts/fetch-resumable.sh` fetches the file in eight byte ranges, caps every
append so a repeated range cannot land twice, checks eight spread windows of each
finished part against the CDN, then verifies the byte count and the SHA-256.
`scripts/probe-ranges.py` locates damage in a local copy in about two minutes,
which is what turned a wrong hash into "parts 0, 2, 5 and 6" instead of another
ten hours of transfer.

### Check whether a download is done

```
scripts/download-status.sh --benchmark
```

It prints one row per file and ends with `ALL COMPLETE` or `INCOMPLETE` plus the
size still to fetch:

```
  DONE     89.88 GiB                                glm53-q2           GLM-5.3-Flash-Q2.gguf
  DONE      1.05 GiB                                glm53-q2 (vision)  GLM-5.3-Flash-Vision-Encoder.gguf
  QUEUED   137.10 GiB                               qwen38-q2          Qwen3.8-Flash-Next-Q2.gguf
  RUNNING    0.1/0.57 GiB 17.0% @48.4Mb/s eta  0.0h qwen38-q2 (vision) mmproj-Qwen3.8-Flash-Next-Q8_0.gguf
```

States are `DONE`, `RUNNING`, `QUEUED`, `STOPPED`, and `BAD` (file present but
the size is wrong). Only `DONE` is verified by exact byte count.

Two numbers come from different places on purpose. The percentage comes from the
`.incomplete` file and lags, because `hf` stages chunks and writes in batches.
The speed comes from the network counter, because that is the rate bytes are
actually arriving. Do not judge progress from the percentage alone.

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

Every model entry uses the largest context that the benchmark ladder proved on
this machine, and `scripts/models.sh` starts the same profile at the same value.
The two must agree. If pi believes it has more room than the server, it
overflows.

| Profile | pi model id | Context | Memory at that size |
|---|---|---|---|
| `v4flash-vision` | `deepseek-v4-flash` | 393,216 | 89.16 GiB planned |
| `glm53-q2` | `glm-5.3-flash`, `-chat`, `-reasoner` | 196,608 | 95.23 GiB planned |
| `qwen38-q2` | `qwen3.8-flash-next`, `-chat`, `-reasoner` | 262,144 | 51.74 GiB planned |
| `ds41f-q2` | `deepseek-v4.1-flash` | 262,144 | 92.62 GiB planned |
| `qwen4-q4k` | `qwen4-35b-a3b`, `-chat`, `-reasoner` | 1,048,576 | 72.76 GiB planned |

The top of each window is usable but slow to fill. A prompt that fills it takes
about 47 minutes to prefill on V4 Flash, 31 minutes on GLM, 15 minutes on Qwen3.8
and 18 minutes on V4.1. The server prints a warning at 393,216 because it moves
the KV cache to managed memory at that size.

## Daily use

### Start the server

The server is not always on. Start the model you want before you use it in pi.

```
scripts/start-ds4.sh v4flash-vision
```

It runs detached and returns at once. The port opens before the model is loaded,
so a listening port does not mean ready. Wait for `/v1/models` to answer:

```
until curl -sS --max-time 3 http://127.0.0.1:8000/v1/models >/dev/null 2>&1; do sleep 1; done
echo ready
```

Measured load time on this machine, from `start-ds4.sh` to `/v1/models`
answering:

| Profile | Context it starts at | Load time |
|---|---|---|
| `ds41f-q2` | 262,144 | 3 s |
| `qwen38-q2` | 262,144 | 8 s |
| `v4flash-vision` | 393,216 | 15 s |
| `glm53-q2` | 196,608 | 17 s |

Load is fast because most weights are mapped, not copied. The slow part is the
first long prompt, which prefills at the rates in the next section.

Watch the load, or a failure, with:

```
podman logs -f ds4-server
```

Only one model can run at a time. Stop the old one first:

```
scripts/stop-ds4.sh
scripts/start-ds4.sh glm53-q2
```

Each profile serves specific model ids in pi. Pick the profile for the id you
want:

| Profile | pi model ids |
|---|---|
| `v4flash-vision` | `deepseek-v4-flash` |
| `glm53-q2` | `glm-5.3-flash`, `glm-5.3-flash-chat`, `glm-5.3-flash-reasoner` |
| `qwen38-q2` | `qwen3.8-flash-next`, `qwen3.8-flash-next-chat`, `qwen3.8-flash-next-reasoner` |
| `ds41f-q2` | `deepseek-v4.1-flash` |

A pi model id is only reachable while its own profile is the one running. If pi
says the model is not available, check which profile is up:

```
curl -sS http://127.0.0.1:8000/v1/models | python3 -c "import json,sys; print([m['id'] for m in json.load(sys.stdin)['data']])"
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

## Measured on this machine

Decode speed is completion tokens divided by the window from the first token of
any kind, so thinking time counts. Same prompt for both, same 629-character
answer.

| Model | Memory planned | First token | First answer | Decode |
|---|---|---|---|---|
| DeepSeek V4 Flash, ctx 126000 | 83.69 GiB | 0.78 s | 16.57 s | 14.7 tok/s |
| GLM 5.3 Flash, ctx 32768, `--mtp` | 93.21 GiB | 1.09 s | 2.46 s | 15.1 tok/s |
| Qwen3.8 Flash Next, ctx 32768, `--mtp` | 44.02 GiB | 0.61 s | 12.5-24.6 s | 34.6 tok/s |

Both fit the 110 GiB pool. Decode speed is about the same. GLM reaches an answer
much sooner because it thinks for about 2.5 s where V4 Flash thinks for about
16.5 s.

`--mtp` on GLM is worth keeping: 15.07 tok/s with it against 13.77 without, three
runs each, about 9% faster.

Model ids the server offers:

| Profile | Ids |
|---|---|
| `v4-flash` | `deepseek-v4-flash`, `deepseek-v4-pro` |
| `glm53-q2` | `glm-5.3-flash`, `glm-5.3-flash-chat`, `glm-5.3-flash-reasoner` |
| `qwen38-q2` | `qwen3.8-flash-next`, `qwen3.8-flash-next-chat`, `qwen3.8-flash-next-reasoner` |

`glm-5.3-flash-chat` answers without thinking. The other two think.

Earlier measurements from the first setup, kept for reference:

| Measurement | Value |
|---|---|
| V4 Flash model load | 80.76 GiB of tensors prepared in 13.97 s |
| GLM model load | 89.87 GiB of tensors prepared in 15.5 s |

To measure the model that is loaded now:

```
scripts/bench-ds4.sh
```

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
| `scripts/models.sh` | model profiles: repo, size, ctx, flags |
| `scripts/create-toolbox.sh` | pull image, create distrobox toolbox |
| `scripts/start-ds4.sh` | start the server detached |
| `scripts/stop-ds4.sh` | stop the server |
| `scripts/verify-ds4.sh` | prove the endpoint answers |
| `scripts/bench-ds4.sh` | decode speed of the loaded model |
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
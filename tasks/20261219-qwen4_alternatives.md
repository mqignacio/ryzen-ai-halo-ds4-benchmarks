# Qwen4-35B-A3B without ds4: the alternatives

Research note, 2026-12-19. Companion to `tasks/20261218-qwen4.md`, which
recorded why the `ds4` engine cannot load Qwen4 on this machine.

## The question

Can this machine run Qwen4-35B-A3B in some engine other than `ds4`, and what
would each route cost?

## Bottom line

Three routes exist. Two of them can be running this week; the third keeps the
same engine as the published four-model table.

| Route | Engine | Status here | Cost to try |
|---|---|---|---|
| **A** | llama.cpp, b13006 or later, HIP on gfx1151 | Package on this box is too old. A source build is needed | One build, plus 33.2 GiB of weights if our existing file will not load |
| **B** | Gufo 0.43.0, MIT, built for gfx1151 | Not installed. Host needs three small changes | One container pull, 37 GB of weights |
| **C** | ds4 built from `antirez/ds4` main | Not built. Same engine as the four published rows, newer source | One build, no download (we have the file) |

Qwen4-Max is not on any of them: 2.4T parameters, no open weights, API only.

## How this was checked

Local probes on this machine (all read-only, nothing installed):

- The packaged `llama.cpp-tools` 0.6.0 from the `rex` repo was extracted to
  `/tmp` and run against our Qwen4 file. It failed at the vocabulary stage with
  `unknown pre-tokenizer type: 'qwen4'`. Details under Route A.
- Both GGUF families were read from their headers: ours (antirez) and the
  `ggml-org` conversion.
- Installed versions, GPU memory settings, kernel and ROCm were read from the
  system, not assumed.

Web sources are listed at the end. Numbers from the Framework community post and
from the Gufo documentation are **their** measurements, not mine, and are
labelled as such.

## Verified local facts

| Fact | How |
|---|---|
| Kernel `7.2.7+rex-amd64`, ROCm packages `10.0.0-4` | `uname -r`, `dpkg -l` |
| GPU shared pool 110.00 GiB, total RAM 125.12 GB | `amd-ttm`, `pages_limit` = 28,835,840 pages |
| `memlock` is 8192 KB | `ulimit -l` |
| Installed llama.cpp is `0.2.0` (build 10566) and its `libllama` has **no** `qwen4` support | package listing, byte scan of `libllama.so.0.2.0` |
| The `rex` repo offers `llama.cpp-tools` `0.6.0` = **build 11429**, whose `libllama` **does** contain `qwen4` strings (64 hits) | `apt-get download`, byte scan |
| Its `libggml-hip.so` is compiled **with `gfx1151`** (278 hits) | byte scan of the extracted package |
| Lemonade 11.8.1 is installed, and its backend is that same too-old llama.cpp | package listing, `lemond --version` |
| No `ollama` package in the `rex` repo | `apt-cache search` |

### The two Qwen4 GGUF families share one architecture string

| | ours (antirez) | `ggml-org` Q4_K_M |
|---|---|---|
| `general.architecture` | `qwen4exp` | `qwen4exp` |
| `tokenizer.ggml.pre` | `qwen4` | `qwen4` |
| tokenizer size | 248,320 | 248,320 |
| `block_count` | 41 | 40 |
| `nextn_predict_layers` | 1 (MTP inside the file) | absent (MTP is a separate file) |
| total bytes | 66,253,568,128 (61.70 GiB) | 32,897,838,496 (30.64 GiB) |
| images | encoder appended inside the same file | separate `mmproj` file |

So our downloaded file is the same architecture as the one llama.cpp is tested
against, with the MTP block and the image encoder folded in rather than split
out. Whether llama.cpp accepts that single-file layout is **not** knowable from
the header; only a load attempt answers it.

## Route A — llama.cpp, HIP, gfx1151

**Why it is plausible.** Upstream `llama.cpp` merged Qwen4 support in PR #33626
("model: qwen4") on 2026-12-03. It runs on ROCm: a documented HIP defect for
exactly these `qwen4exp` models on gfx1151 (a 3.5–4x decode cliff past ~1K
context, caused by `TOP_K`/`ARGSORT` falling back to the CPU) was fixed on master
by PR #27466 on 2026-08-31, and llama.cpp issue #27856 was closed with that fix
confirmed on a Ryzen AI Max+ 395.

**What is verified here.** The `rex` package's HIP backend is compiled for
`gfx1151`, so a HIP build is a supported path on this OS image, not a hope.

**What blocks the packaged route.** The newest package is build 11429. Per the
Framework write-up, the first build with everything Qwen4 needs is **b13006**
(PR #33626 plus the MTP fixes #33702 and #33778). Measured here, not assumed:

```
$ llama-cli -m ~/ds4/Qwen4-35B-A3B-Q4_K-Routed-BF16.gguf -ngl 0 -c 256 -n 8 -p "Say hi"
error loading model: error loading model vocabulary: unknown pre-tokenizer type: 'qwen4'
```

The architecture name was accepted; the vocabulary was not. So the package sits
somewhere between "knows the `qwen4exp` shape" and "knows the `qwen4` tokenizer".
A load from a current source build is required.

**Weights.** `ggml-org/Qwen4-35B-A3B-GGUF` publishes three-shard GGUFs:

| File set | Bytes | Size | Note |
|---|---|---|---|
| `Q2_K` | 27,864,673,920 | 25.95 GiB | smallest |
| `Q4_K` and `Q4_K_M` | 32,897,838,496 each | 30.64 GiB | not two files: every shard carries the same LFS object id, so `Q4_K` and `Q4_K_M` are the same bytes under two names |
| `Q8_0` | 51,624,966,240 | 48.08 GiB | |
| `mmproj-Qwen4-35B-A3B-Q8_0.gguf` | 614,194,208 | 0.57 GiB | images |
| `mtp-Qwen4-35B-A3B-Q8_0.gguf` | 2,006,806,176 | 1.87 GiB | speculative decoding |

One difference matters for memory. Our antirez file carries the 20B-parameter
n-gram table in **BF16** (38.15 GiB, per `antirez/ds4`), which is why the file is
61.70 GiB. The `ggml-org` conversion stores that table at a lower precision and
reads it on demand, which is how the same model fits in 30.64 GiB. A Qwen4
number from the `ggml-org` file is therefore not the same weights as a number
from ours, even though the architecture is identical.

**What one independent measurement reports** (a Framework Desktop, Ryzen AI Max+
395, gfx1151, 128 GB, 100 GiB GTT, **Vulkan backend**, b13006, Q4_K_M + Q8_0 MTP
head): 39 GiB at idle and about 48 GiB under load with 131k context; prefill
1,151 tok/s at ~7.2k tokens; decode 50 tok/s on prose, 72 on code, 73 on file
edits with MTP, and about 4–12% less without the draft. Their prefill at 28.8k
tokens is 1,034 tok/s. They also report that the 20B-parameter n-gram table in
the `ggml-org` file is `IQ4_NL` and read from disk on demand.

**Unknowns.**
1. Whether a current llama.cpp loads *our* 61.7 GiB single-file layout (MTP and
   vision folded in). If it does, no download is needed.
2. HIP versus Vulkan speed on this box. The cited numbers are Vulkan.
3. Whether images work from our file; the standard route is the separate
   `mmproj`.

## Route B — Gufo

**What it is.** `github.com/gufo-org/gufo`, MIT, 1,651 stars, pushed
2026-12-19, described as "the open-source AI engine for AMD Strix Halo", with
OpenAI-compatible APIs on `localhost:8080/v1`, a native Qwen4 35B-A3B
implementation (`qwen4exp` kernels, MTP, a DFlash2 drafter), a Debian package and
a self-contained container image.

**Requirements it states**, against what this box has:

| Gufo wants | This box | Gap |
|---|---|---|
| Linux 6.18.4+ and linux-firmware 20260110+ | kernel `7.2.7+rex-amd64` | none visible |
| ROCm 10.1 for the Debian package | ROCm 10.0 | use the container instead |
| `memlock` unlimited | 8192 KB | one limits config |
| GTT sized to almost all RAM via kernel params | 110.00 GiB via `amd-ttm` | it asks for ~121.5 GB; 110 GiB works but is 11 GiB tighter |
| `/dev/accel/accel0` for NPU features | not checked | irrelevant for LLM serving |

**Weights.** Gufo installs `unsloth/Qwen4-35B-A3B-GGUF` `UD-Q4_K_XL` (about 37 GB
on disk), a BF16 `mmproj`, and its own DFlash2 drafter.

**Reported speed.** Gufo's own table says 125 tok/s single-user with MTP and 135
with DFlash2, prefill about 3,300 tok/s. The independent Framework measurement on
Gufo 0.40 says 70 tok/s prose, 104 code, 306 file edits, 1,952 tok/s prefill at
7.2k. Treat 125 as vendor.

**Traps it documents.** Images need a **BF16** `mmproj` (the Q8_0 one returns
HTTP 400 on every image request while still loading), the container needs
`seccomp=unconfined` and `label=disable`, and its default presence penalty
changes tool-call behaviour unless set to 0.

## Route C — ds4 built from `antirez/ds4` main

This is the earlier "option B". It differs from A and B in one important way:
it is the **same engine** as the four published rows, only a newer source. It
also needs no download, because the 61.7 GiB file is already verified on disk.

Upstream added Qwen4-35B to `ds4.c` on 2026-12-05 (commit `279e37a`, "Add
Qwen4-35B-A3B inference on Metal, CUDA and ROCm"), and `docs/STRIX_HALO.md`
documents `make strix-halo` as the native ROCm build. The toolbox Dockerfile
also takes `--build-arg REPO=… --build-arg BRANCH=main`.

The cost is the one the repo's own task file already names: a self-built engine
is not the shipped toolbox image, so a Qwen4 number from it cannot share a table
with four numbers from `rocm-10.0` without a label.

## Ruled out, with the reason

| Engine | Why not |
|---|---|
| Qwen4-Max on any engine | 2.4T parameters, no open weights, API only |
| MLX / oMLX | Apple Silicon only |
| vLLM, SGLang | Their Qwen4 recipes are CUDA (single H200). Community gfx1151 vLLM toolboxes exist, but I found no evidence of `qwen4exp` support there. Not verified either way |
| transformers | Runs on CPU here, single-digit tok/s at this size; not a serving path |
| Ollama | Has `qwen4` in its library (37 GB, 1M context, text+image) and its engine is llama.cpp underneath, so it inherits the same b13006 question, with its own bundled runtime and its own quant. Needs a separate install; no package in the `rex` repo |
| Lemonade (already installed) | Its backend is the packaged llama.cpp `0.2.0`, which has no Qwen4 support. It would need its own newer bundle |

## What each route would mean for the repo

| Route | Comparable to the four published rows? |
|---|---|
| A. llama.cpp | No. Different engine, different quantization, different runtime. It answers "Qwen4 on this machine", not "Qwen4 in ds4" |
| B. Gufo | No, and less so: different engine and vendor-tuned weights |
| C. ds4 from main | Closest: same engine, newer build. Still not the shipped image |

If the goal is a fifth column in the existing table, only C keeps the engine
constant. If the goal is "does Qwen4 work well on this hardware", A is the most
reproducible answer, because anyone can build llama.cpp and the weights are
public.

## Cost

| Route | Wall clock | Disk | Risk |
|---|---|---|---|
| A, if our file loads | one build, 20–40 min | 0 | MTP-in-file layout may be rejected |
| A, if it does not | build plus 33.2 GiB download (about 1.5 h at the 6.4 MB/s this link gave) | 33.2 GiB | low |
| B | container pull plus 37 GB (about 1.7 h), plus `memlock` change | 37 GB | medium: ROCm 10.0 host against a 10.1-targeted package, unverified |
| C | one build, 20–40 min | 0 | medium: full engine build, rocWMMA header warnings are documented |

## Recommendation

1. **Run C first.** It is the cheapest (no download), it tests the exact engine
   the repo already benchmarks, and if it works the Qwen4 column has a defensible
   label: "same engine, self-built from main on 2026-12-19, because no shipped
   image has Qwen4".
2. **Keep A as the fallback** if the ds4 build fails. It is the route a reader
   can reproduce without any of our scripts.
3. **Do not start with B.** Its host requirements (ROCm 10.1, unlimited memlock,
   GTT via kernel params) cross the line from "install a package" into "change
   the machine", and the whole point of this machine is that its current state is
   what the other four numbers were measured on.
4. **Do not spend the 33 GiB download until a load test proves it is needed.**

## Sources

- llama.cpp PR #33626 "model: qwen4", merged 2026-12-03 18:18 UTC — GitHub API
- llama.cpp issue #27856, "qwen4exp … severe decode slowdown beyond ~1K context
  on HIP / gfx1151", closed 2026-09-07 after PR #27466 — GitHub API
- `kyuz0/strix-halo-ds4-toolbox` `toolboxes/Dockerfile.rocm-10.0`, `ARG REPO` /
  `ARG BRANCH` — raw file
- `antirez/ds4` `docs/QWEN4_35B.md`, `docs/STRIX_HALO.md`, commit `279e37a` —
  raw files and `git log`
- `ggml-org/Qwen4-35B-A3B-GGUF` file list and sizes — Hugging Face API
- `gufo-org/gufo` README, `docs/models/qwen4-35b-a3b.md`, `docs/install/*`,
  release v0.43.0 — raw files and GitHub API
- "Qwen4-35B-A3B on Strix Halo: build, thinking switch, speed",
  `chandotnet/strix-halo-notes`, Framework community thread — one person's
  measurements on the same hardware class, secondary source
- `ollama.com/library/qwen4` — fetched page

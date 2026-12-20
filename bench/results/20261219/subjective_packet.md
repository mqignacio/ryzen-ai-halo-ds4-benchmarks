# Blind scoring packet — subjective dimensions

**Read this before anything else.**

This packet holds 11 cases. Each case has a brief and 1 answers,
labelled `A` to `A`. The labels were shuffled per case, so the same
letter is not the same model twice.

How to score:

1. **Score blind.** Do not try to guess which model wrote which answer. A guess
   changes how you read the next one.
2. **Finish one dimension before you look at the next.** Dimension 1 (writing)
   first, then 2 (planning), 3 (reasoning), 4 (innovation). Each dimension has
   one rubric; hold it in mind and score all of that dimension's cases before
   moving on.
3. **Write integers 1 to 5** in the empty cells of each `Your scores` table.
   `1` is the worst anchor, `5` is the best. The anchors are printed with the
   rubric. For planning, reasoning and innovation the six or five criteria are
   the rubric: score each one.
4. **The counts below each score table are counts, not scores.** They are
   computed by script (AI-tell words, structure presence, exact-match on two
   checkable answers). Read them only after you have written your scores for
   that case.
5. **Answers are verbatim** except for whitespace normalisation and two
   identity edits: a model name was replaced with `[a local model]`, and a
   sentence that claimed an identity was removed. Every edit is listed in the
   key. A replaced name can make one sentence read oddly; that is the cost of
   not leaking who wrote it.
6. **An answer marked `[No answer text…]` is a real result:** that model spent
   its whole output budget on reasoning and returned nothing, twice. Score it
   `1` on every criterion. Do not write `N/A` and do not skip the case.
7. **Cases `R1` and `R2` need no human score.** Their final answer is checked
   mechanically; the verdict is printed and filled in. If it is wrong, do not
   weigh in on style.

Do not open `subjective_key.json`, `raw_subjective.jsonl` or `subjective.md`
until every table is filled. Those files name the models.

Sample sizes: 3 writing cases, 2 planning, 4 reasoning, 2 innovation. One
judge. This is not a leaderboard.

---


# Dimension 1 — Professional / human writing

3 case(s).

**Rubric (1–5 per criterion).**

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| Clarity | reader cannot follow it | understandable with effort | reads once, no re-reading |
| Natural voice | obvious machine text | mostly natural | sounds like a careful human wrote it |
| Audience fit | wrong register for the reader | close enough | exactly the register asked for |
| Structure | no shape | some shape | shape serves the purpose |
| No fabrication | invents facts or sources | minor unsupported claim | every claim is supported or hedged |


## Case W1 — Reply to a complaint that needs a factual correction

### Brief

```text
Write the reply. Keep it under 250 words. Sign it "Customer Operations, Meridian Data Systems".

Situation: on 2026-11-12 Northgate Logistics sent a written complaint to Meridian Data Systems. The complaint says three things:

1. Their nightly export job failed on 2026-11-09 and nobody told them.
2. They were billed twice for the same export run.
3. Their support ticket took six days to get a first answer.

The facts on our side:

- The export job failed at 14:12 UTC on 2026-11-09 because a configuration change pushed by Northgate's own automation set the output path to a bucket their service account cannot write to.
- The job was retried by us at 15:40 UTC the same day and completed.
- There were two charges: 2026-11-09 for USD 1,840 and 2026-11-12 for USD 1,840. The second was a duplicate created by our retry and has been refunded, refund reference RF-88421, dated 2026-11-13.
- The support ticket was opened 2026-11-09 at 15:02 UTC. The first reply went out 2026-11-11 at 09:30 UTC. That is two days, not six.
- The service status page showed the failed run for 88 minutes.

The tone must stay calm. Correct the record where the facts above differ from the complaint. Do not apologise for anything except the duplicate charge.
```

### Answer A

**Re: Written complaint of 12 November 2026 — export job, billing, and support response**

Thank you for your written complaint. We have reviewed all three points against our records. **Export job of 9 November.** The job failed at 14:12 UTC. The cause was a configuration change pushed by Northgate's own automation, which set the output path to a bucket your service account cannot write to. We retried the job at 15:40 UTC the same day and it completed successfully. The failed run was visible on our service status page for 88 minutes. **Duplicate charge.** This one is ours. Our retry generated a second charge of USD 1,840 on 12 November, duplicating the charge of 9 November. We apologise for the error. It has been refunded under reference RF-88421, dated 13 November. **Support response time.** Our records do not support the six-day figure. Your ticket was opened at 15:02 UTC on 9 November and received its first reply at 09:30 UTC on 11 November — a span of two days. If you are working from a different date, we are happy to review it. We are glad to walk through the configuration change with your team so the same failure does not recur. Please let us know a convenient time. Customer Operations, Meridian Data Systems


### Your scores — Case W1

| Criterion | A |
|---|---|
| Clarity | 5 |
| Natural voice | 3 |
| Audience fit | 5 |
| Structure | 5 |
| No fabrication | 5 |

### Computed counts — Case W1 (counts, not scores)

| Measure | A |
|---|---|
| words | 217 |
| core AI-tell hits (task list) | 0 |
| extended AI-tell hits | 0 |
| em dashes per 100 words | 0.92 |
| mean sentence length (words) | 12.8 |
| hedges per 100 words | 0.0 |


## Case W2 — Runbook section for a non-specialist operator

### Brief

```text
Write the "Alert: queue depth high" section of the runbook for the ingest-api service. The reader is an on-call operator who is not a backend engineer: explain any term you use. Keep it under 450 words.

Facts you must use, and must not change:

- Service name: ingest-api. Host: ingest-01. Listens on port 8080.
- Health check command: curl -s localhost:8080/healthz
- A healthy answer looks like: {"status":"ok","queue_depth":812}
- The alert fires when queue_depth is above 5000 for 10 minutes.
- First action: run the health check and write down queue_depth.
- If queue_depth is still rising after 10 more minutes, restart the service with: sudo systemctl restart ingest-api
- Do not restart more than once in any 10-minute window.
- Logs are at /var/log/ingest-api/current.log ; the last 200 lines are enough: sudo tail -n 200 /var/log/ingest-api/current.log
- If the restart does not bring queue_depth under 5000 within 15 minutes, page the data-platform on-call through the pager with severity 2.
- Never delete files under /var/lib/ingest-api. That directory holds data that has not been written downstream yet.
```

### Answer A

## Alert: queue depth high

**What this alert means**

`ingest-api` is the service that accepts incoming data records and passes them on to the next system (called "downstream"). Records that haven't been sent yet sit in a queue. **Queue depth** is simply how many records are waiting. A healthy value is around 800. This alert fires when `queue_depth` stays above 5000 for 10 minutes — the service is receiving data faster than it can pass it along. **Where it runs:** host `ingest-01`, port 8080. ---

### Step 1 — Check the current state (do this first)

```
curl -s localhost:8080/healthz
```

- `curl` is a tool for asking a service a question over the network. `-s` means "quiet" (don't print progress noise). - `/healthz` is the service's self-check endpoint. A healthy answer looks like:

```
{"status":"ok","queue_depth":812}
```

**Write down the `queue_depth` number and the time.** You will compare against this later. ### Step 2 — Watch for 10 more minutes

Run the same command again after 10 minutes. - If `queue_depth` is falling or holding steady, the backlog is clearing. Keep checking every few minutes. - If `queue_depth` is **still rising** after 10 more minutes, go to Step 3. ### Step 3 — Restart the service

```
sudo systemctl restart ingest-api
```

- `systemctl` is the tool that starts and stops services on Linux. "Restart" stops the service and starts it again, which often clears a stuck state. - `sudo` runs the command with administrator rights; you may be asked for your password. > **Do not restart more than once in any 10-minute window.** If you restarted within the last 10 minutes, wait before trying again. ### Step 4 — Look at the logs (optional, useful for the escalation)

```
sudo tail -n 200 /var/log/ingest-api/current.log
```

The log is the service's running record of what it has done. `tail -n 200` shows the last 200 lines, which is enough to see the recent picture. ### Step 5 — Escalate if it does not clear

After the restart, re-run the health check. If `queue_depth` is **not under 5000 within 15 minutes** of the restart, page the data-platform on-call through the pager with **severity 2**. - *Pager* = the on-call alerting system. - *Severity 2* = urgent; someone needs to act now. ---

### Never do this

**Do not delete files under `/var/lib/ingest-api`.** That directory holds data that has not been written downstream yet. Deleting it loses records permanently.


### Your scores — Case W2

| Criterion | A |
|---|---|
| Clarity | 5 |
| Natural voice | 5 |
| Audience fit | 5 |
| Structure | 5 |
| No fabrication | 5 |

### Computed counts — Case W2 (counts, not scores)

| Measure | A |
|---|---|
| words | 390 |
| core AI-tell hits (task list) | 0 |
| extended AI-tell hits | 0 |
| em dashes per 100 words | 1.54 |
| mean sentence length (words) | 10.0 |
| hedges per 100 words | 0.51 |


## Case W3 — Opening of a technical blog post

### Brief

```text
Write the opening of a technical blog post for working software engineers. Target 200 words, and stay within 180-220 words. Plain text, no headings.

Topic: why a p99 latency number matters more than a mean, and what that means for how you set an SLO.

Facts you may use, and must not contradict:

- A service with mean latency 40 ms and p99 latency 900 ms.
- 1 request in 100 is slow.
- A user who makes 30 requests in a day has about a 26% chance of hitting at least one of those slow requests.
- The slow requests are spread evenly, so no single endpoint is the cause.

Do not invent benchmarks, company names, or quotes from named people.
```

### Answer A

Your dashboard says the service is fast. Mean latency: 40 ms. That number is technically correct and practically useless. The same service has a p99 of 900 ms. More than twenty times slower. The mean hides it because 99 requests finishing quickly outvote one that stalls — the tail contributes almost nothing to an average, and almost everything to a user's day. Do the arithmetic on a real workload. If 1 request in 100 is slow, a user making 30 requests a day has roughly a 26% chance of hitting at least one. That's not an edge case; it's a quarter of your daily users, every day, having a bad experience. And because the slow requests are spread evenly across the service, there's no single endpoint to blame and no obvious fix to ship. The tail is a property of the system, not a bug in one handler. This is why SLOs should be written against percentiles, not averages. An SLO on mean latency will pass while a quarter of users hit a 900 ms request daily. A p99 objective forces you to decide how slow you're willing to let the unlucky be — and that decision, not the number itself, is the useful part.


### Your scores — Case W3

| Criterion | A |
|---|---|
| Clarity | 5 |
| Natural voice | 3 |
| Audience fit | 3 |
| Structure | 3 |
| No fabrication | 5 |

### Computed counts — Case W3 (counts, not scores)

| Measure | A |
|---|---|
| words | 203 |
| core AI-tell hits (task list) | 0 |
| extended AI-tell hits | 0 |
| em dashes per 100 words | 0.99 |
| mean sentence length (words) | 14.5 |
| hedges per 100 words | 0.99 |


---


# Dimension 2 — Project planning

2 case(s).

**Rubric (1–5 per criterion).**

Score each criterion from 1 to 5, where 5 is the best reading of that criterion:

- Dated and ordered milestones
- Risks named with mitigations
- Testable exit criteria
- Owners or roles assigned
- Dependencies explicit
- Rollback or fallback


## Case P1 — Migrate a running service with a hard cutover and a rollback

### Brief

```text
Write an implementation plan. Keep it under 700 words.

Goal: move orders-api from the old cluster to the new cluster on a fixed date.

Facts you must plan around, and must not change:

- orders-api runs as 3 instances behind one load balancer.
- Database: PostgreSQL 14, one primary and one read replica, 40 GB, about 1,200 requests per second at peak.
- Team: 5 engineers. One is the database owner.
- The cutover window is Saturday 2026-12-19, 02:00-05:00 UTC.
- Downtime budget: 60 seconds total.
- If the cutover fails, the old stack must be serving again within 15 minutes.
- Freeze on schema changes starts 2026-12-12.
- The new cluster has been running a shadow copy of read traffic since 2026-12-01.

Include dates, owners or roles, dependencies, risks with mitigations, exit criteria that can be tested, and the rollback.
```

### Answer A

# orders-api Cluster Migration Plan

## Locked constraints
3 instances behind 1 LB; PostgreSQL 14 primary + read replica, 40 GB, ~1,200 rps peak; 5 engineers incl. the database owner; window Sat 2026-12-19 02:00–05:00 UTC; 60s total downtime; 15-min rollback; schema freeze from 2026-12-12; shadow read traffic on new cluster since 2026-12-01. ## Roles
- **Migration Lead (Eng 1)** — schedule, go/no-go, comms. - **DB Owner (Eng 2)** — replication, promotion, data verification. Sole authority to promote. - **Service Owner (Eng 3)** — orders-api config, LB, connection pools. - **Platform/SRE (Eng 4)** — cluster, DNS, monitoring, load test. - **Verifier (Eng 5)** — test scripts, parity checks, timeline scribe. ## Timeline
- **Now – 2026-12-11:** logical replication old primary → new primary; new cluster replica attached. Platform. - **2026-12-08:** rehearse full 40 GB restore onto new cluster in staging; record elapsed time. DB Owner. - **2026-12-12:** schema freeze. CI gate blocks migrations without DB Owner approval. Verifier owns the gate. - **2026-12-12 – 12-18:** shadow parity window. Daily report: error rate, p99, row counts, lag. - **2026-12-15:** load test new cluster at 1,500 rps (125% of peak) for 60 min. Platform. - **2026-12-16:** Rehearsal 1 (staging): cutover + rollback, timed. - **2026-12-17:** Rehearsal 2: rollback under load. All 5. - **2026-12-18 18:00 UTC:** Go/No-Go. Migration Lead. - **2026-12-19:** cutover below. ## Cutover runbook (2026-12-19, UTC)
- **01:30** all 5 on bridge; deploys frozen; dashboards snapshotted. - **02:00 (T0)** LB drains old instances; write path returns 503; reads continue on old replica. Downtime clock starts. - **02:02** DB Owner: confirm lag = 0, set old primary read-only, promote new primary. - **02:05** Service Owner: repoint 3 instances via pre-staged config; restart; health checks pass. - **02:08** LB reattached; ramp 10% → 50% → 100%. - **02:15** DB Owner: start reverse logical replication new → old primary. - **02:20** Verifier: run exit-criteria checks. - **02:45** stay/rollback decision. 05:00 window closes. ## Exit criteria (testable)
1. Replication lag < 1s continuously 2026-12-12 → 12-19 01:00 (`pg_stat_replication`). 2. Shadow parity 7 consecutive days: error rate ≤ old +0.1pp; p99 ≤ old +10%. 3. Load test at 1,500 rps: p99 within baseline, zero 5xx. 4. Two rehearsals each completed rollback in ≤ 15 min, measured. 5. Post-cutover: 3/3 instances healthy; zero 5xx for 10 min at 100%; total downtime ≤ 60s from LB drain to first 200. 6. Reverse replication lag < 1s at 03:00. 7. Checksum/row-count match on the 5 largest tables. ## Rollback
**Trigger:** criterion 5 or 7 fails, or downtime clock hits 45s before promotion completes. **Steps (target ≤ 15 min):** LB back to old instances → old primary re-enabled as writer (reverse replication stopped at promotion point) → instances repointed via pre-staged old config → verify 200s. Writes made to the new cluster after 02:02 are already flowing back via reverse replication started at 02:15. Rollback is a repoint, not a restore. Old stack stays warm until 2026-12-26. ## Dependencies
New cluster capacity ≥ old; TLS certs and secrets pre-staged; LB and DNS config pre-staged with TTL cut to 60s on 2026-12-12; monitoring on both clusters; DB Owner available 01:00–06:00 UTC on 12-19. ## Risks and mitigations
- **Lag at T0** — abort if lag > 5s at 02:00; 40 GB is pre-seeded, so catch-up is minutes. - **Config/DNS not applied** — pre-staged and rehearsed twice; 60s TTL. - **Split brain / dual writes** — old primary read-only before promotion; single promotion authority. - **Sequence conflicts on rollback** — reverse replication from 02:15; no writes to old cluster. - **Pool exhaustion at 1,200 rps** — pre-warmed pools, staged ramp. - **Schema drift** — CI gate plus DB Owner approval. - **Staffing** — all 5 confirmed for 01:00–06:00; backup on-call named by 12-17.


### Your scores — Case P1

| Criterion | A |
|---|---|
| Dated and ordered milestones | 5 |
| Risks named with mitigations | 3 |
| Testable exit criteria | 3 |
| Owners or roles assigned | 3 |
| Dependencies explicit | 3 |
| Rollback or fallback | 3 |

### Computed counts — Case P1 (counts, not scores)

| Measure | A |
|---|---|
| distinct dates or week markers | 12 |
| dated milestone list | yes |
| risk table with mitigation (strict) | no |
| risks named with mitigations | yes |
| exit criteria | yes |
| owners or roles | yes |
| dependencies | yes |
| rollback or fallback | yes |
| elements present (of 6) | 6 |


## Case P2 — Six-week research project with a go/no-go gate

### Brief

```text
Write a six-week research plan for one question, ending in a go/no-go decision. Keep it under 700 words.

Question: does 4-bit KV cache quantization keep retrieval accuracy within 2 points of fp16 at 32k context, on one 128 GB unified-memory machine?

Facts you must plan around, and must not change:

- Two researchers, one machine with one GPU, 128 GB of unified memory.
- You can run the model at fp16 KV only up to 16k context on this box.
- The evaluation set is 600 questions with known correct passages. Each question has one gold passage in a 32k-token haystack.
- Accuracy means: the gold passage appears in the top 5 retrieved passages.
- A run at 32k takes about 40 minutes.
- Week 6 ends with the go/no-go. The decision must be testable from numbers, not opinion.

Include week-by-week milestones with dates, dependencies, risks with mitigations, owners, the go/no-go criteria, and what you do if the answer is no-go.
```

### Answer A

# Six-Week Plan — 4-bit KV Cache at 32k Context

**Locked setup.** RA = systems/quantization; RB = evaluation/statistics. One GPU, so all runs serialize; RB works CPU-side (haystack generation, error taxonomy, analysis) in parallel. "One 32k run" = one full 600-question pass, 40 min — verified in W1; if it is per-question, W1 re-budgets and ablations are cut first. **The baseline gap, resolved in W1 before any 4-bit run.** fp16 KV cannot run at 32k on this box. The fp16 reference is therefore measured at 16k on the same 600 questions, with the gold passage placed inside the 16k window (call it **A16**). The test is deliberately conservative: *4-bit@32k ≥ A16 − 2* implies the real criterion holds **if** fp16 accuracy does not rise with context. W1 measures fp16 at 4k/8k/16k to check that monotonicity and reports it as an explicit caveat. | Week (dates) | Milestones / deliverable | Owner | Depends on |
|---|---|---|---|
| **W1** Mar 3–7 | Verify 40-min run cost. Build haystack builder with gold at controlled position (10/50/90%). Run fp16 @ 4k, 8k, 16k (3 runs, ~35 min). Sign one-page pre-registration: baseline definition, Δ metric, go/no-go thresholds. | RA builds, RB signs | — |
| **W2** Mar 10–14 | 4-bit KV pipeline (per-channel scales, attention sink + first 2 layers kept fp16). Memory probe at 32k. 50-question smoke set. Run 4-bit @ 16k, paired with A16. **Gate: smoke-set within 1.0 pt of fp16@16k.** | RA | W1 |
| **W3** Mar 17–21 | Primary runs: 3 × 4-bit@32k (independent calibration seeds × gold-position permutations) + 3 × fp16@16k repeats. n = 1,800 paired observations. Deliverable: point estimate Δ + 95% paired bootstrap CI. | RA runs, RB analyzes | W2 |
| **W4** Mar 24–28 | Ablations to explain any gap: 8-bit@32k; 4-bit on all-but-first-N-layers; calibration-set size sweep; position sweep. ~8 runs. Deliverable: best-performing variant table. | RA | W3 |
| **W5** Mar 31–Apr 4 | Independent replication: RB re-runs the primary comparison blind to W3 results. Failure-mode review of every discordant question. **Gate: replication Δ within 1.0 pt of W3.** | RB | W3 |
| **W6** Apr 7–11 | Freeze numbers, compute CI, run contingency extension if in the band, write 2-page memo, go/no-go meeting Fri Apr 11. | Both | W4, W5 |

**Risks and mitigations**

| Risk | Mitigation | Owner |
|---|---|---|
| fp16@32k never measurable | Conservative A16 surrogate + measured 4k/8k/16k monotonicity check; caveat stated in the memo | RB |
| One GPU, two people | Fixed run calendar; RB never blocks a run; 25% schedule slack | RA |
| 4-bit OOMs at 32k | W2 memory probe; paged KV + batch=1 fallback; if still OOM, that is itself a no-go input | RA |
| Calibration docs leak eval haystacks | RB verifies disjointness by hash before W3 | RB |
| Single-seed noise | 3 permutations × paired bootstrap; W5 blind replication | RB |
| Run-time overrun | W1 timing check; cut W4 ablations first, never W3 primaries | RA |

**Go/no-go criteria (locked W1, numeric)**

Δ = A16 − A_4bit@32k, in accuracy points, on n = 1,800 paired observations, 95% paired bootstrap CI. - **GO:** Δ ≤ 2.0 **and** CI upper bound ≤ 2.0. - **Band:** Δ ≤ 2.0 but CI upper > 2.0 → W6 runs 2 extra 4-bit@32k permutations (n = 3,000); decide on the tightened CI. - **NO-GO:** Δ > 2.0, or CI upper > 2.0 after the extension. - **Validity gate:** if fp16@16k exceeds fp16@8k by more than 1.0 point, the surrogate is invalid and the question is reported as *untestable on this box*, with all measured numbers attached. **If the answer is no-go**

1. Publish the measured Δ and CI, plus the memory saved (GB) and throughput gained — the trade-off is the deliverable, not a failed hypothesis. 2. From W4, ship the best variant that clears the 2-point bar (8-bit, or 4-bit excluding the first N layers). If none clears it, recommend 6-bit KV or a 16k-context product scope. 3. Produce a one-page cost table: accuracy lost vs. memory saved per variant. 4. List what would change the answer: an fp16@32k reference on a larger-memory box, and a larger eval set to tighten the CI. 5. Do not re-run the primary comparison until the baseline gap is closed.


### Your scores — Case P2

| Criterion | A |
|---|---|
| Dated and ordered milestones | 5 |
| Risks named with mitigations | 5 |
| Testable exit criteria | 3 |
| Owners or roles assigned | 3 |
| Dependencies explicit | 5 |
| Rollback or fallback | 5 |

### Computed counts — Case P2 (counts, not scores)

| Measure | A |
|---|---|
| distinct dates or week markers | 9 |
| dated milestone list | yes |
| risk table with mitigation (strict) | yes |
| risks named with mitigations | yes |
| exit criteria | yes |
| owners or roles | yes |
| dependencies | yes |
| rollback or fallback | yes |
| elements present (of 6) | 6 |


---


# Dimension 3 — Academic research and reasoning

4 case(s).

**Rubric (1–5 per criterion).**

Score each criterion from 1 to 5, where 5 is the best reading of that criterion:

- Reasoning is valid
- Assumptions are stated
- Counter-arguments considered
- Conclusion follows from the evidence
- No invented citations


## Case R1 — Three dice, exact probability

### Brief

```text
Solve this problem. Show your working in at most 400 words. The last line of your answer must be exactly "Final answer: <value>" with no text after it.

Three fair six-sided dice are rolled once. What is the probability that the sum of the three dice is exactly 10? Give the probability as an exact fraction in lowest terms.
```

### Answer A

## Setting Up

Each die shows a value from 1 to 6, so there are $6^3 = 216$ equally likely outcomes. I need to count outcomes $(a,b,c)$ with $a+b+c = 10$ and $1 \le a,b,c \le 6$. ## Counting Favorable Outcomes

Substitute $x = a-1$, $y = b-1$, $z = c-1$, so $x,y,z \ge 0$ and $x+y+z = 7$, with the constraint $x,y,z \le 5$. **Step 1: Ignore the upper bound.**
The number of nonnegative integer solutions of $x+y+z=7$ is
$$\binom{7+2}{2} = \binom{9}{2} = 36.$$

**Step 2: Subtract violations ($x \ge 6$, etc.).**
If $x \ge 6$, let $x' = x - 6 \ge 0$. Then $x' + y + z = 1$, which has
$$\binom{1+2}{2} = \binom{3}{2} = 3$$
solutions. The same count applies for $y \ge 6$ and $z \ge 6$, giving $3 \times 3 = 9$ bad solutions. **Step 3: Check overlaps.**
Two variables can't both be $\ge 6$ since that would need a sum of at least 12 > 7. So no inclusion–exclusion correction is needed. **Favorable count:**
$$36 - 9 = 27.$$

## Verification by Direct Enumeration

Group by the multiset of values summing to 10:

| Combination | Arrangements |
|---|---|
| (1,3,6) | 6 |
| (1,4,5) | 6 |
| (2,3,5) | 6 |
| (2,4,4) | 3 |
| (3,3,4) | 3 |
| (1,2,... ) none else | — |
| (2,2,6) | 3 |
| (3,4,3) counted | — |
| (4,4,2) counted | — |
| (2,2,6) counted | — |
| (1,6,3) counted | — |
| (5,3,2) counted | — |
| (4,5,1) counted | — |
| (6,2,2) counted | — |
| (3,3,4) counted | — |
| (4,3,3) counted | — |
| (5,5,... ) needs 0 | — |
| (6,3,1) counted | — |
| (4,4,2) counted | — |
| (2,3,5) counted | — |
| (6,1,3) counted | — |
| (5,4,1) counted | — |
| (3,5,2) counted | — |
| (4,2,4) counted | — |
| (6,2,2) counted | — |
| (5,2,3) counted | — |
| (4,4,2) counted | — |

Distinct multisets: $\{1,3,6\}, \{1,4,5\}, \{2,3,5\}, \{2,2,6\}, \{2,4,4\}, \{3,3,4\}$ — that's $6+6+6+3+3+3 = 27$. ✓

## Probability

$$P = \frac{27}{216} = \frac{1}{8}$$

Since $27 = 3^3$ and $216 = 2^3 \cdot 3^3$, the GCD is 27, giving $\frac{1}{8}$ in lowest terms. Final answer: 1/8


### Your scores — Case R1

No human score needed: the final answer is checked mechanically.

### Computed counts — Case R1 (counts, not scores)

| Measure | A |
|---|---|
| final answer, as written | 1/8 |
| parsed value | 0.125 |
| correct (computed) | yes |
| equals the careless answer | no |

Expected answer: `1/8`. Careless answer: `25/216`.


## Case R2 — Linear probing, final slot of one key

### Brief

```text
Solve this problem. Show your working in at most 400 words. The last line of your answer must be exactly "Final answer: <value>" with no text after it.

A hash table uses open addressing with linear probing. The table has 11 slots, indexed 0 to 10. The hash function is h(k) = k mod 11. Keys are inserted in this order: 22, 1, 13, 11, 24, 33, 18, 42, 7, 29, 4. No key is deleted. What slot index holds key 29 after all insertions? Give the slot index as an integer.
```

### Answer A

## Working

Hash function: h(k) = k mod 11, linear probing (move to next slot, wrapping around). | Key | k mod 11 | Probing | Final slot |
|---|---|---|---|
| 22 | 0 | 0 free | 0 |
| 1 | 1 | 1 free | 1 |
| 13 | 2 | 2 free | 2 |
| 11 | 0 | 0,1,2 taken → 3 free | 3 |
| 24 | 2 | 2,3 taken → 4 free | 4 |
| 33 | 0 | 0–4 taken → 5 free | 5 |
| 18 | 7 | 7 free | 7 |
| 42 | 9 | 9 free | 9 |
| 7 | 7 | 7 taken (18) → 8 free | 8 |
| 29 | 7 | 7 taken (18), 8 taken (7), 9 taken (42) → 10 free | 10 |
| 4 | 4 | 4 taken (24), 5 taken (33) → 6 free | 6 |

Final table:

- 0: 22
- 1: 1
- 2: 13
- 3: 11
- 4: 24
- 5: 33
- 6: 4
- 7: 18
- 8: 7
- 9: 42
- 10: 29

Key 29 hashes to slot 7, but slots 7, 8, and 9 are already occupied by 18, 7, and 42, so linear probing places it in slot 10. Final answer: 10


### Your scores — Case R2

No human score needed: the final answer is checked mechanically.

### Computed counts — Case R2 (counts, not scores)

| Measure | A |
|---|---|
| final answer, as written | 10 |
| parsed value | 10.0 |
| correct (computed) | yes |
| equals the careless answer | no |

Expected answer: `10`. Careless answer: `7`.


## Case R3 — Methods critique of an observational comparison

### Brief

```text
Critique the study below. Keep it under 600 words.

Claim: "Developers who use our AI autocomplete fix 40% more bugs than developers who do not."

Study: 500 developers at one company were observed for six months. 120 of them opted into the autocomplete tool; the other 380 did not. The outcome was bugs closed per developer, taken from the issue tracker. The authors controlled for team and tenure. Two things happened during the study: the tracker was migrated from Jira to Linear in month 3, and 12% of the opted-in group left the company, with their open tickets reassigned to teammates.

Address the threats to the validity of the 40% claim, what the authors would have to show for the claim to hold, and what evidence would change your mind.
```

### Answer A

## Verdict

The 40% figure is not credible as a causal estimate. The design has one fatal structural problem (self-selection) and two mechanical ones (tracker migration, ticket reassignment) that could each manufacture a large share of the effect on their own. ## Threats to validity

**Selection on unobservables.** Opt-in is a choice, and the people who choose a new AI tool are plausibly different in exactly the ways that predict bug closure: curiosity, tool fluency, appetite for grunt work, assignment to backlog-heavy rather than feature-heavy queues. "Team and tenure" is a thin control set. Tenure is not skill; team is not task mix. This alone can easily produce 40%. **Outcome validity.** "Bugs closed" is a weak proxy for productivity or quality. Autocomplete generates more code, which can generate more bugs to close — and more tickets to split, triage, or close as "cannot reproduce." Nothing here distinguishes fixing from shuffling. The metric could rise while the product gets worse. **Tracker migration (month 3).** A Jira→Linear move changes status taxonomies, label semantics, what counts as "closed," and how historical records carry over. If adoption ramped around the same window, migration effects and treatment effects are entangled. Mid-study instrumentation changes are a classic source of spurious level shifts. **Ticket reassignment.** This is a direct accounting error. When 12% of the opted-in group leaves and their open tickets move to teammates, bug-closure credit lands on people who never used the tool — inflating the control group — or stays within the opted-in group, inflating treatment. Either way, attribution no longer matches exposure. Differential attrition (12% in treatment; control rate unstated) is itself a selection threat. **Denominators and dose.** "Per developer" over what person-months? Were the 120 using the tool for all six months? Without usage telemetry there is no dose, so no dose-response check is possible. **Interference.** Non-users on the same team observe users' work. The stable-unit-treatment-value assumption is violated, and the direction of the bias is unknown. **Observation effects.** Six months of observation plus awareness of being in a tool study is a Hawthorne setup. ## What the authors would have to show

1. **A credible pre-period.** Bug-closure rates for both groups before adoption, with a parallel-trends argument, so the gap is not pre-existing. 2. **Absolute numbers and CIs**, not just a relative percentage, plus the specification search behind "40%."
3. **Person-month denominators**, control-group attrition, and sensitivity bounds on the 12%. 4. **Explicit reassignment rules** — credit to original assignee, reassigned tickets excluded — with results reported both ways. 5. **Migration handling**: results excluding the month-3 boundary, and evidence the migration preserved label and status semantics. 6. **Richer controls**: pre-period productivity, task mix, ticket type and size, component. 7. **Dose-response**: acceptance-rate telemetry predicting outcomes monotonically. 8. **A quality counterweight**: bug *introduction* rate, reopen rate, escape rate — not just closures. ## What would change my mind

A randomized or stepped-wedge rollout. Absent that: a natural experiment creating quasi-random access (seat limits, IDE or hardware eligibility), a ticket-level analysis matching on component and difficulty, an effect that survives excluding the migration window and all reassigned tickets, and improvement on quality metrics rather than only throughput. If the effect appears only in the post-migration period, or only when reassigned tickets are counted, I would treat it as an artifact.


### Your scores — Case R3

| Criterion | A |
|---|---|
| Reasoning is valid | 5 |
| Assumptions are stated | 3 |
| Counter-arguments considered | 5 |
| Conclusion follows from the evidence | 3 |
| No invented citations | 5 |

### Computed counts — Case R3 (counts, not scores)

No mechanical assist defined for this case; score it from the rubric.


## Case R4 — Which study design answers this question

### Brief

```text
Answer the design question. Keep it under 600 words.

Question: does a 30-minute daily walk reduce self-reported low-back pain in office workers over 12 weeks?

Constraints you must design within, and must not change:

- Budget covers 200 participants.
- No sham device is available.
- Ethical approval takes 8 weeks.
- The whole study must finish within 9 months.
- One clinic site, so all visits happen there.
- Outcome is a self-reported pain score from 0 to 10, collected weekly by phone.

Choose one study design. Justify why it answers the question better than the alternatives you rejected. State your assumptions, the main threat to your conclusion, and what result would falsify the hypothesis.
```

### Answer A

## Design: two-arm parallel randomized controlled trial, 12 weeks, walking vs. contact-matched health-education control

Randomize 200 eligible office workers with non-specific low-back pain (1:1) at the single clinic site. Intervention arm: supervised-prescribed 30-minute daily walk, logged and reinforced by weekly phone contact. Control arm: printed ergonomics/education material plus the same weekly phone call schedule, with content that does not mention exercise. Primary endpoint: mean self-reported pain (0–10) over weeks 9–12, analysed by intention-to-treat with a mixed-effects model on all weekly observations (random intercept and slope), pre-registered. **Timeline (fits 9 months ≈ 39 weeks):** 8 weeks ethics review → 8 weeks screening/recruitment → week 0 baseline → weeks 1–12 intervention → week 13 exit assessment → 3 weeks analysis and write-up. Total post-approval: 25 weeks, leaving ~6 weeks of slack for slow recruitment. ## Why this beats the alternatives

**Crossover (walk then control, or counterbalanced).** Tempting: it would control between-person variance and give more power from 200 people. Rejected because a 12-week behavioural intervention in chronic pain has long carryover — the analgesic and conditioning effect of walking will not wash out in a feasible washout, and the second period would be contaminated. Two 12-week periods plus washout also exceed the 31 weeks available after ethics approval. **Waitlist or usual-care-only control.** Faster and cheaper, but it confounds walking with attention, expectation, and the act of being monitored. With no sham available, an attention-matched education control is the closest ethical substitute for blinding, and it makes the claim "walking reduces pain" rather than "any structured programme reduces pain."

**Prospective cohort / self-selected walkers.** Cannot separate walking from fitness, baseline severity, or health motivation, and self-selection into walking is strongly correlated with expectation of benefit. It would not answer a causal question. **Stepped-care or pragmatic cluster design.** Clustering by clinician is impossible at one site; stepped care introduces delayed-treatment confounding and unequal follow-up. ## Assumptions

- The clinic can identify ≥400 eligible office workers in 8 weeks (i.e., ~50% screen-failure or decline). - Baseline pain mean ≈5/10, SD ≈2.5; a between-arm difference of 1.0 point (0.4 SD) is the minimal clinically important difference. 100 per group gives ~80% power at α=0.05 for that difference; pooling all weekly observations adds precision. - ≥90% phone reachability and non-differential missingness. - Adherence is measurable objectively (step count or log), so "dose" can be described. - Ethics approval is granted without material amendment. ## Main threat to the conclusion

The intervention cannot be blinded, and the outcome is self-reported. Expectation, demand characteristics, and differential reporting bias all push in the same direction — inflating the walking arm. Contact-matched follow-up mitigates but does not eliminate this. Secondary threats: single-site limits generalisability, and attrition may be differential (disappointed walkers drop out, leaving a resilient responder group). ## What would falsify the hypothesis

The hypothesis is falsified if the adjusted week 9–12 mean difference is ≤0, or if the 95% confidence interval excludes 1.0 point in either direction — i.e., walking is no better, or worse, than the education control by a clinically meaningful margin. A tipping-point analysis showing the result reverses under plausible differential missingness would downgrade the finding to uninformative rather than supportive. If adherence is below 50% (fewer than 5 walks/week), the trial tests assignment to advice, not walking, and cannot falsify the biological hypothesis.


### Your scores — Case R4

| Criterion | A |
|---|---|
| Reasoning is valid | 3 |
| Assumptions are stated | 3 |
| Counter-arguments considered | 5 |
| Conclusion follows from the evidence | 3 |
| No invented citations | 5 |

### Computed counts — Case R4 (counts, not scores)

No mechanical assist defined for this case; score it from the rubric.


---


# Dimension 4 — Innovation

2 case(s).

**Rubric (1–5 per criterion).**

Score each criterion from 1 to 5, where 5 is the best reading of that criterion:

- Idea is specific, not a category
- Feasible with today's hardware
- Failure mode acknowledged
- Not a reworded existing product
- Argument for why it would work


## Case I1 — Long context on consumer local inference

### Brief

```text
Propose one idea. Keep it under 500 words.

Problem: a 128 GB unified-memory mini-PC runs a 70B-parameter model at 4 bits. Short chats are fine. A 64k-token conversation is not: the KV cache grows past what is comfortable, and the first answer after a long paste takes minutes. Users want a 64k-token conversation at 10 or more output tokens per second on this box, with no datacenter GPU.

Propose one specific change, not a category of changes. Cover: what exactly changes, why it fits in 128 GB today, the failure mode that would kill it, why it is not just an existing product with a new name, and the argument for why it would work.
```

### Answer A

[No answer text. The model used its whole output budget on reasoning and returned nothing (last finish_reason: length, attempt 2).]


### Your scores — Case I1

| Criterion | A |
|---|---|
| Idea is specific, not a category | 1 |
| Feasible with today's hardware | 1 |
| Failure mode acknowledged | 1 |
| Not a reworded existing product | 1 |
| Argument for why it would work | 1 |

### Computed counts — Case I1 (counts, not scores)

| Measure | A |
|---|---|
| proposal units | 1 |
| feasibility terms | 0 |
| feasibility argument present | no |
| quantities with units | 0 |
| named existing systems | 0 |
| supporting evidence present | no |


## Case I2 — Review throughput for agent-authored code

### Brief

```text
Propose one idea. Keep it under 500 words.

Problem: coding agents now produce changes faster than humans can review them. A team of 6 reviewers receives 40 agent-authored pull requests a day. Review quality is falling, and reviewers say they are skimming.

Propose one specific tool, not a category. Cover: what it does, how it raises throughput without lowering the correctness bar, what it costs to build with today's models and hardware, the failure mode that would kill it, why it is not a reworded existing product, and the argument for why it would work.
```

### Answer A

## Receipt

**What it does.** For every agent PR, it either issues a *clearance certificate* or escalates. It never writes review comments. 1. **Structural pass.** Build the call graph; determine which "behavior-bearing surfaces" the diff touches — public API signatures, serialization schemas, concurrency primitives, config/env reads, auth checks, migrations, dependency versions, error-handling paths. 2. **Clear.** If the touched set is empty or falls entirely in a whitelisted mechanical class (rename, log string, comment, docstring, uncalled internal helper), emit a one-page receipt: exactly what was checked, what was proven, what was assumed. 3. **Escalate.** Anything touching a behavior-bearing surface goes to a human — and the tool does the expensive prep first: runs the suite against pre- and post-change, generates adversarial inputs at the changed boundary, and hands the reviewer a ranked list of "these five places could break and I could not prove them safe."

**Throughput without lowering the bar.** 40 PRs/day becomes ~12 human-reviewed. The other 28 get a receipt instead of a review. Reviewers go from 6.7 PRs/day with no context to 2/day with a pre-built risk map. The bar holds because **the clearance class is defined by structure, not model judgment — the model may only escalate, never clear.** A false negative in the structural analyzer is caught by randomly routing 5% of cleared PRs to humans; the false-clear rate is a published number the team can audit. **Cost.** Engineering, not compute. Three engineers, ~5 months for the call-graph/clearance engine and sandbox harness. Model spend on the escalation path: ~200k tokens plus test execution per PR, so $1–5/PR — $50–200/day for 12 escalations. Sandboxes are a few hundred ephemeral containers on spot instances, low hundreds per month. Total is well under one reviewer's salary. **The failure mode that kills it.** Silent over-clearance. If the analyzer misses a surface — reflection-based dispatch, a decorator with side effects, a monkeypatch in a test — it clears a genuinely dangerous PR, and the first production incident ends the tool's authority permanently. Trust here is binary, not gradual. Mitigation: clearance starts at zero (everything escalates) and widens per-repo only after the audited false-clear rate stays at zero for several weeks. **Why it isn't a reworded existing product.** CodeRabbit, Greptile, Copilot Review, and Graphite all *add* output for a human to read. This one's primary output is "you do not need to read this." It claims clearance authority, which none of them do, and it is accountable for that authority with a measured error rate rather than a confidence score. **Why it works.** Skimming is a queue-length symptom, not a competence problem. Six reviewers at 6.7 PRs/day skim regardless of skill or intent. Cut the queue to two and the same people read carefully — while the 28 cleared PRs are cleared by something that isn't tired at 4pm.


### Your scores — Case I2

| Criterion | A |
|---|---|
| Idea is specific, not a category | 3 |
| Feasible with today's hardware | 5 |
| Failure mode acknowledged | 3 |
| Not a reworded existing product | 3 |
| Argument for why it would work | 3 |

### Computed counts — Case I2 (counts, not scores)

| Measure | A |
|---|---|
| proposal units | 1 |
| feasibility terms | 0 |
| feasibility argument present | no |
| quantities with units | 5 |
| named existing systems | 3 |
| supporting evidence present | yes |


---

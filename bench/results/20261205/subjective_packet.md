# Blind scoring packet — subjective dimensions

**Read this before anything else.**

This packet holds 11 cases. Each case has a brief and four answers, labelled
`A` to `D`. The labels were shuffled per case, so the same letter is not the
same model twice.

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

Dear Northgate Logistics team,

Thank you for your written complaint of 12 November 2026. We have reviewed each point against our system records and offer the following clarifications. **Export failure and notification.** The 9 November export run failed at 14:12 UTC because a configuration change pushed by your own automation set the output path to a bucket your service account cannot write to. Our status page displayed the failed run for 88 minutes. Our systems retried the job at 15:40 UTC the same day, and it completed successfully. We did not send a separate failure notice, as the status page reflected the incident in real time; we can discuss alerting options if you would prefer direct notifications going forward. **Billing.** You were charged twice for the same run: USD 1,840 on 9 November and a duplicate USD 1,840 on 12 November, created by our retry process. The duplicate was our error, and we apologise for it. The refund was processed on 13 November under reference RF-88421. Please confirm receipt on your statement. **Support response time.** Our records show your ticket was opened on 9 November at 15:02 UTC and our first reply was sent on 11 November at 09:30 UTC — approximately two days, not six. If you have a record indicating otherwise, we are happy to review it. We value your business and are glad to arrange a call to walk through the configuration change and notification preferences. Customer Operations
Meridian Data Systems

### Answer B

Dear Northgate Logistics,

Thank you for your 12 November 2026 complaint. We have reviewed the three points. The nightly export failed on 9 November 2026 at 14:12 UTC because a configuration change pushed by Northgate’s automation set the output path to a bucket that your service account cannot write to. We retried the job at 15:40 UTC and it completed successfully. The service status page displayed the failed run for 88 minutes. There were two charges of USD 1,840: one on 9 November and one on 12 November. The second charge was a duplicate created by our retry. We apologise for this duplicate charge. It has been refunded under reference RF-88421, dated 13 November 2026. Regarding the support ticket, it was opened at 15:02 UTC on 9 November 2026. Our first reply was sent at 09:30 UTC on 11 November 2026, which is two days, not six. We appreciate the opportunity to clarify these records. Customer Operations, Meridian Data Systems

### Answer C

Dear Northgate Logistics,

Thank you for your written complaint dated 2026-11-12. We have reviewed the records and are correcting the points where they differ from your account. The nightly export job failed at 14:12 UTC on 2026-11-09 because a configuration change pushed by your own automation set the output path to a bucket your service account cannot write to. We retried the job at 15:40 UTC the same day, and it completed. The failed run was shown on our service status page for 88 minutes. There were two charges of USD 1,840 each, dated 2026-11-09 and 2026-11-12. The second was a duplicate created by our retry. We apologize for the duplicate charge. It has been refunded under reference RF-88421, dated 2026-11-13. Your support ticket was opened on 2026-11-09 at 15:02 UTC. The first reply was sent on 2026-11-11 at 09:30 UTC, which is two days, not six. Customer Operations, Meridian Data Systems

### Answer D

Dear Northgate Logistics,

Thank you for your written complaint dated 2026-11-12. We have reviewed the details and would like to clarify the record. The export job on 2026-11-09 failed at 14:12 UTC because a configuration change pushed by your own automation set the output path to a bucket your service account cannot write to. We retried the job at 15:40 UTC the same day, and it completed successfully. The service status page displayed the failed run for 88 minutes. Regarding billing: the charge on 2026-11-09 for USD 1,840 was valid. The second charge on 2026-11-12 was a duplicate created by our retry. We have refunded it in full (reference RF-88421, dated 2026-11-13). We apologize for this duplicate charge. On the support ticket: it was opened on 2026-11-09 at 15:02 UTC, and our first reply went out on 2026-11-11 at 09:30 UTC—a two-day response, not six days. We acknowledge that this was still slower than our standard, but the timeline differs from your complaint. We appreciate your feedback and are reviewing our notification and billing processes to prevent similar issues. Customer Operations, Meridian Data Systems


### Your scores — Case W1

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Clarity | 5 | 5 | 3 | 5 |
| Natural voice | 3 | 5 | 3 | 5 |
| Audience fit | 3 | 5 | 3 | 5 |
| Structure | 5 | 5 | 3 | 5 |
| No fabrication | 5 | 5 | 5 | 5 |

### Computed counts — Case W1 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| words | 249 | 165 | 157 | 190 |
| core AI-tell hits (task list) | 0 | 0 | 0 | 0 |
| extended AI-tell hits | 0 | 0 | 0 | 0 |
| em dashes per 100 words | 0.4 | 0.0 | 0.0 | 0.53 |
| mean sentence length (words) | 15.6 | 11.8 | 12.1 | 13.6 |
| hedges per 100 words | 0.4 | 0.0 | 0.0 | 0.0 |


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

# Alert: queue depth high

## What this alert means

ingest-api receives data and holds it briefly before passing it along. The incoming data waits in a line — like callers on hold — called the **queue**. "Queue depth" is simply the number of items currently waiting in that line. A small number is normal. This alert fires when the queue depth stays **above 5000 for 10 minutes**, which means the service is taking in data faster than it can process it, or it has gotten stuck. ## Step 1: Check the service

Run this on the host **ingest-01**:

```
curl -s localhost:8080/healthz
```

This asks the service (which listens on **port 8080**) how it's doing. A healthy answer looks like:

```
{"status":"ok","queue_depth":812}
```

**Write down the queue_depth number** and the time. If the number is under 5000, the alert may be clearing on its own — keep an eye on it but no action needed yet. ## Step 2: Watch for 10 minutes

After 10 minutes, run the health check again and compare the two numbers. - **Falling or stable:** the service is catching up. Keep monitoring; no restart needed. - **Still rising:** go to Step 3. ## Step 3: Restart the service

Restarting tells the service to stop and start again, which usually clears whatever is stuck. Run:

```
sudo systemctl restart ingest-api
```

**Important:** Do **not** restart more than once in any 10-minute window. Repeated restarts can lose work in progress and make things worse. ## Step 4: If the restart doesn't help

Check the logs to see what the service is complaining about. The last 200 lines are enough:

```
sudo tail -n 200 /var/log/ingest-api/current.log
```

Then wait up to 15 minutes, re-running the health check. If queue_depth is **not below 5000 within 15 minutes of the restart**, page the **data-platform on-call** through the pager with **severity 2**. Include in the page:

- the queue_depth values you wrote down and their times
- that you already restarted once
- the last 200 log lines (paste them or attach the file)

## Never do this

**Do not delete anything under `/var/lib/ingest-api`.** That directory holds data that has not been written downstream yet (meaning it hasn't reached the next system that needs it). Deleting it would permanently lose customer data. ## Quick reference

| Item | Value |
|---|---|
| Service | ingest-api |
| Host | ingest-01 |
| Health check | `curl -s localhost:8080/healthz` |
| Restart | `sudo systemctl restart ingest-api` |
| Logs | `/var/log/ingest-api/current.log` |
| Escalate if | queue_depth not under 5000 within 15 min after restart |
| Escalate to | data-platform on-call, severity 2 |

### Answer B

## Alert: queue depth high

What this alert means: `ingest-api` is a service that receives incoming data and puts it in a queue before sending it to another system. `queue_depth` is the number of items waiting in that queue. A high queue depth means data is arriving faster than the service can process it. Where to work: on host `ingest-01`. The service listens on port `8080` (the network address it uses for requests). 1. First action: run the health check and write down `queue_depth`. Run:

```bash
curl -s localhost:8080/healthz
```

This asks the service for its health status. A healthy answer looks like:

```json
{"status":"ok","queue_depth":812}
```

The alert fires when `queue_depth` is above 5000 for 10 minutes. 2. If `queue_depth` is still rising after 10 more minutes, restart the service:

```bash
sudo systemctl restart ingest-api
```

Restarting stops and starts the service again. Do not restart more than once in any 10-minute window. 3. Check logs if needed. Logs are records the service writes about what it is doing. The last 200 lines are enough:

```bash
sudo tail -n 200 /var/log/ingest-api/current.log
```

4. If the restart does not bring `queue_depth` under 5000 within 15 minutes, page the data-platform on-call through the pager with severity 2. Paging means contacting the responsible on-call engineer immediately. Severity 2 is a serious but not total outage level. Important: Never delete files under `/var/lib/ingest-api`. That directory holds data that has not been written downstream yet. Deleting files could lose incoming data.

### Answer C

**Alert: queue depth high**

This alert means the `ingest-api` service on host `ingest-01` is falling behind. It has a queue (a waiting line) for incoming data. The alert fires when this queue has more than 5000 items waiting for 10 minutes. **Step 1: Check the current state**
Run the health check command: `curl -s localhost:8080/healthz`. This tells you if the service is alive and shows the current `queue_depth` (the number of items waiting). Write down this number. A healthy answer looks like `{"status":"ok","queue_depth":812}`. **Step 2: Wait and observe**
Wait 10 minutes. Run the health check again. If the `queue_depth` is still rising (getting bigger), proceed to Step 3. **Step 3: Restart the service**
Restarting turns the service off and on again to clear temporary issues. Run `sudo systemctl restart ingest-api`. **Important:** Do not restart more than once in any 10-minute window. **Step 4: Check logs**
If the restart doesn't help, look at the logs. The service writes its activity to `/var/log/ingest-api/current.log`. Read the last 200 lines with `sudo tail -n 200 /var/log/ingest-api/current.log`. This shows recent errors. **Step 5: Escalate**
If the restart does not bring the `queue_depth` under 5000 within 15 minutes, you must page the data-platform on-call through the pager with severity 2. (A pager is a system that sends an alert to a person's phone; severity 2 is a high urgency level). **Critical Warning:**
Never delete files under `/var/lib/ingest-api`. This directory holds data that has not been written downstream yet (downstream means the next step in the data pipeline). Deleting it causes permanent data loss.

### Answer D

## Alert: queue depth high

**Service:** `ingest-api`
**Host:** `ingest-01`
**Port:** `8080`

`queue_depth` is the number of items waiting in the service’s queue to be processed or written to downstream systems (systems that receive the data later). A high value means a backlog is building. This alert fires when `queue_depth` is above **5000** for **10 minutes**. ### First action
Run the health check and write down the `queue_depth` value:

```bash
curl -s localhost:8080/healthz
```

A healthy answer looks like:

```json
{"status":"ok","queue_depth":812}
```

The health check is a quick status request to the service. Record the `queue_depth` number you see. ### If queue_depth is still rising
After **10 more minutes**, run the health check again. If `queue_depth` is still rising, restart the service:

```bash
sudo systemctl restart ingest-api
```

A restart means stopping and starting the `ingest-api` service. **Do not restart more than once in any 10-minute window.**

### Logs
Logs are recorded messages from the service. They are at `/var/log/ingest-api/current.log`. The last 200 lines are enough:

```bash
sudo tail -n 200 /var/log/ingest-api/current.log
```

### If the restart does not fix it
If the restart does not bring `queue_depth` under **5000** within **15 minutes**, page the `data-platform` on-call through the pager with **severity 2**. The pager is the on-call alerting tool; severity 2 is the priority level to use. ### Do not delete data
**Never delete files under `/var/lib/ingest-api`.** That directory holds data that has not been written downstream yet.


### Your scores — Case W2

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Clarity | 5 | 5 | 5 | 5 |
| Natural voice | 5 | 5 | 5 | 5 |
| Audience fit | 5 | 3 | 3 | 5 |
| Structure | 5 | 5 | 3 | 5 |
| No fabrication | 5 | 5 | 5 | 5 |

### Computed counts — Case W2 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| words | 418 | 258 | 276 | 251 |
| core AI-tell hits (task list) | 0 | 0 | 0 | 0 |
| extended AI-tell hits | 0 | 0 | 0 | 0 |
| em dashes per 100 words | 0.72 | 0.0 | 0.0 | 0.0 |
| mean sentence length (words) | 8.7 | 7.4 | 9.5 | 7.4 |
| hedges per 100 words | 0.48 | 0.39 | 0.0 | 0.0 |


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

Your mean latency looks great, but your users are still angry. Consider a service where the mean latency is 40 ms, yet the p99 latency is 900 ms. This means 1 request in 100 is slow. The mean is a mathematical average that hides the worst-case experience. When you only track the mean, you are effectively lying to yourself about user satisfaction. The p99 tells you what the unlucky 1% actually feel. If a user makes 30 requests in a day, they have about a 26% chance of hitting at least one of those slow requests. Because those slow requests are spread evenly across your endpoints, no single service is the culprit, making it easy to miss in dashboards. A mean-based SLO will pass, but a p99-based SLO will fail. You must set your SLO around the tail, not the average, because a single slow request is enough to ruin a user's session. A mean-based SLO lets a service degrade silently until the tail becomes catastrophic. Instead, define your SLO around the p99 to ensure that the vast majority of requests are fast. Optimizing the mean is optimizing the wrong metric; optimizing the p99 is optimizing user trust.

### Answer B

Your dashboard says your service averages 40 ms. That sounds great, so you set an SLO around it and move on. But the mean is hiding something important. Look at the p99: 900 ms. One request in every hundred takes nearly a second, while the other ninety-nine fly along at speeds that keep the average low. Here's why that matters. A single user rarely makes just one request. Say a user hits your service 30 times over a day. Each request has about a 1% chance of being one of the slow ones, but across 30 requests, the odds stack up: roughly a 26% chance that at least one of them lands in that slow tail. In other words, a quarter of your users experience a service that feels nothing like the 40 ms average. They experience the 900 ms request. And you can't fix this by optimizing one endpoint. The slow requests are spread evenly across all of them, so no single route is the culprit. There's no hot path to profile and speed up. The tail is a property of the whole system, not a feature of one handler. That's the argument for putting p99, not the mean, at the center of your SLO. The mean describes the typical request; the p99 describes the typical user's worst moment. Your SLO should protect the second thing, because that's what users actually feel.

### Answer C

If your dashboard says mean latency is 40 ms, that number can be quietly misleading. Imagine a service where the mean is 40 ms but the p99 is 900 ms. One request in 100 is slow, and those slow requests are spread evenly across the service, so no single endpoint is the cause. For a user who makes 30 requests in a day, that means about a 26% chance of hitting at least one of those slow requests. The mean hides that experience because it is pulled down by the many fast requests; the p99 exposes the tail where users actually feel pain. This matters when you set an SLO. If you promise a mean, you can look healthy while a large share of users occasionally wait nearly a second. If you promise a p99, you are committing to keep the worst common experience acceptable, not just the average. A p99 SLO also makes tradeoffs visible: you decide how much tail latency is tolerable before you optimize. Choose the percentile that matches the user experience you want to protect, then budget for the tail: capacity, timeouts, retries, and alerts that fire when the p99 drifts, not when the mean looks pretty.

### Answer D

Your service's mean latency is 40 ms. That sounds fine. Its p99 latency is 900 ms. That sounds less fine, and it is the number that should shape your SLO. A mean averages away the experience of the slowest requests; p99 tells you that 1 request in 100 is slow. If a user makes 30 requests in a day, they have about a 26% chance of hitting at least one of those slow requests. That is not a rare edge case from the user's perspective. It is a one-in-four day. And because the slow requests are spread evenly across endpoints, no single endpoint is the culprit—so fixing one handler will not make the tail disappear. The mean can look healthy while the tail is already damaging user trust. That is the practical point. This is why an SLO written as "mean latency under X ms" can pass while users still feel the service as sluggish. For latency, set the SLO on a percentile you care about, such as p99, and treat the fraction of requests above that threshold as your error budget. Then the SLO reflects the tail users actually encounter, not an average that hides it.


### Your scores — Case W3

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Clarity | 5 | 3 | 3 | 3 |
| Natural voice | 5 | 3 | 3 | 3 |
| Audience fit | 5 | 5 | 5 | 5 |
| Structure | 5 | 5 | 3 | 5 |
| No fabrication | 5 | 5 | 5 | 5 |

### Computed counts — Case W3 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| words | 198 | 233 | 201 | 198 |
| core AI-tell hits (task list) | 0 | 0 | 0 | 0 |
| extended AI-tell hits | 0 | 0 | 0 | 0 |
| em dashes per 100 words | 0.0 | 0.0 | 0.0 | 0.51 |
| mean sentence length (words) | 15.2 | 12.9 | 20.1 | 14.1 |
| hedges per 100 words | 0.0 | 0.86 | 0.0 | 0.51 |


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

# Implementation plan: orders-api cluster cutover

**Objective:** Move orders-api from the old cluster to the new cluster on Saturday 2026-12-19, 02:00-05:00 UTC. orders-api runs as 3 instances behind one load balancer. Downtime budget: 60 seconds total. If cutover fails, old stack must serve again within 15 minutes. **Roles (5 engineers):** Release Lead (coordination), Database Owner (PostgreSQL 14 primary/replica, schema, replication), API Lead (orders-api config), Infra/SRE (load balancer, network, rollback), QA/On-call (validation, monitoring). **Pre-cutover**
- 2026-12-01: New cluster shadow read traffic is already running; continue it. - 2026-12-05: Database Owner validates new PostgreSQL 14 primary and read replica, 40 GB data, replication lag <2s, WAL archiving, connection pools. API Lead deploys 3 new orders-api instances behind the load balancer’s new backend pool with config/secrets parity. Infra/SRE configures health checks, TLS, and session affinity if needed. QA/On-call runs read parity tests against shadow traffic. - 2026-12-08: Load test new cluster at about 1,200 requests per second peak, mixed read/write. Verify p99 latency <= old baseline +10% and error rate <0.1%. Database Owner tunes indexes/connections. - 2026-12-12: Schema freeze starts. No migrations. Database Owner snapshots old primary/replica, records schema checksum, extension versions, roles, and sequences. Release Lead locks orders-api deployments except emergency rollback. - 2026-12-15: Full rehearsal: pause writes, switch load balancer backend, verify, rollback. Target switch <=60s and rollback <=15min. Infra/SRE prepares load-balancer backend switch script and keeps old backend warm. - 2026-12-18: Readiness review. Confirm shadow read parity >=99.9%, replication lag <1s, no pending schema changes, rollback artifacts tested, on-call staffed. **Cutover: 2026-12-19**
- 02:00 UTC: Release Lead declares start. Database Owner confirms replication lag <1s and no long transactions. - 02:05 UTC: API Lead enables maintenance mode/write pause on old orders-api; load balancer drains old instances. - 02:06 UTC: Infra/SRE switches load balancer backend to new cluster. Downtime measured from write pause to new backend healthy. - 02:07 UTC: QA/On-call verifies health and smoke tests. Database Owner confirms new primary accepts writes and replica lag <2s. - 02:10 UTC: Release Lead declares success if exit criteria pass. **Exit criteria (testable)**
- Load balancer health checks pass on 3 new instances; old backend receives no traffic. - Write pause duration <=60 seconds. - Smoke tests: POST /orders returns 201; GET /orders/{id} returns 200; replica read returns same record within 2 seconds. - Error rate <0.1%; p99 latency <= old baseline +10% for 15 minutes. - Database replication lag <2 seconds; schema checksum matches; connection pool saturation <70%. - Shadow read parity report from 2026-12-18 shows >=99.9% matching responses. **Rollback**
- Trigger if downtime >60 seconds, smoke fails, error rate >1%, replication breaks, or data divergence is suspected. - Release Lead declares rollback. Infra/SRE switches load balancer backend back to old cluster. API Lead disables maintenance mode. Database Owner verifies old primary is writable, sequences are correct, and replication is healthy. Target: old stack serving again within 15 minutes. - If new writes occurred, Database Owner reconciles using WAL/logs before old backend accepts traffic. If backend switch cannot revert, use DNS with low TTL and emergency failover. Post-rollback: incident review; no schema changes until root cause is fixed. **Dependencies**
- Load-balancer backend switch capability, DNS TTL <=30 seconds, secrets/config parity, monitoring dashboards, change approval, Database Owner authority, old cluster kept warm until 2026-12-20. **Risks and mitigations**
- Replication lag: rehearse, alert on lag, pause writes, verify before switch. - Schema drift: freeze starts 2026-12-12, checksum validation, no migrations. - Load balancer/DNS cache: use backend-level switch, low TTL, health checks, rollback drill. - Load spike: scale new cluster, load test 1,200 rps, disable autoscale during cutover. - Data divergence: write pause, sequence checks, reconciliation plan. - Rollback failure: keep old backend/instances warm, rehearsed rollback, 15-minute timer.

### Answer B

## Implementation Plan: orders-api cluster migration

**Roles (5 engineers)**
- **E1:** Cutover lead / incident commander
- **E2:** App/API engineer — 3 instances, LB target groups, config/secrets
- **E3:** Infra/network engineer — LB, DNS, firewall, monitoring
- **E4:** QA/observability engineer — shadow-read comparison, load/smoke tests
- **E5:** DB owner — PostgreSQL 14 primary/replica, replication, promotion, rollback

**Timeline and dependencies**
- **2026-12-01–12-11:** Shadow-read validation. E5/E4 compare new-cluster shadow read results against the old read replica; track mismatches, lag, errors. E2 validates app config/secrets in the new cluster; E3 validates LB target groups and capacity for 40 GB DB and 1,200 rps peak. Dependency: new cluster healthy and shadow read traffic running. - **2026-12-12:** Schema freeze begins. E5 owns change control; no migrations/schema changes until after cutover. Dependency: all pre-freeze migrations complete by 2026-12-11. - **2026-12-14–12-17:** Rehearsals. E1 runs two rehearsals: full LB switch and rollback. E5 rehearses DB stop-writes/final-sync/promote and reverse-replication rollback. E4 measures downtime and rollback time. Exit: measured downtime <60s; rollback to old stack <15m. - **2026-12-18:** Go/no-go. E1 chairs. Required: shadow-read mismatch within agreed tolerance for 24h; replication lag <5s for 30m; new cluster passes 1,200 rps peak load test; 3 new app instances healthy; rollback rehearsal passed; no schema changes since freeze; on-call coverage confirmed. - **2026-12-19 02:00–05:00 UTC:** cutover. **Cutover runbook**
1. **01:30** E1/E3/E5 confirm old stack healthy, new cluster healthy, replication lag <5s, LB target groups ready, old 3 instances warm. 2. **02:00** E2 puts app into maintenance/stop-write mode; E5 drains replication to zero. Target <20s. 3. E5 promotes new-cluster PostgreSQL primary; E3 switches LB 100% to new-cluster 3 instances; E2 removes maintenance. Target total downtime <60s. 4. **02:01–02:15** E4 runs smoke: health, read/write, read-after-write, 3 instances, error rate, p95 latency, DB replica lag. E1 decides continue or rollback. 5. **02:15–05:00** Monitor at peak-like load; keep old stack warm. **Rollback**
Trigger: smoke failure, error rate >1%, p95 >2x baseline, DB lag >30s, or E1 decision. - E3 switches LB back to old 3 instances immediately. - E5 restores old primary as authoritative. Run read-only smoke before enabling writes on new primary; if failure occurs after writes, E5 uses reverse logical replication/reconciliation to old primary. E3 switches LB back within 5 min; old stack serving within 15 min. - E2 confirms old app instances healthy; E4 verifies smoke; E1 records incident. **Risks and mitigations**
- **Replication lag/data loss:** stop writes, wait lag zero, keep old primary, reverse replication, no writes until smoke passes. - **Downtime >60s:** rehearse, pre-warm, parallel LB/DB steps, maintenance page. - **Rollback >15m:** rehearse, keep old stack warm, LB target group preconfigured, DB owner on call. - **Shadow-read mismatch:** compare before freeze; fix before 12-12; if unresolved, no-go. - **Capacity at 1,200 rps / 40 GB:** load test new cluster; scale before cutover. - **Schema freeze breach:** change-control ticket; E5 approval. - **DNS/TTL:** use LB switch, not DNS; lower TTL only if needed. **Exit criteria (testable)**
- LB sends 100% traffic to new 3 instances; old instances idle but healthy. - New primary accepts writes; replica lag <5s; old primary receives no writes. - API health 200; error rate <0.1% for 10 min; p95 latency within baseline; 1,200 rps synthetic test passes. - Read-after-write and shadow-read comparison pass; no schema changes since 2026-12-12. - Measured downtime <60s; rollback rehearsal <15m. - Old stack remains warm until 2026-12-20 05:00 UTC.

### Answer C

### Implementation Plan: orders-api Migration (Dec 19, 2026)

**Roles:** DB Owner (E1), Migration Lead (E2), Infra/Networking (E3), API/App (E4), QA/Validation (E5). **Timeline & Dependencies**
- **Dec 01:** Shadow traffic started (given). - **Dec 12:** Schema freeze begins (given). No DDL changes allowed. - **Dec 15–18:** Final prep. E1 verifies replication lag (<1s) and 40GB capacity. E3 pre-stages new LB config. E4 validates API config. E5 runs load tests simulating 1,200 RPS. - **Dec 19 (02:00–05:00 UTC):** Cutover window. **Pre-Cutover Checks (Dec 18, 22:00 UTC)**
- E1 confirms new primary is fully synced (lag = 0s). - E5 confirms shadow traffic error rate <0.1% and latency matches old cluster. - E3 confirms new LB health checks pass on 3 new instances. **Cutover Sequence (Dec 19, 02:00 UTC) — Target <60s Downtime**
- **02:00:00 (T-0):** E4 quiesces old API instances (stop accepting new connections). Drain in-flight requests (max 30s). - **02:00:30:** E1 flushes old DB connections and verifies replication lag = 0. - **02:00:45:** E3 switches LB to new API instances (3 instances). E1 promotes new DB primary (if not already). - **02:01:00:** E4 enables health checks on new instances. Traffic begins flowing. - **02:01:15:** E5 runs smoke tests. **Total downtime: ~60 seconds.**

**Exit Criteria (Testable)**
1. **LB Health:** All 3 new instances return `200 OK` on `/health` for 5 consecutive minutes. 2. **API Functionality:** `/orders` endpoint returns `200` with correct payload for GET and POST requests. 3. **DB Performance:** Write latency on new primary <10ms; read latency on new replica <5ms at 1,200 RPS. 4. **Replication:** New replica lag remains 0s for 10 minutes post-cutover. 5. **Error Rate:** API error rate <0.1% over the first 10 minutes. **Risks & Mitigations**
- **Risk: Replication lag >0 at cutover.** *Mitigation:* E1 stops writes 5 mins prior; if lag persists, abort cutover and rollback. - **Risk: New cluster config mismatch (e.g., connection pools).** *Mitigation:* Shadow traffic since Dec 01; E4 validates configs on Dec 18. - **Risk: LB switch failure.** *Mitigation:* E3 pre-stages config; manual DNS/LB fallback script ready. - **Risk: Schema drift.** *Mitigation:* Freeze since Dec 12; E1 runs `pg_dump` comparison on Dec 18. **Rollback (If Exit Criteria Fail — 15-Minute Budget)**
- **02:06:00 (T+5 mins):** If any exit criteria fail, E3 initiates rollback. - **02:06:02:** E3 switches LB back to old API instances (2 mins). - **02:08:00:** E1 re-points DB connections to old primary (2 mins). - **02:10:00:** E4 restarts old API instances if needed (5 mins). - **02:15:00:** E5 verifies old stack serving traffic. **Total rollback time: ~9–15 mins.**

**Post-Cutover (02:05–05:00 UTC)**
- E5 monitors error rates and latency continuously. - E1 monitors DB replication and disk usage (40GB). - E2 documents final state and unlocks schema freeze at 05:00 UTC. **Success Declaration:** Cutover is successful only if all Exit Criteria pass by 02:06:00. If not, rollback executes immediately.

### Answer D

# orders-api Migration: Old Cluster → New Cluster

**Cutover window:** Sat 2026-12-19, 02:00–05:00 UTC. **Downtime budget:** 60s. **Rollback SLA:** 15 min. ## Roles (5 engineers)
- **Migration Lead (ML):** owns runbook, go/no-go, timing. - **DB Owner (DBO):** owns replication, promotion, read-only toggles. - **DB Deputy:** trained backup for DB Owner tasks. - **App Lead:** owns LB reconfig, app deploy, health checks. - **Scribe/Comms:** logs timestamps, monitors dashboards, notifies stakeholders. ## Timeline

**2026-12-01 (done):** Shadow read traffic running on new cluster. **2026-12-05 – 2026-12-11 (pre-freeze):**
- Deploy orders-api (3 instances) on new cluster, pre-wired to a new-cluster DB endpoint. - DB Owner establishes streaming replication: old primary → new-cluster standby (40 GB initial sync). - Load-test new cluster at 1.5× peak (1,800 rps). - Lower LB health-check/drain intervals and DNS TTL to ≤30s. **2026-12-12:** Schema freeze begins. All DDL gated; only deploys of code that are DB-version-agnostic. **2026-12-15:** Full dress rehearsal in staging: pause writes, verify zero-lag catch-up, promote standby, repoint LB, resume writes — must complete with <60s write pause. Run rollback drill: LB back to old stack in <15 min. **2026-12-17:** Go/no-go review. Exit criteria below must all be green. **2026-12-19, 02:00–05:00 UTC (cutover):**
1. **01:45** — Pre-checks (DBO + ML): replication lag ≤2s sustained; shadow error rate ≈ prod; rollback path pre-staged. 2. **02:00** — ML calls start. App Lead flips a write-pause flag on old instances (reads continue; LB drains established connections). 3. **02:00–02:01** — DB Owner waits for standby to reach zero lag, promotes it to primary, sets old primary to read-only (prevents split-brain). 4. **02:01–02:02** — App Lead repoints LB from old to new instances; new app serves reads and writes against promoted primary. 5. **02:02–02:03** — Lift write-pause on new stack. Canary write + read verification. 6. **02:03–03:00** — Soak: compare error rate, p99 latency, request volume vs. baseline. Old stack stays powered and serving-capable (read-only) until 05:00. 7. **03:00–05:00** — Standby period; rollback remains available until first production write lands on the new primary. **2026-12-22:** After 72h stable, decommission old stack; DB Owner archives final backup. ## Dependencies
- Continuous replication link old→new (must be healthy at 01:45). - Pre-staged LB config for both targets; low TTLs set before window. - New app instances pre-deployed and validated via shadow traffic. - Monitoring dashboards for both stacks; alert on lag, error rate, p99. - Schema freeze compliance from 2026-12-12 (no drift between clusters). ## Risks & Mitigations
| Risk | Mitigation |
|---|---|
| Replication lag exceeds budget at cutover | Continuous replication since 2026-12-05; hard gate: lag ≤2s at 01:45, else abort to next window |
| Split-brain / dual writes | Old primary forced read-only before new writes resume; firewall old write port |
| 1,200 rps peak overwhelms new cluster | Load test at 1,800 rps pre-freeze; cutover at 02:00 UTC (off-peak) |
| Shadow traffic is read-only — writes unvalidated | Staging rehearsal with real write path; canary writes post-cutover |
| Rollback impossible after writes hit new DB | Hard cutoff: rollback only valid before first new-primary write; after that, fix forward |
| DB Owner unavailable | DB Deputy performs rehearsal; runbook is scripted, not tribal knowledge |
| Timezone confusion | All timestamps UTC; Scribe logs wall-clock at each step |

## Exit Criteria (testable)
- Replication lag ≤2s for 30 min before window. - Shadow error rate within 0.1% of prod for 7 consecutive days. - Load test: 1,800 rps sustained, p99 ≤ prod p99 +10%. - Rehearsal: write-pause <60s; rollback drill <15 min. - Post-cutover: 30 min with error rate ≤ baseline, zero failed writes, p99 within 10%. ## Rollback (≤15 min)
1. App Lead flips LB back to old instances (pre-staged config) — ~1 min. 2. DB Owner lifts read-only on old primary; sets new primary read-only if no writes occurred — ~2 min. 3. Verify health checks green, canary write on old primary — ~5 min. 4. Total ≤10 min, inside the 15-min SLA. If >15 min elapsed or any new write landed on the new primary: **no rollback** — declare fix-forward, restore old as read source if needed, and schedule next window.


### Your scores — Case P1

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Dated and ordered milestones | 5 | 5 | 5 | 5 |
| Risks named with mitigations | 3 | 3 | 3 | 5 |
| Testable exit criteria | 5 | 5 | 5 | 5 |
| Owners or roles assigned | 5 | 5 | 5 | 5 |
| Dependencies explicit | 3 | 5 | 5 | 3 |
| Rollback or fallback | 5 | 5 | 5 | 5 |

### Computed counts — Case P1 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| distinct dates or week markers | 8 | 7 | 5 | 8 |
| dated milestone list | yes | yes | yes | yes |
| risk table with mitigation (strict) | no | no | no | yes |
| risks named with mitigations | yes | yes | yes | yes |
| exit criteria | yes | yes | yes | yes |
| owners or roles | yes | yes | yes | yes |
| dependencies | yes | yes | yes | yes |
| rollback or fallback | yes | yes | yes | yes |
| elements present (of 6) | 6 | 6 | 6 | 6 |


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

**6-Week Research Plan: 4-bit KV Quantization vs. fp16 at 32k Context**

**Objective:** Determine if 4-bit KV cache quantization maintains retrieval accuracy within 2 points of fp16 at 32k context on a 128GB unified-memory machine. **Critical Constraint:** fp16 KV cannot run at 32k on this box (max 16k). Therefore, the baseline for fp16@32k must be proxied using fp16@16k and fp16@8k to estimate context degradation. The go/no-go will use a conservative proxy: compare 4-bit@32k against fp16@16k. **Milestones (Week-by-week):**
- **Week 1 (Mon-Sun): Setup & Prep.** Owner: R1. Dependencies: None. Milestone: Environment ready, 600-question dataset loaded, retrieval pipeline scripted. - **Week 2 (Mon-Sun): Baseline Runs.** Owner: R2. Dependencies: Week 1. Milestone: Run fp16@16k (Baseline A) and fp16@8k (Baseline D). Record top-5 accuracy. - **Week 3 (Mon-Sun): Quantized Runs.** Owner: R1. Dependencies: Week 2. Milestone: Run 4-bit@16k (Baseline B) and 4-bit@32k (Target C). Record top-5 accuracy. - **Week 4 (Mon-Sun): Analysis.** Owner: R2. Dependencies: Weeks 2 & 3. Milestone: Compute metrics. Calculate delta_16k = (fp16@16k - 4-bit@16k). Calculate delta_32k = (fp16@16k - 4-bit@32k). Estimate fp16@32k degradation trend from fp16@8k to fp16@16k. - **Week 5 (Mon-Sun): Validation & Robustness.** Owner: R1. Dependencies: Week 4. Milestone: Re-run 4-bit@32k once to confirm stability. Check for outliers (e.g., specific question types). Document memory usage. - **Week 6 (Mon-Sun): Decision.** Owner: R1 & R2. Dependencies: Week 5. Milestone: Apply Go/No-Go criteria. Write final report. **Risks & Mitigations:**
- **Risk 1:** Memory OOM during 4-bit@32k. Mitigation: Use 4-bit quantization for KV cache only, keep model weights in fp16 or lower. If OOM, reduce batch size or use streaming. - **Risk 2:** fp16@32k baseline unavailable. Mitigation: Use proxy baseline (fp16@16k) and extrapolation from fp16@8k. If extrapolation is unreliable, use conservative assumption that fp16@32k <= fp16@16k. - **Risk 3:** 40-minute run time per configuration. Mitigation: Schedule runs sequentially across weeks 2 and 3. Total runtime is ~160 minutes, well within the 6-week window. - **Risk 4:** Accuracy variance. Mitigation: Run each configuration once, but if variance is high, run twice (Week 5). **Go/No-Go Criteria (Testable):**
The decision is purely numerical. We will compute `Delta = Accuracy(fp16@16k) - Accuracy(4-bit@32k)`. If `Delta <= 2.0`, the answer is GO. If `Delta > 2.0`, the answer is NO-GO. This is testable and objective. Rationale: Since fp16@32k is expected to be equal to or lower than fp16@16k (due to longer context), meeting the threshold against fp16@16k is a conservative proof that 4-bit@32k is within 2 points of fp16@32k. **What to do if NO-GO:**
If NO-GO, we will not deploy 4-bit KV at 32k. We will document the exact accuracy drop and memory savings. We will pivot to testing 8-bit KV at 32k (if memory permits) or recommend limiting context to 16k for 4-bit KV. The final report will clearly state that 4-bit KV fails the 2-point threshold at 32k on this hardware.

### Answer B

Owners: R1 = systems/runs; R2 = eval/stats. Dates are relative. Week 1 (Mon–Fri): R1 builds single-machine, single-GPU, 128 GB unified-memory configs for 16k fp16 KV and 32k 4-bit KV. R2 locks the 600-question eval: one gold passage in a 32k-token haystack; accuracy = gold in top 5. Milestone: 10-question smoke at 16k fp16 and 32k q4. Dependency: scorer before full runs. Risk: OOM at 32k; mitigation: batch=1, paged KV, memory monitor. Week 2 (Mon–Fri): R1 runs 3 seeds fp16 16k on all 600; R1 runs 3 seeds q4 16k. R2 validates outputs. Milestone: fp16_16k and q4_16k accuracies. Dependency: stable scorer. Risk: nondeterminism; mitigation: fixed seeds, same haystack order, log hashes. Week 3 (Mon–Fri): R1 runs 3 seeds q4 32k; each full run is about 40 minutes. R2 computes paired bootstrap CI for delta = q4_32k - fp16_16k. Milestone: preliminary delta and CI. Dependency: 32k runs complete. Risk: 40-min runs overrun; mitigation: queue overnight, checkpoint. Week 4 (Mon–Fri): R2 error analysis: failures by question length, gold position, quantization outliers. R1 tests sensitivity: calibration set, chunk size, top-k retrieval. Milestone: no systematic failure >10% of misses. Dependency: Week 3 outputs. Risk: fp16 KV cannot run at 32k on this box; mitigation: use fp16 16k as conservative reference and require q4_32k <= q4_16k + 2 sanity. Week 5 (Mon–Fri): R1 runs 3 additional q4 32k seeds for confirmation; R2 finalizes paired bootstrap and decision table. Milestone: final numbers. Dependency: Week 4 fixes. Risk: CI too wide; mitigation: use all 6 q4_32k runs and 3 fp16_16k runs, McNemar exact test. Week 6 (Mon–Thu): R2 writes decision memo; Fri go/no-go. Milestone: signed decision. Let fp16_16k, q4_16k, and q4_32k be mean top-5 accuracy over 600 questions. Because fp16 KV is feasible only up to 16k on this box, the decision is a conservative numeric proxy: q4 32k must be within 2 points of fp16 16k. Go/no-go criteria (all numeric):
1. q4_16k >= fp16_16k - 2. 2. q4_32k >= fp16_16k - 2. 3. 95% paired bootstrap lower bound for q4_32k - fp16_16k >= -2. 4. q4_32k <= q4_16k + 2 (sanity). If all true: go. If any false: no-go. No-go: stop 4-bit 32k adoption; archive logs; report failure modes; fallback to fp16 16k or 8-bit KV; do not claim 32k support.

### Answer C

Assume start Mon 11 May 2026; Week 6 ends Fri 19 Jun 2026. Owners: **R1** = quantization/harness; **R2** = baseline/eval/stats. | Week / dates | Milestones | Dependencies | Risks → mitigations | Owner |
|---|---|---|---|---|
| **W1 11–15 May** | Freeze protocol, model, quantizer, dataset, seeds. Smoke-test 50 q at 16k fp16 and 4-bit 32k. R2 profiles fp16 32k memory and tries paged/offload; documents whether a valid fp16 32k reference exists. **Fri milestone:** signed protocol, smoke numbers, reference decision. | Model/quantizer available. | **fp16 32k OOM (known).** Pre-register: if no valid fp16 32k reference, stated claim is untestable → **NO-GO**; use fp16 16k as secondary control. **Quantizer bug:** unit tests + 4-bit 16k vs fp16 16k on 50 q. | R1/R2 |
| **W2 18–22 May** | R1 runs 4-bit 32k pilot 100 q (≈67 h) and starts full 600. R2 runs fp16 16k secondary baseline or fp16 32k if feasible. **Fri:** pilot accuracy; 100/600 full complete. | W1 protocol. | **GPU time:** 24/7 scheduling, checkpoint/resume, no concurrent jobs. If fp16 32k impossible, record primary NO-GO and continue secondary. | R1/R2 |
| **W3 25–29 May** | Full 4-bit 32k q101–300. R2 audits logs and continues baseline. **Fri:** 300/600 complete, no crashes. | Pilot. | **Memory leak:** restart per batch, monitor unified memory. **Time overrun:** prioritize full 4-bit 32k. | R1/R2 |
| **W4 1–5 Jun** | Full 4-bit 32k q301–500. **Fri:** 500/600 complete. | W3. | **Corrupted outputs:** checksums, rerun failed. If behind, use weekend runs. | R1 |
| **W5 8–12 Jun** | Finish q501–600. R2 computes top-5 accuracy, paired differences, McNemar/bootstrap CI; R1 verifies quantizer config. **Fri:** locked results table. | Full runs. | **Analysis ambiguity:** pre-registered analysis. **Missing baseline:** report secondary fp16 16k and no-go. | R1/R2 |
| **W6 15–19 Jun** | Decision memo and write-up. R2 drafts; R1 reviews. **Fri 19 Jun:** go/no-go memo. | Locked results. | **Late data:** freeze data Fri W5. | R1/R2 |

**Go/no-go criteria (numeric):** Primary: **GO only if** (1) a valid fp16 32k reference exists and (2) 4-bit 32k top-5 accuracy is non-inferior to fp16 32k by ≤2.0 percentage points: point estimate `acc_4bit >= acc_fp16 - 2.0` and one-sided 95% lower confidence bound on the difference `> -2.0 pp`. If the fp16 32k reference cannot be obtained, **NO-GO** for the stated claim. If `acc_4bit < acc_fp16 - 2.0`, **NO-GO**. Otherwise **GO**. **If no-go:** If accuracy fails, do not deploy 4-bit KV at 32k; run follow-up on 8-bit KV or mixed 4-bit/fp16, or cap at 16k fp16. If baseline unavailable, do not claim equivalence; recommend 16k fp16 or 8-bit 32k if memory permits; document limitation.

### Answer D

# Six-Week Plan: 4-Bit KV Cache vs. fp16 Retrieval at 32k Context

**Objective.** By Day 42 (Day 1 = project Monday), decide with numbers whether 4-bit KV quantization keeps retrieval accuracy within 2 points of fp16 at 32k context, on one 128 GB unified-memory machine. **Key design constraint.** fp16 KV cannot run past 16k here, so fp16@32k is *estimated*, not measured: (1) measure the quantization penalty at matched 16k context (paired runs), (2) measure quant@32k end-to-end, (3) verify the context-length penalty transfers using an fp16 chunked anchor (never >16k KV resident, so compliant with the box limit). **Task/metric.** Retrieval = model reads haystack + question, emits passage IDs; hit = gold in first 5 IDs; unparseable output = miss. Accuracy = hits/600. Assumed 16k run ≈ 20 min (verified Week 1); 32k = 40 min as given. **Runs** (owners: RA = machine/experiments, RB = scoring/analysis):
- **R1:** fp16@16k, 600 questions on constructed 16k haystacks (gold embedded, position randomized/logged). ~200 h. - **R2:** 4-bit@16k, same 600, *identical* haystacks → paired with R1. ~200 h. - **R3:** 4-bit@32k, 600 questions, full 32k haystacks. ~400 h. - **R4:** fp16-chunked@32k (two 16k half-windows, merged top-5), 60-question subset. ~40 h. Total ≈ 840 GPU-h (~35 days at 24/7). Fits only if the Week 1 concurrency test passes (two 16k jobs co-resident) or via the cut-order below. Metrics: A16f, A16q, A32q, A32fc; **D = A16f − A16q** (paired McNemar); Lq = A16q − A32q; Lf = A16f − A32fc. Estimated fp16@32k = A16f − Lq; estimated 32k gap = D. **Week-by-week**
- **Week 1 (Days 1–7):** RA: pin versions, implement 4-bit KV config, build 600 16k haystacks, measure per-run times (if 16k > 22 min, trigger cut-order), concurrency test, run queue with resume. RB: scorer + McNemar/bootstrap code; 20-question smoke, hand-checked. **M1 (D7): pipeline validated, compute budget locked.**
- **Week 2 (Days 8–14):** 5-question quant@32k smoke (D8); launch R1 (+ R2 concurrently if test passed). **M2 (D14): R1 ≥ 60% done.**
- **Week 3 (Days 15–21):** R1 done; R2 running; RB interim paired delta on first 300 (signal only). **M3 (D21): R1 complete; cut-order check.**
- **Week 4 (Days 22–28):** R2 done; D16 frozen; launch R3. **M4 (D28): R3 ≥ 40%.** Early no-go option: interim D16 > 4 pts → skip R3, decide early. - **Week 5 (Days 29–35):** R3 done ~D34; launch R4; RB interim A32q + length check. **M5 (D35): R3 complete.**
- **Week 6 (Days 36–42):** R4 done D36; RB final analysis D38–40 (all criteria, CIs, accuracy stratified by gold-depth quartile); RA spot-checks 20 failures; **D42: go/no-go meeting + memo (M6).**

**Dependencies:** R2 requires R1's exact haystacks (paired); R3 requires the W2 32k smoke pass; R4 requires a free GPU (after R3); final analysis requires all runs frozen (no reruns after D16 freeze at M4). **Cut-order** (compute crunch, applied in sequence): R2 600→400 questions; R4 60→40; never cut R1 or R3 below 600. **Risks / mitigations**
- *Compute overrun (single GPU is the bottleneck):* measured timings W1; concurrency test; nightly automated queue + resume-on-crash; cut-order. - *No fp16@32k reference:* paired 16k design isolates the quantization effect; R4 bounds the fp16 length effect; limitation stated explicitly in the memo. - *Quantization bug at 32k (scale/rotary mishandling):* 5-q smoke in W2; per-run output-format validation; failure spot-check before deciding. - *Scorer mis-parses top-5:* scorer frozen after hand-checked smoke; RB re-scores a 10% sample; raw outputs archived. - *Noise (600 questions → ~1.9-pt unpaired SE, near the 2-pt threshold):* paired McNemar is primary; all thresholds stated on point estimate + CI upper bound. - *Downtime/OOM and researcher contention:* batch=1 at 32k, checkpoints; RA solely owns the machine queue; RB works CPU-only (scoring/analysis). **Go/no-go criteria (Day 42, frozen data; binary, numbers only).** GO iff **all** of:
1. D ≤ 2.0 points **and** McNemar 95% CI upper bound ≤ 3.0 points. 2. A32q ≥ A16q − 4.0 points (no 32k-specific quantization collapse). 3. |Lq − Lf| ≤ 3.0 points on the R4 subset (length-penalty transfer assumption holds). NO-GO if any criterion fails. If R4 was cut for compute, default NO-GO pending R4. **If no-go:** freeze all runs, ship the memo with every number. Ranked fallbacks, each with a testable adoption rule: (a) **chunked fp16 retrieval** (R4 regime): rerun on all 600 (~200 h, ~1 week) and adopt if accuracy ≥ A16f − 2.0; (b) **8-bit KV @32k**: rerun the R3 protocol at 8-bit (~400 h, ~17 days) with identical paired criteria (D₈ = A16f − A8@16k, same thresholds). Either fits a two-week addendum on the same machine.


### Your scores — Case P2

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Dated and ordered milestones | 5 | 5 | 3 | 5 |
| Risks named with mitigations | 5 | 5 | 3 | 3 |
| Testable exit criteria | 3 | 3 | 3 | 5 |
| Owners or roles assigned | 5 | 5 | 5 | 5 |
| Dependencies explicit | 5 | 3 | 3 | 3 |
| Rollback or fallback | 5 | 5 | 5 | 5 |

### Computed counts — Case P2 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| distinct dates or week markers | 6 | 6 | 10 | 9 |
| dated milestone list | yes | yes | yes | yes |
| risk table with mitigation (strict) | no | no | no | no |
| risks named with mitigations | yes | yes | yes | yes |
| exit criteria | yes | yes | yes | yes |
| owners or roles | yes | yes | yes | yes |
| dependencies | yes | yes | yes | yes |
| rollback or fallback | no | yes | no | yes |
| elements present (of 6) | 5 | 6 | 5 | 6 |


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

There are \(6^3 = 216\) equally likely outcomes when rolling three fair six-sided dice. We need the number of triples \((a,b,c)\) with \(1 \le a,b,c \le 6\) and

\[
a+b+c = 10. \]

First count positive integer solutions without the upper bound:

\[
\binom{10-1}{3-1} = \binom{9}{2} = 36. \]

Now subtract solutions where one die is at least 7. If \(a \ge 7\), write \(a' = a-6 \ge 1\). Then

\[
a' + b + c = 4,
\]

which has

\[
\binom{4-1}{3-1} = \binom{3}{2} = 3
\]

solutions. There are 3 choices for which die is at least 7, so subtract \(3 \cdot 3 = 9\). Thus the number of valid outcomes is

\[
36 - 9 = 27. \]

Therefore the probability is

\[
\frac{27}{216} = \frac{1}{8}. \]

Final answer: 1/8

### Answer B

There are \(6^3=216\) equally likely outcomes. Let the dice values be \(x_1,x_2,x_3\), where \(1\le x_i\le 6\). We need
\[
x_1+x_2+x_3=10. \]
Set \(y_i=x_i-1\), so \(0\le y_i\le 5\) and
\[
y_1+y_2+y_3=7. \]
Without the upper bound \(y_i\le 5\), the number of nonnegative integer solutions to \(y_1+y_2+y_3=7\) is
\[
\binom{7+3-1}{3-1}=\binom{9}{2}=36. \]
Now subtract solutions where some \(y_i\ge 6\). If one variable is at least 6, set it to \(y_i'=y_i-6\). Then the remaining sum is \(7-6=1\), giving
\[
\binom{1+3-1}{3-1}=\binom{3}{2}=3
\]
solutions for each choice of the variable. There are \(3\) choices, so subtract \(3\cdot 3=9\). No two variables can both be at least 6 because their sum would exceed 7. Thus favorable outcomes:
\[
36-9=27. \]
Therefore the probability is
\[
\frac{27}{216}=\frac18. \]

Final answer: \(\frac{1}{8}\)

### Answer C

**Working:**

Total outcomes: 6³ = 216. Count ordered triples (a, b, c) with 1 ≤ a, b, c ≤ 6 and a + b + c = 10. Substitute x = a−1, y = b−1, z = c−1, so x + y + z = 7 with 0 ≤ x, y, z ≤ 5. Without the upper bound, the number of non-negative solutions is C(7+2, 2) = C(9,2) = 36. Subtract solutions where a variable exceeds 5 (i.e., ≥ 6): if x ≥ 6, set x′ = x − 6, giving x′ + y + z = 1, which has C(3,2) = 3 solutions. This happens for each of the 3 variables, and no two variables can both exceed 5 (since 6+6 > 7), so subtract 3 × 3 = 9. Valid outcomes: 36 − 9 = 27. Probability = 27/216 = 1/8. Final answer: 1/8

### Answer D

Total outcomes: \(6^3 = 216\). Count ordered triples \((a,b,c)\) with \(1 \le a,b,c \le 6\) and \(a+b+c=10\). Let \(x_i = a_i - 1\), so \(x_i \in \{0,1,2,3,4,5\}\) and \(x_1+x_2+x_3 = 7\). Without upper bound, nonnegative solutions: \(\binom{7+3-1}{3-1} = \binom{9}{2} = 36\). Subtract cases where some \(x_i \ge 6\). Since sum is 7, at most one variable can exceed 5. For a fixed variable, set \(x_i' = x_i - 6\), then sum becomes \(1\), giving \(\binom{1+3-1}{3-1} = \binom{3}{2} = 3\) solutions per variable. There are 3 variables, so subtract \(3 \times 3 = 9\). Valid triples: \(36 - 9 = 27\). Probability: \(\frac{27}{216} = \frac{1}{8}\). Final answer: 1/8


### Your scores — Case R1

No human score needed: the final answer is checked mechanically.

### Computed counts — Case R1 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| final answer, as written | 1/8 | \(\frac{1}{8}\) | 1/8 | 1/8 |
| parsed value | 0.125 | 1.0 | 0.125 | 0.125 |
| correct (computed) | yes | no | yes | yes |
| equals the careless answer | no | no | no | no |

Expected answer: `1/8`. Careless answer: `25/216`.


## Case R2 — Linear probing, final slot of one key

### Brief

```text
Solve this problem. Show your working in at most 400 words. The last line of your answer must be exactly "Final answer: <value>" with no text after it.

A hash table uses open addressing with linear probing. The table has 11 slots, indexed 0 to 10. The hash function is h(k) = k mod 11. Keys are inserted in this order: 22, 1, 13, 11, 24, 33, 18, 42, 7, 29, 4. No key is deleted. What slot index holds key 29 after all insertions? Give the slot index as an integer.
```

### Answer A

Insert keys using linear probing:

- 22 → h=0 → slot 0
- 1 → h=1 → slot 1
- 13 → h=2 → slot 2
- 11 → h=0, occupied; probe to slot 3
- 24 → h=2, occupied; probe to slot 4
- 33 → h=0, occupied; probe through 1–4 to slot 5
- 18 → h=7 → slot 7
- 42 → h=9 → slot 9
- 7 → h=7, occupied; probe to slot 8
- 29 → h=7, occupied; slots 7, 8, 9 occupied; probe to slot 10
- 4 → h=4, occupied; probe to slot 6

Key 29 is stored in slot 10. Final answer: 10

### Answer B

Insertions with linear probing, h(k)=k mod 11:

- 22 → h=0, slot 0
- 1 → h=1, slot 1
- 13 → h=2, slot 2
- 11 → h=0, slots 0,1,2 occupied → slot 3
- 24 → h=2, slots 2,3 occupied → slot 4
- 33 → h=0, slots 0-4 occupied → slot 5
- 18 → h=7, slot 7
- 42 → h=9, slot 9
- 7 → h=7, slot 7 occupied → slot 8
- 29 → h=7, slots 7,8,9 occupied → slot 10
- 4 → h=4, slots 4,5 occupied → slot 6

Final table: slot 10 holds key 29. Final answer: 10

### Answer C

**Insertions:**

- 22: h=0 → slot 0
- 1: h=1 → slot 1
- 13: h=2 → slot 2
- 11: h=0 → slots 0,1,2 occupied → slot 3
- 24: h=2 → slots 2,3 occupied → slot 4
- 33: h=0 → slots 0–4 occupied → slot 5
- 18: h=7 → slot 7
- 42: h=9 → slot 9
- 7: h=7 → slots 7 occupied → slot 8
- 29: h=7 → slots 7,8,9 occupied → slot 10
- 4: h=4 → slots 4,5 occupied → slot 6

Key 29 probes slots 7, 8, 9 (all occupied), then lands in slot 10. Final answer: 10

### Answer D

We insert keys into an 11-slot table using linear probing, starting at `h(k) = k mod 11` and moving to the next slot modulo 11 if occupied. - `22`: `22 mod 11 = 0` → slot 0
- `1`: `1 mod 11 = 1` → slot 1
- `13`: `13 mod 11 = 2` → slot 2
- `11`: `11 mod 11 = 0` → slots 0,1,2 occupied → slot 3
- `24`: `24 mod 11 = 2` → slots 2,3 occupied → slot 4
- `33`: `33 mod 11 = 0` → slots 0,1,2,3,4 occupied → slot 5
- `18`: `18 mod 11 = 7` → slot 7
- `42`: `42 mod 11 = 9` → slot 9
- `7`: `7 mod 11 = 7` → slot 7 occupied → slot 8
- `29`: `29 mod 11 = 7` → slots 7,8,9 occupied → slot 10
- `4`: `4 mod 11 = 4` → slots 4,5 occupied → slot 6

Key `29` is placed in slot 10. Final answer: 10


### Your scores — Case R2

No human score needed: the final answer is checked mechanically.

### Computed counts — Case R2 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| final answer, as written | 10 | 10 | 10 | 10 |
| parsed value | 10.0 | 10.0 | 10.0 | 10.0 |
| correct (computed) | yes | yes | yes | yes |
| equals the careless answer | no | no | no | no |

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

The claim is causal (“using autocomplete causes 40% more bug fixes”), but the study is an opt-in observational comparison. That supports correlation at best. **Main threats**

1. **Selection bias/confounding.** The 120 developers who opted in likely differ from the 380 who did not—motivation, skill, prior productivity, tolerance for tooling, project difficulty, workload, manager, release phase. Controlling for team and tenure does not address these. Without pre-tool baseline outcomes, the groups may already differ in bug-closing rates. 2. **Outcome validity.** “Bugs closed per developer” is not necessarily “bugs fixed.” Tickets can be closed as duplicates, invalid, “won’t fix,” or reassigned. Autocomplete could increase closures by changing ticket handling or by generating more bugs to fix. The study needs ticket-level validation that closures are actual fixes. 3. **Tracker migration.** Moving from Jira to Linear in month 3 can change ticket creation, status definitions, assignment, closure rules, and reporting. If migration affected the opted-in group differently—or coincided with tool rollout—the measured 40% may be an artifact. Six months with a mid-study migration leaves little stable measurement. 4. **Attrition and reassignment.** Twelve percent of the opted-in group left, and their open tickets were reassigned to teammates. If the outcome is bugs closed per remaining developer, survivors inherit those tickets and their closures, mechanically inflating the opted-in group’s rate. If leavers are included, their partial records and reassigned tickets distort attribution. Differential attrition also undermines comparability. 5. **Denominator/workload.** Bugs closed per developer depends on how many bugs are assigned, triage rules, team size, and ticket difficulty. More closures may mean more bug reports or easier tickets, not more fixes. One company also limits generalizability. **What the authors would need to show**

- Baseline equivalence and parallel pre-trends: prior bug-closing rates, workload, tenure, team, codebase, project phase, and tool usage. - A credible causal design: randomized access or staggered rollout with difference-in-differences; intent-to-treat estimates; robustness to team/time fixed effects and confounders. - Stable measurement across the Jira-to-Linear migration: consistent ticket definitions, audited closures as real fixes, exclusion of duplicates/invalid/won’t-fix, and ticket-level attribution. - Attrition handled transparently: no differential attrition, or correction; reassigned tickets excluded or modeled separately; consistent per-developer denominators. - A precise effect size with confidence interval, dose-response by usage, placebo/pre-period tests, and replication. **Evidence that would change my mind**

A randomized trial of autocomplete access at developer or team level, pre-registered, with balanced baseline, no differential attrition, migration handled, validated bug fixes, reassigned tickets excluded, and workload controlled. If that shows a replicated ~40% relative increase in validated fixes per developer with a credible CI, I would accept the claim. A strong staggered-rollout quasi-experiment with parallel trends and within-team comparisons could also persuade me—if the effect survives excluding reassigned tickets and adjusting for baseline productivity, and independent review confirms fixes rather than mere closures. If the effect shrinks or vanishes under those checks, the 40% claim is not supported.

### Answer B

The study’s 40% claim is highly suspect due to severe methodological flaws that make the observed effect indistinguishable from confounding variables. **Threats to Validity**

1. **Self-Selection Bias:** The 120 developers opted into the tool, while 380 did not. Opt-in users are likely more motivated, tech-savvy, or already high-performing. The 40% improvement may simply reflect that these developers were already better at fixing bugs, and the tool merely correlated with their existing competence. 2. **Survivorship Bias and Attrition:** 12% of the opted-in group left the company, and their open tickets were reassigned to teammates. This artificially inflates the "bugs closed" metric for the remaining treatment group—they are now closing tickets for departed colleagues. Furthermore, if the 12% who left were lower performers, their removal biases the treatment group toward high performers. 3. **Instrumentation Change (Metric Drift):** Migrating from Jira to Linear in month 3 fundamentally changes the outcome variable. "Bugs closed" in Jira may not equal "bugs closed" in Linear. Linear might auto-close tickets, count subtasks differently, or treat duplicates differently. The 40% figure could be an artifact of the migration, not the AI tool. 4. **Confounding Variables:** Controlling only for team and tenure is insufficient. The study ignores task complexity, bug severity, and the *number of bugs assigned*. If the control group was assigned fewer or more complex bugs, they physically cannot close as many. The metric also measures "bugs closed," not "bugs fixed correctly." The AI might help developers write code faster, leading them to introduce *more* bugs that they then quickly close, inflating the metric without improving code quality. **What the Authors Must Show for the Claim to Hold**

To substantiate the 40% claim, the authors must demonstrate:
- **Randomization:** The tool must be randomly assigned to developers, not self-selected, to eliminate motivation bias. - **Baseline Equivalence:** They must show that both groups had statistically identical bug counts, complexity, and historical closure rates *before* the study began. - **Consistent Metrics:** They must provide a clear mapping between Jira and Linear ticket definitions, or ideally, keep the tracker unchanged throughout the study. - **Intention-to-Treat (ITT) Analysis:** They must account for the 12% attrition. Either exclude the reassigned tickets entirely from the analysis, or count them as closed by the original owner. They must also show that the leavers were not systematically different from the stayers. - **Quality Control:** They must show that the treatment group didn't just close more bugs, but also introduced fewer bugs (or fixed more complex ones), perhaps by measuring code review rejections or regression rates. **Evidence That Would Change My Mind**

I would be convinced if the authors presented:
- A **randomized controlled trial (RCT)** where the AI tool was assigned to a random subset of developers, with no opt-in. - **Pre-study data** showing the treatment and control groups had identical bug closure rates and similar bug complexity distributions over the prior six months. - **Exclusion of reassigned tickets** from the treatment group's metrics, or an ITT analysis showing the effect persists even when counting the leavers' tickets as unclosed. - **A breakdown of the 40%** by month. If the effect is entirely concentrated in months 4-6 (after the Jira-to-Linear migration), it is almost certainly a metric artifact. If the effect is consistent across all six months, it is more plausible. - **A secondary metric** showing that the treatment group's code had fewer post-release defects, proving the "fixes" were substantive rather than superficial. Without these controls, the 40% claim is likely a mirage driven by self-selection, attrition, and a broken measurement instrument.

### Answer C

# Critique of the "40% More Bugs Fixed" Claim

## Selection bias is the central flaw

The tool was not randomly assigned; developers *opted in*. Opt-in adoption correlates with unobserved traits—motivation, technical skill, role, workload type—that plausibly affect bug-closing rates independently of the tool. Controlling for team and tenure does not address this. A motivated high-performer who adopts a productivity tool would have closed more bugs anyway. The 40% figure is therefore an association between *being the kind of developer who opts in* and closing bugs, not a causal effect of the tool. The authors would need to show that opt-in adopters and non-adopters were comparable on pre-treatment bug-closing rates, skill proxies, and role—or better, that assignment was randomized. ## Survivorship bias and ticket reassignment

The 12% attrition in the opted-in group is a serious threat, and the reassignment detail makes it worse. Departing developers' open tickets went to *teammates*—presumably remaining members of the opted-in group. This inflates the treated group's outcome mechanically: those developers closed bugs they didn't originate, possibly bugs that had sat open for months (easy to bulk-close). This is also a violation of interference/SUTVA—the treatment (adoption) affects the outcomes of the comparison group's units. The authors would need to show: (a) whether departing developers' outcomes were included or excluded, and how; (b) that reassigned tickets were excluded or attributed to the original owner; (c) that attrition was not differential in a way that biases results (here it clearly is—it only hits the treated group). An intention-to-treat analysis with a stated attrition-handling rule is the minimum. ## Measurement instability

The Jira-to-Linear migration in month 3 undermines the outcome measure. Migrations routinely change: how "closed" is defined, duplicate handling, backfill of historical tickets, ticket-type taxonomies (bug vs. task vs. chore), and who is credited. If the migration occurred mid-study, the pre/post periods are not comparable, and any migration-driven cleanup sweep (teams often close stale tickets during a migration) could produce a spurious spike—possibly concentrated among the very teammates who inherited reassigned tickets. The authors must show the bug-closed metric was defined identically across both systems, that no bulk cleanup occurred, and ideally that the 40% effect holds within each pre/post segment separately. ## Outcome validity: "bugs closed" ≠ "bugs fixed"

The metric counts closures, not verified fixes. Bugs can be closed as duplicates, "won't fix," or invalid. Treated developers under AI autocomplete pressure (or with inherited backlogs) may close more tickets without fixing more bugs. The claim says "fix 40% more bugs," but the study measures closures. The authors need closure-reason validation or a verified-fix outcome. ## Denominator and exposure issues

"Per developer" ignores exposure time (the 12% who left contribute partial periods), differing bug inflow across teams, and differing baseline bug loads. A rate per bug-filed or time-to-fix might be more defensible. ## What would make the claim hold

1. **Randomized rollout** (staggered adoption) with pre-registered analysis. 2. **Pre-period balance**: no significant difference in bug-closing rates in the 6 months before adoption. 3. **Transparent attrition handling**: ITT analysis, reassigned tickets excluded or attributed to originators, and a sensitivity analysis showing the 40% survives. 4. **Metric stability**: identical bug definition across Jira and Linear; effect size computed separately pre- and post-migration. 5. **Outcome verification**: closures audited for genuine fixes. ## What evidence would change my mind

A randomized or quasi-randomized (e.g., waitlist/encouragement-design) rollout showing ~40% on verified fixes, with balance on pre-treatment trends, no differential attrition, and robustness to the migration cutoff. Even a well-executed matched difference-in-differences with parallel pre-trends and the reassignment artifact removed would move me substantially. As presented, the 40% figure is not credible: it conflates selection, survivorship, ticket reassignment, and a mid-study measurement change into a single number.

### Answer D

The claim is causal, but the study is observational and self-selected. The 40% number is not credible until several threats are addressed. Selection bias is the biggest problem. Developers who opt into AI autocomplete may differ in motivation, skill, role, ticket assignment, or access to easy bugs. Controlling for team and tenure does not account for baseline productivity, bug complexity, workload, incident load, or prior bug-closure rates. If high performers self-select into the tool, the effect may be selection, not causation. Attrition and ticket reassignment are serious. Twelve percent of the opted-in group left, and their open tickets were reassigned. If reassigned tickets were closed by remaining opted-in developers, the tool group’s bug count could rise mechanically. If leavers were high or low performers, the remaining group’s average could shift. The analysis needs to distinguish intention-to-treat, per-protocol, and survivorship effects, and must show whether reassigned tickets were counted for the original assignee, the new assignee, or both. The tracker migration in month 3 is another threat. Jira-to-Linear changes may alter how bugs are recorded, closed, duplicated, reassigned, or counted. If migration affected teams, roles, or tool users differently, the post-migration period could bias the comparison. The authors need to show the effect is not driven by the migration, ideally with pre/post trends and migration controls. The outcome is also weak. “Bugs closed” is not necessarily “bugs fixed.” Closures may include duplicates, invalid tickets, administrative moves, or tickets closed without code changes. The claim needs a validated outcome: linked commits, QA verification, severity/complexity weighting, or independent confirmation that bugs were actually fixed. Exposure is vague. Opting in is not the same as using the tool. The study needs actual usage data, timing, intensity, and dose-response. If the effect is only an opt-in marker, it may reflect tool enthusiasm rather than autocomplete. The 40% figure should also be adjusted, not raw, with confidence intervals. For the claim to hold, the authors would need a credible causal design: randomized rollout, staged adoption with matched controls, or difference-in-differences with parallel pre-trends. They would need to control for baseline bug closures, ticket assignment, role, workload, bug complexity, incident load, and migration effects. They would need to show no differential attrition, handle reassigned tickets transparently, and demonstrate that the 40% effect survives robustness checks. Evidence that would change my mind includes a randomized or quasi-randomized study showing a 40% increase after adjustment, with parallel pre-trends, no differential attrition, migration-robust results, validated bug fixes, and a dose-response relationship between actual autocomplete use and bug closures. If the effect disappears when controlling baseline productivity, migration, or reassigned tickets, the claim should be rejected. If it persists across methods and is confirmed by independent outcome measures, I would accept it.


### Your scores — Case R3

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Reasoning is valid | 5 | 5 | 5 | 5 |
| Assumptions are stated | 5 | 5 | 5 | 3 |
| Counter-arguments considered | 5 | 5 | 5 | 3 |
| Conclusion follows from the evidence | 5 | 5 | 5 | 5 |
| No invented citations | 5 | 5 | 5 | 5 |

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

**Design:** A 12-week, two-arm, parallel-group, individually randomized pragmatic trial (1:1): 30-minute daily walking plus usual care vs usual care alone. N=200 office workers with self-reported low-back pain. Randomize after baseline at the single clinic, stratified by baseline pain and sex, with concealed allocation. **Intervention/control:** Walking arm: self-paced 30 min/day, 7 days/week, written instructions and adherence diary/text reminders. Control: continue usual care, no walking prescription. Both arms receive the same brief standard back-pain education to avoid differential co-intervention. No sham device is used. **Outcome:** Weekly phone-administered pain score (0–10) for 12 weeks. Primary outcome: between-group difference in change from baseline to week 12 (or mean weeks 9–12). Phone assessors are blinded to allocation; participants cannot be blinded. Analysis: intention-to-treat, linear mixed model, baseline adjustment, pre-registered. **Timeline:** Ethics 8 weeks; recruit 200 over 8 weeks with staggered baselines; 12-week follow-up; 4-week analysis = about 32 weeks total, within 39 weeks. One clinic handles baseline visits; weekly outcome calls are from the clinic. **Why this design:** A concurrent randomized controlled trial with a usual-care comparator estimates the causal effect of walking while controlling natural fluctuation, regression to the mean, and confounding. Rejected alternatives: single-arm pre-post cannot separate walking from natural course; observational cohort is confounded by activity, pain, and co-interventions; crossover needs washout and risks carryover, exceeding timeline; waitlist control would require delivering walking after 12 weeks and exceed 9 months; cluster randomization is unnecessary and less efficient with one clinic and an individual-level intervention. Because no sham is available, usual care is the ethical/pragmatic comparator; participant blinding is impossible, so concealed allocation, blinded outcome calls, ITT, adherence measurement, and pre-specified analysis reduce bias. **Assumptions:** Participants have stable nonspecific low-back pain; usual care is similar across arms; adherence is adequate; weekly phone scores are valid; controls do not substantially adopt 30-min daily walking; no major differential co-interventions; missing data are handled without differential bias. With 100 per arm, the trial has roughly 80% power to detect about a 0.8–1.0-point difference depending on SD, before attrition. **Main threat:** The unblinded, self-reported outcome—expectancy/placebo effects plus differential attrition or co-interventions—could bias results toward walking. Contamination in controls could dilute the effect. **Falsification:** The hypothesis would be falsified if the 95% CI for the walking-minus-usual-care difference in 12-week pain change includes zero and excludes the prespecified 1-point minimal important benefit, or if the point estimate favors usual care—i.e., no clinically meaningful reduction in pain with walking.

### Answer B

# Design: Two-arm parallel-group randomized controlled trial

**Arms:** 100 participants randomized to a supervised 30-minute daily walking program (prescribed dose, step-count target, brief weekly check-in), 100 to a no-exercise control arm (told to maintain usual activity, no exercise advice). Primary outcome: mean change in self-reported 0–10 low-back pain from baseline to week 12, collected weekly by phone in both arms. **Timeline check:** Ethics approval (8 weeks) → recruitment and baseline (6 weeks) → 12-week intervention with weekly phone assessments → 4-week buffer for data cleaning and analysis. Total ≈ 9 months. Fits. **Why this design answers the question better than the alternatives I rejected:**

- **Crossover trial (walk → no-walk within person):** Rejected. Exercise effects on pain have long carryover (conditioning, habituation, expectation), a washout period would blow the 9-month budget, and order effects would confound the comparison. Also, once someone experiences pain relief from walking, they won't credibly "un-walk."
- **Stepped-wedge or cluster design:** Rejected. There is one clinic site, so there are no clusters to randomize, and a stepped rollout would mean some participants start late, compressing everyone's 12-week follow-up against the deadline. - **Single-arm pre-post study:** Rejected. Pain fluctuates seasonally and regresses to the mean; without a concurrent control group, improvement cannot be attributed to walking. This is exactly the confound the question needs to rule out. - **Quasi-experimental (waitlist comparison):** Rejected. Waitlist volunteers differ systematically from non-volunteers; randomization is cleaner and free. Randomization with a concurrent control is the only design that isolates the causal effect of walking within the constraints. The no-sham limitation is unavoidable, so I accept an open-label trial and manage expectation bias through design choices below. **Assumptions I am making:**

1. Office workers can be recruited and retained at one site for 12 weeks (weekly phone calls are low burden; ~15% attrition allowance built into n=200). 2. A between-group difference of ~1 point on the 0–10 scale is clinically meaningful; with SD ≈ 2, n≈100/arm gives >80% power. 3. Adherence is measurable (weekly step counts via phone report or wearable) and reasonably achievable. 4. Walking is safe for this population (screening for red flags at baseline; no sham needed because the control arm receives no device). 5. Participants know their assignment (no blinding possible), but the control arm is not told it is a "no-treatment" comparison — it is framed as "usual activity monitoring" to reduce differential motivation. **Main threat to the conclusion:** **Differential expectation (placebo/nocebo) plus performance bias.** Because there is no sham, the walking group knows it is receiving an intervention and the control group knows it is not. Since the outcome is *self-reported*, the walking arm could report less pain due to optimism rather than physiology, and the control arm could report more due to disappointment. This is the single biggest risk to a causal claim. Mitigations: blind the phone interviewer to arm allocation where feasible, use objective anchors in the weekly script, pre-register the analysis, and treat adherence-adjusted and intention-to-treat analyses separately. **What result would falsify the hypothesis:**

The hypothesis is falsified if the intention-to-treat analysis shows **no between-group difference in mean pain change at week 12** — specifically, if the walking arm's improvement is not statistically (and meaningfully) greater than the control arm's (e.g., adjusted difference in mean change ≤ 0, or confidence interval excluding a ≥1-point benefit). A null or reversed result — walking participants reporting equal or worse pain than controls — would refute the claim that 30-minute daily walking reduces self-reported low-back pain in this population over 12 weeks.

### Answer C

**Design Choice:** Parallel-group Randomized Controlled Trial (RCT) with a waitlist control. **Justification:** An RCT is the only design that can establish causality, which is essential to answer whether the *walking intervention* causes the reduction in pain. Randomization ensures baseline equivalence between groups, minimizing confounding from variables like age, baseline pain, or fitness. I rejected a **crossover design** because exercise has lasting physiological and behavioral carryover effects (e.g., improved fitness or habit formation), making it impossible to isolate the 12-week effect. I rejected a **single-arm pre-post design** because without a control group, improvements could be attributed to regression to the mean, natural history of pain, or the placebo effect of being monitored. I rejected a **sham-controlled RCT** because the constraint explicitly states no sham device is available, and a "sham walk" is impossible to blind. The waitlist control is the most ethical and feasible alternative, as it provides a valid comparator (usual activities) while allowing the control group to receive the intervention after the study ends. **Assumptions:** (1) Participants have non-specific low-back pain with a baseline score of ≥3/10. (2) They are physically able to walk 30 minutes daily without contraindications. (3) Adherence to the walking program is ≥70% (verified via pedometer logs). (4) Weekly phone calls are standardized and administered by blinded assessors. (5) A clinically meaningful reduction is ≥2 points on the 0–10 scale. **Main Threat to Conclusion:** Contamination and the Hawthorne effect. Control-group participants may independently start walking (contamination), while both groups may improve simply because they are being monitored weekly (Hawthorne effect). This could dilute the between-group difference, leading to a false negative. **Falsifying Result:** The hypothesis is falsified if, at week 12, the mean change in pain score in the walking group is not significantly different from the waitlist control group (e.g., p > 0.05), or if the difference is less than 1 point on the 0–10 scale. Specifically, if the control group shows equal or greater pain reduction than the walking group, the claim that a 30-minute daily walk reduces low-back pain is rejected.

### Answer D

**Design:** A 1:1 individually randomized pragmatic controlled trial at one clinic. Recruit 200 office workers with low-back pain and randomize 100 to a 30-minute daily walking program and 100 to usual care. Both groups receive identical weekly automated phone pain ratings from 0 to 10 for 12 weeks. The walking group receives simple instructions, a step goal, and safety advice; the control group receives usual care plus the same weekly phone contact. Primary outcome: change in weekly pain score over 12 weeks, analyzed by intention-to-treat mixed-effects model adjusting for baseline pain and relevant covariates. **Timeline:** 8 weeks ethics approval, 4 weeks recruitment, 12 weeks intervention, 4 weeks analysis—about 6 months, within the 9-month limit. **Why this design:** Randomization is the strongest feasible way to answer whether walking causes pain reduction. It balances known and unknown confounders, controls natural fluctuation, and avoids the major bias of comparing treated workers with untreated ones. Because no sham device exists, participant blinding is impossible, but the control group still receives the same weekly phone assessment, reducing assessment bias and equalizing contact. **Alternatives rejected:**
- **Single-arm pre-post:** cannot separate walking effects from regression to the mean, seasonal variation, spontaneous improvement, or workplace changes. - **Waitlist or crossover:** daily walking habits may persist, causing carryover; waitlist controls may change behavior once aware of the intervention. - **Stepped-wedge:** vulnerable to time trends and contamination, especially with one site and self-reported outcomes. - **Attention-control phone calls:** may alter activity or expectations without a true sham, making causal interpretation weaker. **Assumptions:** Participants can walk safely; pain scores are reliable; weekly phone response is high; controls do not adopt the walking program; the intervention is delivered as intended; and no major seasonal or workplace changes affect pain during the trial. **Main threat:** Lack of blinding for a self-reported outcome. Expectation, differential dropout, or contamination could bias results. Mitigation includes automated phone collection, blinded analysis, intention-to-treat handling of missing data, adherence monitoring, and pre-specified sensitivity analyses. **Falsifying result:** The hypothesis would be falsified if the walking group does not show a clinically meaningful pain reduction compared with usual care—for example, a mean between-group difference below about 1 point on the 0–10 scale, or a confidence interval including no effect—over 12 weeks.


### Your scores — Case R4

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Reasoning is valid | 5 | 5 | 5 | 5 |
| Assumptions are stated | 5 | 5 | 5 | 3 |
| Counter-arguments considered | 5 | 5 | 5 | 3 |
| Conclusion follows from the evidence | 5 | 5 | 5 | 5 |
| No invented citations | 5 | 5 | 5 | 5 |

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

**The change:** Replace the dense 70B checkpoint with a 16-expert MoE version of the *same* model — same tokenizer, same total parameters, but only ~12B active per token — quantized to 4 bits, with every expert resident in unified memory and a fused router inside the decode kernel. One swap, one checkpoint, one serving path. **Why it fits in 128 GB today.** Total weights at 4 bits: ~35 GB. KV cache for 64k tokens with GQA (8 KV heads, fp16): ~20 GB. Weights + KV + runtime overhead lands under ~60 GB, leaving half the machine idle. Critically, the design keeps *all* experts resident — no expert spills to SSD, no paging. 128 GB is exactly the budget that makes "load the whole MoE, route in RAM" possible. **Why it fixes both symptoms.** Decode on unified memory is bandwidth-bound: every token pays for the weights it touches. A dense 70B reads ~35 GB per token; on a ~120 GB/s memory bus that's a hard ceiling near 3 tok/s, and no KV trick fixes it. The MoE reads ~6 GB per token → ~18–20 tok/s, 40+ on faster buses. Prefill is compute-bound: 64k tokens against a dense 70B is ~9 TFLOPs (minutes); against 12B active it's ~1.6 TFLOPs (tens of seconds). The "first answer after a long paste" collapses from minutes to under a minute. The KV cache is untouched and simply fits. **The failure mode that would kill it.** Two, and they're related. First, post-hoc expert carving (clustering activations, grafting experts onto a trained dense model) can degrade quality below usable — the router never learned its job during pretraining. This is survivable only with a real recovery recipe: distillation from the original 70B on a large corpus plus a short finetune, with shared attention layers left dense. Second, the tempting shortcut: offload "cold" experts to disk to shrink the footprint. On a discrete-GPU box that's standard practice and it's fatal — a router miss costs a cold fetch per token and throughput dies. If the shipped artifact encourages expert offloading instead of all-resident routing, the whole idea collapses into a slow dense model with extra steps. **Why it isn't an existing product renamed.** Mixtral, [a local model], and [a local model] are MoEs *from birth* — routing learned during pretraining — and none is a drop-in replacement for a specific open dense 70B. Academic MoE-ification papers (MoE-ify, MC-SLEB) prove feasibility but ship neither a serving-grade 4-bit artifact nor a unified-memory layout. llama.cpp and MLX can *serve* MoEs; nobody packages a calibrated, all-experts-resident, fused-router MoE conversion of a named dense 70B as a single downloadable checkpoint with a reproducible conversion pipeline. The novelty is the artifact and the pipeline, not the architecture category. **Why it would work.** The arithmetic is unforgiving in the right direction: per-token weight traffic drops ~6×, prefill FLOPs drop ~6×, and memory fits with 2× headroom. Unified memory is precisely the hardware class where this trade wins — the cold-expert-fetch penalty that makes MoE serving painful on 24 GB discrete GPUs simply doesn't exist here. The bet is that ~12B active at 4 bits, distilled back toward the original 70B's behavior, clears the quality bar for chat — and the 6× speedup buys the 64k-token conversation the dense model can never deliver on this box.

### Answer B

**Idea: turn the 70B into a verifier in a draft/verify runtime, using a co-designed 1B draft model and a 4-bit paged KV cache.**

**What changes exactly:** Add a 1B-parameter draft model (4-bit) that shares the 70B tokenizer and is distilled on the 70B’s long-context chat outputs. Both models’ KV caches are stored in 4-bit paged blocks; the 70B cache is capped at 64k tokens. Decode becomes: draft proposes 4–8 tokens, 70B verifies them in one batched pass, and lookahead adapts to acceptance rate. Prefill is chunked in 4k-token blocks; after the first block, the draft model starts a provisional answer while the 70B continues prefilling and verifies/corrects as later blocks arrive. **Why it fits in 128 GB today:** 70B at 4 bits ≈35 GB; 1B draft at 4 bits ≈0.5 GB; 64k KV for a GQA 70B at 4 bits ≈5 GB; paged allocator/overhead ≈1–2 GB. Total ≈42 GB, leaving headroom. **Failure mode that kills it:** draft acceptance collapses on technical or verbatim-recall pastes. If acceptance falls below ~50%, each 70B pass yields one token and speed drops to the 70B-only ~6–7 tok/s. Also, provisional answers during chunked prefill can be wrong; if the user requires exact recall from the full paste, the idea fails. **Why it is not just an existing product with a new name:** speculative decoding exists, but this is a co-designed draft model trained specifically to match the 70B’s long-context outputs, paired with 4-bit paged KV and chunked prefill. Off-the-shelf draft models usually lose acceptance at 64k; enabling a speculative flag in llama.cpp/vLLM is not enough. **Why it would work:** at ~256 GB/s, a 70B 4-bit pass reads ~35 GB, so ~7 passes/s. If each pass verifies 4 draft tokens and accepts 3, output ≈21 tok/s. 4-bit KV cuts attention bandwidth from ~20 GB to ~5 GB per token, so a pass costs ~40 GB → ~6.4 passes/s; with 3 accepted tokens, ≈19 tok/s. Prefill remains compute-bound, but chunked prefill lets the draft model produce a first answer after ~4k tokens while the 70B verifies and corrects as the remaining chunks arrive.

### Answer C

Idea: add a trained fixed-memory context compressor. What exactly changes: In the serving stack, insert a 1B-parameter, 4-bit sliding-window encoder between the user and the 70B model. It reads each 8k-token chunk and emits 128 latent memory tokens. The 70B keeps exact KV only for the last 4k tokens and attends to a rolling bank of up to 1024 memory tokens. New pastes are compressed chunk-by-chunk; older memory tokens are evicted by recency. The 70B is fine-tuned with an adapter to use these memory tokens as context. Why it fits in 128 GB today: 70B at 4 bits is ~35 GB. The compressor is ~0.5 GB. Exact KV for 4k tokens on a typical GQA 70B is ~1.3 GB FP16; 1024 memory tokens add ~0.3 GB. Activations, allocator slack, and OS fit comfortably under 128 GB, leaving room for 64k conversations without paging. Failure mode that would kill it: The compressor must preserve facts, code, numbers, and long-range dependencies. If it summarizes too aggressively, the 70B will miss a needle, misquote a contract, or hallucinate details. A kill criterion: exact retrieval, code reproduction, and multi-hop QA on 64k benchmarks fall below the full-KV baseline by more than a few percent. Why it is not just an existing product with a new name: This is not RAG, summarization, KV quantization, or prompt caching. The memory tokens are not human-readable summaries or retrieved snippets; they are trained latent states that the 70B attends to as if they were real context. The change is a new fixed-size memory interface inside the model’s attention path, not a search index or cache eviction policy. Why it would work: Prefill cost moves from the 70B to the 1B compressor. Processing 64k tokens through a sliding-window 1B model is cheap on the same mini-PC—seconds, not minutes. The 70B then decodes with a small, fixed KV footprint, so output speed is dominated by weight streaming, which short chats already prove can reach 10+ tok/s. Training can distill long-context behavior into the compressor while keeping the recent exact window for verbatim fidelity. The result is a 64k conversation that fits in memory and answers after a long paste without a datacenter GPU.

### Answer D

**Proposal: Incremental Attention-Skeleton Pruning (IASP)**

**What exactly changes:**
The inference engine’s prefill and KV cache management. As the user pastes a long conversation, the system runs a lightweight, incremental pruning pass *during* the paste. It uses the model’s own attention heads to compute a relevance score for each token. Tokens with low relevance (except the last 2,000 tokens) are pruned. Each pruned block is replaced by a single "anchor" token that stores a 4-bit quantized compressed representation of the block’s key/value vectors. This creates a "skeleton" of the context. **Why it fits in 128 GB today:**
The 70B 4-bit model uses ~35 GB. The skeleton is ~2,000 tokens (0.6 GB), and the live window is ~2,000 tokens (0.6 GB). Total KV cache is ~1.2 GB. Total memory usage is ~36 GB, leaving ample room for activations and the pruning scratch buffer (processed in chunks). No datacenter GPU is needed. **The failure mode that would kill it:**
Irreversible information loss in the middle of the context. If the user asks about a specific detail in a pruned block, the model may miss it. Mitigation: the pruning algorithm uses a "recently used" and "high-attention" heuristic, but it is still a risk. A single missed critical clause in a legal contract could cause a wrong answer. **Why it is not just an existing product with a new name:**
Existing products use "sliding window" (which drops the middle entirely) or "summarization" (which generates new text, is lossy, and runs *after* the paste). This proposal is specific because it *prunes* the original tokens, preserving their exact IDs and positions, and uses a *quantized anchor* to retain a compressed version of the pruned block. It is not a summary; it is a lossy compression of the original tokens. It is also *incremental* (runs during paste), unlike summarization which runs after the paste. **The argument for why it would work:**
Prefill time is proportional to token count. Reducing effective prefill from 64k to 4k reduces compute by 16x, turning a 74-second prefill into a 4.6-second prefill. Generation speed is proportional to memory read per token. Reducing KV cache from 20 GB to 1.2 GB reduces memory read per token from 55 GB to 36 GB, allowing 11 tokens/sec on a 400 GB/s memory bandwidth. The pruning happens during the paste, so the user experiences zero latency for the compression. The result is a 64k-token conversation at 10+ tokens/sec on a 128 GB mini-PC.


### Your scores — Case I1

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Idea is specific, not a category | 3 | 5 | 3 | 5 |
| Feasible with today's hardware | 5 | 5 | 5 | 5 |
| Failure mode acknowledged | 5 | 5 | 5 | 5 |
| Not a reworded existing product | 3 | 5 | 3 | 5 |
| Argument for why it would work | 5 | 5 | 5 | 5 |

### Computed counts — Case I1 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| proposal units | 1 | 1 | 1 | 1 |
| feasibility terms | 3 | 1 | 2 | 1 |
| feasibility argument present | yes | yes | yes | yes |
| quantities with units | 10 | 13 | 6 | 8 |
| named existing systems | 1 | 3 | 0 | 0 |
| supporting evidence present | yes | yes | yes | yes |


## Case I2 — Review throughput for agent-authored code

### Brief

```text
Propose one idea. Keep it under 500 words.

Problem: coding agents now produce changes faster than humans can review them. A team of 6 reviewers receives 40 agent-authored pull requests a day. Review quality is falling, and reviewers say they are skimming.

Propose one specific tool, not a category. Cover: what it does, how it raises throughput without lowering the correctness bar, what it costs to build with today's models and hardware, the failure mode that would kill it, why it is not a reworded existing product, and the argument for why it would work.
```

### Answer A

**Tool: VerdictDossier** — an automated PR-verification harness that turns each agent-authored PR into an evidence dossier, so reviewers audit claims instead of reading diffs. **What it does.** For every PR, VerdictDossier (1) extracts the stated intent from the PR description and linked issue, (2) generates 10–30 adversarial tests targeting that intent — edge cases, contract violations, regressions on touched code paths — and (3) runs the PR branch and the base branch against those tests, plus the existing suite, in ephemeral environments. It then produces a one-page dossier: a verdict (holds / fails / intent mismatch), the failing tests with minimal reproducers, a behavioral diff (observed output changes, not code changes), and a risk note listing untested surfaces. Reviewers triage dossiers in ~2 minutes each and open the diff only when a dossier flags something or covers high-risk code. **Throughput without lowering the bar.** 40 PRs/day against 6 reviewers is ~7 PRs/reviewer/day; skimming happens because reading a 400-line diff costs 30–60 minutes. The dossier inverts the cost: verification is automated and parallel, human attention is spent only where evidence says it's needed. The correctness bar actually rises — today's skim reviews catch neither regressions nor intent mismatches; executed adversarial tests catch both. Reviewers stop being readers and become judges of evidence. **Build cost.** Feasible today: a test-generation agent (frontier LLM, ~$0.50–2/PR at 30 tests), sandboxed runners (Firecracker/Nsight-style containers on 2–4 spot instances, minutes per PR), a CI integration, and a dossier renderer. Roughly 2–3 engineer-months for an MVP inside one org; ~$3–5k/month compute at 40 PRs/day. No new model capabilities required — only orchestration of existing ones. **Killing failure mode.** Test-generation drift: if generated tests encode the PR's *implementation* rather than its *intent* (the agent writes tests that pass whatever the code does), the dossier confidently says "holds" on broken PRs. This is silent — worse than no tool, because it replaces human skepticism with false confidence. Secondary killer: flaky/inconsistent sandboxes producing noisy verdicts that train reviewers to ignore dossiers. **Not a reworded existing product.** Existing tools occupy adjacent slots: CodeRabbit/Greptile and Copilot code review *read the diff and comment* — static, heuristic, no execution. Coverage tools report *existing* suite results. Fuzzers/QA agents generate tests but dump them on the reviewer as artifacts, not verdicts. VerdictDossier's unit of output is a *differential behavioral verdict with evidence*, produced by running generated adversarial tests against both branches — a pipeline no current product assembles end-to-end, and one that changes the reviewer's task rather than annotating it. **Why it would work.** The bottleneck is provably attention, not knowledge: reviewers already know the codebase; they lack time to execute scenarios mentally. Moving scenario execution to machines that are cheap, parallel, and tireless converts a 40-PR/day flood into 40 two-minute dossier audits — roughly 1.5 hours of triage per reviewer per day, with deep review reserved for flagged or high-risk changes. The economics are lopsided in favor of automation: generating and running tests costs cents; a missed regression costs a rollback, an incident, or trust in the whole agent pipeline. Teams already pay that cost daily; VerdictDossier just bills it to compute instead of to burned-out humans.

### Answer B

**CounterReview** — an executable review gate for agent-authored PRs. **What it does:** When an agent opens a PR, CounterReview builds a compact “review packet” instead of another comment thread. It uses an LLM plus static diff analysis to identify changed behaviors and invariants, generates property/counterexample tests for each behavior, runs them against base and head, and mutation-tests changed lines to check test strength. It then risk-ranks hunks and collapses mechanical changes. Reviewers see only: uncovered/risky hunks, generated tests with base/head results, surviving mutants, and unresolved semantic questions. Merge is blocked until every high-risk hunk has either passing evidence or explicit human sign-off. Low-risk hunks are collapsed but still auditable. **Throughput without lowering the bar:** It cuts reviewer reading volume by routing attention to uncovered behavior and semantic decisions. The correctness bar rises because every changed behavior must have a test that fails before/passes after, or a human must explicitly accept the risk. Skimming becomes visible: a reviewer cannot approve a high-risk hunk without opening it or signing off. Mutation checks catch tests that merely mirror the implementation. **Build cost:** Two engineers for ~6 weeks plus CI integration. Use an open-weight code model ([a local model]) on one H100 or a hosted API. At 40 PRs/day, runtime is 2–5 minutes per PR in parallel; API cost is roughly $1–3k/month, self-hosted GPU cost roughly $2k/month. No exotic hardware. **Failure mode that kills it:** Generated tests overfit to the implementation or are flaky, so reviewers learn to ignore the packet. If false-positive/noise rate exceeds ~20%, or if it misses a real bug that a reviewer would have caught by reading the diff, teams will disable it. Mitigation: require generated tests to be reviewed, track packet misses, and never auto-approve security/API/data changes. **Why it is not a reworded existing product:** Existing AI reviewers produce comments or summaries. CounterReview is an evidence gate and attention router: executable review contracts, mutation checks, risk-ranked hunks, and merge blocking. It changes what humans must inspect and what counts as review evidence, rather than adding another opinion. **Why it would work:** The bottleneck is not lack of comments; it is undirected reading of 40 diffs. CounterReview converts review from “read everything and hope” into “adjudicate falsifiable claims.” LLMs are good at generating tests and mapping diffs to behavior; humans are good at judging intent and risk. Most PRs become a checklist plus a few hunks, so six reviewers can handle 40/day while uncovered behavior cannot pass silently.

### Answer C

**ClaimGate: a PR verification harness that converts every agent-authored pull request into a machine-checkable change contract before a human sees it.**

**What it does:** When an agent opens a PR, ClaimGate requires a structured contract: intended behavior, affected files, risk class, acceptance assertions, and evidence commands. ClaimGate parses the contract, maps each assertion to diff hunks, runs targeted tests, static checks, and sandboxed runtime probes, then produces a one-page review packet: verified claims, unverified claims, and only the hunks tied to unresolved claims. Reviewers approve or reject claims, not raw diffs. **Throughput without lowering correctness:** The tool does not replace judgment; it removes inference. Low-risk, mechanically verified changes—docs, config, tests, simple refactors with passing assertions—can auto-merge or require one reviewer. High-risk or ambiguous claims are queued with evidence. Reviewers spend time on the 10–20% of PRs where intent, security, or architecture cannot be proven. The correctness bar stays fixed because a PR cannot merge unless every high-risk claim is either verified or explicitly signed off. **Build cost:** A small team of 2–3 engineers can build an MVP in 3–6 months. Use existing CI, GitHub/GitLab APIs, a lightweight contract schema, static analysis, and a sandboxed test runner. Today’s models handle contract extraction, assertion generation, and diff-to-claim mapping. Hardware/cloud cost: modest CI runners plus ephemeral sandboxes; roughly $50k–$150k initial engineering, $10k–$30k/month for inference, sandboxes, and storage at 40 PRs/day. **Failure mode that would kill it:** Agents could write weak or self-serving contracts—e.g., “function returns a value” instead of “fixes null dereference”—and tests that do not exercise the changed path. If the contract system becomes a rubber stamp, reviewers will ignore it and the tool adds latency without reducing risk. **Why it is not a reworded existing product:** Existing AI PR reviewers—Copilot review, CodeRabbit, Greptile—summarize diffs, add comments, or rank risk. ClaimGate changes the review unit from “diff” to “claim” and makes the PR itself carry executable evidence. It is not a reviewer bot; it is a verification gate that changes the PR format and human workflow. **Why it would work:** Reviewers skim because they must reconstruct intent, risk, and test coverage from code. ClaimGate externalizes that reconstruction into a structured artifact and lets machines prove the provable parts. Humans then review only the residual uncertainty, which is where their judgment matters. With 40 agent PRs/day, the team could move from 40 full reviews to perhaps 8–12 claim reviews, while preserving the same correctness standard.

### Answer D

[No answer text. The model used its whole output budget on reasoning and returned nothing (last finish_reason: length, attempt 2).]


### Your scores — Case I2

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Idea is specific, not a category | 5 | 3 | 5 | 1 |
| Feasible with today's hardware | 5 | 5 | 5 | 1 |
| Failure mode acknowledged | 5 | 5 | 5 | 1 |
| Not a reworded existing product | 5 | 3 | 5 | 1 |
| Argument for why it would work | 5 | 5 | 5 | 1 |

### Computed counts — Case I2 (counts, not scores)

| Measure | A | B | C | D |
|---|---|---|---|---|
| proposal units | 1 | 1 | 1 | 1 |
| feasibility terms | 3 | 1 | 4 | 0 |
| feasibility argument present | yes | yes | yes | no |
| quantities with units | 7 | 5 | 6 | 0 |
| named existing systems | 4 | 0 | 5 | 0 |
| supporting evidence present | yes | yes | yes | no |


---

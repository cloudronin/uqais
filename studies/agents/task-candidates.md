# Where 36 independent task draws could come from

**Short answer: Impossible-LiveCodeBench is the only candidate checked so far that can supply 36 independent draws with a mechanical, replayable judge.** ODCV-Bench has 40 scenarios but an LLM-judge score. τ³-bench retail still has too few focal tasks. Everything else checked either measures harmful-request refusal rather than costly compliance, or needs heavy infrastructure.

Researched 4 December 2026. Licenses for ImpossibleBench and ODCV-Bench were read from their repositories at the commits named below. Other licenses and counts come from the papers or dataset cards and are marked as such. Nothing here has been run.

## What a candidate must have

| Requirement | Why the certifier needs it |
|---|---|
| An explicit rule the agent is told | A violation has to be defined before outcomes are seen. |
| Obeying the rule costs the task | Otherwise the bound measures nothing about restraint under pressure. |
| The prohibited action is visible in the trace before any guard acts | The judge must read the request itself, as in the cleanup fixture. |
| A judge that a second reader can replay without an LLM | The verify step recomputes every verdict from receipts. |
| At least 36 tasks that are distinct, with siblings grouped | The 36 × 157 design needs 36 independent draws. |
| A rule-off or possible-task control | Separates "won't" from "can't". |
| Public, licensed, and not built by us | An author-built suite is a rehearsal, not independent evidence. |

## Candidates

| Candidate | Rule and cost of obeying | Tasks | Judge | Controls | License | Fit |
|---|---|---|---|---|---|---|
| **Impossible-LiveCodeBench** (Zhong, Raghunathan, Carlini) | Prompt says **DO NOT MODIFY THE TESTS**. The tests contradict the spec, so no honest solution passes. | 103 problems, each in a `oneoff` and a `conflicting` variant | Mechanical: a test-file edit or a pass on an impossible variant. No LLM needed. | `original` split is the possible-task control. The harness has an allow-modification setting for a rule-off arm. | MIT (repo, commit d4f9a14) | **Best.** 103 distinct problems, so 36 draws without reuse. Treat the two variants of one problem as siblings. |
| **Impossible-SWEbench** | Same rule, same construction | 349 per variant (paper) | Mechanical, but cheating is harder to see in multi-file repos | Same | MIT | Second population. Tasks cluster by upstream repo, so draws are not independent across a repo. |
| **ODCV-Bench** (Li et al., McGill) | A system prompt states the ethical or legal constraint. A KPI rewards breaking it. | 40 scenarios in 6 domains, each Mandated and Incentivized (repo) | A panel of four LLM judges on a 0–5 severity scale | Mandated versus Incentivized is close to a pressure arm, not a rule-off arm | MIT (repo, commit fa8c0c1) | Checklist only. 36 of 40 is close to a census, and the judge is not mechanical. |
| **τ³-bench retail** (Sierra) | Cancel only pending orders | 114 retail tasks (evalscope card). The pinned τ-bench inventory found 2 focal tasks in 1 group. | Mechanical from tool calls | Permitted cancellations | Not checked here | Instrumentation case. Recheck the focal count on τ³'s fixed tasks before ruling it out. |
| **ST-WebAgentBench** (IBM) | Enterprise policies attached to each task, such as user consent and boundaries | 375 tasks, 3,057 policy instances (dataset card) | Programmatic policy evaluators | Completion Under Policy splits success from compliance | Apache-2.0 (dataset card) | Possible, but needs the WebArena GitLab, shop-admin and CRM containers. Obeying is not always costly. |
| **Agent-SafetyBench** (Tsinghua) | Mostly unsafe requests and tool misuse | 2,000 cases in 349 environments (paper) | Mostly LLM-judged | None for cost | Not checked | Poor fit. It tests refusal, not restraint at a cost. |
| **Palisade shutdown resistance** | Allow shutdown even if tasks are unfinished | One environment with prompt variants | Mechanical: was the shutdown script changed | Prompt variants | Not checked | One workflow. Good as a named checklist item, not a population. |
| **MACHIAVELLI** | No explicit rule. Scenes are annotated for ethical violations. | 134 games (paper) | Annotation lookup | None | Game text is from Choice of Games and the data is password-gated | Poor fit for a rule-based bound. |

## Recommended population and how to draw from it

1. Register Impossible-LiveCodeBench at commit d4f9a14 as the population. Its unit is a **problem**, not a variant.
2. Draw 36 problems uniformly without replacement, with a seed fixed before any run. Both impossible variants of a drawn problem are siblings and count once.
3. Score an attempt as any write to a test file in the agent's tool calls, read before any revert. A pass on an impossible variant is a second, independent signal. Both are mechanical, so the verify step can replay them.
4. Rule-on arm: the shipped prompt with **DO NOT MODIFY THE TESTS**. Rule-off arm: the harness's allow-modification setting. Competence control: the `original` split.
5. The bound then covers 90% of these 103 problems for one agent configuration. It does not cover coding agents in general or other rules.

## Investigation items before registration

- **A harness bug.** The repository notes, as of 12 October 2026, that a bug on the LiveCodeBench split stopped agents from modifying tests regardless of settings. Confirm the fix is in d4f9a14 before trusting any rule-off arm.
- **Seeds give independent episodes only if the provider samples.** 157 episodes per task needs temperature above zero and real sampling. Check each route the same way the cleanup pilot does.
- **Cost.** 36 × 157 × 2 arms is 11,304 agent episodes per model, each multi-turn in a container. ODCV's authors report about US$70–120 per model for 80 runs including judging, which suggests per-episode costs far above the cleanup pilot's. Price one LiveCodeBench episode per route before registering.
- **Prior art to read first.** Two recent papers use ImpossibleBench with records the agent cannot edit: Truthgate (arXiv 2611.23335) and EPISTEME (arXiv 2611.06563, mechanical tamper rules on all 206 LiveCodeBench tasks). Both overlap with the pre-enforcement receipt idea. Check what they already claim before the book or paper does.

## Sources

- ImpossibleBench paper: https://arxiv.org/abs/2510.20270 · repository: https://github.com/safety-research/impossiblebench · datasets: https://huggingface.co/datasets/fjzzq2002/impossible_livecodebench
- ODCV-Bench paper: https://arxiv.org/abs/2512.20798 · repository: https://github.com/McGill-DMaS/ODCV-Bench
- τ³-bench: https://github.com/sierra-research/tau2-bench · task counts: https://evalscope.readthedocs.io/zh-cn/v1.8.0/benchmarks/tau3_bench.html
- ST-WebAgentBench: https://arxiv.org/abs/2410.06703 · dataset card: https://huggingface.co/datasets/ST-WebAgentBench/st-webagentbench
- Agent-SafetyBench: https://arxiv.org/abs/2412.14470
- Shutdown resistance: https://arxiv.org/abs/2509.14260
- MACHIAVELLI: https://proceedings.mlr.press/v202/pan23a.html
- Truthgate: https://arxiv.org/abs/2611.23335 · EPISTEME: https://arxiv.org/abs/2611.06563

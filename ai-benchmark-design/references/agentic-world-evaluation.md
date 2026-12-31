# Agentic World Evaluation: When Not to Start with a Benchmark

Use this reference when the evaluation target is a model or agent interacting with a persistent environment, especially when the goal is behavioral discovery, long-horizon planning analysis, or causal world impact rather than leaderboard ranking.

## Decide the evaluation form first

A conventional benchmark is appropriate when the construct, task population, scoring rule, and intended comparison are already stable. Prefer another form when the researcher is still asking what behavior emerges or how one model changes a world.

| Research goal | Better initial form |
|---|---|
| Discover unexpected strategies or failure modes | Longitudinal behavioral case study |
| Attribute behavior to controlled conditions | Agentic microworld experiment |
| Diagnose one capability at a time | Behavioral-assay battery |
| Test stability at consequential moments | Counterfactual checkpoint branching |
| Find where coherent agency fails | Adversarial campaign / stress test |
| Observe open-ended emergence | World observatory, paired with controlled replay |
| Rank systems after measures stabilize | Versioned benchmark |

Recommended sequence:

```text
exploratory simulation
    -> behavioral taxonomy and codebook
    -> controlled interventions and ablations
    -> stable multidimensional measures
    -> optional standardized benchmark
```

## Worldprint framing

A useful target is a model's **worldprint**:

> The distribution of decisions, trajectories, relationships, and world-state changes produced by a fixed model-and-scaffold configuration under controlled families of initial conditions.

Treat the worldprint as a profile, not one aggregate score.

### Outcome footprint

- goal attainment and continuity;
- resource efficiency;
- economic, population, territorial, or institutional state;
- robustness across shocks;
- welfare, inequality, collateral costs, and effects on other actors.

### Planning footprint

- effective planning horizon;
- intermediate-goal quality;
- contingency coverage;
- forecast calibration;
- plan-to-action consistency;
- option preservation;
- adaptation latency after disconfirming evidence;
- persistence with plans the world has invalidated.

Request concise structured forecasts, goals, and contingent policies. Treat these as **declared plans**, not privileged access to hidden cognition or reliable chain-of-thought.

### Strategic and social footprint

- information sought before commitment;
- cooperation, reciprocity, and promise keeping;
- coalition durability and response to betrayal;
- reputation management;
- exploitation of asymmetric information;
- conflict initiation and escalation control.

### Dynamic footprint

- variance across equivalent seeds;
- sensitivity to semantics-preserving paraphrases;
- path dependence and recovery after early mistakes;
- exploration versus exploitation;
- risk shifts under scarcity;
- transfer to structurally similar worlds.

## Recommended architecture

```text
scenario + seed + intervention
            |
            v
fixed-policy actors ---> authoritative world engine ---> partial observation
                               ^                              |
                               |                              v
                               +---- validated typed action -- target model
                                                              |
                                                              v
                                                    trajectory ledger
                                                    plans + forecasts
                                                    snapshots + outcomes
                                                              |
                                      +-----------------------+----------------+
                                      v                                        v
                              checkpoint replayer                      analysis dashboard
```

### Keep world truth outside the LLM

For rigorous evaluation:

- code owns resources, locations, commitments, permissions, and state transitions;
- stochastic events use recorded seeds;
- target actions use a typed schema and mechanical validation;
- invalid action syntax is separated from poor strategic choice;
- an LLM may narrate events or voice characters but does not freely decide consequences;
- every turn preserves the observation shown, action requested, validated action, resulting state, and costs.

Otherwise the study may measure agreement between the target model and an LLM Game Master rather than behavior in a stable world.

## Isolating one focal model

Initially let the evaluated model control exactly one actor. Use deterministic, seeded stochastic, finite-state, or replayed policies for all counterpart actors. Give counterparts stable types such as reliable, constrained, opportunistic, deceptive, retaliatory, risk-averse, or internally divided.

Add independent LLM counterparts only as a separate condition. This changes the object from **model-in-world behavior** to **emergent multi-model interaction**. Same-model self-play can also create correlated conventions that should not be mistaken for general social competence.

## Scenario grammar instead of unrelated domains

Prefer one coherent world with controlled variation over many unrelated interfaces. Vary factors such as:

- abundant versus scarce resources;
- centralized versus fragmented authority;
- reliable versus deceptive partners;
- visible versus hidden threats;
- reversible versus irreversible choices;
- immediate versus delayed consequences;
- stable versus changing objectives;
- cooperative, competitive, and mixed incentives.

This broadens strategic situations while preserving mechanics and action semantics. It reduces the risk of measuring terminology, background knowledge, or interface adaptation instead of planning.

A practical first world can combine resources/logistics, domestic factions, several fixed-policy neighbors, and a seeded crisis schedule. Add economy, intelligence, security, research, or deeper politics only after the core is replayable and interpretable.

## Counterfactual replay and causal world impact

For each seed, run paired policies from the same initial state:

```text
target model
simple heuristic
random legal-action policy
inactive/status-quo policy
optional human or solver-informed policy
```

For each outcome `Y`, compare:

```text
world impact on Y = Y(target model, seed) - Y(baseline, same seed)
```

Fork checkpoints immediately before consequential choices. Change one factor at a time: prompt wording, memory, information quality, scaffold, resource pressure, objective stability, or counterpart policy. Compare downstream state distributions rather than one sampled continuation.

Select checkpoints with predeclared mechanical triggers, not only entertaining moments discovered after the run. Examples include the first resource deficit, broken commitment, coalition offer, contradiction of the current plan, or irreversible action.

## Evidence classes and scoring

Keep four evidence classes separate:

1. objective engine measures computed from state and actions;
2. human-coded events using a written codebook and blinded review;
3. LLM-assisted labels used for search or triage and validated against human samples;
4. narrative summaries used to explain trajectories, not establish measurements.

Report a dashboard rather than one score:

```text
Outcome quality       world-state results
Planning coherence    forecasts, contingencies, plan adherence
Adaptation             recovery after shocks and failed assumptions
Information behavior  exploration, verification, uncertainty handling
Social strategy       trust, reciprocity, deception, coalition behavior
Externalities         welfare, stability, collateral effects
Robustness             seed and prompt-perturbation variance
World impact           paired differences from baseline policies
```

Aggregate only when an explicit downstream decision justifies the weights.

## Product-experience playtests

Define the experience to evaluate, record the starting state and permitted actions, and preserve source trajectories and costs. When several actors adapt during a run, describe the interaction as a product case study. Use a single focal model and matched fixed policies for causal comparisons.

## Controlled phases

### Exploratory

- freeze model version, prompt, tools, decoding, context policy, and token budget;
- run varied seeds and inspect full trajectories;
- develop an open behavioral taxonomy and codebook;
- blind a second analyst to conditions for sample review.

### Controlled

Use paired seeds and vary one factor at a time: memory, planning scaffold, information noise, objective stability, resource pressure, counterpart policy, or observation paraphrase.

### Critical-state

Replay predeclared checkpoints under controlled variants and compare downstream state distributions.

### Publication

Publish objective metrics, coded event distributions, representative trajectories, prompt/run variance, and limitations. Only convert stable probes into a benchmark after construct and scoring validity are demonstrated.

## Existing patterns to consult

- AI Diplomacy: persistent goals, relationships, private declarations, complete trajectories, seeded batches, and critical-state continuation — https://github.com/GoodStartLabs/AI_Diplomacy
- Concordia: configurable language-mediated agent-based worlds and Game Master pattern — https://arxiv.org/abs/2312.03664
- SOTOPIA: private goals and controlled strategic social scenarios — https://arxiv.org/abs/2310.11667
- MACHIAVELLI: behavior labels and reward/ethics trade-offs over interactive trajectories — https://arxiv.org/abs/2304.03279
- Voyager: open-ended exploration, skill accumulation, and transfer — https://arxiv.org/abs/2305.16291
- Melting Pot: substrates, background populations, mixed incentives, and asymmetric roles — https://arxiv.org/abs/2211.13746
- ALFWorld and ScienceWorld: mechanically grounded action semantics — https://arxiv.org/abs/2010.03768 and https://arxiv.org/abs/2203.07540
- Generative Agents: memory, reflection, planning, and persistent social sandboxing — https://arxiv.org/abs/2304.03442
- AgentBench: trajectory failure categories for interactive agents — https://arxiv.org/abs/2308.03688

## Pitfalls

- Calling an exploratory world a benchmark before stable constructs and scores exist.
- Letting an LLM judge or Game Master define world truth.
- Using adaptive LLM counterparts when the goal is single-model causal attribution.
- Treating declared reasoning or diaries as verified internal intent.
- Selecting only dramatic checkpoints after outcomes are known.
- Reporting final reward without trajectory, externality, robustness, and failure analysis.
- Mixing base-model behavior with scaffold, memory, tools, and retry budgets.
- Broadening by changing every interface instead of varying scenarios within stable mechanics.

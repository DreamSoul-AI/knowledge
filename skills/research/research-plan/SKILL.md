---
name: research-plan
description: Create or review scientific research plans from an initial idea through literature, research questions, hypotheses, and coordinated data, model, algorithm, metric, and experiment choices. Use for study planning and experiment protocols, not solely for paper discovery, paper analysis, or implementing an already-defined experiment.
---

# 研究计划 research-plan

Write a plan that shows what evidence would support the claim, count against it,
or leave it open. Use the depth the question needs. Planning does not authorize
training, data collection, publication, or external repository changes.

## Start with the question

1. Read the current plan, project rules and relevant implementation. Keep
   confirmed priorities and separate completed work, next work and proposals.
2. Note what sparked the question. While listening, reading or examining results,
   look for surprises, contradictions and connections worth checking. When the
   question or mechanism is still open, use the optional
   skill named brainstorm to develop alternatives. Carry back the observation
   and its source, what existing evidence already supports, competing
   explanations, and one comparison that could change the hypothesis.
   Keep evidence used to generate a hypothesis separate from its later test.
3. Check relevant literature and competing explanations. Trace decisive claims
   to papers, configurations or run records. State what was searched, how far it
   was read and which gaps matter. Mark novelty unverified until the closest work
   is checked. An early idea can start with whatever evidence is available.
4. Narrow the question, scope, contribution and mechanism. Identify observations
   that would change the conclusion. Separate exploratory discovery from testing.

## Connect the design choices

- **Literature** sets the gap, routes, alternatives and baselines.
- **Data** sets provenance, allowed use, versions, observations, splits and scope.
- **Model** sets representation, assumptions, inputs/outputs and baselines.
- **Algorithm** sets the change from baseline, steps, randomness and cost.
- **Metrics** set measures, uncertainty and how to interpret the result.
- **Experiments** set comparisons, controls, resource needs and execution order.

These choices can change together, but record data, model and algorithm changes
separately. For theory, use assumptions, proofs, counterexamples or bounds.
For literature-only work, compare reported evidence and describe validation as proposed.

## Plan checks and decide what their results mean

- For each decisive comparison, name what changes, what stays fixed, and the
  outcomes that would support, weaken or leave the hypothesis unresolved.
- Start with a small correctness check and representative baselines. Use the
  author's code and configuration when available. Explain material gaps before
  drawing a negative conclusion. Weight evaluation and retraining establish
  different things. Keep actual runs and planned outcomes separate.
- Separate tuning from mechanism tests. Keep evaluation data independent of
  model selection and log adaptive search. Choose repeats and analysis based
  on independent observations, expected effects, variability and resources.
- Leave unsupported budgets, owners, dates, thresholds and outcomes open. Update
  the plan when evidence changes the question or choices. Record why, and keep
  departures from protocol, failures, negative results and conclusion limits.

## Use the references for a full plan

Read the standard and copyable template in [English](references/README.md) or
[Chinese](references/README_zh.md) for detailed choices and experimental methods.
Use the project's existing plan location and link from its README when appropriate.
Link ideas, issues, configurations and PR evidence only within the requested scope.
A follow-up should leave enough information to revisit important findings.
The references are self-contained; adjacent skills are optional.

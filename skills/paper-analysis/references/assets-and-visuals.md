# Reusable research assets and diagrams

## Reusable research assets

Research infrastructure starts with the scientific resources the paper actually
uses: data, models, algorithms, metrics, baselines and code. Identify the concrete
items and their role first, including upstream resources; novelty is not an
inclusion requirement. Then explain how another study could use them and the
relevant conditions. Mark a new contribution as such without using "no new
dataset/model" as a substitute for describing what was actually used.
After method and evidence, develop these categories separately when applicable:

- **数据 Data:** datasets, collection/processing recipes and splits actually used.
- **模型 Model:** architectures, base models, checkpoints, adapters and configurations used.
- **算法 Algorithm:** procedures, update rules, objectives and components used or proposed.
- **评价指标 Metrics:** metric definitions, evaluators and protocols used for the claims.
- **基线 Baselines:** comparison methods actually run or cited, their implementations and conditions.
- **代码与实现 Code and Implementation:** official/third-party source, revision,
  implementation entry points and relevant usage/configuration.

For each category explain **what the paper actually uses, its role, how to
obtain/use it, and its conditions or limits**, with source evidence and the actual verification depth.
Distinguish a new resource contributed by this work from an upstream resource
it merely uses, and a conceptual recipe from a downloadable or tested artifact.
State when a category is unused, an item is unspecified or access is unverified
rather than inventing availability. Link back to method/experiment details instead of
copying them into the asset section. A combined summary table is not a substitute
for developing the applicable categories.

For baselines, identify names/versions and their role, cited versus rerun results,
implementation, data/metric comparability, training/tuning budgets and missing
controls. An experiment proposed by the analyst is not a baseline already run
in the paper. For code, record the repository and inspected commit/release,
paper-to-code entry points, requirements, license and concrete reuse limitations
when checked. Reading a README/source does not prove installation, compatibility,
reproduction or performance. Checking code is not authorization to execute it.

## Diagrams and mathematical abstraction

Write mathematical formulas in LaTeX, including inline and display equations.
For targeted/deep analysis, explain mechanisms in text and use Mermaid diagrams
and applicable LaTeX to show the same concept's structure and transformations.
Define symbols, dimensions and assumptions and explain how representations
correspond. Distinguish source equations, equivalent rewrites and your own models,
with source positions and applicability limits. Do not invent formulas or impose
a diagram quota; triage or nonmathematical arguments may need neither.
Keep editable diagram source, check arrows and formulas against the text, and
verify derivations/rendering where supported. State what was not checked; a
numerical spot check is not a general proof. Follow destination conventions.

Use the agreed outline and enough detail to support the requested analysis. The [English guide](README.md)
and [Chinese guide](README_zh.md) preserve the human reading tutorial
and offer optional analysis prompts. Neither overrides the current task or rules.

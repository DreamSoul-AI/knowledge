# product-usability-test

[中文](README_zh.md) · [Skill instructions](../SKILL.md)

Turn existing trial reports, activity notes and artifacts into a product research report. Investigate when a design helps, why people work around it and which needs remain unmet. The report distinguishes evidence from interpretation. Collect new trials separately.

## Installation

Ask an Agent Skills client with GitHub access and permission to write to its local skills directory:

> Install the entire skills/product-usability-test directory from the dev branch of https://github.com/DreamSoul-AI/knowledge and verify that SKILL.md and its references are present.

Alternatively, copy the complete `product-usability-test` folder into your client’s skills directory and reload as required. No extra scripts, account setup or companion skills are required.

## Usage

Attach your material or replace these paths with accessible locations.

> $product-usability-test Analyze ./trials for a design audience. Explain the main value, barriers and unmet needs. Include the strongest counterexample alongside each finding.

> $product-usability-test Revisit the previous findings using the new notes. Compare them with ./Product.md and explain which design decisions might change. Save the report as ./research.md.

For a comparison, copy the optional [product context template](Product.template.md) into your project. Skip it for standalone research. The agent returns a single report in chat unless the request or project specifies a destination.

For larger collections, the agent retrieves and checks relevant evidence using available tools. Incremental research depends on access to prior material, an index and write permissions. Simulated trials can reveal failure modes but cannot establish real-world prevalence.

# code-analysis

Use `$code-analysis` for a repository or subsystem analysis. Deliver two independent, cross-linked Markdown reports from the same source version: architecture analysis explains system responsibilities, boundaries and flows; structure analysis explains actual directories, files, entry points and dependencies. Review both reports against their source evidence. An explicitly scoped mechanism question can receive a direct answer without generating both reports. Build the structural evidence first, then use it to explain the architecture. Cross-check both reports against the same source revision, including real entry points, runtime paths and relevant failures.

Install the complete `skills/code-analysis/` directory, including metadata, references and scripts. The Python AST helper requires Python 3.9+. See the [skill](../SKILL.md) and [structure method](structure-analysis.md).

The old `$code-architecture-analysis` invocation remains a transitional entry that delegates to the sibling `code-analysis` package. Install both complete directories when preserving the old invocation; the compatibility entry alone is insufficient. Existing installations retain their old behavior until updated. Preserve local customizations and verify adopted consumers before removing the old directory. Historical records keep their original identifiers.

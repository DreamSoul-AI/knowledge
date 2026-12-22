# Lark comment review

[中文](README_zh.md) · [Skill](../SKILL.md)

Review a specified set of Lark documents and complete comment threads, resolve questions against the current document and evidence, and prepare drafts or post replies only within explicit authorization. This complements collection; a comment does not authorize execution of a task mentioned inside it.

## Requirements and installation

Install the complete leaf package at `skills/lark/lark-comment-review` under the stable host ID `lark-comment-review`. Python 3.9+ and its standard library support the local checker; business access requires an existing `lark-cli` installation and the applicable `lark-doc`, `lark-drive` and `lark-shared` skills. These external packages are not bundled here. Follow their identity and authorization instructions, explicitly using user identity for operations performed for a user.


This is a local receiving candidate, not a package currently available from Knowledge main. Inspect the supplied review checkout and its [receiving record](<../../../../docs/开发记录 Development Record/2026-12-23 飞书评论审阅接收候选.md>) first. Do not substitute a guessed main URL. If local evaluation is authorized, give the installer the complete leaf directory, for example:

```text
$skill-installer
Install the complete local package from <review-checkout>/skills/lark/lark-comment-review as lark-comment-review. Preview differences against the existing installation and preserve local changes before applying.
```

Replace the placeholder with the actual supplied review checkout. This is an optional installer request, not authorization to run it during this source review. Once formally published, use that release's verified canonical source and full package instead. Source review, installation, host discovery and actual invocation are separate checks.

## Use

Ask for review or drafts for the specified documents, or explicitly authorize replies to their comments. Preserve the requested document set, authors, resolved-state scope and read/write boundary. Fetch both comment and reply pagination, bind drafts to source context, check for existing replies before writing, then read back each accepted result.

See [pagination and recovery](recovery.md). The local [state helper](../scripts/review_state.py) checks saved data; it is not a remote writer or an answer-quality evaluator.

## Validation and limits

```text
python -B -m unittest discover -s tests -v
```

Run from the package root. The synthetic tests cover pagination, edited context and unknown receipt recovery. Historical snapshot replay, live API pagination and real business writes are distinct evidence levels. Local test success does not verify automatic host discovery, answer accuracy or network fault recovery. No schedule, global scan or automatic task dispatch is configured.

# Lark comment review

[中文](README_zh.md) · [Skill](../SKILL.md)

Review a specified set of Lark documents and complete comment threads, resolve questions against the current document and evidence, and prepare drafts or post replies only within explicit authorization. This complements collection; a comment does not authorize execution of a task mentioned inside it.

## Requirements and installation

Install the complete leaf package at `skills/lark/lark-comment-review` under the stable host ID `lark-comment-review`. Python 3.9+ and its standard library support the local checker; business access requires an existing `lark-cli` installation and the applicable `lark-doc`, `lark-drive` and `lark-shared` skills. These external packages are not bundled here. Follow their identity and authorization instructions, explicitly using user identity for operations performed for a user.


Prefer the complete canonical package from a verified, fixed formal release. When evaluating an unpublished candidate, inspect the actual supplied review checkout and its [receiving record](<https://github.com/DreamSoul-AI/knowledge/blob/767926b22f26b8a209d5bfed65ed5a78afea309e/docs/%E5%BC%80%E5%8F%91%E8%AE%B0%E5%BD%95%20Development%20Record/2026-12-23%20%E9%A3%9E%E4%B9%A6%E8%AF%84%E8%AE%BA%E5%AE%A1%E9%98%85%E6%8E%A5%E6%94%B6%E5%80%99%E9%80%89.md>), rather than guessing a main URL. If local evaluation is authorized, give the existing installer the complete leaf directory, for example:

```text
$skill-installer
Install the complete local package from <review-checkout>/skills/lark/lark-comment-review as lark-comment-review. Preview differences against the existing installation and preserve local changes before applying.
```

Replace the placeholder with the actual supplied review checkout. Preview differences and preserve local changes before applying. This is an optional installer request, not authorization to run it during source review. Source review, installation, host discovery and actual invocation are separate checks.

## Use

Ask for review or drafts for the specified documents, or explicitly authorize replies to their comments. Preserve the requested document set, authors, resolved-state scope and read/write boundary. Fetch both comment and reply pagination, bind drafts to source context, check for existing replies before writing, then read back each accepted result.

See [pagination and recovery](recovery.md). The local [state helper](../scripts/review_state.py) checks saved data; it is not a remote writer or an answer-quality evaluator.

For cross-document collection, follow the [collection guide](collection.md) and run `scripts/collect_comments.py`. Configure the current user's open ID, an authorized document list and optional inclusive Unix-second `since`/`until` limits on each reply's update time. The reader keeps complete comment/reply pages, full matched-thread context, before/after changes and per-document successful snapshots. Failures retain the last good snapshot; `--retry-failed` resumes only failed documents in the same run, while a normal collection refreshes changes. The Agent reviews responsibility before handing reviewed records to the existing todo-collection contract. A record not returned in a later read remains an observation to investigate. The program uses existing read-only lark-cli commands; it neither infers obligations nor writes comments, logs or tasks.

## Validation and limits

```text
python -B -m unittest discover -s tests -v
```

Run from the package root. The synthetic tests cover pagination, edited context and unknown receipt recovery. Historical snapshot replay, live API pagination and real business writes are distinct evidence levels. Local test success does not verify automatic host discovery, answer accuracy or network fault recovery. No schedule, global scan or automatic task dispatch is configured.

## Downstream conversation delivery

Collection/review does not establish automatic conversation delivery. Follow the [integration preflight and recovery steps](conversation-handoff.md) to locate the original application, authorized route and receiving interface. The original prototype has an existing queue bridge. Reuse it with an authorized source-to-target route and receiving-side readback; a successful enqueue is not a delivery receipt. Until that route is confirmed, retain local review material.

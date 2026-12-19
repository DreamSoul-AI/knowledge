# Generate and check a work-message preview offline

Run the bundled preflight and preview scripts with Python and the `markdown-it-py` dependency. Provide versioned summary items, board routing and a title map. Each section starts at 1 unless its routing specifies `start_number`. Internal items remain in the review output.

```text
python skills/work/work-message/scripts/preview_boards.py SUMMARY.json ROUTING.json TITLES.json NEW_OUTPUT_DIRECTORY
```

The output contains Markdown and DocxXML drafts per board, a review breakdown and a result file. To compare against approved and independently prepared saved requests, pass `--approved APPROVED.json --prepared PREPARED.json`. This comparison uses existing receipts and does not submit a write. Check the live board, identity and revision separately before publication.

To append to an existing recipient group, add [an independent board structure manifest](board-publication-check.md#已有收件分组的独立写前依据). Confirm each listed heading path from that board's own before-write snapshot before creating the draft. Use the same board keys in the routing and in the saved receipts.

```text
python -B -X utf8 skills/work/work-message/scripts/preview_boards.py SUMMARY.json ROUTING.json TITLES.json NEW_OUTPUT_DIRECTORY --approved APPROVED.json --prepared PREPARED.json --board-structure GROUPS.json
```

For a listed board, the draft may contain one existing group per request. The visible preview retains its date and group headings. Its heading path must match the manifest, and its ordered list must exactly match the prepared body, including numbering, links and emphasis. The prepared request must append the items after the verified group's last entry at the same document revision. Other boards keep the ordinary check against the full preview. `result.json` lists the board keys checked under `board_structure`. The exit status is 0 for a match, 1 for a difference, and 2 for invalid evidence.

For an existing DocxXML draft that uses features the Markdown renderer cannot reproduce, use [the saved-request checker](board-publication-check.md#已有收件分组的独立写前依据) with the same manifest. That checks the approved and prepared DocxXML directly. It does not check equivalence to a generated draft.

## 两级列表输入

version 1 底稿原有的 `children: ["单行条目"]` 保持兼容。需要「技能 Skill → 每项更新」这类两级结构时，可写成：

```json
{
  "children": [
    {
      "text": "技能 Skill",
      "children": ["[更新] [技能甲](https://example.com/a)", "[更新] [技能乙](https://example.com/b)"]
    }
  ]
}
```

预览会在 Markdown 和 DocxXML 中保留两级圆点及各自的句内链接。子项必须是非空单行文本；最多支持两级，不接受无父级子项或更深层级。旧单层底稿仍按原样渲染。

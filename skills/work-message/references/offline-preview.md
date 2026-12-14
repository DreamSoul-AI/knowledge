# Generate and check a work-message preview offline

Run the bundled preflight and preview scripts with Python and the `markdown-it-py` dependency. Provide versioned summary items, board routing and a title map. Each section starts at 1 unless its routing specifies `start_number`. Internal items remain in the review output.

```text
python skills/work-message/scripts/preview_boards.py SUMMARY.json ROUTING.json TITLES.json NEW_OUTPUT_DIRECTORY
```

The output contains Markdown and DocxXML drafts per board, a review breakdown and a result file. To compare against approved and independently prepared saved requests, pass `--approved APPROVED.json --prepared PREPARED.json`. This comparison uses existing receipts and does not submit a write. Check the live board, identity and revision separately before publication.

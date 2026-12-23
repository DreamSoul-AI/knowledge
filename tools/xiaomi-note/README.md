# 小米 Note

[中文](README_zh.md)

小米 Note manages monthly checklists and a separate quick-notes document from a local browser. The server listens on loopback and uses a pinned version of the third-party [micloud-cli](https://github.com/ceynri/micloud-cli). The phone receives updates through Xiaomi Cloud when Xiaomi Notes sync is enabled for the same account. [Xiaomi Notes guide](https://i.mi.com/guide/zh-CN/note/overview)

## Get started

Use Node.js 24 or newer. In this directory, run `npm ci`, copy [config.example.json](config.example.json) to `config.local.json`, and run `npm run micloud -- login`. An existing session cache can be reused by setting `cacheDir`. An empty value uses the upstream CLI default.

Set `schedule.id`, `schedule.title`, and `schedule.month` to the existing note ID as a string, exact title, and `YYYY-MM` month. The app reads checkboxes under standalone `MM/DD/YYYY` lines. To locate an ID by title, explicitly run `npm run micloud -- --json note search "note title"`. The upstream search reads note listings and snippets and filters them locally.

For quick notes, set `quickNoteId` to the string ID of a separate note titled `随手记`. You can create one in Xiaomi Notes or run `npm run micloud -- --json note create --title 随手记 --content "开始记录"`.

Run `npm start` and keep it running while you use the page. Set `port` to change the local port. `XIAOMI_NOTES_CONFIG` can point to a configuration file outside the checkout. A relative `cacheDir` is resolved next to that file. [Open the local page](http://127.0.0.1:43163/)

Use the handle on the left to reorder a list or drag a dated task into ongoing follow-ups. Ongoing tasks are stored once in the schedule note, retaining their title and checked state. Use Edit to rename an existing task. Ordering, renaming, transfers and checkmarks are staged and saved together with Submit All. Transfers can be undone.

The follow-up section shows daily routines for the selected date, unfinished items from the latest checklist and independent ongoing tasks with consistent controls and no per-row frequency or source-date badges. Drag across these sources to reorder the combined view, or focus a handle and use the arrow keys. This view order is saved automatically in the local browser across reloads and date changes; it does not reorder historical checklists in Xiaomi. The built-in routines are 开会, Email and 家居用具. Dropping these routines from a dated checklist into follow-ups locates the existing routine and preserves its dated record. A separately configured local scheduler creates daily entries and carries unfinished tasks forward. Starting the web app provides viewing and editing.

## Sync

In follow-ups, click **补齐所选日期（MM/DD）** to fill missing unfinished items and the three daily routines in the selected date. Existing titles, checkmarks, ordering and staged renames or deletions are preserved. Repeated clicks do not add duplicates. Changes are staged until **Submit All**; ongoing source entries remain available.

Stage changes across dates and submit them together. Select a date and enter a title to add a task. Saving creates the date section when it is missing. You can mark or unmark checkboxes, remove selected entries, or stage removal of the unchecked entries for a day. In Quick Notes, add a timestamped entry or edit the existing text. Refresh on the task page reloads the interface and cloud data, restoring staged changes from the current tab's session storage.

The app checks current cloud content before each write and reads back the result. Drafts remain available when a conflict is detected. Phone edits made in the short interval between the cloud read and upload can still race with the upload.

Run `npm test` to verify the local HTTP workflow with mock notes. Check the actual Xiaomi Notes app on the phone to verify device sync. Keep the account cache, real IDs, and note contents in your local environment. The upstream npm dependency is licensed AGPL-3.0-only. [Upstream project](https://github.com/ceynri/micloud-cli)

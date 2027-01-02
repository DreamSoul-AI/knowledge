# 小米 Note

[中文](README_zh.md)

小米 Note manages monthly checklists and a separate quick-notes document from a local browser. The server listens on loopback and uses a pinned version of the third-party [micloud-cli](https://github.com/ceynri/micloud-cli). The phone receives updates through Xiaomi Cloud when Xiaomi Notes sync is enabled for the same account. [Xiaomi Notes guide](https://i.mi.com/guide/zh-CN/note/overview)

## Get started

Use Node.js 24 or newer. In this directory, run `npm ci`, copy [config.example.json](config.example.json) to `config.local.json`, and run `npm run micloud -- login`. An existing session cache can be reused by setting `cacheDir`. An empty value uses the upstream CLI default.

Set `schedule.id`, `schedule.title`, and `schedule.month` to the existing note ID as a string, exact title, and `YYYY-MM` month. The app reads checkboxes under standalone `MM/DD/YYYY` lines. To locate an ID by title, explicitly run `npm run micloud -- --json note search "note title"`. The upstream search reads note listings and snippets and filters them locally.

The `个人待办（持续）` and `工作待办（持续）` headings remain section boundaries when the phone adds text attributes such as indentation. The original heading attributes and line endings are retained. Legacy work sections stay in the original text and outside the editable lists.

For quick notes, set `quickNoteId` to the string ID of a separate note titled `随手记`. You can create one in Xiaomi Notes or run `npm run micloud -- --json note create --title 随手记 --content "开始记录"`.

Run `npm start` and keep it running while you use the page. Set `port` to change the local port. `XIAOMI_NOTES_CONFIG` can point to a configuration file outside the checkout. A relative `cacheDir` is resolved next to that file. [Open the local page](http://127.0.0.1:43163/)

Use the handle on the left to reorder a list or drag a dated task into ongoing follow-ups. Ongoing tasks are stored once in the schedule note, retaining their title and checked state. Use Edit to rename an existing task. Ordering, renaming, transfers and checkmarks are staged and saved together with Submit All. Transfers can be undone.

The follow-up section shows daily routines for the selected date, unfinished items from the latest checklist and independent ongoing tasks with consistent controls and no per-row frequency or source-date badges. Drag across these sources to reorder the combined view, or focus a handle and use the arrow keys. The combined Web-view order is staged and stored in the same cloud note with Submit All. Another Web client reads it on refresh if Xiaomi preserves the metadata. An existing browser-only order is offered as an uncommitted migration. This view order does not reorder the native phone checklist or historical records. The built-in routines are 开会, Email and 家居用具. Dropping these routines from a dated checklist into follow-ups locates the existing routine and preserves its dated record. A separately configured local scheduler creates daily entries and carries unfinished tasks forward. Starting the web app provides viewing and editing.

## Sync

In follow-ups, click **补齐所选日期（MM/DD）** to fill missing unfinished items and the three daily routines in the selected date. New and existing matching entries follow the current visible follow-up order together. Other dated entries retain their relative order after them. Existing checkmarks and staged renames or deletions are retained. Repeated clicks do not add duplicates; drafts for a new date also retain their entries and submit in this order. Additions and ordering are staged until **Submit All**; ongoing source entries remain available.

When a daily routine and an unfinished independent ongoing entry share a title, the combined view shows the dated routine once. This only removes a duplicate from the view: it neither merges nor deletes the underlying records or their associations. Saving an association still requires the explicit confirmation described below.

Stage changes across dates and submit them together. Select a date and enter a title to add a task. Saving creates the date section when it is missing. You can mark or unmark checkboxes, remove selected entries, or stage removal of the unchecked entries for a day. In Quick Notes, add a timestamped entry or edit the existing text. Refresh on the task page reloads the interface and cloud data, restoring staged changes from the current tab's session storage.

The app checks current cloud content before each write and reads back the result. Drafts remain available when a conflict is detected. Phone edits made in the short interval between the cloud read and upload can still race with the upload.

Run `npm test` to verify the local HTTP workflow with mock notes. Check the actual Xiaomi Notes app on the phone to verify device sync. Keep the account cache, real IDs, and note contents in your local environment. The upstream npm dependency is licensed AGPL-3.0-only. [Upstream project](https://github.com/ceynri/micloud-cli)

## Explicit ongoing links and daily integration

Fill Selected Date now offers an explicit confirmation for a unique existing same-title copy or a new copy of an independent ongoing entry. Same text is a suggestion, never proof of identity. Confirming a link preserves both existing checkbox states, including a disagreement. The staged associations have a separate Cancel Pending Links control and are saved with Submit All. A later checkbox operation names the affected dates in its confirmation and changes only that ongoing source and its explicitly linked copies. Text changes stay local to the edited entry. Removing an entry detaches its link and preserves other copies; moving an already linked copy back into ongoing is rejected to avoid creating a second source. External renames or missing/ambiguous references require review, not title-based reassignment.

Associations and Web-view order use one versioned XML comment in the configured monthly note. Old notes read without modification. Malformed, duplicate or unknown-version metadata stops processing; missing references remain in the metadata for review. Writes retain the existing single-attempt and exact readback checks. If a client strips the comment, that write is unverified, rather than retried automatically. Base64 is an encoding, not encryption: the metadata contains row identities and view-order titles and has the same access scope as that note.

[selective-adapter.mjs](selective-adapter.mjs) connects an existing selective daily executor through `prepareWithOngoing({content, input, record, prepare, xmlToMarkdown, autoOngoing: false})`. `prepare` is the existing pure selection/formatting function. The adapter scans the complete independent ongoing section and returns `ongoingSources`; default calls add no sources. Explicit `input.ongoingSelections` entries contain the freshly read row `key` and boolean `before`. A separately authorized local policy may set `autoOngoing: true` to select unfinished independent entries. It excludes completed sources, preserves original `items` / `complete` routing and history, rejects unknown identities or same-title conflicting origins, and adds persistent links only for newly created dated copies. Existing unlinked copies remain explicit confirmation candidates. An evidenced completion of an already bound dated copy also completes its bound ongoing source. The owner retains locking, pending recovery, final reread, write and verification; starting the Web app does not deploy this adapter or alter a schedule. The external executor must end a date section at an ongoing heading as well as at the next date; otherwise the last day incorrectly absorbs ongoing/legacy sections.

Tests use synthetic cloud text, the pinned converter, local HTTP and controlled application of actual UI functions. No production cloud write, phone rendering or native-device order/sync has been tested for this metadata format. Phone edits do not run the Web/daily linkage logic automatically. Before deployment, verify comment preservation with a separately authorized disposable note and a native-phone roundtrip; retain the current production setup until that evidence exists.

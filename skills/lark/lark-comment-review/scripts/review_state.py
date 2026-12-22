"""Local comment-page validation and reply recovery. Never writes to Lark."""
import argparse
import hashlib
import json
from pathlib import Path

class IncompleteRead(ValueError):
    pass

def merge_pages(pages):
    """pages: [{request_cursor: str, response: CLI success envelope}]."""
    if not pages:
        raise IncompleteRead("no_pages")
    expected, seen, rows, by_id, scope = "", set(), [], {}, None
    for index, page in enumerate(pages):
        if page.get("request_cursor") != expected:
            raise IncompleteRead("cursor_gap")
        raw = page["response"]
        if raw.get("ok") is not True or raw.get("identity") != "user":
            raise IncompleteRead("unsuccessful_user_read")
        data = raw["data"]
        current = (data.get("file_token"), data.get("file_type"), data.get("comment_id"))
        if not current[0] or not current[1]:
            raise IncompleteRead("missing_scope")
        if scope is None:
            scope = current
        if current != scope:
            raise IncompleteRead("scope_changed")
        if type(data.get("has_more")) is not bool:
            raise IncompleteRead("missing_page_status")
        for row in data.get("items", []):
            key = row.get("reply_id") if current[2] else row.get("comment_id")
            if not key:
                raise IncompleteRead("missing_record_id")
            if key in by_id and by_id[key] != row:
                raise IncompleteRead("conflicting_page_record")
            if key not in by_id:
                rows.append(row)
                by_id[key] = row
        if not data["has_more"]:
            if index != len(pages)-1:
                raise IncompleteRead("pages_after_terminal")
            return dict(file_token=scope[0], file_type=scope[1], comment_id=scope[2], items=rows, complete=True)
        cursor = data.get("page_token")
        if not cursor or cursor in seen:
            raise IncompleteRead("cursor_loop")
        seen.add(cursor)
        expected = cursor
    raise IncompleteRead("pagination_not_finished")

def reply_text(reply):
    return "".join(e["text_run"]["text"] for e in reply.get("content", {}).get("elements", []) if e.get("text_run"))

def fingerprint(card, document_revision=None):
    stable = dict(document_revision=document_revision, comment_id=card.get("comment_id"),
                  quote=card.get("quote"), is_solved=card.get("is_solved"), is_whole=card.get("is_whole"),
                  replies=sorted([dict(reply_id=r.get("reply_id"),user_id=r.get("user_id"),content=r.get("content"),
                                       update_time=r.get("update_time")) for r in card["reply_list"]["replies"]],
                                 key=lambda r:r["reply_id"]))
    return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def decide(card, draft, actor, baseline, *, complete, write_unknown=False, document_revision=None):
    """baseline: fingerprint plus ids captured before a potential write."""
    if not complete or card.get("has_more"):
        return {"status":"hold_incomplete"}
    replies=card["reply_list"]["replies"]
    matches=[r for r in replies if r.get("user_id")==actor and reply_text(r)==draft]
    if len(matches)>1:
        return {"status":"hold_duplicate_matches"}
    if matches:
        r=matches[0]
        status="already_present" if r["reply_id"] in baseline["reply_ids"] else "recovered_present"
        return {"status":status,"reply_id":r["reply_id"]}
    if write_unknown:
        # Absence, including a complete read, does not prove a prior write failed.
        return {"status":"hold_unknown_write"}
    if card.get("is_solved") or card.get("is_whole"):
        return {"status":"not_replyable"}
    if fingerprint(card,document_revision)!=baseline["fingerprint"]:
        return {"status":"review_changed_context"}
    if not draft.startswith("Codex 回复："):
        return {"status":"needs_attribution"}
    return {"status":"draft_ready"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    request=json.loads(args.input.read_text(encoding="utf-8-sig"))
    if request["operation"]=="merge_pages":
        result=merge_pages(request["pages"])
    else:
        raise ValueError("unsupported operation")
    # Never replaces a previous successful result on a failed merge.
    temporary=args.output.with_name(args.output.name+".pending")
    temporary.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temporary.replace(args.output)

if __name__=="__main__":
    main()

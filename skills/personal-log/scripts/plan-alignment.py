"""Plan a personal-log alignment archive from locally saved full DocxXML reads."""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass
class Snapshot:
    revision: int
    root: ET.Element


def load_snapshot(path, document_id):
    response = json.loads(path.read_bytes())
    document = response['data']['document']
    if (response.get('ok') is not True or response.get('identity') != 'user'
            or document['document_id'] != document_id
            or type(document.get('revision_id')) is not int):
        raise ValueError('Snapshot does not match the expected user document and revision')
    return Snapshot(document['revision_id'], ET.fromstring(f"<root>{document['content']}</root>"))


def text(node):
    return ''.join(node.itertext()).strip()


def unique_index(nodes, tag, title):
    indices = [i for i, n in enumerate(nodes) if n.tag == tag and text(n) == title]
    if len(indices) != 1:
        raise ValueError(f'Expected a unique {tag} heading for {title}')
    return indices[0]


def end_at(nodes, start, tag, limit):
    return next((i for i in range(start + 1, limit) if nodes[i].tag == tag), limit)


def alignment(root):
    nodes = list(root)
    start = unique_index(nodes, 'h1', '对齐')
    return nodes[start + 1:end_at(nodes, start, 'h1', len(nodes))]


def by_id(nodes):
    boxes = [n for n in nodes if n.tag == 'checkbox' and n.get('id')]
    found = {n.get('id'): n for n in boxes}
    if len(found) != len(boxes):
        raise ValueError('Duplicate checkbox IDs')
    return found


def content(item):
    element = deepcopy(item)
    element.attrib.pop('id', None)
    element.attrib.pop('done', None)
    element.tail = None
    # An empty terminal break may be inserted by the editor when ticking a box.
    while len(element) and element[-1].tag == 'br' and not (element[-1].tail or '').strip():
        element.remove(element[-1])
    return ET.canonicalize(ET.tostring(element, encoding='unicode'))


def active_day(root):
    nodes = list(root)
    at = unique_index(nodes, 'h1', 'TODO')
    if at + 1 >= len(nodes) or nodes[at + 1].tag != 'h2':
        raise ValueError('Current TODO date is missing')
    return text(nodes[at + 1])


def select(current, earlier, date, confirmed):
    if active_day(current.root) != date:
        raise ValueError('Current snapshot is not for the supplied closing date')
    prior = {}
    if earlier and earlier.revision < current.revision and active_day(earlier.root) == date:
        prior = by_id(alignment(earlier.root))
    selected, needs_review = {}, []
    for block_id, item in by_id(alignment(current.root)).items():
        if item.get('done') != 'true' or any(child.tag == 'checkbox' for child in item.iter() if child is not item):
            continue
        if block_id in confirmed:
            selected[block_id] = 'explicit_today'
            continue
        before = prior.get(block_id)
        if before is not None and before.get('done') == 'false' and content(item) == content(before):
            selected[block_id] = 'same_day_unchecked_to_checked'
        else:
            needs_review.append(block_id)
    return selected, needs_review


def history(root, date):
    nodes = list(root)
    month, _, year = date.split('/')
    month_start = unique_index(nodes, 'h1', f'{month}/{year}')
    month_end = end_at(nodes, month_start, 'h1', len(nodes))
    start = month_start + 1 + unique_index(nodes[month_start + 1:month_end], 'h2', date)
    section = nodes[start + 1:end_at(nodes, start, 'h2', month_end)]
    if not section or text(section[0]) != 'TODO':
        raise ValueError('Target is not a daily history section with TODO')
    return section


def preview(current, archived, date, selected):
    root = deepcopy(archived.root)
    moved, already, stale = [], [], []
    if not selected:
        return root, moved, already, stale
    if archived.revision < current.revision:
        raise ValueError('Archive snapshot predates the planning snapshot')
    section = history(root, date)
    headings = [n for n in section if n.tag == 'p' and text(n) == '对齐']
    if len(headings) > 1:
        raise ValueError('Several historical alignment headings match')
    # Confirm only entries under the existing alignment heading, not TODO checkboxes.
    heading = headings[0] if headings else None
    entries = []
    if heading is not None:
        for node in section[section.index(heading) + 1:]:
            if node.tag != 'checkbox':
                break
            entries.append(node)
    old = by_id(entries)
    source = by_id(alignment(root))
    planned = by_id(alignment(current.root))
    for block_id in selected:
        original = planned[block_id]
        candidate = source.get(block_id)
        if block_id in old and candidate is None and old[block_id].get('done') == 'true' and content(old[block_id]) == content(original):
            already.append(block_id)
        elif (candidate is None or block_id in old or candidate.get('done') != 'true'
                or ET.tostring(candidate) != ET.tostring(original)
                or any(content(entry) == content(candidate) for entry in old.values())):
            stale.append(block_id)
        else:
            moved.append(block_id)
    if moved:
        anchor = (entries or headings)[-1] if heading is not None else next(n for n in reversed(section) if n.tag != 'hr')
        offset = list(root).index(anchor) + 1
        if heading is None:
            heading = ET.Element('p')
            ET.SubElement(heading, 'b').text = '对齐'
            root.insert(offset, heading)
            anchor = heading
        for block_id in moved:
            node = source[block_id]
            root.remove(node)
            root.insert(list(root).index(anchor) + 1, node)
            anchor = node
    return root, moved, already, stale


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--document-id', required=True, help='expected document ID from the current authorized log')
    parser.add_argument('--day', required=True, help='closing date in the displayed M/D/YYYY format')
    parser.add_argument('--current', type=Path, required=True, help='full read of the closing date before rollover')
    parser.add_argument('--earlier', type=Path, help='earlier full read on the same displayed date')
    parser.add_argument('--archived', type=Path, help='fresh full read after the TODO archive; enables local preview')
    parser.add_argument('--confirmed-id', action='append', default=[], help='block whose date the user explicitly confirmed')
    parser.add_argument('--preview', type=Path, help='create a new local XML preview file; never overwrite')
    args = parser.parse_args()
    try:
        datetime.strptime(args.day, '%m/%d/%Y')
        if args.preview and not args.archived:
            raise ValueError('--preview requires an --archived snapshot')
        current = load_snapshot(args.current, args.document_id)
        earlier = load_snapshot(args.earlier, args.document_id) if args.earlier else None
        selected, unproven = select(current, earlier, args.day, set(args.confirmed_id))
        data = dict(closing_day=args.day, baseline_revision=current.revision,
                    selection=[dict(block_id=k, evidence=v) for k, v in selected.items()],
                    unproven=unproven)
        if args.archived:
            archived = load_snapshot(args.archived, args.document_id)
            root, moved, already, stale = preview(current, archived, args.day, selected)
            data.update(preview_base_revision=archived.revision, move_ids=moved,
                        already_archived=already, needs_fresh_check=stale)
            if args.preview:
                with args.preview.open('xb') as stream:
                    stream.write(ET.tostring(root, encoding='utf-8'))
    except (OSError, KeyError, TypeError, ValueError, ET.ParseError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(data, ensure_ascii=False))


if __name__ == '__main__':
    main()

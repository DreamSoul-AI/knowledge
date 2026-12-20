"""Create a new protocol copy with an explicit desktop-participant section."""

from pathlib import Path
import argparse
import hashlib
import json

LEGACY = '外部控制将按规则放置顶区；主不额外操作侧栏。'


def prepare(source: Path, output: Path, section: str) -> dict:
    if not section.strip() or any(c in section for c in '\r\n\x00'):
        raise ValueError('Provide one explicitly selected sidebar section name or ID.')
    if source.resolve() == output.resolve():
        raise ValueError('The source protocol must remain unchanged; choose a new output.')
    original = source.read_bytes()
    text = original.decode('utf-8-sig')
    if text.count(LEGACY) != 1:
        raise ValueError('Expected one known legacy sidebar clause; inspect this protocol separately.')
    replacement = (
        f'仅桌面参与聊天由创建者放入本次已确认的侧栏分区「{section}」并回读核对；'
        '不能因立即运行而自行改为置顶。原生子代理没有独立侧栏操作。'
    )
    changed = text.replace(LEGACY, replacement)
    result = changed.encode('utf-8')
    if original.startswith(b'\xef\xbb\xbf'):
        result = b'\xef\xbb\xbf' + result
    # Exclusive creation preserves existing candidate and historical protocols.
    with output.open('xb') as stream:
        stream.write(result)
    return {
        'source': str(source), 'output': str(output), 'sidebar_section': section,
        'source_sha256': hashlib.sha256(original).hexdigest(),
        'output_sha256': hashlib.sha256(result).hexdigest(),
        'protocol_generated_only': True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--sidebar-section', required=True,
                        help='Use the section explicitly selected for this new run.')
    args = parser.parse_args()
    try:
        receipt = prepare(args.source, args.output, args.sidebar_section)
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(1, str(error) + '\n')
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

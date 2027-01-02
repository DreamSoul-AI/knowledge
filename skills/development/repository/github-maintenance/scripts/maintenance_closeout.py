"""Validate an explicitly reviewed local closeout report; no network or writes."""
import argparse
import json
import sys
from pathlib import Path

from maintenance_runtime import closeout_coverage


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path, help='Reviewed JSON report')
    args = parser.parse_args(argv)
    try:
        value = json.loads(args.input.read_text(encoding='utf-8-sig'))
        result = closeout_coverage(value['expected'], value['decisions'],
                                  read_complete=value['read_complete'])
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(json.dumps({'status': 'invalid_report', 'error': str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['maintenance_complete'] else 2


if __name__ == '__main__':
    sys.exit(main())

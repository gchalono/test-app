import argparse
import csv
import json
import sys

from .stats import summarize


def _read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            rows = list(reader)
            return header, rows
    except FileNotFoundError:
        print("error: file not found", file=sys.stderr)
        raise SystemExit(2)
    except StopIteration:
        print("error: CSV file has no header row", file=sys.stderr)
        raise SystemExit(2)


def _format_text(summary, columns):
    lines = []
    for name in columns:
        data = summary[name]
        lines.append(f"Column: {name}")
        lines.append(f"  type: {data['type']}")
        lines.append(f"  count: {data['count']}")
        lines.append(f"  missing: {data['missing']}")
        if data["type"] == "numeric":
            lines.append(f"  min: {data['min']}")
            lines.append(f"  max: {data['max']}")
            lines.append(f"  mean: {data['mean']}")
        else:
            lines.append(f"  distinct: {data['distinct']}")
            lines.append(f"  most_frequent: {data['most_frequent']}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="csvstats")
    parser.add_argument("path")
    parser.add_argument("--columns")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    header, rows = _read_csv(args.path)
    summary = summarize(rows, header)
    columns = header
    if args.columns:
        columns = args.columns.split(",")
        for name in columns:
            if name not in summary:
                print(f"error: unknown column {name}", file=sys.stderr)
                return 2
    filtered = {name: summary[name] for name in columns}
    if args.json:
        print(json.dumps(filtered))
    else:
        print(_format_text(filtered, columns))
    return 0

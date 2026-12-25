from collections import Counter


def _is_missing(value):
    return value is None or value.strip() == ""


def _parse_number(value):
    try:
        if "." in value or "e" in value.lower():
            return float(value)
        return int(value)
    except ValueError:
        return None


def summarize(rows, header):
    columns = {name: [] for name in header}
    for row_index, row in enumerate(rows):
        for idx, name in enumerate(header):
            value = row[idx] if idx < len(row) else ""
            columns[name].append((row_index, value))

    result = {}
    for name in header:
        values = columns[name]
        non_missing = []
        parsed_numbers = []
        numeric = True
        for row_index, value in values:
            if _is_missing(value):
                continue
            non_missing.append((row_index, value))
            parsed = _parse_number(value)
            if parsed is None:
                numeric = False
            else:
                parsed_numbers.append(parsed)
        if numeric and non_missing:
            count = len(parsed_numbers)
            result[name] = {
                "type": "numeric",
                "count": count,
                "missing": len(values) - len(non_missing),
                "min": min(parsed_numbers),
                "max": max(parsed_numbers),
                "mean": round(sum(parsed_numbers) / count, 2),
            }
        else:
            counter = Counter()
            first_seen = {}
            for row_index, value in non_missing:
                counter[value] += 1
                first_seen.setdefault(value, row_index)
            most_frequent = None
            best = None
            for value, count in counter.items():
                candidate = (count, -first_seen[value])
                if best is None or candidate > best:
                    best = candidate
                    most_frequent = value
            result[name] = {
                "type": "text",
                "count": len(non_missing),
                "missing": len(values) - len(non_missing),
                "distinct": len(counter),
                "most_frequent": most_frequent,
            }
    return result

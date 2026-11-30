"""Map workplace sessions to hourly, non-preemptive requests on a common workday."""

import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
URL = "https://ornl.opendatasoft.com/api/explore/v2.1/catalog/datasets/workplace-charging-data/exports/csv"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="local Oak Ridge export, otherwise download it")
    args = parser.parse_args()
    blob = args.source.read_bytes() if args.source else urlopen(URL, timeout=120).read()
    counts = Counter()
    grouped = []
    errors = []
    for r in csv.DictReader(io.StringIO(blob.decode("utf-8-sig")), delimiter=";"):
        counts["source"] += 1
        try:
            start = datetime.fromisoformat(r["start_date_time"])
            end = datetime.fromisoformat(r["end_date_time"])
            peak = float(r["max_charge_power"])
            energy = float(r["energy_charged"])
        except (ValueError, TypeError):
            counts["missing"] += 1
            continue
        p = 1 if peak < 4.95 else 2
        nominal = 3.3 * p
        if not math.isfinite(peak) or not math.isfinite(energy) or energy <= 0 or abs(peak - nominal) > 0.5:
            counts["outside_power_energy"] += 1
            continue
        if start.date() != end.date() or end <= start:
            counts["non_same_day"] += 1
            continue
        origin = start.replace(hour=8, minute=0, second=0, microsecond=0)
        release = max(0, math.ceil((start - origin).total_seconds() / 3600))
        deadline = min(8, math.floor((end - origin).total_seconds() / 3600))
        duration = math.floor(energy / nominal + 0.5)
        if duration < 1 or deadline - release < duration:
            counts["hour_grid"] += 1
            continue
        counts["kept"] += 1
        errors.append(abs(energy - nominal * duration))
        grouped.append((start.date().isoformat(), release, duration, deadline - release - duration + 1, p))
    with (ROOT / "session_counts.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["day", "release", "duration", "starts", "power", "count"])
        for group, n in sorted(Counter(grouped).items()):
            writer.writerow((*group, n))
    summary = {"source": URL, "sha256": hashlib.sha256(blob).hexdigest(), "rows": dict(counts),
               "dates": len(set(row[0] for row in grouped)), "mean_abs_energy_rounding_kwh": sum(errors)/len(errors)}
    (ROOT / "session_provenance.json").write_bytes((json.dumps(summary, indent=2) + "\n").encode())
    print(summary)


if __name__ == "__main__":
    main()

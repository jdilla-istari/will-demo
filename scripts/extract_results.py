#!/usr/bin/env python3
"""Extract all results from the nTop model artifacts.

This script retrieves all output.json and aerodeck_metrics.json artifacts
from the model and displays them in a formatted table for analysis.

Usage:
    python scripts/extract_results.py              # Show all results
    python scripts/extract_results.py --csv        # Output as CSV
    python scripts/extract_results.py --latest 5   # Show only latest 5 results
"""

import argparse
import json
import sys

from istari_client import get_client

MODEL_ID = "ca381159-9f5c-45df-ac25-7c445c3b8dc9"

# Requirements for pass/fail evaluation
REQUIREMENTS = {
    "weight": 275.0,      # lb max
    "range": 1000.0,      # nm min
    "speed": 100.0,       # kts min
}


def extract_all_results(client, model_id):
    """Extract all results from model artifacts."""
    model = client.get_model(model_id)

    outputs = []
    metrics = []

    for artifact in model.artifacts:
        if artifact.name == "output.json":
            try:
                data = json.loads(artifact.read_text())
                if isinstance(data, list):
                    for item in data:
                        if item.get("type") == "json":
                            structural = item["value"]["jsonObject"]
                            outputs.append({
                                "weight_composite": structural.get("Weight_Composite (lbm)", 0),
                                "weight_metal": structural.get("Weight_Metal (lbm)", 0),
                                "displacement": structural.get("wingtipDisplacement (in)", 0),
                            })
            except Exception as e:
                print(f"Warning: Failed to parse output.json: {e}", file=sys.stderr)

        elif "aerodeck_metrics" in artifact.name.lower():
            try:
                data = json.loads(artifact.read_text())
                if "range_mission" in data:
                    rm = data["range_mission"]
                    metrics.append({
                        "range": rm.get("range_nm", 0),
                        "speed": rm.get("cruise_speed_kts", 0),
                        "endurance": rm.get("total_endurance_hr", 0),
                    })
                if "aerodynamic_performance" in data:
                    ap = data["aerodynamic_performance"]
                    if metrics:
                        metrics[-1]["ld_max"] = ap.get("LD_max", 0)
            except Exception as e:
                print(f"Warning: Failed to parse metrics: {e}", file=sys.stderr)

    # Combine outputs and metrics (they should be in same order)
    results = []
    for i, output in enumerate(outputs):
        result = {
            "index": i + 1,
            "weight_total": output["weight_composite"] + output["weight_metal"],
            "weight_composite": output["weight_composite"],
            "weight_metal": output["weight_metal"],
            "displacement": output["displacement"],
        }
        if i < len(metrics):
            result.update(metrics[i])
        else:
            result["range"] = "N/A"
            result["speed"] = "N/A"
        results.append(result)

    return results


def evaluate_result(result):
    """Check if a result meets all requirements."""
    weight_ok = result["weight_total"] <= REQUIREMENTS["weight"]
    range_ok = isinstance(result.get("range"), (int, float)) and result["range"] >= REQUIREMENTS["range"]
    speed_ok = isinstance(result.get("speed"), (int, float)) and result["speed"] >= REQUIREMENTS["speed"]

    if weight_ok and range_ok and speed_ok:
        return "PASS"

    fails = []
    if not weight_ok:
        fails.append("weight")
    if not range_ok:
        fails.append("range")
    if not speed_ok:
        fails.append("speed")
    return f"FAIL ({', '.join(fails)})"


def print_table(results, latest=None):
    """Print results as a formatted table."""
    if latest:
        results = results[-latest:]

    print("=" * 85)
    print("WING OPTIMIZATION RESULTS")
    print("=" * 85)
    print(f"Requirements: Weight <= {REQUIREMENTS['weight']} lb, "
          f"Range >= {REQUIREMENTS['range']} nm, Speed >= {REQUIREMENTS['speed']} kts")
    print("-" * 85)
    print(f"{'#':>3} | {'Weight (lb)':>11} | {'Range (nm)':>10} | {'Speed (kts)':>11} | {'Status':<25}")
    print("-" * 85)

    for r in sorted(results, key=lambda x: x["weight_total"]):
        status = evaluate_result(r)
        range_str = f"{r['range']:.0f}" if isinstance(r.get("range"), (int, float)) else "N/A"
        speed_str = f"{r['speed']}" if isinstance(r.get("speed"), (int, float)) else "N/A"
        print(f"{r['index']:>3} | {r['weight_total']:>11.2f} | {range_str:>10} | {speed_str:>11} | {status:<25}")

    print("-" * 85)

    # Summary
    passing = [r for r in results if evaluate_result(r) == "PASS"]
    if passing:
        best = min(passing, key=lambda x: x["weight_total"])
        print(f"\nBEST PASSING CONFIG: #{best['index']} - {best['weight_total']:.2f} lb, {best['range']:.0f} nm")
    else:
        closest = min(results, key=lambda x: x["weight_total"])
        print(f"\nNO PASSING CONFIG FOUND. Closest: #{closest['index']} - {closest['weight_total']:.2f} lb")


def print_csv(results, latest=None):
    """Print results as CSV."""
    if latest:
        results = results[-latest:]

    print("index,weight_total,weight_composite,weight_metal,range,speed,status")
    for r in results:
        status = evaluate_result(r)
        range_val = r.get("range", "")
        speed_val = r.get("speed", "")
        print(f"{r['index']},{r['weight_total']:.2f},{r['weight_composite']:.2f},"
              f"{r['weight_metal']:.2f},{range_val},{speed_val},{status}")


def main():
    parser = argparse.ArgumentParser(description="Extract nTop optimization results")
    parser.add_argument("--csv", action="store_true", help="Output as CSV")
    parser.add_argument("--latest", type=int, help="Show only latest N results")
    args = parser.parse_args()

    client = get_client()
    results = extract_all_results(client, MODEL_ID)

    if not results:
        print("No results found.")
        return 1

    if args.csv:
        print_csv(results, args.latest)
    else:
        print_table(results, args.latest)

    return 0


if __name__ == "__main__":
    sys.exit(main())

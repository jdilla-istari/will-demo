#!/usr/bin/env python3
"""Run an nTop analysis job on the Istari platform.

This script submits a job to run the Group3-UAS-Wing model with configurable
parameters and polls until completion.

Usage:
    python scripts/run_ntop_job.py                    # Run with default parameters
    python scripts/run_ntop_job.py --span 160         # Custom span (inches)
    python scripts/run_ntop_job.py --le-sweep1 35     # Custom leading edge sweep
    python scripts/run_ntop_job.py --no-wait          # Submit without waiting for completion
"""

import argparse
import json
import sys
import time

from istari_client import get_client

try:
    from istari_digital_client import JobStatusName
except ImportError:
    # Fallback for older SDK versions
    JobStatusName = None

# Target model configuration
MODEL_ID = "ca381159-9f5c-45df-ac25-7c445c3b8dc9"
MODEL_EXTERNAL_ID = "group3-uas-demo-wing-model"

# Default parameters (baseline configuration)
DEFAULT_PARAMS = {
    "LOA In": 99.0,           # Length overall (inches)
    "Span": 144.0,            # Wingspan (inches)
    "LE Sweep P1": 30.0,      # Leading edge sweep panel 1 (degrees)
    "LE Sweep P2": 30.0,      # Leading edge sweep panel 2 (degrees)
    "TE Sweep P1": -46.0,     # Trailing edge sweep panel 1 (degrees)
    "TE Sweep P2": 30.0,      # Trailing edge sweep panel 2 (degrees)
    "Panel Break Span %": 0.3, # Panel break location (fraction)
    "MAIN PATH": "/home/bradrothenberg/nTopGrp3/output/"
}


def build_input_json(params: dict) -> dict:
    """Build the nTop input JSON structure from parameter dict."""
    inputs = []

    for name, value in params.items():
        entry = {"name": name, "value": value}

        # Add type and units based on parameter name
        if name == "MAIN PATH":
            entry["type"] = "file_path"
        elif name == "Panel Break Span %":
            entry["type"] = "real"
        elif "Sweep" in name:
            entry["type"] = "real"
            entry["units"] = "deg"
        else:
            entry["type"] = "real"
            entry["units"] = "in"

        inputs.append(entry)

    return {"inputs": inputs}


def submit_job(client, model_id: str, input_json: dict, verbose: bool = True):
    """Submit an nTop job and return the job object."""
    if verbose:
        print(f"Submitting job to model: {model_id}")
        print(f"Parameters:")
        for inp in input_json["inputs"]:
            units = inp.get("units", "")
            print(f"  {inp['name']}: {inp['value']} {units}".strip())

    job = client.add_job(
        model_id=model_id,
        function="@ntop:run_model",
        tool_name="ntopcl",
        tool_version="5.30",
        operating_system="RHEL 8",
        parameters={"ntop_input_json": input_json},
    )

    if verbose:
        print(f"\nJob submitted: {job.id}")

    return job


def wait_for_completion(client, job, poll_interval: int = 10, verbose: bool = True):
    """Poll until job completes or fails."""
    if verbose:
        print(f"\nWaiting for job completion (polling every {poll_interval}s)...")

    terminal_states = ["COMPLETED", "FAILED"]

    while True:
        job = client.get_job(job.id)
        status_name = job.status.name

        # Handle both enum and string status
        if hasattr(status_name, 'name'):
            status_str = status_name.name
        else:
            status_str = str(status_name)

        if verbose:
            print(f"  Status: {status_str}")

        if status_str in terminal_states:
            break

        time.sleep(poll_interval)

    return job, status_str


def extract_results(client, model_id: str, verbose: bool = True):
    """Extract results from the model's artifacts after job completion."""
    model = client.get_model(model_id)
    results = {}

    if verbose:
        print(f"\nArtifacts ({len(model.artifacts)}):")

    for artifact in model.artifacts:
        if verbose:
            print(f"  - {artifact.name}")

        # Parse output.json for structural results
        if artifact.name == "output.json":
            try:
                data = json.loads(artifact.read_text())
                if isinstance(data, list):
                    for item in data:
                        if item.get("type") == "json":
                            results["structural"] = item["value"]["jsonObject"]
            except Exception as e:
                if verbose:
                    print(f"    (failed to parse: {e})")

        # Parse aerodeck metrics for flight performance
        if "aerodeck_metrics" in artifact.name.lower():
            try:
                results["aerodeck"] = json.loads(artifact.read_text())
            except Exception as e:
                if verbose:
                    print(f"    (failed to parse: {e})")

    return results


def print_results(results: dict):
    """Print a summary of the job results."""
    print("\n" + "="*50)
    print("RESULTS SUMMARY")
    print("="*50)

    if "structural" in results:
        s = results["structural"]
        weight_composite = s.get("Weight_Composite (lbm)", 0)
        weight_metal = s.get("Weight_Metal (lbm)", 0)
        displacement = s.get("wingtipDisplacement (in)", 0)

        print(f"\nStructural Analysis:")
        print(f"  Composite Weight: {weight_composite:.2f} lbm")
        print(f"  Metal Weight:     {weight_metal:.2f} lbm")
        print(f"  Total Weight:     {weight_composite + weight_metal:.2f} lbm")
        print(f"  Wingtip Displacement: {displacement:.4f} in")

    if "aerodeck" in results:
        a = results["aerodeck"]

        if "range_mission" in a:
            rm = a["range_mission"]
            print(f"\nMission Performance:")
            print(f"  Range:      {rm.get('range_nm', 0):.0f} nm")
            print(f"  Cruise:     {rm.get('cruise_speed_kts', 0)} kts")
            print(f"  Endurance:  {rm.get('total_endurance_hr', 0):.1f} hr")

        if "aerodynamic_performance" in a:
            ap = a["aerodynamic_performance"]
            print(f"\nAerodynamic Performance:")
            print(f"  L/D Max: {ap.get('LD_max', 0):.1f}")


def main():
    parser = argparse.ArgumentParser(
        description="Run an nTop analysis job on Istari",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Run with baseline parameters
  %(prog)s --span 160               # Increase wingspan to 160 inches
  %(prog)s --le-sweep1 35           # Change leading edge sweep
  %(prog)s --no-wait                # Submit job without waiting
  %(prog)s --params params.json     # Load parameters from JSON file
        """
    )

    # Parameter overrides
    parser.add_argument("--loa", type=float, help="Length overall (inches)")
    parser.add_argument("--span", type=float, help="Wingspan (inches)")
    parser.add_argument("--le-sweep1", type=float, help="LE sweep panel 1 (degrees)")
    parser.add_argument("--le-sweep2", type=float, help="LE sweep panel 2 (degrees)")
    parser.add_argument("--te-sweep1", type=float, help="TE sweep panel 1 (degrees)")
    parser.add_argument("--te-sweep2", type=float, help="TE sweep panel 2 (degrees)")
    parser.add_argument("--panel-break", type=float, help="Panel break span fraction (0-1)")

    # Other options
    parser.add_argument("--params", type=str, help="Load parameters from JSON file")
    parser.add_argument("--no-wait", action="store_true", help="Don't wait for completion")
    parser.add_argument("--poll-interval", type=int, default=10, help="Polling interval in seconds")
    parser.add_argument("--quiet", action="store_true", help="Minimal output")

    args = parser.parse_args()
    verbose = not args.quiet

    # Build parameters
    params = DEFAULT_PARAMS.copy()

    # Load from file if specified
    if args.params:
        with open(args.params) as f:
            file_params = json.load(f)
            if "ntop_input_json" in file_params:
                # Handle wrapped format
                for inp in file_params["ntop_input_json"]["inputs"]:
                    params[inp["name"]] = inp["value"]
            else:
                params.update(file_params)

    # Apply CLI overrides
    if args.loa is not None:
        params["LOA In"] = args.loa
    if args.span is not None:
        params["Span"] = args.span
    if args.le_sweep1 is not None:
        params["LE Sweep P1"] = args.le_sweep1
    if args.le_sweep2 is not None:
        params["LE Sweep P2"] = args.le_sweep2
    if args.te_sweep1 is not None:
        params["TE Sweep P1"] = args.te_sweep1
    if args.te_sweep2 is not None:
        params["TE Sweep P2"] = args.te_sweep2
    if args.panel_break is not None:
        params["Panel Break Span %"] = args.panel_break

    # Build input JSON
    input_json = build_input_json(params)

    # Connect and submit
    client = get_client()
    job = submit_job(client, MODEL_ID, input_json, verbose=verbose)

    if args.no_wait:
        print(f"\nJob ID: {job.id}")
        print("Use 'python -c \"from scripts.istari_client import get_client; j=get_client().get_job('<job_id>'); print(j.status.name)\"' to check status")
        return 0

    # Wait for completion
    job, status = wait_for_completion(client, job, poll_interval=args.poll_interval, verbose=verbose)

    if status == "FAILED":
        print(f"\nJob FAILED!")
        print(f"Message: {job.status.message if hasattr(job.status, 'message') else 'N/A'}")
        return 1

    # Extract and display results
    results = extract_results(client, MODEL_ID, verbose=verbose)

    if results:
        print_results(results)

    print("\nDone!")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Submit multiple nTop jobs with different configurations.

This script submits multiple jobs in parallel and optionally waits for completion.

Usage:
    # Submit jobs defined in a JSON file
    python scripts/batch_submit.py configs.json

    # Submit and wait for completion
    python scripts/batch_submit.py configs.json --wait

Example configs.json:
[
    {"span": 105},
    {"span": 110},
    {"span": 108, "panel_break": 0.4},
    {"span": 115, "le_sweep1": 25}
]
"""

import argparse
import json
import sys
import time

from istari_client import get_client

try:
    from istari_digital_client import JobStatusName
except ImportError:
    JobStatusName = None

MODEL_ID = "ca381159-9f5c-45df-ac25-7c445c3b8dc9"

DEFAULT_PARAMS = {
    "LOA In": 99.0,
    "Span": 144.0,
    "LE Sweep P1": 30.0,
    "LE Sweep P2": 30.0,
    "TE Sweep P1": -46.0,
    "TE Sweep P2": 30.0,
    "Panel Break Span %": 0.3,
    "MAIN PATH": "/home/bradrothenberg/nTopGrp3/output/"
}

# Map short names to full parameter names
PARAM_MAP = {
    "loa": "LOA In",
    "span": "Span",
    "le_sweep1": "LE Sweep P1",
    "le_sweep2": "LE Sweep P2",
    "te_sweep1": "TE Sweep P1",
    "te_sweep2": "TE Sweep P2",
    "panel_break": "Panel Break Span %",
}


def build_input_json(params: dict) -> dict:
    """Build nTop input JSON from parameters."""
    inputs = []
    for name, value in params.items():
        entry = {"name": name, "value": value}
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


def submit_job(client, params: dict, verbose: bool = True):
    """Submit a single job with given parameters."""
    # Start with defaults and apply overrides
    full_params = DEFAULT_PARAMS.copy()
    for key, value in params.items():
        full_name = PARAM_MAP.get(key, key)
        if full_name in full_params:
            full_params[full_name] = value

    input_json = build_input_json(full_params)

    job = client.add_job(
        model_id=MODEL_ID,
        function="@ntop:run_model",
        tool_name="ntopcl",
        tool_version="5.30",
        operating_system="RHEL 8",
        parameters={"ntop_input_json": input_json},
    )

    if verbose:
        config_str = ", ".join(f"{k}={v}" for k, v in params.items())
        print(f"Submitted: {job.id} ({config_str})")

    return job


def wait_for_jobs(client, jobs: list, poll_interval: int = 30):
    """Wait for all jobs to complete."""
    terminal_states = [JobStatusName.COMPLETED, JobStatusName.FAILED] if JobStatusName else ["COMPLETED", "FAILED"]

    print(f"\nWaiting for {len(jobs)} jobs to complete...")
    while True:
        all_done = True
        statuses = []

        for job_id, config in jobs:
            job = client.get_job(job_id)
            status = job.status.name
            status_str = status.name if hasattr(status, "name") else str(status)
            statuses.append((config, status_str))

            if status not in terminal_states and status_str not in ["COMPLETED", "FAILED"]:
                all_done = False

        # Print status update
        for config, status in statuses:
            config_str = ", ".join(f"{k}={v}" for k, v in config.items())
            print(f"  {config_str}: {status}")

        if all_done:
            print("\nAll jobs finished!")
            break

        print(f"  --- waiting {poll_interval}s ---")
        time.sleep(poll_interval)


def main():
    parser = argparse.ArgumentParser(description="Submit batch nTop jobs")
    parser.add_argument("config_file", help="JSON file with list of configurations")
    parser.add_argument("--wait", action="store_true", help="Wait for jobs to complete")
    parser.add_argument("--poll-interval", type=int, default=30, help="Polling interval (seconds)")
    args = parser.parse_args()

    # Load configurations
    with open(args.config_file) as f:
        configs = json.load(f)

    if not isinstance(configs, list):
        print("Error: Config file must contain a JSON array of configurations")
        return 1

    print(f"Submitting {len(configs)} jobs...")

    client = get_client()
    jobs = []

    for config in configs:
        job = submit_job(client, config)
        jobs.append((job.id, config))

    print(f"\nSubmitted {len(jobs)} jobs")

    if args.wait:
        wait_for_jobs(client, jobs, args.poll_interval)

    return 0


if __name__ == "__main__":
    sys.exit(main())

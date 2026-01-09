#!/usr/bin/env python3
"""Check the status of an Istari job.

Usage:
    python scripts/check_job.py <job_id>
    python scripts/check_job.py --latest         # Check most recent job
    python scripts/check_job.py --list           # List recent jobs
"""

import argparse
import sys

from istari_client import get_client


def check_job(client, job_id: str):
    """Check and display status of a specific job."""
    job = client.get_job(job_id)

    print(f"Job ID: {job.id}")
    print(f"Name: {getattr(job, 'name', 'N/A')}")
    print(f"Status: {job.status.name}")

    if hasattr(job.status, 'message') and job.status.message:
        print(f"Message: {job.status.message}")

    if hasattr(job.status, 'created'):
        print(f"Last Updated: {job.status.created}")


def list_jobs(client, count: int = 10):
    """List recent jobs."""
    jobs = client.list_jobs()

    print(f"Total jobs: {jobs.total}\n")
    print(f"{'ID':<38} {'Status':<12} {'Name'}")
    print("-" * 80)

    for job in jobs.items[:count]:
        status = job.status.name
        if hasattr(status, 'name'):
            status_str = status.name
        else:
            status_str = str(status).split('.')[-1]

        name = getattr(job, 'name', 'N/A')
        print(f"{job.id}  {status_str:<12} {name}")


def main():
    parser = argparse.ArgumentParser(description="Check Istari job status")
    parser.add_argument("job_id", nargs="?", help="Job ID to check")
    parser.add_argument("--latest", action="store_true", help="Check most recent job")
    parser.add_argument("--list", action="store_true", help="List recent jobs")
    parser.add_argument("-n", type=int, default=10, help="Number of jobs to list (default: 10)")

    args = parser.parse_args()

    client = get_client()

    if args.list:
        list_jobs(client, args.n)
    elif args.latest:
        jobs = client.list_jobs()
        if jobs.items:
            check_job(client, jobs.items[0].id)
        else:
            print("No jobs found")
    elif args.job_id:
        check_job(client, args.job_id)
    else:
        parser.print_help()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

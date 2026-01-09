#!/usr/bin/env python3
"""Download a file from Istari Digital by ID or name."""

import argparse
import sys
from pathlib import Path

from istari_client import get_client


def find_file_by_name(client, name: str):
    """Find a file by name (searches through all files)."""
    for f in client.list_files().iter_items():
        if f.revisions and f.revisions[0].name == name:
            return f
    return None


def download_file(file_id: str = None, file_name: str = None, output_dir: str = "."):
    """Download a file by ID or name.

    Args:
        file_id: UUID of the file to download
        file_name: Name of the file to download (searches all files)
        output_dir: Directory to save the file (default: current directory)
    """
    client = get_client()

    # Get the file
    if file_id:
        print(f"Fetching file by ID: {file_id}")
        file = client.get_file(file_id)
    elif file_name:
        print(f"Searching for file: {file_name}")
        file = find_file_by_name(client, file_name)
        if not file:
            print(f"Error: File '{file_name}' not found")
            sys.exit(1)
    else:
        print("Error: Must provide either --id or --name")
        sys.exit(1)

    # Get the latest revision
    if not file.revisions:
        print(f"Error: File {file.id} has no revisions")
        sys.exit(1)

    revision = file.revisions[0]
    print(f"Found: {revision.name} (size: {revision.size} bytes)")

    # Download using revision.read_bytes()
    # Note: client.read_contents() does NOT work - must use revision methods
    print("Downloading...")
    contents = revision.read_bytes()

    # Save to output directory
    output_path = Path(output_dir) / revision.name
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        f.write(contents)

    print(f"Saved to: {output_path}")
    print(f"Size: {len(contents)} bytes")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Download a file from Istari Digital")
    parser.add_argument("--id", dest="file_id", help="File UUID to download")
    parser.add_argument("--name", dest="file_name", help="File name to search for and download")
    parser.add_argument("--output", "-o", default=".", help="Output directory (default: current directory)")

    args = parser.parse_args()

    if not args.file_id and not args.file_name:
        parser.error("Must provide either --id or --name")

    download_file(file_id=args.file_id, file_name=args.file_name, output_dir=args.output)


if __name__ == "__main__":
    main()

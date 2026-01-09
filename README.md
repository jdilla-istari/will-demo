# Istari Digital nTop Wing Optimization Demo

Scripts and tools for running nTop wing optimization jobs via the Istari Digital platform.

## Setup

### Requirements

- Python 3.10-3.13
- Istari Digital account with API access

### Installation

```bash
# Create virtual environment
python3.13 -m venv venv
source venv/bin/activate

# Install dependencies
pip install istari-digital-client
```

### Configuration

Set your Istari Digital PAT as an environment variable:

```bash
export ISTARI_PAT="your-pat-token-here"
```

Or copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
# Edit .env with your PAT
```

## Usage

### List Files

```bash
python scripts/list_files.py
```

### Download Files

```bash
python scripts/download_file.py --name baseline_aerodeck.html
python scripts/download_file.py --id <file-uuid>
```

### Run nTop Jobs

```bash
# Run with default parameters
python scripts/run_ntop_job.py

# Run with custom parameters
python scripts/run_ntop_job.py --span 145 --loa 85 --le-sweep1 45

# Submit without waiting for completion
python scripts/run_ntop_job.py --no-wait
```

### Check Job Status

```bash
python scripts/check_job.py --list       # List recent jobs
python scripts/check_job.py --latest     # Check most recent job
python scripts/check_job.py <job-id>     # Check specific job
```

### Extract Results

```bash
python scripts/extract_results.py            # Display results table
python scripts/extract_results.py --csv      # Export as CSV
python scripts/extract_results.py --latest 5 # Show latest 5 results
```

### Batch Submit

```bash
python scripts/batch_submit.py configs.json        # Submit from config file
python scripts/batch_submit.py configs.json --wait # Submit and wait for completion
```

## Parameter Constraints

| Parameter | Min | Max | Default |
|-----------|-----|-----|---------|
| Length Overall (in) | 72 | 192 | 99 |
| Wingspan (in) | 140 | 150 | 144 |
| LE Sweep Inboard (deg) | 0 | 65 | 30 |
| LE Sweep Outboard (deg) | -20 | 60 | 30 |
| TE Sweep Inboard (deg) | -60 | 60 | -46 |
| TE Sweep Outboard (deg) | -60 | 60 | 30 |
| Panel Break Span Fraction | 0.1 | 0.75 | 0.3 |

## Documentation

See [CLAUDE.md](CLAUDE.md) for detailed API documentation and optimization methodology.

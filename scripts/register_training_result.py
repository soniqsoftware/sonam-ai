"""Report a Colab/Kaggle training result back to SonaM.1.

Usage (set secrets in the notebook environment, never hardcode):
    export SONAM_API_BASE=https://your-backend.example.com
    export SONAM_API_KEY=sonam_...        # from POST /api/v1/api-keys (shown once)
    python scripts/register_training_result.py \
        --job-id <uuid> --status succeeded \
        --checkpoint-path "hf://<org>/<repo>" \
        --metrics '{"loss": 1.23, "eval_accuracy": 0.8}'

Uses only stdlib. Exit code 0 on success, 1 on any API/HTTP error.
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error


def main() -> int:
    p = argparse.ArgumentParser(description="Sync training job result to SonaM.1")
    p.add_argument("--job-id", required=True)
    p.add_argument("--status", required=True, choices=["running", "succeeded", "failed", "cancelled"])
    p.add_argument("--checkpoint-path")
    p.add_argument("--logs-url")
    p.add_argument("--metrics", help='JSON object, e.g. {"loss": 1.2}')
    args = p.parse_args()

    base = os.environ.get("SONAM_API_BASE", "").rstrip("/")
    api_key = os.environ.get("SONAM_API_KEY", "")
    token = os.environ.get("SUPABASE_ACCESS_TOKEN", "")
    if not base:
        print("ERROR: set SONAM_API_BASE", file=sys.stderr); return 1
    if not api_key and not token:
        print("ERROR: set SONAM_API_KEY (preferred for notebooks) or SUPABASE_ACCESS_TOKEN", file=sys.stderr); return 1

    body = {"status": args.status}
    if args.checkpoint_path: body["checkpoint_path"] = args.checkpoint_path
    if args.logs_url: body["logs_url"] = args.logs_url
    if args.metrics:
        try: body["metrics"] = json.loads(args.metrics)
        except json.JSONDecodeError as e:
            print(f"ERROR: --metrics is not valid JSON: {e}", file=sys.stderr); return 1

    req = urllib.request.Request(
        f"{base}/api/v1/training/jobs/{args.job_id}", method="PATCH",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 **({"X-Sonam-Api-Key": api_key} if api_key else {"Authorization": f"Bearer {token}"})})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 (user's own API base)
            print(resp.read().decode()[:1000])
            return 0
    except urllib.error.HTTPError as e:
        print(f"ERROR: HTTP {e.code}: {e.read().decode()[:500]}", file=sys.stderr); return 1
    except OSError as e:
        print(f"ERROR: request failed: {e}", file=sys.stderr); return 1


if __name__ == "__main__":
    raise SystemExit(main())

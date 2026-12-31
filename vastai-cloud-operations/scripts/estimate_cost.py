#!/usr/bin/env python3
"""Estimate Vast.ai GPU, storage, and bandwidth costs."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal


HOURS_PER_MONTH = Decimal("720")


def nonnegative_decimal(value: str) -> Decimal:
    parsed = Decimal(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be non-negative")
    return parsed


def money(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.000001'))}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Estimate all-in Vast.ai instance cost in USD."
    )
    parser.add_argument("--gpu-hourly", required=True, type=nonnegative_decimal)
    parser.add_argument("--runtime-hours", required=True, type=nonnegative_decimal)
    parser.add_argument("--storage-gb", required=True, type=nonnegative_decimal)
    parser.add_argument(
        "--storage-monthly-per-gb", required=True, type=nonnegative_decimal
    )
    parser.add_argument(
        "--instance-hours",
        required=True,
        type=nonnegative_decimal,
        help="Total lifetime including setup, transfers, and cleanup.",
    )
    parser.add_argument("--download-gb", default=Decimal("0"), type=nonnegative_decimal)
    parser.add_argument(
        "--download-per-gb", default=Decimal("0"), type=nonnegative_decimal
    )
    parser.add_argument("--upload-gb", default=Decimal("0"), type=nonnegative_decimal)
    parser.add_argument(
        "--upload-per-gb", default=Decimal("0"), type=nonnegative_decimal
    )
    args = parser.parse_args()

    gpu = args.gpu_hourly * args.runtime_hours
    storage = (
        args.storage_gb
        * args.storage_monthly_per_gb
        * args.instance_hours
        / HOURS_PER_MONTH
    )
    download = args.download_gb * args.download_per_gb
    upload = args.upload_gb * args.upload_per_gb
    total = gpu + storage + download + upload

    print(
        json.dumps(
            {
                "currency": "USD",
                "assumption": "30-day month (720 hours)",
                "gpu": money(gpu),
                "storage": money(storage),
                "download": money(download),
                "upload": money(upload),
                "total": money(total),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

"""Shared feature definitions for batch training and online scoring."""

import numpy as np

EXTRA = [
    "dst_mean",
    "packet_rate",
    "byte_rate",
    "reply_packets_per_request",
    "reply_bytes_per_request",
]


def expand(x):
    duration, src, dst, sbytes, dbytes, _ = x.T
    # Bound near-zero durations to a millisecond for derived rates.
    seconds = np.maximum(duration, 0.001)
    return np.column_stack(
        (
            x,
            dbytes / np.maximum(dst, 1),
            (src + dst) / seconds,
            (sbytes + dbytes) / seconds,
            dst / np.maximum(src, 1),
            dbytes / np.maximum(sbytes, 1),
        )
    )

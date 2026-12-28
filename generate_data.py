#!/usr/bin/env python3
"""Generate synthetic K-means input data (plain Python, no extra installs).

Output: one point per line, D comma-separated values with 6 decimals,
no header, no ID and no cluster label. Example for D = 4:
    23.481920,71.003415,45.920013,8.557102

Usage:
    python3 generate_data.py                # 10,000,000 points -> data/input.txt
    python3 generate_data.py --n 5000000    # 5,000,000 points

The same settings and seed always give the same data.
"""
import argparse
import random
from pathlib import Path

DEFAULT_OUTPUT = Path(__file__).resolve().parent / "data" / "input.txt"

# Centres stay between 20 and 80 so that nearly all points fall within 0-100.
CENTRE_MIN = 20.0
CENTRE_MAX = 80.0
CLUSTER_STD = 5.0


def generate(n, d, k, seed, output):
    """Write n points with d values each, drawn from k Gaussian clusters."""
    rng = random.Random(seed)

    centres = [
        [rng.uniform(CENTRE_MIN, CENTRE_MAX) for _ in range(d)]
        for _ in range(k)
    ]

    output.parent.mkdir(parents=True, exist_ok=True)

    # newline="\n" keeps Linux line endings even when run on Windows.
    with open(output, "w", encoding="ascii", newline="\n") as f:
        for _ in range(n):
            # A random cluster per point keeps the clusters mixed. This matters
            # because the first K lines are used as the starting centroids.
            centre = centres[rng.randrange(k)]
            f.write(",".join(f"{rng.gauss(c, CLUSTER_STD):.6f}" for c in centre) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Generate K-means input data.")
    parser.add_argument("--n", type=int, default=10_000_000, help="number of points")
    parser.add_argument("--d", type=int, default=4, help="values per point")
    parser.add_argument("--k", type=int, default=8, help="number of clusters")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="output file")
    args = parser.parse_args()

    if args.d < 1 or args.k < 1:
        parser.error("--d and --k must be at least 1")
    if args.n < args.k:
        parser.error("--n must be at least --k")

    print(f"Generating N={args.n:,} D={args.d} K={args.k} seed={args.seed} ...")
    generate(args.n, args.d, args.k, args.seed, args.output)
    size_mb = args.output.stat().st_size / 1_000_000
    print(f"Done: {args.output} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()

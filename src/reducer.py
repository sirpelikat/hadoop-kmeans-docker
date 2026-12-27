#!/usr/bin/env python3
"""K-means reducer (update step) for Hadoop Streaming.

Input  (stdin): cluster_id<TAB>count,sum1,sum2,...   (sorted by cluster_id)
Output (stdout): cluster_id<TAB>c1,c2,...<TAB>count

Adds up the partial sums from all mappers, then divides by the number of points
to get the new centroid of each cluster.
"""
import sys
from itertools import groupby


def parse(lines):
    """Yield (cluster_id, [count, sum1, sum2, ...]) for each input line."""
    for line in lines:
        if line.strip():
            cluster_id, values = line.split("\t")
            yield cluster_id, [float(v) for v in values.split(",")]


def main():
    # Hadoop sorts by key, so all lines of one cluster arrive together.
    for cluster_id, group in groupby(parse(sys.stdin), key=lambda pair: pair[0]):
        count, *sums = [sum(column) for column in zip(*(values for _, values in group))]
        centroid = ",".join(repr(s / count) for s in sums)
        print(f"{cluster_id}\t{centroid}\t{int(count)}")


if __name__ == "__main__":
    main()

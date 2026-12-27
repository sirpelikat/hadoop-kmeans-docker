#!/usr/bin/env python3
"""K-means mapper (assignment step) for Hadoop Streaming.

Input  (stdin): one point per line, e.g. 23.481920,71.003415,45.920013,8.557102
Side file     : centroids.txt, one "cluster_id<TAB>c1,c2,..." line per cluster
Output (stdout): cluster_id<TAB>count,sum1,sum2,...

Each mapper adds up its own points per cluster and emits one line per cluster,
instead of one line per point. The result is the same, but far less data has to
travel over the network during the shuffle.
"""
import sys

CENTROIDS_FILE = "centroids.txt"


def load_centroids(path):
    """Return a list of (cluster_id, coordinates)."""
    centroids = []
    with open(path) as f:
        for line in f:
            if line.strip():
                cluster_id, coords = line.split("\t")[:2]
                centroids.append((int(cluster_id), [float(v) for v in coords.split(",")]))
    return centroids


def nearest(point, centroids):
    """Return the id of the closest centroid (squared Euclidean distance)."""
    best_id = -1
    best_dist = float("inf")
    for cluster_id, centroid in centroids:
        dist = 0.0
        for p, c in zip(point, centroid):
            diff = p - c
            dist += diff * diff
        if dist < best_dist:
            best_dist = dist
            best_id = cluster_id
    return best_id


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else CENTROIDS_FILE
    centroids = load_centroids(path)
    dims = len(centroids[0][1])

    counts = {cluster_id: 0 for cluster_id, _ in centroids}
    sums = {cluster_id: [0.0] * dims for cluster_id, _ in centroids}

    for line in sys.stdin:
        if not line.strip():
            continue
        point = [float(v) for v in line.split(",")]
        if len(point) != dims:
            raise ValueError(f"expected {dims} values, got: {line!r}")

        cluster_id = nearest(point, centroids)
        counts[cluster_id] += 1
        total = sums[cluster_id]
        for i, value in enumerate(point):
            total[i] += value

    for cluster_id, count in counts.items():
        if count:
            # repr() keeps full precision.
            print(f"{cluster_id}\t{count},{','.join(map(repr, sums[cluster_id]))}")


if __name__ == "__main__":
    main()

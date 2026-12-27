#!/usr/bin/env python3
"""K-means driver: repeats the MapReduce job until the centroids stop moving.

Run on Hadoop (inside the namenode container, input.txt already in HDFS):
    python3 /src/driver.py

Run locally without Hadoop, to test on a small sample:
    python src/driver.py --local --input data/sample.txt

As in Assignment 1, the first K points are the starting centroids and a cluster
that receives no points keeps its old centroid.
"""
import argparse
import subprocess
import sys
import tempfile
import time
from itertools import islice
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
MAPPER = SRC_DIR / "mapper.py"
REDUCER = SRC_DIR / "reducer.py"
STREAMING_JAR = "/opt/hadoop/share/hadoop/tools/lib/hadoop-streaming-3.3.6.jar"
DEFAULT_INPUT = "/user/root/input/input.txt"
DEFAULT_RESULT = SRC_DIR.parent / "data" / "centroids.txt"  # /data in the container


def first_points(args):
    """Read the first K points of the input as the starting centroids."""
    if args.local:
        with open(args.input) as f:
            lines = list(islice(f, args.k))
    else:
        proc = subprocess.Popen(
            ["hdfs", "dfs", "-cat", args.input], stdout=subprocess.PIPE, text=True
        )
        lines = list(islice(proc.stdout, args.k))
        proc.kill()  # only the first K lines are needed
        proc.stdout.close()
        proc.wait()
    if len(lines) < args.k:
        sys.exit(f"Error: could not read {args.k} points from {args.input}")
    return {i: [float(v) for v in line.split(",")] for i, line in enumerate(lines)}


def write_centroids(centroids, path):
    with open(path, "w", newline="\n") as f:
        for cluster_id, coords in sorted(centroids.items()):
            f.write(f"{cluster_id}\t{','.join(map(repr, coords))}\n")


def run_hadoop(args, centroids_file, iteration):
    """Run one MapReduce job on Hadoop and return the reducer output."""
    output = f"{args.output}/iter_{iteration:03d}"
    # Hadoop refuses to start if the output folder is left over from an old run.
    subprocess.run(["hdfs", "dfs", "-rm", "-r", "-f", "-skipTrash", output], check=True)
    subprocess.run(
        [
            "hadoop", "jar", STREAMING_JAR,
            "-D", f"mapreduce.job.name=kmeans-iter-{iteration}",
            "-D", f"mapreduce.job.maps={args.maps}",
            "-D", "mapreduce.job.reduces=1",
            "-files", f"{MAPPER},{REDUCER},{centroids_file}",
            "-mapper", "python3 mapper.py",
            "-reducer", "python3 reducer.py",
            "-input", args.input,
            "-output", output,
        ],
        check=True,
    )
    return subprocess.run(
        ["hdfs", "dfs", "-cat", f"{output}/part-*"],
        check=True, stdout=subprocess.PIPE, text=True,
    ).stdout


def run_local(args, centroids_file):
    """Same as: cat input | mapper.py | sort | reducer.py"""
    with open(args.input) as f:
        mapped = subprocess.run(
            [sys.executable, str(MAPPER), str(centroids_file)],
            stdin=f, check=True, stdout=subprocess.PIPE, text=True,
        ).stdout
    shuffled = "".join(sorted(mapped.splitlines(keepends=True)))
    return subprocess.run(
        [sys.executable, str(REDUCER)],
        input=shuffled, check=True, stdout=subprocess.PIPE, text=True,
    ).stdout


def parse_result(text):
    """Turn the reducer output into {id: centroid} and {id: number of points}."""
    centroids, counts = {}, {}
    for line in text.splitlines():
        cluster_id, coords, count = line.split("\t")
        centroids[int(cluster_id)] = [float(v) for v in coords.split(",")]
        counts[int(cluster_id)] = int(count)
    return centroids, counts


def main():
    parser = argparse.ArgumentParser(description="K-means on Hadoop Streaming.")
    parser.add_argument("--input", default=DEFAULT_INPUT, help="input file (HDFS, or local with --local)")
    parser.add_argument("--output", default="/user/root/kmeans", help="HDFS folder for job outputs")
    parser.add_argument("--result", type=Path, default=DEFAULT_RESULT, help="local file for the final centroids")
    parser.add_argument("--k", type=int, default=8, help="number of clusters")
    parser.add_argument("--max-iter", type=int, default=20, help="maximum number of iterations")
    parser.add_argument("--tol", type=float, default=1e-9, help="stop when no coordinate moves more than this")
    parser.add_argument("--maps", type=int, default=3, help="suggested number of map tasks")
    parser.add_argument("--local", action="store_true", help="run without Hadoop")
    args = parser.parse_args()
    if args.k < 1 or args.max_iter < 1 or args.maps < 1:
        parser.error("--k, --max-iter and --maps must be at least 1")

    centroids = first_points(args)
    counts = {}
    converged = False
    start = time.perf_counter()

    with tempfile.TemporaryDirectory() as tmp:
        # mapper.py opens this file by name, so it must be called centroids.txt.
        centroids_file = Path(tmp) / "centroids.txt"
        for iteration in range(1, args.max_iter + 1):
            iter_start = time.perf_counter()
            write_centroids(centroids, centroids_file)
            if args.local:
                output = run_local(args, centroids_file)
            else:
                output = run_hadoop(args, centroids_file, iteration)

            updated, counts = parse_result(output)
            if not updated:
                sys.exit("Error: the MapReduce job returned no centroids")
            shift = max(
                abs(new - old)
                for cluster_id, coords in updated.items()
                for new, old in zip(coords, centroids[cluster_id])
            )
            centroids.update(updated)  # empty clusters keep their old centroid
            seconds = time.perf_counter() - iter_start
            print(f"Iteration {iteration}: max shift = {shift:.9f}, time = {seconds:.2f} s", flush=True)
            if shift <= args.tol:
                converged = True
                break

    total = time.perf_counter() - start
    args.result.parent.mkdir(parents=True, exist_ok=True)
    write_centroids(centroids, args.result)

    print("\n=== K-MEANS RESULT ===")
    print(f"Iterations: {iteration} ({'converged' if converged else 'reached max-iter'})")
    for cluster_id, coords in sorted(centroids.items()):
        values = ", ".join(f"{v:.6f}" for v in coords)
        print(f"Cluster {cluster_id}: [{values}]  points = {counts.get(cluster_id, 0)}")
    print(f"Total time: {total:.2f} s")
    print(f"Centroids saved to {args.result}")


if __name__ == "__main__":
    main()

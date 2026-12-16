# CST435 Assignment 2 — Hadoop + Python Docker Setup (Member 1)

This folder contains both the **Single-Container** and **Multi-Container** Apache Hadoop 3.3.6 + Python 3 Docker setups.

## Folder Structure
- `Dockerfile` — Builds `cst435-hadoop-python:3.3.6` (Ubuntu 22.04 + Java 11 + Python 3 + Hadoop 3.3.6)
- `config/` — `core-site.xml`, `hdfs-site.xml`, `mapred-site.xml`, `yarn-site.xml`
- `docker-compose-single.yml` — 1 container (`hadoop-single`) running NameNode + DataNode + ResourceManager + NodeManager
- `docker-compose-multi.yml` — 4 containers (`hadoop-master` + `hadoop-worker1`, `hadoop-worker2`, `hadoop-worker3`)
- `data/` — Shared folder mounted to `/data` inside the master/single container (Member 3 puts `input.txt` here)
- `src/` — Shared folder mounted to `/src` inside the master/single container (Member 2 puts `mapper.py`, `reducer.py`, `driver` here)

---

## Step 1: Build the Docker Image (Once)
Open PowerShell in this folder and run:
```powershell
docker compose -f docker-compose-single.yml build
```

## Step 2: Test Single-Container Mode
Start:
```powershell
docker compose -f docker-compose-single.yml up -d
```
Check running container & Web UIs:
- `docker ps`
- HDFS NameNode UI: http://localhost:9870 (check **Datanodes** = 1)
- YARN ResourceManager UI: http://localhost:8088 (check **Active Nodes** = 1)

Smoke test (Python + Hadoop Streaming):
```powershell
docker exec hadoop-single python3 --version
docker exec hadoop-single bash -c "echo -e 'hello hadoop\nhello docker' > /tmp/test.txt && hdfs dfs -mkdir -p /test && hdfs dfs -put -f /tmp/test.txt /test/ && hadoop jar /opt/hadoop/share/hadoop/mapreduce/hadoop-mapreduce-examples-3.3.6.jar wordcount /test/test.txt /test/out && hdfs dfs -cat /test/out/part-r-00000"
```

Stop single-container before starting multi-container (they share ports 9870 and 8088):
```powershell
docker compose -f docker-compose-single.yml down
```

## Step 3: Test Multi-Container Mode (1 Master + 3 Workers)
Start:
```powershell
docker compose -f docker-compose-multi.yml up -d
```
Check running containers & Web UIs:
- `docker ps` (should show 4 containers: `hadoop-master`, `hadoop-worker1`, `hadoop-worker2`, `hadoop-worker3`)
- HDFS NameNode UI: http://localhost:9870 (check **Datanodes** = 3)
- YARN ResourceManager UI: http://localhost:8088 (check **Active Nodes** = 3)

Stop multi-container when done:
```powershell
docker compose -f docker-compose-multi.yml down
```

---

## Handoff Info for Members 2, 3, and 4
- **Python version inside containers:** `python3` (Ubuntu 22.04 default Python 3.10)
- **Hadoop Streaming JAR path:** `/opt/hadoop/share/hadoop/tools/lib/hadoop-streaming-3.3.6.jar`
- **Mounted paths inside `hadoop-single` / `hadoop-master`:**
  - Local `./src` → Container `/src`
  - Local `./data` → Container `/data`

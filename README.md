# CST435 Assignment 2 — Hadoop + Python Docker Setup (Member 1)

This folder contains the Apache Hadoop 3.3.6 + Python 3 Docker setup for both:
1. **Single-Machine Mode (`docker-compose-single.yml`)** — 1 VM running 1 container (`hadoop-single`).
2. **Multi-Machine Mode (`docker-compose-swarm.yml`)** — 2+ Cloud VMs (AWS/Azure/GCP) connected via **Docker Swarm** (`overlay` network).

> Note: `docker-compose-multi.yml` is kept for local single-PC testing only. For the graded **2+ machines** benchmark, use `docker-compose-single.yml` on VM 1 vs. `docker-compose-swarm.yml` across VM 1 + VM 2 (+ VM 3).

---

## Folder Structure
- `Dockerfile` — Builds `cst435-hadoop-python:3.3.6` (Ubuntu 22.04 + Java 11 + Python 3 + Hadoop 3.3.6)
- `config/` — `core-site.xml`, `hdfs-site.xml`, `mapred-site.xml`, `yarn-site.xml`
- `docker-compose-single.yml` — Single-machine baseline (1 container on VM 1)
- `docker-compose-swarm.yml` — Multi-machine cluster across 2–3 Cloud VMs via Docker Swarm overlay network
- `data/` — Mounted to `/data` inside `namenode` on VM 1 (Member 3 puts `input.txt` here)
- `src/` — Mounted to `/src` inside `namenode` on VM 1 (Member 2 puts `mapper.py`, `reducer.py`, `driver` here)

---

## Cloud VM Setup (2 or 3 VMs: 1 Manager + 1–2 Workers)

### 1. Required Ports (Cloud Firewall / Security Group)
Open these ports **between your VMs** (same VPC/VNet private IPs):
- **TCP `2377`** — Docker Swarm cluster management
- **TCP & UDP `7946`** — Swarm node discovery
- **UDP `4789`** — Swarm overlay network traffic (VXLAN)
- **TCP `22`** — SSH access from your laptop
- **TCP `9870` & `8088`** — (Optional) View HDFS & YARN Web UIs from your browser (or use SSH port forwarding)

### 2. On EVERY VM (VM 1, VM 2, and VM 3 if using 3 VMs)
Install Docker and build the image from this repo:
```bash
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER
# Log out and back in, then clone and build:
git clone https://github.com/sirpelikat/hadoop-kmeans-docker.git
cd hadoop-kmeans-docker
docker compose -f docker-compose-single.yml build
```
*(Wait: if using 2 VMs total — 1 Manager + 1 Worker — comment out `worker2` in `docker-compose-swarm.yml`, or keep `worker1` + `worker2` when using 3 VMs: VM 1 Manager + VM 2 Worker + VM 3 Worker.)*

---

## Benchmark A: Single-Machine Baseline (VM 1 Only)
Run on **VM 1**:
```bash
docker compose -f docker-compose-single.yml up -d
docker ps
```
Verify:
- `docker exec hadoop-single yarn node -list` → **Total Nodes: 1**
- Web UIs: `http://<VM1_PUBLIC_IP>:9870` and `:8088`

Stop before starting the Swarm cluster:
```bash
docker compose -f docker-compose-single.yml down
```

---

## Benchmark B: Multi-Machine Cluster (Docker Swarm Across 2–3 VMs)

### 1. Initialize Swarm on VM 1 (Manager)
```bash
docker swarm init --advertise-addr <VM1_PRIVATE_IP>
```
Copy the `docker swarm join --token ... <VM1_PRIVATE_IP>:2377` command it prints.

### 2. Join VM 2 (and VM 3) as Workers
Run the `docker swarm join ...` command on **VM 2** (and **VM 3**).
Then verify on **VM 1**:
```bash
docker node ls
```
You should see 2 or 3 nodes (`Ready`, `Active`), with VM 1 as `Leader`.

### 3. Deploy the Hadoop Stack from VM 1
```bash
cd ~/hadoop-kmeans-docker
docker stack deploy -c docker-compose-swarm.yml hadoop
docker stack services hadoop
docker stack ps hadoop
```
Verify active workers inside the `namenode` container on VM 1:
```bash
MASTER_ID=$(docker ps -q -f name=hadoop_namenode)
docker exec $MASTER_ID yarn node -list
docker exec $MASTER_ID hdfs dfsadmin -report | grep -i "Live datanodes"
```

### 4. Running Python MapReduce Across VMs
Because `namenode` mounts `./src` and `./data` on VM 1:
1. Upload `input.txt` to HDFS from `namenode` (HDFS automatically distributes blocks across Worker VMs):
   ```bash
   docker exec $MASTER_ID hdfs dfs -mkdir -p /user/root/input
   docker exec $MASTER_ID hdfs dfs -put -f /data/input.txt /user/root/input/
   ```
2. Pass `-files /src/mapper.py,/src/reducer.py` to `hadoop-streaming-3.3.6.jar` so Hadoop ships the Python scripts to all Worker VMs automatically.

### 5. Tear Down Swarm Stack When Done
```bash
docker stack rm hadoop
```

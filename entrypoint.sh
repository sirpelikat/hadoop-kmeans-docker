#!/bin/bash
set -e

ROLE="${HADOOP_ROLE:-single}"

if [ "$ROLE" = "single" ] || [ "$ROLE" = "master" ]; then
  if [ ! -d "/hadoop/dfs/name/current" ]; then
    echo "Formatting NameNode..."
    hdfs namenode -format -nonInteractive
  fi

  echo "Starting NameNode..."
  hdfs --daemon start namenode

  echo "Starting ResourceManager..."
  yarn --daemon start resourcemanager
fi

if [ "$ROLE" = "single" ] || [ "$ROLE" = "worker" ]; then
  echo "Starting DataNode..."
  hdfs --daemon start datanode

  echo "Starting NodeManager..."
  yarn --daemon start nodemanager
fi

if [ "$ROLE" = "single" ] || [ "$ROLE" = "master" ]; then
  echo "Waiting for HDFS safemode to leave..."
  hdfs dfsadmin -safemode wait || true
  hdfs dfs -mkdir -p /user/root || true
fi

echo "Hadoop node (${ROLE}) is running."
tail -f /opt/hadoop/logs/*.log

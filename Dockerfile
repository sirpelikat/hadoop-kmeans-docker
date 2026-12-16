FROM eclipse-temurin:11-jdk-jammy

ENV HADOOP_VERSION=3.3.6
ENV HADOOP_HOME=/opt/hadoop
ENV PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin
ENV HDFS_NAMENODE_USER=root
ENV HDFS_DATANODE_USER=root
ENV HDFS_SECONDARYNAMENODE_USER=root
ENV YARN_RESOURCEMANAGER_USER=root
ENV YARN_NODEMANAGER_USER=root

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL "https://archive.apache.org/dist/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz" -o /tmp/hadoop.tar.gz \
    && tar -xzf /tmp/hadoop.tar.gz -C /opt/ \
    && mv "/opt/hadoop-${HADOOP_VERSION}" "${HADOOP_HOME}" \
    && rm /tmp/hadoop.tar.gz

# Ensure JAVA_HOME is set in hadoop-env.sh
RUN echo "export JAVA_HOME=${JAVA_HOME}" >> "${HADOOP_HOME}/etc/hadoop/hadoop-env.sh"

COPY config/core-site.xml "${HADOOP_HOME}/etc/hadoop/core-site.xml"
COPY config/hdfs-site.xml "${HADOOP_HOME}/etc/hadoop/hdfs-site.xml"
COPY config/mapred-site.xml "${HADOOP_HOME}/etc/hadoop/mapred-site.xml"
COPY config/yarn-site.xml "${HADOOP_HOME}/etc/hadoop/yarn-site.xml"
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create directories for HDFS storage and shared workspace
RUN mkdir -p /hadoop/dfs/name /hadoop/dfs/data /data /src

EXPOSE 9870 8088 9864 8042

ENTRYPOINT ["/entrypoint.sh"]

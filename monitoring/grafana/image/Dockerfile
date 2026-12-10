# Grafana for the monitoring profile (OB-19): the upstream OSS image, digest-pinned (SF-027), plus the Alpine package
# fixes the upstream build doesn't carry yet (`apk upgrade`, like every other image here), minus the bundled
# Elasticsearch data source (we only use Prometheus and Alertmanager; it carried most of the image's High findings).
# Nothing else is added:
# configuration, provisioning and dashboards are mounted read-only by compose. Upgrade procedure:
# docs/security/dependency-updates.md#grafana-and-the-monitoring-images.
FROM grafana/grafana-oss:13.0.2@sha256:5dad0df181cb644a14e13617b913b261a54f7d4fd4510721dba420929f35bea2
USER root
RUN apk upgrade --no-cache && rm -rf /usr/share/grafana/data/plugins-bundled/elasticsearch
USER 472

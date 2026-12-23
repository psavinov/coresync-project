# Dashboard provisioning

[`coresync.yml`](coresync.yml) tells Grafana to load the files in [`monitoring/grafana/dashboards/`](../../dashboards/README.md). Dashboards can't be changed or deleted in
Grafana itself, because the next start would undo it: edit the source in [`monitoring/grafana/spec/`](../../spec/README.md).

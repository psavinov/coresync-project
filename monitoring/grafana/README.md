# Grafana dashboards as code

`spec/*.py` (one module per folder) → `build_dashboards.py` → `dashboards/<NN-folder>/<slug>.json` (committed). Grafana reads the
tree read-only through the compose volume and `provisioning/dashboards/coresync.yml` (`foldersFromFilesStructure`,
`allowUiUpdates: false`, `disableDeletion: true`). Design rules and the panel list per dashboard: `plans/…/Observability/Dashboards.md`.

```sh
make dashboards          # regenerate the JSON after editing a spec
make dashboards-check    # stale JSON, uid/folder/panel-count/unit rules, queries parse (promtool), metrics in docs/observability/metrics.md, no forbidden labels
```

Add a dashboard: a `Dashboard(...)` in the folder's spec module (≤ 12 panels; top row = `stat` tiles, then `ts` / `table` panels),
`make dashboards`, commit spec and JSON together. Thresholds shared with alerts live in `STEPS` in `build_dashboards.py`.
Placeholders (`hidden=True`) are written to `hidden/`, which Grafana does not mount. The app's periodic-job label is `exported_job`
(Prometheus renames a clashing `job`). Grafana settings (home dashboard, UTC, Monday, 30 s minimum refresh) are in the compose environment.

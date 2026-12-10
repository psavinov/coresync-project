# Sourced by backup.sh and restore.sh (OB-09): write Prometheus textfile-collector metrics for node_exporter.
#
#   textfile_write <name> <metric-line>...     # atomic: written to a hidden temp file, then renamed
#
# NODE_TEXTFILE_DIR is the directory node_exporter reads (`--collector.textfile.directory`); without it nothing is
# written and the backup behaves exactly as before. A success and a failure live in separate files, so a failed run
# never changes the last-success timestamp.
textfile_write() {
  local dir="${NODE_TEXTFILE_DIR:-}"
  [[ -n "$dir" ]] || return 0
  local name="$1"; shift
  mkdir -p "$dir" 2>/dev/null || return 0
  local tmp
  tmp="$(mktemp "$dir/.${name}.XXXXXX")" || return 0
  printf '%s\n' "$@" > "$tmp" && chmod 0644 "$tmp" && mv -f "$tmp" "$dir/${name}.prom" || rm -f "$tmp"
  return 0
}

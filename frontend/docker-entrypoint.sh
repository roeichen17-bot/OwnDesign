#!/bin/sh
# Writes js/config.js from the environment at container start, then runs the command.
set -eu
out="${CONFIG_OUT:-/run/atelier/js/config.js}"

for name in API_URL SUPABASE_URL SUPABASE_PUBLISHABLE_KEY; do
  eval "v=\${$name:-}"
  # Never echo the value: the message names the variable only.
  [ -n "$v" ] || { echo "docker-entrypoint: $name is not set" >&2; exit 1; }
  case "$v" in
    *[!A-Za-z0-9:/._-]*) echo "docker-entrypoint: $name contains a disallowed character" >&2; exit 1 ;;
  esac
done
for name in API_URL SUPABASE_URL; do
  eval "v=\$$name"
  case "$v" in
    # api.js appends paths starting with /, so a trailing slash would give // and a 404.
    */) echo "docker-entrypoint: $name must not end with /" >&2; exit 1 ;;
    https://?*) ;;
    *) echo "docker-entrypoint: $name must start with https://" >&2; exit 1 ;;
  esac
done

printf 'export const config = {\n  apiUrl: "%s",\n  supabaseUrl: "%s",\n  supabasePublishableKey: "%s",\n};\n' \
  "$API_URL" "$SUPABASE_URL" "$SUPABASE_PUBLISHABLE_KEY" > "$out"
exec "$@"

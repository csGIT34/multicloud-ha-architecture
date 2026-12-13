#!/usr/bin/env bash
# Creates the two HTTP health monitors the lab pools use. The Terraform
# provider has no resource for DTC monitors, so this goes to the Grid's API.
#
#   INFOBLOX_SERVER=grid.lab.example INFOBLOX_USERNAME=... ./monitors.sh health.lab.corp.example 8080
#
# The password is read from INFOBLOX_PASSWORD, or asked for.
#
# NOT TESTED against a Grid. Field names are from the WAPI object
# dtc:monitor:http as documented; confirm them for the NIOS version in use:
#
#   curl -u USER "https://$INFOBLOX_SERVER/wapi/$WAPI/dtc:monitor:http?_schema"
#
# Damping follows §4.4: three consecutive failures over about 30 seconds.
set -euo pipefail

host_header="${1:?the platform health host name the monitor sends, e.g. health.lab.corp.example}"
port="${2:-443}"
secure=true; [[ "$port" == 443 || "$port" == 8443 ]] || secure=false
WAPI="${WAPI:-v2.12}"
: "${INFOBLOX_SERVER:?}" "${INFOBLOX_USERNAME:?}"
if [[ -z "${INFOBLOX_PASSWORD:-}" ]]; then read -r -s -p "Password for $INFOBLOX_USERNAME: " INFOBLOX_PASSWORD; echo; fi

for check in write serve; do
  body=$(jq -n --arg name "lab-l4-$check" --arg host "$host_header" --arg path "/healthz/$check" \
            --argjson port "$port" --argjson secure "$secure" '{
    name: $name,
    comment: "L4 lab",
    port: $port,
    secure: $secure,
    request: ("GET " + $path + " HTTP/1.1\nHost: " + $host + "\nConnection: close\n\n"),
    result: "CODE_IS",
    result_code: 200,
    interval: 10,
    timeout: 5,
    retry_down: 3,
    retry_up: 1
  }')
  echo "Creating monitor lab-l4-$check on port $port (TLS: $secure)"
  # The credential goes to curl on standard input, not on the command line,
  # where any user of this machine could read it from the process list.
  curl --fail-with-body -sS --config - \
    -H 'Content-Type: application/json' \
    -X POST "https://$INFOBLOX_SERVER/wapi/$WAPI/dtc:monitor:http" --data "$body" \
    <<<"user = \"$INFOBLOX_USERNAME:$INFOBLOX_PASSWORD\""
  echo
done

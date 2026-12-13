#!/usr/bin/env bash
# L3 test matrix. Run from this folder after `terraform apply`.
#
#   ./test.sh            baseline: no rule lets company A call company B
#   ./test.sh a          the rule is on company A's firewall only
#   ./test.sh b          the rule is on company B's firewall only
#   ./test.sh sh         the rule is on the shared-services firewall only
#   ./test.sh a b        the rule is on both company firewalls
#
# The arguments must match the open_a_to_b_on value last applied. The script
# only checks; it changes nothing.
#
# Needs: az (signed in to the sandbox subscription), terraform, jq.
set -u

on_a=no; on_b=no
for arg in "$@"; do
  case "$arg" in
    a) on_a=yes ;;
    b) on_b=yes ;;
    sh) ;;
    *) echo "unknown firewall: $arg (use a, b, sh)" >&2; exit 2 ;;
  esac
done

out=$(terraform output -json) || exit 2
rg=$(jq -r .resource_group.value <<<"$out")
port=8080
declare -A ip
for k in a b sh; do ip[$k]=$(jq -r ".vm_addresses.value.$k" <<<"$out"); done

# Returns the HTTP status seen from one VM calling another, or 000.
probe() { # from to
  az vm run-command invoke --resource-group "$rg" --name "vm-lab-$1" \
    --command-id RunShellScript \
    --scripts "curl -s -m 6 -o /dev/null -w 'code=%{http_code}' http://${ip[$2]}:${port}/ || true" \
    --query 'value[0].message' --output tsv 2>/dev/null | grep -o 'code=[0-9]*' | head -1 | cut -d= -f2
}

fail=0
check() { # from to expectation why
  local code; code=$(probe "$1" "$2"); code=${code:-000}
  local got=closed; [[ "$code" == 200 ]] && got=open
  if [[ "$got" == "$3" ]]; then r=PASS; else r=FAIL; fail=1; fi
  printf '%s  %-3s -> %-3s  %-6s (wanted %-6s)  %s\n' "$r" "$1" "$2" "$got" "$3" "$4"
}

a_to_b=closed; [[ $on_a == yes && $on_b == yes ]] && a_to_b=open

echo "Rule under test present on: ${*:-no firewall}"
echo
check sh a  open    "shared services reaches company A on the named port"
check sh b  open    "shared services reaches company B on the named port"
check a  b  "$a_to_b" "the wall: open only with the rule on BOTH company firewalls"
check b  a  closed  "no rule in this direction on any firewall"
check a  sh closed  "no rule for this in the lab rule base"
check b  sh closed  "no rule for this in the lab rule base"

cat <<TXT

Evidence to attach to the record. A flow that crossed both firewalls appears
twice, once under each firewall's resource id:

  az monitor log-analytics query --workspace $(jq -r .workspace_id.value <<<"$out") --analytics-query '
    AZFWNetworkRule
    | where TimeGenerated > ago(30m) and DestinationPort == ${port}
    | summarize flows = count() by Firewall = tostring(split(_ResourceId, "/")[-1]), SourceIp, DestinationIp, Action
    | order by SourceIp asc, DestinationIp asc' --output table

TXT
exit $fail

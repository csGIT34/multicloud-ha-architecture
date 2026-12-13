#!/usr/bin/env bash
# Staged rollout for the identity pilot (§11.4): the pilot group signs in at
# Entra with its synchronised password hash and is no longer redirected to
# Okta. Everyone else continues exactly as today.
#
#   ./staged-rollout.sh show
#   ./staged-rollout.sh enable  <pilot group object id>
#   ./staged-rollout.sh disable <pilot group object id>
#
# `enable` changes where real people sign in. It asks before it does.
# It is reversed by `disable`, or by removing a person from the group.
#
# Needs: az, signed in as an account allowed to manage staged rollout
# (Hybrid Identity Administrator or above), and jq.
set -euo pipefail

GRAPH="https://graph.microsoft.com/v1.0"
NAME="lab-l5 password hash sync for the identity pilot"

policy_id() {
  az rest --method get --url "$GRAPH/policies/featureRolloutPolicies" \
    | jq -r --arg n "$NAME" '.value[] | select(.displayName == $n) | .id' | head -1
}

case "${1:-}" in
  show)
    az rest --method get --url "$GRAPH/policies/featureRolloutPolicies?\$expand=appliesTo" \
      | jq '.value[] | {displayName, feature, isEnabled, groups: [.appliesTo[]?.displayName]}'
    ;;

  enable)
    group="${2:?pilot group object id}"
    echo "This makes every member of group $group sign in at Entra instead of Okta."
    echo "Members of that group right now:"
    az rest --method get --url "$GRAPH/groups/$group/members?\$select=userPrincipalName" \
      | jq -r '.value[].userPrincipalName'
    read -r -p "Type the word pilot to continue: " answer
    [[ "$answer" == pilot ]] || { echo "Nothing changed."; exit 1; }

    id=$(policy_id)
    if [[ -z "$id" ]]; then
      id=$(az rest --method post --url "$GRAPH/policies/featureRolloutPolicies" \
        --headers 'Content-Type=application/json' \
        --body "$(jq -n --arg n "$NAME" '{displayName: $n, feature: "passwordHashSync", isEnabled: true, isAppliedToOrganization: false}')" \
        | jq -r .id)
    fi
    az rest --method post --url "$GRAPH/policies/featureRolloutPolicies/$id/appliesTo/\$ref" \
      --headers 'Content-Type=application/json' \
      --body "$(jq -n --arg g "$group" '{"@odata.id": ("https://graph.microsoft.com/v1.0/directoryObjects/" + $g)}')"
    echo "Enabled. Note the time: the first test is how long until a member is no longer redirected."
    ;;

  disable)
    group="${2:?pilot group object id}"
    id=$(policy_id)
    [[ -n "$id" ]] || { echo "No pilot rollout policy found."; exit 0; }
    az rest --method delete --url "$GRAPH/policies/featureRolloutPolicies/$id/appliesTo/$group/\$ref"
    az rest --method delete --url "$GRAPH/policies/featureRolloutPolicies/$id"
    echo "Removed. Members of the group are redirected to Okta again."
    ;;

  *)
    sed -n '2,13p' "$0"; exit 2 ;;
esac

#!/usr/bin/env bash
# L2 test matrix. Needs the AWS CLI and one named profile per row, each signed
# in through IAM Identity Center (aws sso login --profile <name>).
#
#   Profile              Signed in as            Account      Expected
#   lab-a-in-a           company A test user     company A    allowed
#   lab-b-in-b           company B test user     company B    allowed
#   lab-b-in-a           company B test user     company A    DENIED  (the wall)
#   lab-shared-in-a      shared-services user    company A    allowed
#   lab-shared-in-b      shared-services user    company B    allowed
#
# Override the profile names with environment variables of the same name in
# upper case, for example LAB_B_IN_A=my-profile.
set -u

fail=0

# Several read-only calls across services, so that "refused on every action"
# is tested on more than one API.
calls=(
  "s3api list-buckets"
  "ec2 describe-vpcs"
  "iam list-roles --max-items 1"
  "kms list-keys --limit 1"
  "secretsmanager list-secrets --max-results 1"
)

run() { # profile expectation
  local profile="$1" expect="$2" call out rc
  for call in "${calls[@]}"; do
    # shellcheck disable=SC2086
    out=$(aws --profile "$profile" $call 2>&1); rc=$?
    if [[ "$expect" == allowed && $rc -eq 0 ]]; then
      printf 'PASS  %-18s allowed  %s\n' "$profile" "$call"
    elif [[ "$expect" == denied && $rc -ne 0 && "$out" =~ AccessDenied|UnauthorizedOperation|"not authorized" ]]; then
      # Most services say which kind of policy refused the call. Where the
      # message names the service control policy, say so: that is the evidence.
      if [[ "$out" == *"service control policy"* ]]; then why="by the policy"; else why="(message does not name the policy; check CloudTrail)"; fi
      printf 'PASS  %-18s denied   %s  %s\n' "$profile" "$call" "$why"
    else
      printf 'FAIL  %-18s wanted %s: %s\n        %s\n' "$profile" "$expect" "$call" "$(head -c 300 <<<"$out")"
      fail=1
    fi
  done
}

run "${LAB_A_IN_A:-lab-a-in-a}"           allowed
run "${LAB_B_IN_B:-lab-b-in-b}"           allowed
run "${LAB_B_IN_A:-lab-b-in-a}"           denied
run "${LAB_SHARED_IN_A:-lab-shared-in-a}" allowed
run "${LAB_SHARED_IN_B:-lab-shared-in-b}" allowed

# sts:GetCallerIdentity needs no permission and cannot be denied by any
# policy. It is expected to SUCCEED for the wrongly assigned user: this is
# the call EKS uses to authenticate, and the reason the cluster API is
# outside this rule (§25.3). Recorded, not judged.
echo
echo "For the record (expected to succeed; see §25.3 on EKS):"
aws --profile "${LAB_B_IN_A:-lab-b-in-a}" sts get-caller-identity --query Arn --output text

# The user must not be able to choose the tag. A session tag is set by
# whoever calls AssumeRole*, so try to obtain a new session on the same role
# with a different value. It should fail twice over: the role trusts only
# Identity Center's SAML provider, and the policy refuses a company B session
# nothing in company A. A success here is a finding.
echo
echo "Trying to change the tag from inside a company B session:"
role_name=$(aws --profile "${LAB_B_IN_B:-lab-b-in-b}" sts get-caller-identity --query Arn --output text | cut -d/ -f2)
role_arn=$(aws --profile "${LAB_B_IN_B:-lab-b-in-b}" iam list-roles --path-prefix /aws-reserved/sso.amazonaws.com/ \
  --query "Roles[?RoleName=='${role_name}'].Arn | [0]" --output text)
echo "Role: $role_arn"
if aws --profile "${LAB_B_IN_B:-lab-b-in-b}" sts assume-role --role-arn "$role_arn" \
     --role-session-name retag --tags Key=company,Value=a >/dev/null 2>&1; then
  echo "FAIL  a user re-tagged their own session"; fail=1
else
  echo "PASS  re-tagging refused"
fi

exit $fail

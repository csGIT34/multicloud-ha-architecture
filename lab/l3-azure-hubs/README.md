# L3: three Virtual WAN hubs in one region

**Design:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §25.4. **Test:** §17.2, L3.

The network wall in Azure is: every path between the two companies crosses two firewalls, one per company, each closed by default and each with a rule base of its own. Hubs of one Virtual WAN are always connected to each other, so the wall rests on routing intent putting each hub's firewall on every path. This test finds out whether it does.

## Passes when

- Each hub learns the corporate routes.
- A packet between the two companies crosses both firewalls or is dropped.
- The shared-services hub reaches both companies and forwards nothing between them.
- Losing one hub does not disturb the others.

Also recorded, pass or fail: whether a hub can be stopped from announcing the other hubs' networks to the circuit.

## What this builds

One Virtual WAN in one region, with three hubs: company A, company B, shared services. Each hub has an Azure Firewall on its own policy with no parent, routing intent for private traffic, one spoke network and one test VM that listens on TCP 8080. All three firewalls log to one workspace.

**This bills by the hour** for three hubs and three firewalls, and for three ExpressRoute gateways when a circuit is connected. Hubs, firewalls and gateways are slow to create, so expect the first apply to take a long time. Destroy it when the record is written.

## Run

```sh
terraform init
cat > lab.auto.tfvars <<'TFVARS'
subscription_id      = "00000000-0000-0000-0000-000000000000"
owner_tag            = "who to ask"
admin_ssh_public_key = "ssh-ed25519 AAAA..."
address_space = {
  a  = { hub = "10.200.0.0/23", spoke = "10.201.0.0/24" }
  b  = { hub = "10.200.2.0/23", spoke = "10.202.0.0/24" }
  sh = { hub = "10.200.4.0/23", spoke = "10.203.0.0/24" }
}
TFVARS
terraform apply
```

The address values above are placeholders. Get lab space from the IPAM owner: it must not overlap anything reachable over the circuit.

Then walk the matrix. Each step is one apply and one check.

| Step | Apply | Check | Company A → company B must be |
|---|---|---|---|
| 1 | `terraform apply` | `./test.sh` | closed |
| 2 | `terraform apply -var 'open_a_to_b_on=["a"]'` | `./test.sh a` | closed: **one wrong rule opens nothing** |
| 3 | `terraform apply -var 'open_a_to_b_on=["b"]'` | `./test.sh b` | closed |
| 4 | `terraform apply -var 'open_a_to_b_on=["sh"]'` | `./test.sh sh` | closed: shared services forwards nothing |
| 5 | `terraform apply -var 'open_a_to_b_on=["a","b"]'` | `./test.sh a b` | open, and logged by both firewalls |

Step 5 is the proof that the path crosses both firewalls: the query that `test.sh` prints must show the flow twice, once under each company's firewall. If the flow is open at step 2 or 3, the wall does not hold in this topology.

## With a circuit

Set `expressroute_circuit_peering_id` to the private peering of a lab or non-production circuit. All three hubs then connect to it. Each connection counts against the circuit's limit.

Record these:

```sh
# What each hub has learned. The corporate routes must be there.
az network vhub get-effective-routes --resource-group rg-lab-l3-three-hubs \
  --name hub-lab-a --resource-type RouteTable \
  --resource-id "$(az network vhub route-table show --resource-group rg-lab-l3-three-hubs \
      --vhub-name hub-lab-a --name defaultRouteTable --query id --output tsv)"

# What the circuit hears from Azure. Note which hub announces which prefix:
# the design expects every hub to announce the other hubs' networks as well.
az network express-route list-route-tables --resource-group <circuit rg> \
  --name <circuit> --peering-name AzurePrivatePeering --path primary
```

Then answer, for the record: can a hub be stopped from announcing the other hubs' networks to the circuit? And: when a packet for company B's spoke arrives from the circuit at company A's hub, does company A's firewall see it and drop it?

## Losing a hub's firewall

A hub cannot be switched off, so the nearest thing is tested: company B's firewall and routing intent are removed while everything else stays.

```sh
terraform apply -var 'without_firewall=["b"]'
./test.sh
terraform apply          # put it back
```

Passes when the rows that do not involve company B are unchanged: shared services still reaches company A, and company A's rows read as before.

Then record, without judging, what the rows that involve company B do. Microsoft documents routing intent as something every hub of the Virtual WAN should have, so this state is outside what is documented, and that is the reason to look at it. Two questions matter:

- Is company B's spoke now reachable, unfiltered, from anything another hub's firewall allows?
- With the rule under test on company A's firewall only (`-var 'open_a_to_b_on=["a"]' -var 'without_firewall=["b"]'`), does company A reach company B?

If either answer is yes, a hub without routing intent is a hole in the wall. It then goes into the failure table (§14) as a state to alarm on, and into the guardrails as something only central IT's pipeline can cause.

## If it fails

A hub-and-spoke virtual network per company with its own gateway and firewall, in place of Virtual WAN. §6 changes for Azure; the wall does not (§17.2).

## Clean up

```sh
terraform destroy
```

## Not covered here

- The Azure Policy that denies connecting a network to the other company's hub, and the deny policies on peering and private endpoints (§25.4, rule 2).
- The online zone's rule set on the company's hub firewall (§25.4, rule 5).
- Hub-to-hub between two regions.

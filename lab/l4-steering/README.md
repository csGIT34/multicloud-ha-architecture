# L4: the steering engine

**Design:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §4.4, §4.8. **Test:** §17.2, L4.

Region steering is a purchase that has not been made. The recommendation is to prove Infoblox DTC first and buy F5 BIG-IP DNS only if DTC fails. This folder is the test rig, and it works with either engine.

## Passes when

The seven exit tests in §4.8, all of them. They are listed below with how to run each.

## What is here

| File | Does | Tested |
|---|---|---|
| `healthz_stub.py` | Stands in for one region's front end. Serves `/healthz/serve` and `/healthz/write`, and lets you flip either while the engine watches. Logs every monitor request with its source address and Host header | Run locally: switches, status codes and bad input behave as written |
| `steer_probe.py` | Asks a resolver for the steered name every few seconds. Prints a line when the answer changes, with how long the old answer was held, and the share per address at the end | Parser unit-tested; run against a real resolver |
| `dtc/` | The steered name on Infoblox DTC: two pools over the same servers, used in order | Checked against the provider's schema only. **Never applied to a Grid** |
| `dtc/monitors.sh` | Creates the two health monitors through the Grid's API | **Not tested.** Confirm the field names for your NIOS version first; the script says how |

Both Python files use the standard library only.

## Set up

1. **Four stubs**, one per pretend region, on lab hosts the Grid members can reach. Two on one side of the lab stand for Azure, two for AWS.

   ```sh
   ./healthz_stub.py --name azure-eastus2 --port 8080 --admin-from 10.0.0.0/8
   ```

   `--admin-from` limits who may flip the switches. The default is the host itself.

2. **A lab steering zone** on a lab Grid, for example `gslb.lab.corp.example`, with ordinary static A records for the test name as well. Never a production zone.

3. **The steered name.**

   ```sh
   cd dtc
   export INFOBLOX_SERVER=grid.lab.example INFOBLOX_USERNAME=...
   ./monitors.sh health.lab.corp.example 8080
   terraform init
   terraform apply \
     -var steering_zone=gslb.lab.corp.example \
     -var steered_name=app.gslb.lab.corp.example \
     -var 'regions={
       "azure-eastus2"={address="10.1.0.10",ratio=1},
       "aws-use1"     ={address="10.2.0.10",ratio=1},
       "azure-westus2"={address="10.3.0.10",ratio=1},
       "aws-usw2"     ={address="10.4.0.10",ratio=1}}'
   ```

   Topology rules by resolver subnet are central objects and are made in Grid Manager for this test.

4. **A probe**, left running, at each test site:

   ```sh
   ./steer_probe.py --name app.gslb.lab.corp.example --resolver <an ordinary Grid member> \
     --label 10.1.0.10=azure-eastus2 --label 10.2.0.10=aws-use1 \
     --label 10.3.0.10=azure-westus2 --label 10.4.0.10=aws-usw2
   ```

## The exit tests

| # | Exit test (§4.8) | How | Read the result from |
|---|---|---|---|
| 1 | A client that resolves through an ordinary member, one without DTC, gets a steered answer | Point the probe at such a member | The probe hands out region addresses, not the static records |
| 2 | With the Grid Master unreachable, and separately with one side of the lab cut off from the other, members keep answering and send clients only to regions they can reach | Block the paths at the lab firewall | Probes on each side. No answer names a region that side cannot reach |
| 3 | With every pool marked down, the name still resolves to the static records | `serve=down` on all four stubs | The probe shows the static addresses, not `EMPTY` or `NXDOMAIN` |
| 4 | A dead region is removed within about 30 seconds, and one member with a broken path does not remove it for everyone | `serve=down` on one stub; then block one member's path to a healthy stub | "previous answer held" in the probe; the stub's log shows which members still check it |
| 5 | Each site goes to its nearest region, and each cloud keeps at least 20 % | Probes at two sites, ten minutes each | The share table at the end of each probe |
| 6 | The pipeline can create, change and delete one application's objects without touching another's, and refuses a name or address that is not the requesting company's | Apply `dtc/` twice with different names from two workspaces; then try a name outside the zone | Terraform plans show no change to the other's objects. The Grid's audit log records each change |
| 7 | The licence quote for ten members is acceptable | Ask Infoblox | The quote |

Three more, added after review, apply to either engine:

| Test | How | Passes when |
|---|---|---|
| **Preferred, then usable** (§4.4) | `write=down` on one stub, then on all four, then `write=up` on one | One down: that region gets no traffic. All down: traffic stays spread over all four, because all are usable. One back up: traffic moves to it alone |
| **A bad steering change is found and reversed inside 10 minutes** (§4.5) | Apply a change that points the name at an address where nothing listens. Start a clock | The probe shows the bad answer, a person notices from the alert, and the break-glass restores the last good state, all inside ten minutes |
| **A recovered region is held out until released, then given a reduced share with one change** (§15.1) | `serve=down`, wait, `serve=up` on one stub | It does not come back by itself. One change gives it a small ratio, and the share table shows that ratio |

For "preferred, then usable" the table in §4.4 is the expected behaviour, row by row. Any difference is a finding, not a tuning problem.

## Watch for

- **Where the monitors come from.** The stub's log shows each monitor's source address. The design assumes they come from the ten steering members, in the shared-services segment and on-premises (§4.8). Each source needs a firewall rule to every regional front end.
- **The Host header and SNI the monitor sends.** The real front end routes on them. The design uses the platform's own health host name, not an application's.
- **Two monitors in all, not two per application.** Health is per cell (§4.4): one serve monitor and one write monitor on each regional front end, shared by every steered name. DTC allows at most ten monitors per server, so per-application monitors would not scale; confirm that many steered names can share the two.

## If DTC fails

Buy F5 BIG-IP DNS. The design is otherwise unchanged (§4.8). The stub and the probe are reused as they are; only `dtc/` is replaced, by a wide IP in the central AS3 declaration.

## Clean up

```sh
cd dtc && terraform destroy
```

Delete the two `lab-l4-*` monitors in Grid Manager, and stop the stubs.

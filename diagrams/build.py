#!/usr/bin/env python3
"""Build the SVG diagrams embedded in ARCHITECTURE.md.

Usage:  python3 diagrams/build.py      (writes *.svg next to this file)

Plain standard-library Python; every coordinate is explicit so a diagram can
be adjusted by editing the numbers in its function.
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent
FONT = "Inter, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"

INK, MUTE, LINE, PANEL = "#0f172a", "#475569", "#64748b", "#f8fafc"
AWS, AWS_BG, AWS_INK = "#f59e0b", "#fffbeb", "#9a3412"
AZ, AZ_BG, AZ_INK = "#0078d4", "#f0f9ff", "#075985"
BLUE, BLUE_BG = "#2563eb", "#dbeafe"
GREEN, GREEN_BG = "#16a34a", "#dcfce7"
DATA, DATA_BG, DATA_INK = "#7c3aed", "#f5f3ff", "#5b21b6"
NET, NET_BG, NET_INK = "#0d9488", "#f0fdfa", "#115e59"
EDGE_BG = "#e2e8f0"
WRITE = "#ea580c"
GHOST = "#94a3b8"
ENTRY, ENTRY_BG, ENTRY_INK = "#be123c", "#fff1f2", "#9f1239"


class Svg:
    def __init__(self, w, h, title, subtitle):
        self.w, self.h = w, h
        self.body, self.markers = [], {}
        self.text(30, 36, title, size=21, weight=700, anchor="start")
        self.text(30, 58, subtitle, size=13, fill=MUTE, anchor="start")

    def add(self, s):
        self.body.append(s)

    def rect(self, x, y, w, h, fill="#ffffff", stroke=LINE, rx=8, sw=1.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
        )

    def text(self, x, y, s, size=12, fill=INK, weight=400, anchor="middle", halo=False):
        h = (
            ' paint-order="stroke" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"'
            if halo
            else ""
        )
        self.add(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{h}>{escape(s)}</text>'
        )

    def lines(self, x, y, rows, size=11, lh=None, **kw):
        lh = lh or size * 1.5
        for i, row in enumerate(rows):
            self.text(x, y + i * lh, row, size=size, **kw)

    def box(self, x, y, w, h, title, sub=(), fill="#ffffff", stroke=LINE, tsize=13,
            ssize=11, tfill=INK, sfill=MUTE, dash=None, sw=1.5, rx=8):
        """Rounded box with a bold title and optional sub-lines, centred."""
        self.rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx, sw=sw, dash=dash)
        gap = ssize * 1.45
        block = tsize + len(sub) * gap
        ty = y + (h - block) / 2 + tsize * 0.85
        cx = x + w / 2
        self.text(cx, ty, title, size=tsize, weight=600, fill=tfill)
        for i, s in enumerate(sub, 1):
            self.text(cx, ty + i * gap, s, size=ssize, fill=sfill)

    @staticmethod
    def _pull(a, b, by):
        """Move point b towards a by `by` px (room for the arrowhead)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        return (round(b[0] - dx / n * by, 1), round(b[1] - dy / n * by, 1))

    def arrow(self, pts, color=LINE, w=1.6, dash=None, both=False, head=True):
        pts = list(pts)
        mid = self.markers.setdefault(color, f"m{len(self.markers)}")
        attrs = ""
        if head:
            pts[-1] = self._pull(pts[-2], pts[-1], 6)
            attrs += f' marker-end="url(#{mid}-e)"'
        if both:
            pts[0] = self._pull(pts[1], pts[0], 6)
            attrs += f' marker-start="url(#{mid}-s)"'
        if dash:
            attrs += f' stroke-dasharray="{dash}"'
        d = " ".join(f"{x},{y}" for x, y in pts)
        self.add(
            f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{w}" '
            f'stroke-linejoin="round"{attrs}/>'
        )

    def dot(self, x, y, color, r=4):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')

    def save(self, name):
        defs = []
        for color, mid in self.markers.items():
            common = 'viewBox="0 0 10 10" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"'
            defs.append(f'<marker id="{mid}-e" refX="4" {common}><path d="M0,1 L10,5 L0,9 z" fill="{color}"/></marker>')
            defs.append(f'<marker id="{mid}-s" refX="6" {common}><path d="M10,1 L0,5 L10,9 z" fill="{color}"/></marker>')
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" font-family="{FONT}">\n'
            f'<defs>{"".join(defs)}</defs>\n'
            f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>\n'
            + "\n".join(self.body)
            + "\n</svg>\n"
        )
        (OUT / name).write_text(svg, encoding="utf-8")
        print("wrote", OUT / name)


# --------------------------------------------------------------------------
# 1. Overall topology
# --------------------------------------------------------------------------
def topology():
    d = Svg(1480, 1090, "One company's internal zone: private only, two clouds, four regions",
            "Company A is drawn; company B has the same, built from the same code. Eight app cells (2 clouds × 2 regions × blue/green) "
            "in front of one Postgres write primary. The online zone is in diagram 12.")

    # corporate network band
    d.rect(240, 76, 1000, 150, fill=PANEL, stroke=LINE, rx=12)
    d.text(256, 98, "Corporate network (on-premises) and what both companies share", size=12.5, weight=700, anchor="start")
    onprem = [
        ("Company A's clients", ["its own corporate segments", "sites · VPN / ZTNA users"], "#ffffff", LINE, INK),
        ("Infoblox Grid · shared", ["Grid Master + members", "DNS · IPAM · zones per company"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Steering engine · shared", ["GSLB listeners on-premises", "two sync groups"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Transport · shared", ["ExpressRoute + Direct Connect", "on Equinix Fabric Cloud Router"], NET_BG, NET, NET_INK),
    ]
    for i, (t, sub, fill, stroke, ink) in enumerate(onprem):
        d.box(256 + i * 244, 108, 228, 62, t, sub, fill=fill, stroke=stroke, tfill=ink, tsize=12.5, ssize=10.5)
    d.text(740, 206, "① client asks Infoblox   →   ② gslb zone is delegated to any steering listener   →   "
           "③ answer: company A's regional BIG-IP address   →   ④ client connects over the private transport", size=11, fill=MUTE)

    clouds = [
        dict(x=30, name="AWS", ink=AWS_INK, stroke=AWS, bg=AWS_BG, k8s="EKS", code="aws",
             hub="Transit Gateway: company A's route table · company A's inspection and egress VPC",
             hub_sub="shared: the Transit Gateway itself and the one Direct Connect gateway",
             regions=[("us-west-2 · Oregon", "usw2", "READ + DR", False), ("us-east-1 · N. Virginia", "use1", "WRITE PRIMARY", True)]),
        dict(x=780, name="Azure", ink=AZ_INK, stroke=AZ, bg=AZ_BG, k8s="AKS", code="az",
             hub="Virtual WAN: company A's hub · Azure Firewall + routing intent · ExpressRoute gateway",
             hub_sub="shared: the Virtual WAN itself; company B and shared services have hubs of their own",
             regions=[("East US 2 · Virginia", "eus2", "HOT STANDBY", False), ("West US 2 · Washington", "wus2", "READ + DR", False)]),
    ]
    ry = 338
    edge_x = [440, 640, 840, 1040]
    n = 0
    for c in clouds:
        d.rect(c["x"], 300, 670, 570, fill=c["bg"], stroke=c["stroke"], sw=2, rx=12)
        d.text(c["x"] + 18, 325, c["name"], size=16, weight=700, fill=c["ink"], anchor="start")
        for i, (rname, rcode, role, primary) in enumerate(c["regions"]):
            rx = c["x"] + 15 + i * 330
            cell = f"a-{c['code']}-{rcode}"
            d.arrow([(edge_x[n], 226), (rx + 155, ry)], color=NET, w=2)
            n += 1
            d.rect(rx, ry, 310, 456, fill="#ffffff", stroke=c["stroke"])
            d.text(rx + 14, ry + 22, rname, size=12.5, weight=700, anchor="start")
            # shared by both companies: DNS, steering, administration
            d.box(rx + 14, ry + 34, 282, 46, "Shared-services segment · both companies",
                  ["Infoblox members × 2 · steering listener · jump hosts"],
                  fill=EDGE_BG, stroke=LINE, tsize=11.5, ssize=10)
            # company A's entry spoke: the entry tier
            d.box(rx + 14, ry + 88, 282, 62, "Company A's entry spoke (long-lived VMs)",
                  ["BIG-IP × 3 behind internal LB — ratio blue / green", "management cluster · DNS resolver endpoints"],
                  fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK, tsize=11.5, ssize=10)
            # app cells
            d.arrow([(rx + 81, ry + 150), (rx + 81, ry + 170)], color=BLUE)
            d.arrow([(rx + 229, ry + 150), (rx + 229, ry + 170)], color=GREEN, dash="4 3")
            d.box(rx + 14, ry + 170, 134, 112, f"{c['k8s']} blue",
                  [f"{cell}-blue", "LIVE · ratio 100", "full app stack", "3 AZ · autoscaled"],
                  fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a", ssize=10.5)
            d.box(rx + 162, ry + 170, 134, 112, f"{c['k8s']} green",
                  [f"{cell}-green", "NEXT · ratio 0", "built per rollout", "then roles swap"],
                  fill=GREEN_BG, stroke=GREEN, tfill="#14532d", dash="6 4", ssize=10.5)
            d.arrow([(rx + 81, ry + 282), (rx + 81, ry + 306)], color=DATA)
            d.arrow([(rx + 229, ry + 282), (rx + 229, ry + 306)], color=DATA, dash="4 3")
            # data cluster
            d.rect(rx + 14, ry + 306, 282, 136, fill=DATA_BG, stroke=DATA, sw=2 if primary else 1.5)
            d.text(rx + 155, ry + 326, f"{c['k8s']} data cluster (long-lived)", size=12, weight=600, fill=DATA_INK)
            labels = [("PG primary", "AZ 1"), ("PG sync", "AZ 2"), ("PG sync", "AZ 3")] if primary else \
                     [("PG replica", "AZ 1"), ("PG replica", "AZ 2"), ("PG replica", "AZ 3")]
            for j, (t, s) in enumerate(labels):
                d.box(rx + 24 + j * 90, ry + 336, 82, 44, t, [s], stroke=DATA, tsize=11, ssize=10,
                      fill="#ddd6fe" if (primary and j == 0) else "#ffffff")
            d.text(rx + 155, ry + 402, f"pg-{cell} · CloudNativePG ×3 + PgBouncer", size=10.5, fill=MUTE)
            d.text(rx + 155, ry + 424, role, size=12, weight=700, fill=DATA_INK)
        d.box(c["x"] + 15, 806, 640, 50, c["hub"], [c["hub_sub"]], fill=NET_BG, stroke=NET, tsize=11.5, ssize=10, tfill=NET_INK)

    d.text(740, 268, "Direct Connect / ExpressRoute only", size=10.5, weight=600, fill=NET_INK, halo=True)

    # replication between data clusters (y = centre of PG instance row)
    y = ry + 358
    d.arrow([(389, y), (341, y)], color=DATA, w=2)
    d.text(365, y - 8, "async", size=10, fill=DATA_INK, halo=True)
    d.arrow([(671, y), (809, y)], color=DATA, w=3)
    d.text(740, y - 22, "async", size=10.5, weight=600, fill=DATA_INK, halo=True)
    d.text(740, y - 9, "mTLS stream", size=10, fill=DATA_INK, halo=True)
    d.arrow([(1091, y), (1139, y)], color=DATA, w=2)
    d.text(1115, y - 8, "async", size=10, fill=DATA_INK, halo=True)

    # interconnect
    d.arrow([(685, 831), (795, 831)], color=NET, w=3, both=True)
    d.arrow([(740, 835), (740, 892)], color=NET, w=1.2, dash="2 3", head=False)
    d.text(740, 906, "Cloud to cloud: Direct Connect ⇄ ExpressRoute joined on Equinix Fabric Cloud Router in two metros (shared transport) · "
           "IPsec VPN until Direct Connect is live (BGP)", size=11.5, weight=600, fill=NET_INK)

    # platform services
    d.rect(30, 924, 1420, 122, fill=PANEL, stroke=LINE)
    d.text(46, 946, "Platform services — one code base builds both companies' instances · each cloud keeps running and stays operable if the other is down",
           size=12.5, weight=700, anchor="start")
    cards = [
        ("Build", ["one image, signed (cosign)", "company A's registries: ECR and ACR"]),
        ("Deploy", ["Argo CD in every cluster (pull)", "company A's GitHub organisations", "and the platform's"]),
        ("Infrastructure", ["OpenTofu cell factory", "same module contract per cloud", "the company is a parameter"]),
        ("Identity", ["Okta today, Entra ID the target", "a company value on every user", "workload OIDC federation"]),
        ("Secrets + PKI", ["Secrets Manager + Key Vault", "External Secrets · cert-manager", "issuing CA per company and cloud"]),
        ("Observability", ["OpenTelemetry → shared backend", "every signal carries the company", "synthetic probes per front end"]),
    ]
    for i, (t, sub) in enumerate(cards):
        d.box(44 + i * 236, 958, 222, 76, t, sub, tsize=12.5, ssize=10.5)

    # legend
    lx, ly = 30, 1070
    for label, fill, stroke, dash in [
        ("live color (takes traffic)", BLUE_BG, BLUE, None),
        ("next color (ratio 0 until rollout)", GREEN_BG, GREEN, "4 3"),
        ("Postgres data tier + replication", DATA_BG, DATA, None),
        ("entry tier: F5 + Infoblox", ENTRY_BG, ENTRY, None),
        ("private network", NET_BG, NET, None),
        ("serves both companies", EDGE_BG, LINE, None),
    ]:
        d.rect(lx, ly - 11, 18, 14, fill=fill, stroke=stroke, rx=3, dash=dash)
        d.text(lx + 26, ly, label, size=11, fill=MUTE, anchor="start")
        lx += 60 + len(label) * 6.2
    d.save("01-topology.svg")


# --------------------------------------------------------------------------
# 2. Network
# --------------------------------------------------------------------------
def network():
    d = Svg(1480, 1122, "Network: a routing domain, a firewall and an address block per company, on one shared transport",
            "The east pair is drawn; the west regions are built the same. Every path between the companies crosses two firewalls, one per company. "
            "Pod address space is cluster-local and never routed.")
    CA, CS, CB, CW, SW = 40, 574, 920, 520, 332     # column x: company A, shared services, company B; widths

    def spokes(x0, y, net):
        """One company's four networks in a region: app cells, data, entry spoke, online."""
        x = x0 + 10
        d.rect(x, y, 136, 82, fill="#ffffff", stroke=LINE)
        d.text(x + 68, y + 17, f"App cells {net}", size=11, weight=600)
        d.box(x + 8, y + 26, 56, 30, "blue", fill=BLUE_BG, stroke=BLUE, tsize=10.5, tfill="#1e3a8a")
        d.box(x + 72, y + 26, 56, 30, "green", fill=GREEN_BG, stroke=GREEN, tsize=10.5, tfill="#14532d", dash="6 4")
        d.text(x + 68, y + 72, "nodes × 3 AZ each", size=10, fill=MUTE)
        d.box(x + 144, y, 100, 82, f"Data {net}", ["Postgres × 3 AZ", "PgBouncer", "internal LB"],
              fill=DATA_BG, stroke=DATA, tfill=DATA_INK, tsize=11, ssize=10)
        d.box(x + 252, y, 124, 82, f"Entry spoke {net}", ["BIG-IP × 3 behind LB", "management cluster", "resolver endpoints"],
              fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK, tsize=11, ssize=10)
        tail = "TGW route table" if net == "VPC" else "the company's hub"
        d.box(x + 384, y, 116, 82, f"Online {net}", ["online cells, data", "own prefix · " + ("own" if net == "VPC" else "joins"), tail],
              fill=PANEL, stroke=LINE, tsize=11, ssize=10, dash="5 4")
        return [x + 68, x + 194, x + 314, x + 442]

    def shared_col(y, h, net):
        d.rect(CS, y, SW, h, fill=EDGE_BG, stroke=LINE)
        d.text(CS + 14, y + 20, "Shared services · shared block", size=12, weight=700, anchor="start")
        d.box(CS + 10, y + 30, SW - 20, 48, f"Shared-services {net}", ["Infoblox members × 2 · steering listener · jump hosts"],
              tsize=11, ssize=10)
        d.lines(CS + SW / 2, y + 96, ["reaches each company on named ports: DNS, health", "checks, administration · forwards nothing between them"],
                size=10, lh=15, fill=MUTE)

    # ---------------- AWS, one region
    d.rect(30, 84, 1420, 370, fill=AWS_BG, stroke=AWS, sw=2, rx=12)
    d.text(46, 108, "AWS us-east-1", size=14, weight=700, fill=AWS_INK, anchor="start")
    d.text(1434, 108, "us-west-2 is built the same · one address block per company and one for shared services, in every region of each cloud",
           size=10.5, fill=MUTE, anchor="end")
    for x0, name, blk in ((CA, "Company A", "block A"), (CB, "Company B", "block B")):
        d.rect(x0, 120, CW, 190, fill="#ffffff", stroke=LINE)
        d.text(x0 + 14, 140, f"{name} · {blk}", size=12, weight=700, anchor="start")
        for cx in spokes(x0, 150, "VPC"):
            d.arrow([(cx, 232), (cx, 256)], color=NET, both=True)
        d.box(x0 + 10, 256, CW - 20, 44, f"{name}'s inspection and egress VPC",
              ["Network Firewall + NAT · closed by default · a rule base of its own · appliance mode on its attachment"],
              fill=NET_BG, stroke=NET, tfill=NET_INK, tsize=11.5, ssize=10, sw=2)
        d.arrow([(x0 + CW / 2, 310), (x0 + CW / 2, 338)], color=NET, w=2.4, both=True)
    shared_col(120, 190, "VPC")
    d.arrow([(740, 310), (740, 338)], color=NET, w=2.4, both=True)
    # Transit Gateway
    d.rect(40, 338, 1400, 104, fill=NET_BG, stroke=NET, sw=2)
    d.text(56, 356, "Transit Gateway us-east-1 · one per region, shared · a route table per company · peered with us-west-2 on the AWS backbone",
           size=12, weight=700, fill=NET_INK, anchor="start")
    for x0, name in ((CA, "A"), (CB, "B")):
        d.box(x0 + 10, 364, CW - 20, 68, f"Company {name}'s route tables",
              [f"spoke table: one route, everything to {name}'s firewall · nothing is propagated into it",
               "the online zone has a table of its own"], tsize=11.5, ssize=10, stroke=NET)
    d.box(CS + 10, 364, SW - 20, 28, "Shared-services and transport tables", tsize=11, stroke=NET)
    d.text(740, 407, "registered flows only (§25.5)", size=10.5, weight=700, fill=ENTRY_INK)
    d.arrow([(CA + CW - 10, 414), (CB + 10, 414)], color=ENTRY, w=2.4, both=True)
    d.text(740, 429, "static routes between the two inspection attachments", size=10, fill=MUTE)

    # ---------------- shared transport, between the clouds
    d.arrow([(740, 442), (740, 478)], color=NET, w=3, both=True)
    d.box(570, 478, 340, 46, "Direct Connect gateway · one, shared",
          ["hosted connections · reaches the Transit Gateways of both regions"], fill=NET_BG, stroke=NET, tfill=NET_INK, tsize=12, ssize=10)
    d.arrow([(740, 524), (740, 544)], color=NET, w=3, head=False)
    d.box(570, 544, 340, 68, "Equinix Fabric Cloud Router · one per metro",
          ["east metro for this pair, west metro for the west regions", "no router of the organisation's own · BGP + BFD",
           "one route table, with both companies' prefixes in it"], fill=NET_BG, stroke=NET, sw=2, tfill=NET_INK, tsize=12.5, ssize=10)
    d.arrow([(740, 612), (740, 630)], color=NET, w=3, head=False)
    d.box(570, 630, 340, 46, "ExpressRoute circuits · shared",
          ["two diverse circuits per metro · every hub has its own connection"], fill=NET_BG, stroke=NET, tfill=NET_INK, tsize=12, ssize=10)
    d.arrow([(740, 676), (740, 712)], color=NET, w=3, both=True)

    d.rect(40, 478, 460, 198, fill=PANEL, stroke=LINE, sw=2)
    d.text(56, 500, "Corporate network (on-premises)", size=12.5, weight=700, anchor="start")
    d.box(52, 512, 152, 58, "Company A", ["its own segments"], tsize=12, ssize=10.5)
    d.box(212, 512, 116, 58, "Firewall", ["named flows", "only · it stays"], tsize=11.5, ssize=10, fill=NET_BG, stroke=NET, tfill=NET_INK)
    d.box(336, 512, 152, 58, "Company B", ["its own segments"], tsize=12, ssize=10.5)
    d.lines(56, 594, ["Each company's segments reach that company's blocks in both clouds",
                      "over the shared transport: each cloud directly, never through the other.",
                      "The Grid Master and the on-premises steering listeners are here.",
                      "The cloud firewalls do not rely on the corporate firewall."],
            size=10.5, lh=18, fill=MUTE, anchor="start")
    d.arrow([(500, 578), (570, 578)], color=NET, w=3, both=True)

    d.arrow([(945, 454), (945, 700)], color=LINE, w=1.6, dash="6 4", both=True)
    d.lines(945, 574, ["IPsec VPN", "bridge"], size=10, lh=14, fill=MUTE, halo=True)
    d.rect(980, 478, 460, 198, fill=PANEL, stroke=LINE)
    d.text(996, 500, "The transport is shared, so each company filters what arrives", size=12.5, weight=700, anchor="start")
    d.lines(996, 526, ["• Circuits, Fabric ports and the cloud routers are one routing domain.",
                       "• Whatever arrives from the transport meets that company's firewall first.",
                       "• That firewall admits by source: own segments, own blocks, shared services.",
                       "• Each region's prefixes prefer the local metro; the other is the backup.",
                       "• Each metro is sized for the full load.",
                       "• Before Direct Connect: IPsec VPN, Transit Gateway ⇄ Azure VPN gateways.",
                       "• Both directions of a flow cross the same firewall (no asymmetry)."],
            size=10.5, lh=20, fill=MUTE, anchor="start")

    # ---------------- Azure, one region
    d.rect(30, 700, 1420, 308, fill=AZ_BG, stroke=AZ, sw=2, rx=12)
    d.rect(40, 712, 1400, 104, fill=NET_BG, stroke=NET, sw=2)
    d.text(56, 730, "Azure Virtual WAN · one, shared · in each region a hub per company and a hub for shared services, routing intent on each · "
           "hub-to-hub with West US 2 on the Microsoft backbone", size=12, weight=700, fill=NET_INK, anchor="start")
    for x0, name in ((CA, "A"), (CB, "B")):
        d.box(x0 + 10, 738, CW - 20, 68, f"Company {name}'s hub",
              ["Azure Firewall on a policy of its own, with no parent policy · closed by default",
               f"ExpressRoute gateway · only company {name}'s VNets may connect to this hub"], tsize=11.5, ssize=10, stroke=NET)
        d.arrow([(x0 + CW / 2, 816), (x0 + CW / 2, 846)], color=NET, w=2.4, both=True)
    d.text(740, 751, "registered flows only (§25.5)", size=10.5, weight=700, fill=ENTRY_INK)
    d.arrow([(CA + CW - 10, 758), (CB + 10, 758)], color=ENTRY, w=2.4, both=True)
    d.text(740, 773, "hub to hub, inspected by both hubs' firewalls", size=10, fill=MUTE)
    d.box(CS + 10, 780, SW - 20, 26, "Shared-services hub · a firewall of its own", tsize=11, stroke=NET)
    d.arrow([(740, 816), (740, 846)], color=NET, w=2.4, both=True)
    for x0, name, blk in ((CA, "Company A", "block A"), (CB, "Company B", "block B")):
        d.rect(x0, 846, CW, 126, fill="#ffffff", stroke=LINE)
        d.text(x0 + 14, 866, f"{name} · {blk}", size=12, weight=700, anchor="start")
        spokes(x0, 876, "VNet")
    shared_col(846, 126, "VNet")
    d.text(46, 994, "Azure East US 2", size=14, weight=700, fill=AZ_INK, anchor="start")
    d.text(1434, 994, "West US 2 is built the same · a VNet connects to one hub only, so shared services has a hub of its own: three hubs per region, six in all",
           size=10.5, fill=MUTE, anchor="end")

    # rules
    d.rect(30, 1024, 1420, 80, fill=PANEL, stroke=LINE)
    d.text(46, 1046, "Routing rules", size=12.5, weight=700, anchor="start")
    cols = [
        ["• One address plan: a block per company per region per cloud; nothing overlaps",
         "• Only node, data, entry-spoke and shared-services subnets are routed"],
        ["• Company to company: registered flows only, through both firewalls",
         "• Peering and private endpoints that cross companies are denied by guardrail"],
        ["• Online prefixes reach online prefixes and registered internal routes only",
         "• Only central IT's pipeline can attach a network or associate a route table"],
    ]
    for i, rows in enumerate(cols):
        d.lines(46 + i * 474, 1068, rows, size=10.5, lh=19, fill=MUTE, anchor="start")
    d.save("02-network.svg")


# --------------------------------------------------------------------------
# 3. Data tier
# --------------------------------------------------------------------------
def data():
    d = Svg(1480, 886, "Data tier: one database group has one Postgres write primary and a promotable replica cluster per region",
            "Physical streaming replication between identical CloudNativePG clusters; every cluster also "
            "archives WAL to object storage in its own cloud")

    xs, w, top, h = [40, 403, 767, 1130], 310, 150, 290
    clusters = [
        ("AWS us-west-2", "pg-a-aws-usw2", "READ + DR", AWS, AWS_INK, "S3 · us-west-2", "EBS io2 / gp3", "EKS", False),
        ("AWS us-east-1", "pg-a-aws-use1", "PRIMARY", AWS, AWS_INK, "S3 · us-east-1", "EBS io2 / gp3", "EKS", True),
        ("Azure East US 2", "pg-a-az-eus2", "HOT STANDBY", AZ, AZ_INK, "Blob · East US 2", "Premium SSD v2", "AKS", False),
        ("Azure West US 2", "pg-a-az-wus2", "READ + DR", AZ, AZ_INK, "Blob · West US 2", "Premium SSD v2", "AKS", False),
    ]

    for x, (name, pg, role, stroke, ink, store, disk, k8s, primary) in zip(xs, clusters):
        d.rect(x, top, w, h, fill=DATA_BG, stroke=DATA, sw=2.5 if primary else 1.5, rx=12)
        d.text(x + 14, top + 26, name, size=13.5, weight=700, fill=ink, anchor="start")
        d.text(x + w - 14, top + 26, role, size=12, weight=700, fill=DATA_INK, anchor="end")
        d.box(x + 12, top + 40, w - 24, 38, "PgBouncer · pg-rw → primary · pg-ro → local", tsize=11, fill="#ffffff", stroke=DATA)
        inst = ([("primary", ["AZ 1", "read-write"]), ("standby", ["AZ 2", "quorum sync"]), ("standby", ["AZ 3", "quorum sync"])]
                if primary else
                [("leader", ["AZ 1", "receives WAL"]), ("replica", ["AZ 2", "local stream"]), ("replica", ["AZ 3", "local stream"])])
        for j, (t, sub) in enumerate(inst):
            d.box(x + 12 + j * 100, top + 96, 86, 82, t, sub, stroke=DATA, tsize=12, ssize=10,
                  fill="#ddd6fe" if (primary and j == 0) else "#ffffff")
        caption = (["synchronous quorum (ANY 1) → RPO 0 in region", "automatic failover, typically under a minute"] if primary else
                   ["read-only · serves pg-ro to local cells", "same size as primary · promotable"])
        d.lines(x + w / 2, top + 204, caption, size=11, lh=18, fill=INK)
        d.lines(x + w / 2, top + 248, [f"{pg} · {disk} · dedicated nodes", f"CloudNativePG on long-lived {k8s} data cluster"],
                size=10.5, lh=17, fill=MUTE)
        # object store
        d.arrow([(x + 155, top + h), (x + 155, 500)], color=DATA)
        d.text(x + 145, 474, "continuous archive", size=10, fill=DATA_INK, anchor="end", halo=True)
        d.box(x, 500, w, 62, store, ["WAL archive + base backups · point-in-time recovery"],
              fill="#ffffff", stroke=stroke, sw=2, tsize=12.5, ssize=10.5)

    # write bus
    d.text(740, 94, "pg-rw — every app cell of the company writes to the group's one current primary; other regions reach it over the private transport",
           size=12, weight=600, fill=WRITE)
    d.arrow([(xs[0] + 155, 116), (xs[3] + 155, 116)], color=WRITE, w=2.4, head=False)
    for i in (0, 2, 3):
        d.arrow([(xs[i] + 155, top), (xs[i] + 155, 116)], color=WRITE, w=2.4, head=False)
        d.dot(xs[i] + 155, top, WRITE)
    d.arrow([(xs[1] + 155, 116), (xs[1] + 155, top)], color=WRITE, w=2.4)

    # replication arrows between clusters (instance row)
    y = top + 137
    d.arrow([(xs[1], y), (xs[0] + w, y)], color=DATA, w=2.2)
    d.text((xs[1] + xs[0] + w) / 2, y - 9, "async", size=10.5, weight=600, fill=DATA_INK, halo=True)
    d.arrow([(xs[1] + w, y), (xs[2], y)], color=DATA, w=3.4)
    d.text((xs[1] + w + xs[2]) / 2, y - 9, "async", size=10.5, weight=600, fill=DATA_INK, halo=True)
    d.arrow([(xs[2] + w, y), (xs[3], y)], color=DATA, w=2.2)
    d.text((xs[2] + w + xs[3]) / 2, y - 9, "async", size=10.5, weight=600, fill=DATA_INK, halo=True)
    d.text((xs[2] + w + xs[3]) / 2, y + 18, "cascade", size=10, fill=MUTE, halo=True)

    # archive fallback
    d.arrow([(xs[1] + w - 20, 500), (xs[2] + 30, top + h)], color=DATA, w=1.4, dash="5 4")
    d.text((xs[1] + w + xs[2]) / 2 + 2, 462, "archive fallback", size=10, fill=DATA_INK, halo=True)

    # failover cards
    cards = [
        ("Instance or AZ loss — automatic",
         ["CloudNativePG promotes a synchronous standby.",
          "RPO 0 · writes resume in under a minute · pg-rw follows.",
          "No human, no cross-region change."]),
        ("Region or cloud loss — human decision, automated run",
         ["Fence old primary → promote East US 2 → repoint pg-rw.",
          "RPO = replication lag (seconds) · RTO ≤ 15 min.",
          "Never automatic: two sites cannot tell failure from partition."]),
        ("Planned switchover — zero data loss",
         ["Demote the primary cluster, promote the target with the",
          "demotion token; the old primary follows as a replica.",
          "Rehearsed quarterly: the primary alternates clouds."]),
    ]
    for i, (t, rows) in enumerate(cards):
        x = 40 + i * 473
        d.rect(x, 600, 453, 118, fill=PANEL, stroke=LINE)
        d.text(x + 16, 626, t, size=12.5, weight=700, anchor="start")
        d.lines(x + 16, 650, rows, size=11, lh=19, fill=MUTE, anchor="start")

    d.rect(40, 740, 1400, 64, fill="#ffffff", stroke=LINE, dash="5 4")
    d.lines(56, 765, [
        "Stream first, archive second: a replica cluster follows its source over streaming replication and falls back to replaying WAL "
        "from the source's object store when the stream is unavailable,",
        "so an interconnect outage raises lag instead of breaking the replica. Each cluster also keeps its own full backup set in its "
        "own cloud, so either cloud can be promoted or rebuilt with nothing reachable in the other.",
    ], size=11, lh=20, fill=MUTE, anchor="start")
    d.box(40, 816, 1400, 50, "One database group is drawn: company A's, in its internal zone",
          ["Each company has at least one group, and one more if it has customer applications, in its online zone (diagram 12). "
           "No cluster, object store, backup or key is shared between companies or between zones."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("03-data-tier.svg")


# --------------------------------------------------------------------------
# 4. Blue/green cluster swap
# --------------------------------------------------------------------------
def bluegreen():
    d = Svg(1480, 758, "Blue/green cluster swap inside one region",
            "Used for platform changes (Kubernetes version, node image, CNI, add-ons). "
            "App releases normally ship as canaries inside the live cluster.")

    LIVE = dict(fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    NEXT = dict(fill=GREEN_BG, stroke=GREEN, tfill="#14532d")
    GONE = dict(fill="#ffffff", stroke=GHOST, tfill=GHOST, sfill=GHOST, dash="5 4")
    steps = [
        ("1  Steady state",
         ("blue", ["platform N", "LIVE"], LIVE, "100 %"), ("green", ["not built", "(or zero nodes)"], GONE, None),
         ["Blue takes all regional traffic.", "App releases roll out inside blue", "as canaries.",
          "Whole-cluster swaps are kept for", "platform changes."]),
        ("2  Build green",
         ("blue", ["platform N", "LIVE"], LIVE, "100 %"), ("green", ["platform N+1", "BUILDING"], NEXT, "0 %"),
         ["The cell factory builds green with", "the new platform version.", "Argo CD syncs every app.",
          "Conformance and smoke tests run", "through a green-only test hostname."]),
        ("3  Canary",
         ("blue", ["platform N", "LIVE"], LIVE, "95 → 50 %"), ("green", ["platform N+1", "CANARY"], NEXT, "5 → 50 %"),
         ["BIG-IP ratio steps 5 → 25 → 50 %.", "Each step is gated on SLO burn,", "errors and latency against blue.",
          "Any breach returns green to 0 %", "automatically."]),
        ("4  Cut over and bake",
         ("blue", ["platform N", "WARM STANDBY"], LIVE, "0 %"), ("green", ["platform N+1", "LIVE"], NEXT, "100 %"),
         ["Green takes 100 %. Blue stays", "at full size at first, then", "reduced, for 24–72 h.",
          "Rollback is one weight change:", "no redeploy, no data move."]),
        ("5  Retire blue",
         ("blue", ["deleted"], GONE, None), ("green", ["platform N+1", "LIVE"], NEXT, "100 %"),
         ["Blue is destroyed. Green is now", "the live color.", "The next platform change builds",
          "a new blue: neither color is", "permanently “prod”."]),
    ]
    for i, (title, left, right, desc) in enumerate(steps):
        x, y = 30 + i * 287, 84
        d.rect(x, y, 272, 400, fill=PANEL, stroke=LINE, rx=12)
        d.text(x + 16, y + 28, title, size=14.5, weight=700, anchor="start")
        d.box(x + 16, y + 44, 240, 36, "Regional BIG-IP virtual server", fill=EDGE_BG, tsize=11.5)
        for (name, sub, style, weight), bx in ((left, x + 16), (right, x + 144)):
            cx = bx + 56
            if weight:
                idle = weight == "0 %"
                d.arrow([(cx, y + 80), (cx, y + 136)], color=style["stroke"], w=2.2,
                        dash="4 3" if idle else None)
                d.text(cx + 8, y + 112, weight, size=11.5, weight=700, fill=style["tfill"], anchor="start")
            d.box(bx, y + 136, 112, 92, name, sub, tsize=13, ssize=10.5, **style)
        d.lines(x + 16, y + 262, desc, size=11.5, lh=20, fill=MUTE, anchor="start")
        if i < 4:
            d.arrow([(x + 274, y + 182), (x + 286, y + 182)], color=LINE, w=2)

    d.box(30, 500, 1420, 62,
          "Regional Postgres (pg-rw / pg-ro) — shared by both colors, never part of the swap",
          ["Schema changes follow expand → migrate → contract, so versions N and N+1 run against the same database at the same time"],
          fill=DATA_BG, stroke=DATA, sw=2, tfill=DATA_INK, tsize=13.5, ssize=11.5)

    d.rect(30, 578, 1420, 98, fill=PANEL, stroke=LINE)
    d.text(46, 602, "Fleet order — one region at a time, never the same change in both clouds at once",
           size=12.5, weight=700, anchor="start")
    chips = ["1 · AWS us-west-2", "2 · Azure West US 2", "3 · Azure East US 2", "4 · AWS us-east-1 (write primary, last)"]
    for i, c in enumerate(chips):
        x = 50 + i * 350
        d.box(x, 618, 300, 40, c, tsize=12)
        if i < 3:
            d.arrow([(x + 300, 638), (x + 350, 638)], color=LINE, w=2)
            d.text(x + 325, 630, "bake", size=10, fill=MUTE, halo=True)
    d.box(30, 690, 1420, 48, "In the online zone the steps are the same, and the weight lives at the edge",
          ["There is no BIG-IP in that path: the color weight is the weight of each color's endpoint in the region's Cloudflare pools, "
           "set by the same rollout controller (diagram 12)."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("04-blue-green.svg")


# --------------------------------------------------------------------------
# 5. Entry path
# --------------------------------------------------------------------------
def entry_path():
    d = Svg(1480, 624, "Entry path: how a client finds and reaches the service",
            "Infoblox and the steering engine are shared by both companies and only answer DNS questions. Application traffic flows "
            "client → that company's regional BIG-IP → its cluster, on private addresses.")
    E = dict(fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)

    # ---- name resolution
    d.text(40, 98, "NAME RESOLUTION — SHARED: ONE GRID AND ONE STEERING ENGINE SERVE BOTH COMPANIES, WITH ZONES AND WIDE IPS PER COMPANY",
           size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 110, 200, 84, "Internal client", ["on company A's corporate", "segments, or one of its", "workloads in either cloud"], ssize=10.5)
    d.box(420, 110, 260, 84, "Infoblox Grid member · shared",
          ["nearest: on-premises, or the region's", "shared-services segment", "app name is a CNAME into the gslb zone"], ssize=10.5, **E)
    d.box(900, 110, 300, 84, "F5 DNS listener (BIG-IP VE) · shared",
          ["any of: four shared-services segments + on-prem", "two sync groups · wide IP, one pool per geography"], ssize=10.5, **E)
    d.box(1250, 110, 200, 84, "Steering", ["nearest healthy region", "ratio keeps both clouds loaded"],
          fill=PANEL, ssize=10.5)
    d.arrow([(240, 138), (420, 138)], color=ENTRY, w=2)
    d.text(330, 130, "① DNS query for the app name", size=10.5, weight=600, fill=ENTRY_INK, halo=True)
    d.arrow([(680, 138), (900, 138)], color=ENTRY, w=2)
    d.text(790, 130, "② gslb zone is delegated", size=10.5, weight=600, fill=ENTRY_INK, halo=True)
    d.arrow([(900, 168), (680, 168)], color=ENTRY, w=2, dash="5 3")
    d.arrow([(420, 168), (240, 168)], color=ENTRY, w=2, dash="5 3")
    d.text(790, 186, "③ a regional BIG-IP address", size=10.5, weight=600, fill=ENTRY_INK, halo=True)
    d.text(330, 186, "③ answer · TTL 30 s", size=10.5, weight=600, fill=ENTRY_INK, halo=True)
    d.arrow([(1200, 152), (1250, 152)], color=LINE, head=False, dash="3 3")

    # ---- traffic
    d.text(300, 328, "TRAFFIC — PER COMPANY: COMPANY A'S OWN FRONT END AND CELLS", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(300, 340, 210, 84, "Internal L4 load balancer",
          ["internal NLB / Azure Standard LB", "its private address is answer ③"], fill=NET_BG, stroke=NET, tfill=NET_INK, ssize=10.5)
    d.box(600, 340, 250, 84, "BIG-IP VE × 3 (one per zone)",
          ["TLS · SNAT · optional WAF", "pool ratio decides blue / green"], ssize=10.5, **E)
    d.box(950, 318, 230, 58, "blue cluster ingress", ["internal L4 LB → Envoy Gateway"],
          fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a", ssize=10.5)
    d.box(950, 392, 230, 58, "green cluster ingress", ["internal L4 LB → Envoy Gateway"],
          fill=GREEN_BG, stroke=GREEN, tfill="#14532d", ssize=10.5, dash="6 4")
    d.box(1270, 340, 180, 84, "App pods", ["HTTPRoute is owned", "by the app team"], ssize=10.5)
    d.arrow([(140, 194), (140, 382), (300, 382)], color=NET, w=3)
    d.text(152, 290, "④ HTTPS over Direct Connect / ExpressRoute", size=10.5, weight=600, fill=NET_INK, anchor="start", halo=True)
    d.arrow([(510, 382), (600, 382)], color=NET, w=3)
    d.text(555, 373, "⑤", size=11, weight=700, fill=NET_INK, halo=True)
    d.arrow([(850, 372), (950, 349)], color=BLUE, w=2.4)
    d.text(896, 350, "⑥ ratio 100", size=10.5, weight=700, fill="#1e3a8a", halo=True)
    d.arrow([(850, 394), (950, 419)], color=GREEN, w=2.4, dash="4 3")
    d.text(896, 424, "ratio 0", size=10.5, weight=700, fill="#14532d", halo=True)
    d.arrow([(1180, 349), (1270, 372)], color=BLUE, w=2.4)
    d.text(1225, 350, "⑦", size=11, weight=700, fill="#1e3a8a", halo=True)
    d.arrow([(1180, 419), (1270, 394)], color=GREEN, w=2.4, dash="4 3")

    # health
    d.arrow([(770, 340), (960, 194)], color=ENTRY, w=1.6, dash="3 3", both=True)
    d.text(880, 282, "health: HTTPS monitor from the shared-services segment, through the front-end address",
           size=10.5, fill=ENTRY_INK, anchor="start", halo=True)
    d.text(405, 442, "cloud-native · private address only", size=10, fill=MUTE)
    d.text(725, 442, "EC2 / Azure VMs in company A's entry spoke", size=10, fill=MUTE)
    d.text(1065, 470, "BIG-IP monitors /healthz/serve on each color", size=10, fill=MUTE)
    d.text(1360, 444, "Linkerd mTLS, gateway to pods", size=10, fill=MUTE)

    cards = [
        ("Not in the traffic path",
         ["Infoblox and F5 DNS answer DNS only. If every F5 DNS listener",
          "failed, established sessions keep flowing, and static records",
          "in Infoblox restore new lookups."]),
        ("Two different clocks",
         ["Region choice is DNS: bound by the 30 s TTL and by client caches.",
          "Color choice is the BIG-IP pool ratio: it applies to the next",
          "connection, so cutover and rollback do not wait for DNS."]),
        ("No single home, and no shared front end",
         ["F5 DNS listeners run in all four cloud regions and on-prem as",
          "two sync groups, and any one can answer. The BIG-IPs, the load",
          "balancer and the cells behind them belong to one company."]),
    ]
    for i, (t, rows) in enumerate(cards):
        x = 40 + i * 473
        d.rect(x, 494, 453, 108, fill=PANEL, stroke=LINE)
        d.text(x + 16, 518, t, size=12.5, weight=700, anchor="start")
        d.lines(x + 16, 541, rows, size=11, lh=19, fill=MUTE, anchor="start")
    d.save("05-entry-path.svg")


# --------------------------------------------------------------------------
# 6. Access model
# --------------------------------------------------------------------------
def access_model():
    d = Svg(1480, 752, "Who can change what: self-service for app teams, least privilege, central ownership of shared platforms",
            "Two routes for an app team. Each lands only on that team's own objects, in its own company's instance. "
            "No person holds write credentials on F5 or Cloudflare for routine changes, and teams hold no account on either.")
    cols = [40, 520, 1000]
    W = 440

    # ---- app team
    d.text(40, 98, "APP TEAM — CHANGES ONLY ITS OWN OBJECTS", size=11, weight=700, fill=MUTE, anchor="start")
    team = [
        ("① Kubernetes API · own namespace",
         ["HTTPRoute: paths, header rules, weights between own services",
          "Traffic policy: timeouts, retries, circuit breaking, rate limits",
          "Authenticated by: workforce identity provider group → Kubernetes RBAC"]),
        ("② Service entry in Git · pull request",
         ["hostname · exposure: internal or internet · whether it writes · certificate",
          "allowed options · enable or drain a region for this app",
          "Authenticated by: Git SSO + code owners on the team's path"]),
        ("No third route · no team login on BIG-IP or Cloudflare",
         ["Incident lever: set a region to drained in the service entry",
          "If Git is down: central IT on-call, manual path",
          "Blue/green weight: one platform-owned object per region"]),
    ]
    for x, (t, sub) in zip(cols, team):
        d.box(x, 110, W, 118, t, sub, tsize=13, ssize=10.5, fill="#ffffff", stroke=INK, sw=1.8)

    # ---- pipeline
    d.text(600, 288, "PIPELINE — THE AUTHORIZATION BOUNDARY FOR F5 AND CLOUDFLARE", size=11, weight=700, fill=MUTE, anchor="start")
    steps = [
        ("Validate", ["company = the repository's", "GitHub organisation", "schema + policy: own zone,", "own certificate, allow-listed", "shared objects only"]),
        ("Render", ["exposure: internal →", "AS3 app, wide IP, Gateway", "listener, Infoblox record", "exposure: internet →", "Cloudflare objects instead"]),
        ("Apply by region", ["one device, then one", "region at a time", "a runner per company", "per region, holding only", "that region's credentials"]),
    ]
    for i, (t, sub) in enumerate(steps):
        d.box(456 + i * 174, 300, 156, 108, t, sub, tsize=12.5, ssize=10, fill=PANEL)
        if i < 2:
            d.arrow([(456 + i * 174 + 156, 354), (456 + (i + 1) * 174, 354)], color=LINE, w=2)
    d.arrow([(560, 228), (560, 300)], color=INK, w=2)
    d.box(84, 300, 348, 108, "Why a pipeline, and not direct API access?",
          ["F5's declarative API (AS3) requires the Administrator role", "and has no per-team permissions of its own. A Cloudflare",
           "token stops at the account or zone. So the pipeline holds", "the credential and enforces the limits."],
          tsize=12, ssize=10.5, fill="#fffbeb", stroke=AWS, tfill=AWS_INK)
    d.box(1000, 300, 390, 108, "Audit trail",
          ["Git history + pipeline run identify the person.", "BIG-IP, Infoblox and Cloudflare logs go to the SIEM;",
           "the commit ID links the two."],
          tsize=12, ssize=10.5, fill=PANEL)

    # ---- targets
    d.text(76, 468, "WHERE THE CHANGE LANDS", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 480, 348, 104, "Cluster gateway (Envoy Gateway)",
          ["routes attach only to the team's own hostname listener", "Argo CD project: own repositories and namespaces only", "enforced by Kubernetes itself"],
          tsize=12.5, ssize=10.5, fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    d.box(404, 480, 176, 104, "BIG-IP + F5 DNS", ["this app only: host", "map line, certificate,", "WAF choice, wide IP"],
          tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
    d.box(592, 480, 176, 104, "Infoblox", ["team zone only,", "API-only account,", "enforced by Infoblox"],
          tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
    d.box(782, 480, 200, 104, "Cloudflare", ["the company's own account:", "this app's hostname, WAF", "profile, limits and pools"],
          tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
    d.box(1000, 480, 440, 104, "Gateway listener + certificate for this hostname",
          ["created from the same service entry: no platform ticket", "accepts routes only from the team's namespaces"],
          tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
    d.arrow([(60, 228), (60, 480)], color=BLUE, w=2)
    d.text(72, 444, "kubectl / Argo CD", size=10.5, fill="#1e3a8a", anchor="start", halo=True)
    d.arrow([(882, 408), (882, 446), (492, 446), (492, 480)], color=ENTRY, w=2)
    d.arrow([(680, 446), (680, 480)], color=ENTRY, w=2)
    d.arrow([(882, 444), (882, 480)], color=ENTRY, w=2)
    d.text(586, 436, "exposure: internal · per-region service identity", size=10.5, fill=ENTRY_INK, halo=True)
    d.text(890, 468, "exposure: internet", size=10.5, fill=ENTRY_INK, anchor="start", halo=True)
    d.arrow([(882, 446), (1220, 446), (1220, 480)], color=BLUE, w=2)

    # ---- central
    d.text(40, 634, "CENTRAL IT AND PLATFORM TEAM ONLY — NEVER DELEGATED", size=11, weight=700, fill=MUTE, anchor="start")
    central = [
        ("BIG-IP devices and /Common", ["images, licensing, onboarding, upgrades", "shared profiles, WAF policies, iRules"]),
        ("F5 DNS global objects", ["GSLB servers, data centres, prober pools", "topology records, sync groups"]),
        ("Infoblox Grid and IPAM", ["Grid, delegation, address plan", "zones, and who may write to each"]),
        ("Cloudflare accounts", ["one per company, and who can sign in", "zones, WAF profiles, API tokens"]),
        ("Network and platform", ["circuits, routing, firewalls", "clusters, Gateways, blue/green ratio"]),
    ]
    for i, (t, sub) in enumerate(central):
        d.box(40 + i * 283, 646, 268, 84, t, sub, tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("06-access-model.svg")


# --------------------------------------------------------------------------
# 7. Identity layers
# --------------------------------------------------------------------------
def identity():
    d = Svg(1480, 1000, "Identity: three layers, one decision",
            "Okta is the workforce identity provider today and Entra ID is the target; only layer ① depends on that. "
            "Every user carries a company value, and the wall between the companies keys on it.")
    # today's path is solid, the target path dashed

    # ---- layer 1: people
    d.text(40, 98, "① PEOPLE — WORKFORCE IDENTITY: OKTA TODAY, ENTRA ID THE TARGET · ONE FOREST, A CHILD DOMAIN PER COMPANY",
           size=11, weight=700, fill=MUTE, anchor="start")
    d.rect(40, 110, 210, 190, fill="#ffffff", stroke=INK, sw=1.8)
    d.text(145, 130, "Who signs in", size=13, weight=600)
    staff = [
        ("Company A staff", "child domain A → company = a", PANEL, LINE),
        ("Company B staff", "child domain B → company = b", PANEL, LINE),
        ("Shared-services staff", "separate account → company = shared", EDGE_BG, LINE),
    ]
    for i, (t, sub, bg, st) in enumerate(staff):
        d.box(48, 140 + i * 52, 194, 46, t, [sub], tsize=11.5, ssize=10, fill=bg, stroke=st)
    d.box(290, 110, 320, 62, "Today: Okta, federated into Entra for Azure",
          ["Azure sign-in needs both", "Okta also serves AWS and GitHub"], tsize=12.5, ssize=10.5, fill=PANEL, stroke=INK)
    d.box(290, 180, 320, 62, "Target: sign in at Entra ID directly",
          ["passkeys · phishing-resistant policy · one provider"], tsize=12.5, ssize=10.5, fill=AZ_BG, stroke=AZ, tfill=AZ_INK)
    d.box(290, 250, 320, 50, "The company value",
          ["derived from the child domain by the sync; nobody types it"], tsize=12, ssize=10, fill=PANEL)
    d.arrow([(250, 141), (290, 141)], color=INK, w=2)
    d.arrow([(250, 211), (290, 211)], color=AZ, w=1.6, dash="5 4")
    d.rect(690, 104, 750, 202, fill="#ffffff", stroke=LINE, dash="5 4")
    top = [
        ("Azure · AKS", ["every service signs in at Entra", "a management-group branch per company", "role assignments written by pipelines"], AZ_BG, AZ, AZ_INK),
        ("AWS · EKS", ["Identity Center: Okta today, Entra target", "company arrives as a session tag; each", "branch refuses every other company's"], AWS_BG, AWS, AWS_INK),
        ("GitHub · Argo CD", ["organisations per company", "on Okta today, Entra the target", "teams linked to the company's groups"], PANEL, LINE, INK),
    ]
    for i, (t, sub, bg, st, ink) in enumerate(top):
        d.box(700 + i * 247, 112, 236, 90, t, sub, tsize=12.5, ssize=10, fill=bg, stroke=st, tfill=ink)
    low = [
        ("BIG-IP", ["central IT only:", "Active Directory via", "jump host with MFA"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Infoblox", ["SAML for the console", "the API uses", "service accounts"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Cloudflare", ["an account per company", "sign-in through the", "workforce provider"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Wiz", ["shared, run by security", "sign-in through the", "workforce provider"], NET_BG, NET, NET_INK),
    ]
    for i, (t, sub, bg, st, ink) in enumerate(low):
        d.box(700 + i * 184, 210, 178, 88, t, sub, tsize=12.5, ssize=10, fill=bg, stroke=st, tfill=ink)
    d.arrow([(610, 141), (690, 141)], color=INK, w=2)
    d.arrow([(610, 211), (690, 211)], color=AZ, w=1.6, dash="5 4")
    d.text(650, 133, "groups", size=10, fill=INK, halo=True)
    d.text(650, 157, "+ company", size=10, fill=INK, halo=True)
    d.box(40, 314, 1400, 48, "Elevation is per company",
          ["Each elevation group opens one company only and has an approver from that company. Shared-services staff are eligible through groups of their own, "
           "one per company and role (sh-a-aks-admin, sh-b-aks-admin); no group opens both."],
          tsize=12.5, ssize=10.5, fill=PANEL)

    # ---- layer 2: workloads
    dy = 122
    d.text(40, 300 + dy, "② WORKLOADS — CLOUD IDENTITY, NATIVE IN EACH CLOUD, NO STATIC KEYS", size=11, weight=700, fill=MUTE, anchor="start")
    d.rect(40, 312 + dy, 680, 150, fill=AWS_BG, stroke=AWS)
    d.text(56, 334 + dy, "AWS", size=12, weight=700, fill=AWS_INK, anchor="start")
    d.rect(760, 312 + dy, 680, 150, fill=AZ_BG, stroke=AZ)
    d.text(1424, 334 + dy, "Azure", size=12, weight=700, fill=AZ_INK, anchor="end")
    for x0, mid, mid_sub, right, right_sub in (
            (60, "EKS Pod Identity", ["ServiceAccount → IAM role"], "AWS APIs", ["S3 · Secrets Manager"]),
            (780, "Entra Workload ID", ["ServiceAccount → managed identity"], "Azure APIs", ["Blob · Key Vault"])):
        d.box(x0, 350 + dy, 170, 84, "Pod", ["ServiceAccount token"], tsize=12.5, ssize=10.5)
        d.box(x0 + 220, 350 + dy, 220, 84, mid, mid_sub, tsize=12.5, ssize=10.5)
        d.box(x0 + 490, 350 + dy, 150, 84, right, right_sub, tsize=12.5, ssize=10.5)
        d.arrow([(x0 + 170, 392 + dy), (x0 + 220, 392 + dy)], color=LINE, w=2)
        d.arrow([(x0 + 440, 392 + dy), (x0 + 490, 392 + dy)], color=LINE, w=2)
    d.text(740, 486 + dy, "Cross-cloud, only where unavoidable: each cloud trusts the other cluster's OIDC issuer, inside one company. Re-created for every new blue/green cluster.",
           size=10.5, fill=MUTE)

    # ---- layer 3: services
    d.text(40, 536 + dy, "③ SERVICES — IN-CLUSTER IDENTITY (LINKERD), NEVER LEAVES THE CLUSTER", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 548 + dy, 300, 96, "Service A pod + proxy", ["identity = its ServiceAccount"], tsize=12.5, ssize=10.5, fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    d.box(560, 548 + dy, 300, 96, "Service B pod + proxy", ["allows callers by identity"], tsize=12.5, ssize=10.5, fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    d.arrow([(340, 596 + dy), (560, 596 + dy)], color=BLUE, w=2, both=True)
    d.text(450, 586 + dy, "mutual TLS", size=10.5, fill="#1e3a8a", halo=True)
    d.box(940, 548 + dy, 500, 96, "Linkerd identity, one per cluster",
          ["own trust anchor · 24-hour certificates, rotated automatically", "no link to the workforce provider or to other clusters"],
          tsize=12.5, ssize=10.5, fill=PANEL)
    d.arrow([(940, 596 + dy), (860, 596 + dy)], color=LINE, w=1.6, dash="5 4")

    # ---- customers
    d.text(40, 818, "CUSTOMERS — NOT IN THE WORKFORCE DIRECTORY", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 830, 1400, 52, "A customer directory per company",
          ["Separate from the shared workforce tenant and from the other company's customers. "
           "The gateway of the online zone checks the customer's token on every request (diagram 12)."],
          tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)

    # ---- static stability strip
    d.box(40, 906, 1400, 70, "If workforce sign-in is unavailable",
          ["The platform keeps serving and failing over: it uses only layers ② and ③.  Users of applications keep their sessions but cannot start new ones.  Engineers use break-glass accounts native to each cloud and appliance."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("07-identity.svg")

# --------------------------------------------------------------------------
# 8. Trust boundaries
# --------------------------------------------------------------------------
def trust():
    d = Svg(1480, 1014, "Trust boundaries: private is not the same as trusted",
            "Each dashed line is a place where something must prove who it is. The corporate network is treated as hostile: a stolen laptop session starts there.")

    def boundary(x, y1, y2, label, cap=(), cy=None):
        d.add(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{ENTRY}" stroke-width="2" stroke-dasharray="6 5"/>')
        d.add(f'<circle cx="{x}" cy="{y1}" r="14" fill="#ffffff" stroke="{ENTRY}" stroke-width="2"/>')
        d.text(x, y1 + 4, label, size=10, weight=700, fill=ENTRY_INK)
        for i, c in enumerate(cap):
            d.text(x, (cy or y2 + 20) + i * 14, c, size=10, fill=MUTE)

    # ---- request path
    d.text(40, 92, "THE REQUEST PATH INSIDE ONE COMPANY'S INTERNAL ZONE", size=11, weight=700, fill=MUTE, anchor="start")
    y, h, ay = 128, 116, 186
    d.box(40, y, 190, h, "Corporate network", ["the company's own segments", "assumed hostile"], tsize=13, ssize=10.5, fill=EDGE_BG)
    d.box(290, y, 190, h, "Regional front end", ["BIG-IP ×3", "holds the hostname keys", "WAF option"], tsize=13, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
    d.box(540, y, 190, h, "Cluster gateway", ["Envoy Gateway", "rate limits per route"], tsize=13, ssize=10.5, fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    d.rect(790, y, 190, h, fill=BLUE_BG, stroke=BLUE)
    d.text(804, y + 24, "Pods", size=13, weight=600, fill="#1e3a8a", anchor="start")
    d.box(800, y + 38, 70, 64, "Team 1", [], tsize=11)
    d.box(900, y + 38, 70, 64, "Team 2", [], tsize=11)
    d.box(1040, y, 190, h, "PgBouncer · PostgreSQL", ["one database and", "one pool per service"], tsize=13, ssize=10.5, fill=DATA_BG, stroke=DATA, tfill=DATA_INK)
    d.box(1290, y, 150, h, "Other cloud", ["replicas,", "write forwarding"], tsize=13, ssize=10.5, fill=DATA_BG, stroke=DATA, tfill=DATA_INK, dash="5 4")
    for x1, x2 in ((230, 290), (480, 540), (730, 790), (980, 1040)):
        d.arrow([(x1, ay), (x2, ay)], color=INK, w=2)
    d.arrow([(1230, ay), (1290, ay)], color=DATA, w=2, both=True)
    boundary(260, 114, 256, "B1", ["TLS, corporate PKI.", "Nobody is signed in yet"])
    boundary(510, 114, 256, "B2", ["mutual TLS: only the", "front end is accepted"])
    boundary(760, 114, 256, "B3", ["the caller signs in:", "a person or a system"])
    boundary(885, 160, 236, "B4", ["default-deny", "between teams"], cy=276)
    boundary(1010, 114, 256, "B5", ["a role and a fixed", "pool per service"])
    boundary(1260, 114, 256, "B6", ["mutual TLS,", "named flows only"])

    # ---- zones and companies
    d.text(40, 340, "BETWEEN ZONES AND BETWEEN COMPANIES", size=11, weight=700, fill=MUTE, anchor="start")
    y, h, ay = 376, 92, 422
    d.box(40, y, 290, h, "Internet", ["customers, and anyone else", "assumed hostile"], tsize=13, ssize=10.5, fill=EDGE_BG)
    d.box(410, y, 290, h, "Online zone · company A", ["online cells and their data", "no public address in either cloud"], tsize=13, ssize=10.5,
          fill="#ffffff", stroke=ENTRY, tfill=ENTRY_INK)
    d.box(780, y, 290, h, "Internal zone · company A", ["the request path above", "systems of record"], tsize=13, ssize=10.5, fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    d.box(1150, y, 290, h, "Company B", ["its own instance: internal and", "online zones, its own firewalls"], tsize=13, ssize=10.5, fill=GREEN_BG, stroke=GREEN, tfill="#14532d")
    d.arrow([(330, ay), (410, ay)], color=INK, w=2)
    d.arrow([(700, ay), (780, ay)], color=INK, w=2)
    d.arrow([(1070, ay), (1150, ay)], color=INK, w=2, both=True)
    boundary(370, 362, 482, "B12", ["only through Cloudflare, and a tunnel", "that each online cell opens outward"])
    boundary(740, 362, 482, "B13", ["registered routes only, by name,", "through the internal front end"])
    boundary(1110, 362, 482, "B11", ["registered flows only,", "through both companies' firewalls"])

    # ---- people
    d.text(40, 560, "PEOPLE AND THE MANAGEMENT PLANE", size=11, weight=700, fill=MUTE, anchor="start")
    y, h, ay = 590, 88, 634
    d.box(40, y, 190, h, "Engineer", ["phishing-resistant sign-in", "managed device"], tsize=13, ssize=10.5, stroke=INK, sw=1.8)
    d.box(290, y, 250, h, "Elevation", ["time-limited, approved, per company", "jump host for the appliances"], tsize=13, ssize=10.5, fill=PANEL)
    d.rect(590, y - 10, 850, h + 20, fill="#ffffff", stroke=LINE, dash="5 4")
    for i, (t, sub) in enumerate([
            ("Cloud consoles and APIs", ["read and operate by default"]),
            ("Cluster API", ["own namespaces only"]),
            ("BIG-IP · Infoblox", ["central IT only"]),
            ("GitHub administration", ["few standing owners"])]):
        d.box(600 + i * 210, y, 200, h, t, sub, tsize=12.5, ssize=10.5, fill=PANEL)
    d.arrow([(230, ay), (290, ay)], color=INK, w=2)
    d.arrow([(540, ay), (590, ay)], color=INK, w=2)
    boundary(260, 580, 686, "B7")

    # ---- change path
    d.text(40, 732, "THE CHANGE PATH — THE MOST PRIVILEGED SYSTEM IN THE DESIGN", size=11, weight=700, fill=MUTE, anchor="start")
    y, h = 764, 92
    d.box(40, y, 190, h, "Pull request", ["signed commit", "code-owner review"], tsize=13, ssize=10.5, stroke=INK, sw=1.8)
    d.box(290, y, 250, h, "GitHub", ["enterprise rulesets", "provenance for every build"], tsize=13, ssize=10.5, fill=PANEL)
    d.box(600, y, 300, 42, "Runners per company and region", ["one company's and one region's credentials only"], tsize=12, ssize=10, fill=PANEL)
    d.box(600, y + 50, 300, 42, "Argo CD in each cluster", ["pulls · admission checks the signature"], tsize=12, ssize=10, fill=BLUE_BG, stroke=BLUE, tfill="#1e3a8a")
    d.box(960, y, 200, h, "Production", ["devices, cloud APIs,", "clusters"], tsize=13, ssize=10.5, fill=EDGE_BG)
    d.box(1220, y, 220, h, "Backup account", ["separate administrators", "and keys · object lock"], tsize=13, ssize=10.5, fill=DATA_BG, stroke=DATA, tfill=DATA_INK)
    d.arrow([(230, y + 46), (290, y + 46)], color=INK, w=2)
    d.arrow([(540, y + 21), (600, y + 21)], color=INK, w=2)
    d.arrow([(540, y + 71), (600, y + 71)], color=INK, w=2)
    d.arrow([(900, y + 21), (960, y + 21)], color=INK, w=2)
    d.arrow([(900, y + 71), (960, y + 71)], color=INK, w=2)
    d.arrow([(1160, y + 46), (1220, y + 46)], color=DATA, w=2)
    boundary(570, 752, 864, "B8", ["approval per environment,", "one region at a time"])
    boundary(1190, 752, 864, "B9", ["the platform can write,", "not delete or shorten"])

    d.box(40, 932, 1400, 60, "B10 · Outbound only",
          ["Cells reach named destinations through their company's regional egress firewall: the identity provider, GitHub, telemetry, Wiz, "
           "the other cloud's token endpoint, and Cloudflare from the online zone. Nothing listens."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("08-trust-boundaries.svg")


# --------------------------------------------------------------------------
# 9. Accounts, subscriptions and a team's infrastructure pipeline
# --------------------------------------------------------------------------
def accounts():
    d = Svg(1480, 1042, "Cloud services beyond Kubernetes: accounts, guardrails and a team's own pipeline",
            "Each team gets an account and a subscription per environment, under its own company's branch. "
            "The cloud enforces the boundary; the pipeline makes the safe path the easy one.")
    d.text(40, 92, "ONE STRUCTURE, MIRRORED IN BOTH CLOUDS · EVERY ACCOUNT AND SUBSCRIPTION IS CREATED FROM A PULL REQUEST", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 104, 1400, 34, "The root: one AWS organisation (organisational units) and one Azure tenant (management groups) · "
          "nothing of either company runs in the AWS management account", tsize=12, fill=PANEL)
    top, hc = 156, 298
    G = "guardrails on this branch: the wall"

    # shared services
    d.arrow([(260, 138), (260, top)], color=LINE, w=2, head=False)
    d.rect(40, top, 440, hc, fill=EDGE_BG, stroke=LINE, sw=1.8)
    d.text(54, top + 22, "Shared services", size=13, weight=700, anchor="start")
    d.text(466, top + 22, "serves both companies, forwards nothing", size=10.5, fill=MUTE, anchor="end")
    shared = [
        ("Security", ["log archive · audit", "the Wiz Outpost account and subscription"], PANEL, LINE, INK, None),
        ("Infrastructure", ["transport · Transit Gateways · the Virtual WAN and its hubs", "the shared-services segment: Infoblox, steering, jump hosts"], NET_BG, NET, NET_INK, None),
        ("Sandbox", ["throwaway accounts and the shared lab", "no route to the corporate network · neither company's data"], "#ffffff", LINE, INK, "5 4"),
    ]
    for i, (t, sub, bg, st, ink, dash) in enumerate(shared):
        d.box(52, top + 34 + i * 87, 416, 78, t, sub, tsize=12.5, ssize=10.5, fill=bg, stroke=st, tfill=ink, dash=dash)

    # one branch per company
    for x0, name in ((496, "Company A"), (976, "Company B")):
        d.arrow([(x0 + 232, 138), (x0 + 232, top)], color=LINE, w=2, head=False)
        d.rect(x0, top, 464, hc, fill="#ffffff", stroke=INK, sw=1.8)
        d.text(x0 + 14, top + 22, name, size=13, weight=700, anchor="start")
        d.text(x0 + 450, top + 22, G, size=10.5, weight=700, fill=ENTRY_INK, anchor="end")
        d.box(x0 + 12, top + 34, 440, 58, "Network",
              ["entry spoke: BIG-IP × 3, management cluster, resolver endpoints", "on AWS also the inspection and egress VPC"],
              tsize=12.5, ssize=10, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
        halves = [
            (top + 100, "Platform", "cells, data clusters, registries", "online cells and data clusters", BLUE_BG, BLUE, "#1e3a8a", 1.5),
            (top + 158, "Backup", "separate administrators and keys", "the same, kept apart", DATA_BG, DATA, DATA_INK, 1.5),
            (top + 236, "Teams", "one per team and environment", "one per team and environment", "#ffffff", INK, INK, 2),
        ]
        for yy, t, s_int, s_on, bg, st, ink, sw in halves:
            d.box(x0 + 12, yy, 216, 50, f"{t} · internal", [s_int], tsize=12, ssize=10, fill=bg, stroke=st, tfill=ink, sw=sw)
            d.box(x0 + 236, yy, 216, 50, f"{t} · online", [s_on], tsize=12, ssize=10, fill=bg, stroke=st, tfill=ink, sw=sw)
        d.add(f'<line x1="{x0 + 12}" y1="{top + 222}" x2="{x0 + 452}" y2="{top + 222}" stroke="{ENTRY}" stroke-width="2" stroke-dasharray="6 5"/>')
        d.text(x0 + 232, top + 226, "guardrails above every team account and subscription", size=10, weight=700, fill=ENTRY_INK, halo=True)

    # what each cloud enforces
    for x0, bg, st, ink, title, anchor, tx, rows in (
            (40, AWS_BG, AWS, AWS_INK, "AWS organisation", "start", 56, [
                ("The wall: on each company's branch",
                 ["service control policy: a session whose company tag is neither this company's nor shared is refused",
                  "resource control policy: no access from outside the branch · no peering or resource shares across companies"]),
                ("Guardrails above every team account",
                 ["service control policies: the four regions, approved services, nothing public, no network building, no access keys",
                  "a permissions boundary on every role a team creates"]),
                ("Access",
                 ["team group → permission set: read and operate",
                  "write access by time-limited elevation, through that company's own groups"])]),
            (750, AZ_BG, AZ, AZ_INK, "Azure management groups", "end", 1424, [
                ("The wall: on each company's branch",
                 ["Azure Policy denies peering, private endpoints and hub connections that cross companies",
                  "role assignments are written by pipelines only, each with a condition on roles and principals"]),
                ("Guardrails above every team subscription",
                 ["Azure Policy deny: the four regions, approved resource types, nothing public, no network building, no client secrets",
                  "a team may assign only named roles, and only to its own identities"]),
                ("Access",
                 ["team group → role at subscription scope: read and operate",
                  "write access by time-limited elevation, through that company's own groups"])])):
        d.rect(x0, 472, 690, 248, fill=bg, stroke=st)
        d.text(tx, 494, title, size=12, weight=700, fill=ink, anchor=anchor)
        for i, (t, sub) in enumerate(rows):
            guard = i < 2
            d.box(x0 + 14, 506 + i * 70, 662, 62, t, sub, tsize=12.5, ssize=10.5,
                  stroke=ENTRY if guard else LINE, tfill=ENTRY_INK if guard else INK)

    d.text(40, 764, "A TEAM'S INFRASTRUCTURE PIPELINE — NO TICKET, NO STANDING WRITE ACCESS", size=11, weight=700, fill=MUTE, anchor="start")
    steps = [
        ("Pull request", ["to the team's own repository", "platform modules · plan and", "cost shown on the request"], "#ffffff", INK, INK),
        ("Checks", ["policy as code repeats the", "guardrails, so a refusal", "comes with an explanation"], PANEL, LINE, INK),
        ("Apply", ["approval per environment", "OIDC: a role for this team,", "account and environment only"], PANEL, LINE, INK),
        ("Team account or subscription", ["queues, buckets, caches", "private endpoints only", "labelled for cost"], "#ffffff", INK, INK),
        ("Pods in the platform's clusters", ["ServiceAccount → the team's role", "connected to every live cluster", "and to each new color"], BLUE_BG, BLUE, "#1e3a8a"),
    ]
    for i, (t, sub, bg, st, ink) in enumerate(steps):
        x = 40 + i * 286
        d.box(x, 778, 256, 104, t, sub, tsize=12.5, ssize=10.5, fill=bg, stroke=st, tfill=ink)
        if i < 3:
            d.arrow([(x + 256, 830), (x + 286, 830)], color=INK, w=2)
    d.arrow([(40 + 3 * 286 + 256, 830), (40 + 4 * 286, 830)], color=BLUE, w=2, both=True)
    d.text(40 + 4 * 286 - 15, 902, "workload identity, no keys", size=10.5, fill="#1e3a8a")

    d.box(40, 940, 1400, 78, "The cloud is the boundary; the pipeline is a convenience",
          ["A team that bypassed its pipeline could still not leave its account, build a network, widen its own permissions or expose anything publicly.",
           "On F5, and inside a Cloudflare account, it is the other way round: the product cannot enforce a team boundary, so the pipeline does."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("09-accounts.svg")


# --------------------------------------------------------------------------
# 10. Environments
# --------------------------------------------------------------------------
def environments():
    d = Svg(1480, 668, "Environments: faithful in shape, small in size",
            "Pre-production has both clouds and all four regions, because the behaviours this design depends on come from its shape. "
            "The lab is shared; the other three exist once per company.")
    d.text(40, 92, "FOUR ENVIRONMENTS, EACH FOR A DIFFERENT QUESTION", size=11, weight=700, fill=MUTE, anchor="start")
    cols = [
        ("Lab", "Does the product behave as documented?", "shared · holds neither company's data",
         ["platform team and central IT", "lab BIG-IPs · a lab Grid", "a test zone at Cloudflare", "sandbox AWS organisation",
          "cells built and thrown away"], PANEL, LINE, 1.5),
        ("Development", "Does my change work?", "once per company",
         ["that company's application teams", "one cell per cloud, east pair", "a small PostgreSQL per cloud,",
          "replicating across clouds"], PANEL, LINE, 1.5),
        ("Pre-production", "Will it behave in production as we think?", "once per company",
         ["every drill runs here first", "all four regions, both clouds", "full entry tier and data topology",
          "small nodes, identical shape", "online zone: its own Cloudflare zone"], "#ffffff", INK, 2.2),
        ("Production", "The rest of this document", "once per company",
         ["eight internal cells per company", "four PostgreSQL clusters per group", "online cells for customer applications",
          "one cell, then one region,", "then one cloud, then all"], EDGE_BG, LINE, 1.5),
    ]
    for i, (t, q, tag, rows, bg, st, sw) in enumerate(cols):
        x = 40 + i * 360
        d.rect(x, 106, 320, 252, fill=bg, stroke=st, sw=sw)
        d.text(x + 160, 138, t, size=15, weight=700)
        d.text(x + 160, 162, q, size=11, fill=MUTE)
        d.add(f'<line x1="{x + 30}" y1="178" x2="{x + 290}" y2="178" stroke="{LINE}" stroke-width="1"/>')
        d.text(x + 160, 202, tag, size=11, weight=700, fill=NET_INK if i == 0 else ENTRY_INK)
        d.lines(x + 160, 230, rows, size=11.5, lh=26)
        if i < 3:
            d.arrow([(x + 320, 232), (x + 360, 232)], color=INK, w=2)

    d.text(40, 408, "HOW A CHANGE TRAVELS", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 422, 690, 70, "A platform change",
          ["lab → development → pre-production, for at least a week and one drill → production, one cell at a time"],
          tsize=12.5, ssize=10.5, fill=PANEL)
    d.box(750, 422, 690, 70, "An application change",
          ["its company's development → pre-production → production canary · the same commit and the same image digest throughout"],
          tsize=12.5, ssize=10.5, fill=PANEL)

    d.text(40, 542, "SEPARATE IN EVERY ENVIRONMENT, AND IN EVERY COMPANY", size=11, weight=700, fill=MUTE, anchor="start")
    sep = [
        ("Accounts, subscriptions", ["own branch under the company's"]),
        ("BIG-IP devices", ["never a partition on production"]),
        ("DNS and steering zones", ["steering changes: lab Grid first"]),
        ("Issuing CAs", ["production trusts none of them"]),
        ("Runners and cloud roles", ["per company and environment"]),
        ("Access groups", ["production access is its own decision"]),
    ]
    for i, (t, sub) in enumerate(sep):
        d.box(40 + i * 236, 556, 220, 66, t, sub, tsize=12, ssize=10, fill="#ffffff")
    d.text(40, 646, "Only the people and the tooling are common to all environments. Non-production data is synthetic or masked.", size=11, fill=MUTE, anchor="start")
    d.save("10-environments.svg")


# --------------------------------------------------------------------------
# 11. Two companies in one estate
# --------------------------------------------------------------------------
def companies():
    d = Svg(1480, 800, "Two companies in one estate: what each has of its own, and what is shared",
            "Each company gets its own instance of the platform. The tenants, the transport and a short list of services are shared.")
    d.text(40, 92, "SHARED TENANTS — THEY STAY SHARED · THE FEW ROLES THAT SPAN BOTH COMPANIES ARE HELD BY SHARED SERVICES, ELEVATED AND ALARMED",
           size=11, weight=700, fill=MUTE, anchor="start")
    tenants = [
        ("Active Directory forest", ["a child domain per company"]),
        ("Entra tenant", ["one directory;", "every member can list it"]),
        ("Okta tenant", ["in front of sign-in today"]),
        ("AWS organisation", ["an OU branch per company"]),
        ("Azure tenant", ["a management-group", "branch per company"]),
        ("GitHub enterprise", ["organisations per company"]),
    ]
    for i, (t, sub) in enumerate(tenants):
        d.box(40 + i * 236, 104, 220, 84, t, sub, tsize=12.5, ssize=10.5, fill=PANEL)

    rows = [
        ("Identity", ["its child domain · team groups that can hold only its own people · its GitHub organisations · its approvers"]),
        ("Cloud structure", ["its branch in each cloud · every account and subscription below it · guardrails attached to the branch"]),
        ("Network", ["its address block · a routing domain and a firewall of its own in every region of each cloud · its own egress"]),
        ("Platform instance", ["regional BIG-IPs · app cells · data clusters · management clusters · registries · issuing CAs · keys and backups"]),
    ]
    for x0, name, bg, st, ink in ((40, "Company A  ·  the protected side (§25.8)", BLUE_BG, BLUE, "#1e3a8a"), (790, "Company B", GREEN_BG, GREEN, "#14532d")):
        d.rect(x0, 216, 650, 396, fill=bg, stroke=st, sw=2)
        d.text(x0 + 16, 240, name, size=14, weight=700, fill=ink, anchor="start")
        for i, (t, sub) in enumerate(rows):
            d.box(x0 + 14, 254 + i * 68, 622, 58, t, sub, tsize=12.5, ssize=10.5)
        d.box(x0 + 14, 526, 304, 70, "Internal zone", ["private: corporate network only", "sections 3 to 24, per company"], tsize=12.5, ssize=10.5)
        d.box(x0 + 332, 526, 304, 70, "Online zone", ["customer applications", "one way in from the internet (§26)"],
              tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)

    d.add(f'<line x1="740" y1="210" x2="740" y2="618" stroke="{ENTRY}" stroke-width="4" stroke-dasharray="10 6"/>')
    d.lines(740, 290, ["no route", "no shared", "cluster,", "database,", "bucket", "or key"], size=10.5, fill=ENTRY_INK, weight=600, halo=True)
    d.arrow([(690, 487), (790, 487)], color=INK, w=2.2, both=True)
    d.lines(740, 508, ["named flows", "only (§25.5)"], size=10.5, weight=600, halo=True)

    d.text(40, 642, "SHARED SERVICES — A THIRD SEGMENT THAT REACHES BOTH COMPANIES AND FORWARDS NOTHING BETWEEN THEM",
           size=11, weight=700, fill=MUTE, anchor="start")
    shared = [
        ("DNS and region steering", ["Infoblox Grid, steering engine", "zones and permissions per company"]),
        ("Transport", ["circuits, Equinix Fabric Cloud Router", "each company filters what arrives"]),
        ("Observability and SIEM", ["one backend, every signal labelled", "each company sees its own"]),
        ("Wiz", ["one list of findings for both", "scanning runs in its Outpost"]),
        ("Platform PKI", ["the offline root is shared", "issuing CAs are per company"]),
        ("People", ["central IT, platform team, security", "no standing access", "elevation per company"]),
    ]
    for i, (t, sub) in enumerate(shared):
        d.box(40 + i * 236, 654, 220, 70, t, sub, tsize=12.5, ssize=10.5, fill=NET_BG, stroke=NET, tfill=NET_INK)
    d.box(40, 738, 1400, 46, "What shared tenants cannot separate",
          ["A directory everyone can read, one forest, a few roles that span both, one relationship with each provider, one transport. As today, and limited as section 25.1 says."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("11-two-companies.svg")


# --------------------------------------------------------------------------
# 12. Internet-facing applications
# --------------------------------------------------------------------------
def internet_edge():
    d = Svg(1480, 760, "Applications that face the internet: their own zone, one way in",
            "Customer applications run in online cells, apart from the internal platform. Cloudflare is the only entry, and nothing in either cloud has a public address.")
    d.text(40, 92, "ONE COMPANY'S ONLINE ZONE · THE OTHER COMPANY HAS ITS OWN, WITH ITS OWN CLOUDFLARE ACCOUNT", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 200, 150, 80, "Customers", ["on the internet"], tsize=13, ssize=11)
    d.arrow([(190, 240), (230, 240)], color=ENTRY, w=2.2)
    d.box(230, 110, 250, 330, "Cloudflare",
          ["public DNS and certificates", "DDoS, WAF, bot control", "", "load balancing: pools per region", "and application, with one", "endpoint per color in each", "", "the only way in"],
          tsize=14, ssize=11, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK, sw=2)

    d.rect(520, 104, 920, 366, fill="#ffffff", stroke=ENTRY, sw=2)
    d.text(536, 126, "Online zone: its own accounts and subscriptions, network, clusters, data and egress", size=12, weight=700, fill=ENTRY_INK, anchor="start")
    chain = [
        ("Cloudflare Tunnel", ["cloudflared runs in the cell", "and dials out", "one tunnel per cell"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Gateway", ["Envoy Gateway", "accepts only the connector,", "checks the customer's token"], "#ffffff", LINE, INK),
        ("Online cells", ["blue and green · {cell}", "same build as internal cells"], BLUE_BG, BLUE, "#1e3a8a"),
        ("Online data", ["PostgreSQL: own database", "groups, own backups"], DATA_BG, DATA, DATA_INK),
    ]
    for ly, bg, st, ink, name, cell in ((136, AWS_BG, AWS, AWS_INK, "AWS regions in use", "a-on-aws-use1-blue"),
                                        (302, AZ_BG, AZ, AZ_INK, "Azure regions in use", "a-on-az-eus2-blue")):
        d.rect(536, ly, 888, 150, fill=bg, stroke=st)
        d.text(552, ly + 22, name, size=11.5, weight=700, fill=ink, anchor="start")
        for i, (t, sub, fb, fs, fi) in enumerate(chain):
            x = 552 + i * 220
            d.box(x, ly + 46, 196, 84, t, [r.format(cell=cell) for r in sub], tsize=12.5, ssize=10.5, fill=fb, stroke=fs, tfill=fi)
            if i < 3:
                d.arrow([(x + 196, ly + 88), (x + 220, ly + 88)], color=INK, w=1.8)
        d.arrow([(480, ly + 88), (552, ly + 88)], color=ENTRY, w=2.2, both=True)
    d.arrow([(1310, 266), (1310, 348)], color=DATA, w=2, both=True)
    d.text(1300, 280, "replication over the private transport", size=10.5, fill=DATA_INK, anchor="end", halo=True)

    d.box(552, 480, 420, 32, "Firewall between the zones: default deny, named flows", tsize=11.5, fill=NET_BG, stroke=NET, tfill=NET_INK)
    d.rect(520, 524, 920, 116, fill=PANEL, stroke=LINE, dash="6 4")
    d.text(536, 546, "Internal zone of the same company: private, unchanged (sections 3 to 24, diagram 01)", size=12, weight=700, fill=INK, anchor="start")
    d.box(536, 560, 208, 64, "Rollout controller", ["in the company's management cluster", "sets the color weights at Cloudflare"], tsize=12.5, ssize=10.5)
    d.arrow([(536, 592), (504, 592), (504, 455), (420, 455), (420, 440)], color=ENTRY, w=1.8, dash="5 4")
    d.lines(760, 577, ["Operations reach the online zone", "from inside: deployment, telemetry,", "administration. From the online side,", "only the named calls get in."],
            size=10.5, lh=15, fill=MUTE, anchor="start")
    d.box(992, 560, 196, 64, "Regional BIG-IP", ["the internal front end"], tsize=12.5, ssize=10.5, fill=ENTRY_BG, stroke=ENTRY, tfill=ENTRY_INK)
    d.box(1212, 560, 196, 64, "Internal cells and data", ["systems of record"], tsize=12.5, ssize=10.5)
    d.arrow([(1188, 592), (1212, 592)], color=INK, w=1.8)
    d.arrow([(1090, 432), (1090, 560)], color=NET, w=2.2)
    d.text(1100, 500, "named internal APIs, by name", size=10.5, fill=NET_INK, anchor="start", halo=True)

    d.box(40, 470, 440, 170, "Customer identity",
          ["Customers sign in to a customer directory,", "one per company, separate from the workforce tenant.", "", "The gateway checks the token on every request (§19.5).", "Staff reach customer applications the same way customers do."],
          tsize=13, ssize=11, fill=PANEL)
    d.box(40, 664, 1400, 76, "Private by default, one named way in",
          ["No cluster, database, node or load balancer in the online zone has a public address. The connection to Cloudflare is opened from inside.",
           "A flood or a compromise in the online zone does not share a cluster, a database or a front end with the internal platform."],
          tsize=12.5, ssize=10.5, fill=EDGE_BG)
    d.save("12-internet-edge.svg")


# --------------------------------------------------------------------------
# 13. Image lifecycle and vulnerability response
# --------------------------------------------------------------------------
def images():
    d = Svg(1480, 730, "Container images: from base image to running pod, and back again when a fix appears",
            "One gate decides what may run. One list of findings says what has gone stale. One loop carries a fix to every cell.")
    d.text(40, 92, "BUILD AND ADMIT — SECTION 11.8", size=11, weight=700, fill=MUTE, anchor="start")
    top = [
        ("Base catalogue", ["platform team", "minimal images, a new tag per rebuild", "rebuilt weekly and on a fix"], PANEL, LINE, INK),
        ("Application build", ["from a catalogue base", "GitHub Actions, short-lived runner", "build attestation"], "#ffffff", LINE, INK),
        ("Promotion gate", ["provenance · bill of materials", "vulnerability scan · secrets", "then the signature"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Registries", ["ECR and ACR, per company", "tags cannot be overwritten", "only promotion can push"], DATA_BG, DATA, DATA_INK),
        ("Clusters", ["admission: own registry", "and the signature", "deployed by digest"], BLUE_BG, BLUE, "#1e3a8a"),
    ]
    for i, (t, sub, bg, st, ink) in enumerate(top):
        x = 40 + i * 286
        d.box(x, 106, 256, 104, t, sub, tsize=13, ssize=10.5, fill=bg, stroke=st, tfill=ink)
        if i < 4:
            d.arrow([(x + 256, 158), (x + 286, 158)], color=INK, w=2)

    d.text(40, 262, "WATCH — ONE LIST OF FINDINGS", size=11, weight=700, fill=MUTE, anchor="start")
    d.box(40, 276, 1400, 84, "Wiz",
          ["re-evaluates every stored image as new vulnerabilities are published · keeps an inventory of what runs in every cluster of both clouds",
           "its runtime sensor reports whether the vulnerable package is actually loaded · findings carry company, team, service, tier and cell",
           "shared by both companies · scanning runs in the Wiz Outpost, an account and a subscription of its own under shared services"],
          tsize=14, ssize=11, fill=NET_BG, stroke=NET, tfill=NET_INK, sw=2)
    for x in (40 + 3 * 286 + 128, 40 + 4 * 286 + 128):
        d.arrow([(x, 210), (x, 276)], color=NET, w=1.8, dash="5 4")
    d.arrow([(40 + 2 * 286 + 128, 276), (40 + 2 * 286 + 128, 210)], color=NET, w=1.8, dash="5 4")
    d.text(40 + 2 * 286 + 138, 248, "scan at the gate", size=10.5, fill=NET_INK, anchor="start", halo=True)

    d.text(186, 412, "RESPOND — EACH KIND OF IMAGE BY ITS OWN PATH, THE DEADLINES APPLY TO ALL", size=11, weight=700, fill=MUTE, anchor="start")
    bot = [
        ("Are we affected?", ["package → images → workloads", "→ cells → owning teams", "target: 15 minutes"], "#ffffff", INK, INK),
        ("Base image rebuilt", ["weekly, or triggered", "by a finding with a fix", "new tag and digest published"], PANEL, LINE, INK),
        ("Pull request everywhere", ["in every repository on that base", "raised by Renovate", "merged when tests pass"], PANEL, LINE, INK),
        ("Ordinary pipeline", ["build, gate, sign", "canary, cell by cell", "sections 8 and 12"], PANEL, LINE, INK),
        ("Fixed everywhere", ["measured from the moment", "a fix existed", "reported per team"], GREEN_BG, GREEN, "#14532d"),
    ]
    for i, (t, sub, bg, st, ink) in enumerate(bot):
        x = 40 + i * 286
        d.box(x, 426, 256, 104, t, sub, tsize=13, ssize=10.5, fill=bg, stroke=st, tfill=ink)
        if i < 4:
            d.arrow([(x + 256, 478), (x + 286, 478)], color=INK, w=2)
    d.arrow([(168, 360), (168, 426)], color=NET, w=2)

    d.text(40, 582, "DEADLINES — PROPOSED · THE CLOCK STARTS WHEN A FIX IS AVAILABLE", size=11, weight=700, fill=MUTE, anchor="start")
    dl = [
        ("Emergency: 48 hours", ["exploited or exploitable, in anything running;", "pages security when it appears"], ENTRY_BG, ENTRY, ENTRY_INK),
        ("Critical: 7 days", ["critical severity, fix available"], "#ffffff", LINE, INK),
        ("High: 30 days", ["high severity, fix available"], "#ffffff", LINE, INK),
        ("Never at pod start", ["a new CVE must not stop a cell scaling;", "a missed deadline blocks promotion instead"], EDGE_BG, LINE, INK),
    ]
    for i, (t, sub, bg, st, ink) in enumerate(dl):
        d.box(40 + i * 354, 596, 338, 76, t, sub, tsize=12.5, ssize=10.5, fill=bg, stroke=st, tfill=ink)
    d.text(40, 704, "Exceptions are written down, approved by security and expire. Nodes are replaced, never patched in place.", size=11, fill=MUTE, anchor="start")
    d.save("13-images.svg")


if __name__ == "__main__":
    topology()
    network()
    data()
    bluegreen()
    entry_path()
    access_model()
    identity()
    trust()
    accounts()
    environments()
    companies()
    internet_edge()
    images()

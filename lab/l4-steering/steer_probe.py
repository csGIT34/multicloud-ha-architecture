#!/usr/bin/env python3
"""Watch what a steered name resolves to, from where a client stands (L4).

Asks one or more resolvers for a name at a fixed interval and prints a line
whenever the answer changes, with the time since the last change. At the end
it prints the share of answers per address. That is enough to measure:

  - how long a dead region keeps being handed out (exit test 4 of §4.8)
  - the ratio between clouds (exit test 5)
  - that a name still resolves when every pool is down (exit test 3)
  - "preferred, then usable" (§4.4): flip /healthz/write on the stubs and
    watch which regions are handed out

    ./steer_probe.py --name app.gslb.a.corp.example --resolver 10.0.0.53 \\
        --label 10.1.0.10=azure-eastus2 --label 10.2.0.10=aws-use1 \\
        --interval 2 --duration 600

Ask through an ORDINARY Grid member, one without the steering licence, to
test what real clients see (exit test 1). Run it from more than one site to
test steering by resolver subnet.

Standard library only. It sends plain DNS queries over UDP, and over TCP when
an answer is truncated.
"""
import argparse
import collections
import secrets
import socket
import struct
import sys
import time

TYPE_A, TYPE_CNAME, CLASS_IN = 1, 5, 1
RCODES = {0: "NOERROR", 1: "FORMERR", 2: "SERVFAIL", 3: "NXDOMAIN", 5: "REFUSED"}


def build_query(name, query_id):
    """A recursive A query for name."""
    header = struct.pack("!HHHHHH", query_id, 0x0100, 1, 0, 0, 0)
    question = b""
    for label in name.rstrip(".").split("."):
        raw = label.encode("idna")
        if not 0 < len(raw) < 64:
            raise ValueError(f"bad label in name: {label!r}")
        question += bytes([len(raw)]) + raw
    return header + question + b"\x00" + struct.pack("!HH", TYPE_A, CLASS_IN)


def read_name(packet, offset):
    """Decode a possibly compressed name. Returns (name, offset after it)."""
    labels, end, hops = [], None, 0
    while True:
        if offset >= len(packet):
            raise ValueError("name runs past the end of the packet")
        length = packet[offset]
        if length & 0xC0 == 0xC0:  # a pointer to an earlier name
            if offset + 1 >= len(packet):
                raise ValueError("truncated compression pointer")
            if end is None:
                end = offset + 2
            offset = ((length & 0x3F) << 8) | packet[offset + 1]
            hops += 1
            if hops > 64:
                raise ValueError("compression loop")
            continue
        offset += 1
        if length == 0:
            break
        labels.append(packet[offset : offset + length].decode("ascii", "replace"))
        offset += length
    return ".".join(labels), (end if end is not None else offset)


def parse_response(packet, query_id):
    """Returns a dict: rcode, truncated, addresses [(ip, ttl)], cnames [name]."""
    if len(packet) < 12:
        raise ValueError("short packet")
    got_id, flags, questions, answers, _, _ = struct.unpack("!HHHHHH", packet[:12])
    if got_id != query_id:
        raise ValueError("answer to a different query")
    offset = 12
    for _ in range(questions):
        _, offset = read_name(packet, offset)
        offset += 4
    addresses, cnames = [], []
    for _ in range(answers):
        _, offset = read_name(packet, offset)
        if offset + 10 > len(packet):
            raise ValueError("truncated record")
        rtype, rclass, ttl, rdlength = struct.unpack("!HHIH", packet[offset : offset + 10])
        offset += 10
        if rtype == TYPE_A and rclass == CLASS_IN and rdlength == 4:
            addresses.append((socket.inet_ntoa(packet[offset : offset + 4]), ttl))
        elif rtype == TYPE_CNAME:
            cnames.append(read_name(packet, offset)[0])
        offset += rdlength
    return {
        "rcode": RCODES.get(flags & 0xF, str(flags & 0xF)),
        "truncated": bool(flags & 0x0200),
        "addresses": addresses,
        "cnames": cnames,
    }


def _read_exact(sock, count):
    data = b""
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ValueError("connection closed mid-answer")
        data += chunk
    return data


def ask(resolver, name, timeout):
    """One query. Falls back to TCP when the UDP answer is truncated."""
    query_id = secrets.randbelow(65536)
    query = build_query(name, query_id)
    family = socket.AF_INET6 if ":" in resolver else socket.AF_INET
    with socket.socket(family, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        sock.sendto(query, (resolver, 53))
        packet, _ = sock.recvfrom(4096)
    result = parse_response(packet, query_id)
    if result["truncated"]:
        with socket.create_connection((resolver, 53), timeout=timeout) as sock:
            sock.sendall(struct.pack("!H", len(query)) + query)
            size = struct.unpack("!H", _read_exact(sock, 2))[0]
            result = parse_response(_read_exact(sock, size), query_id)
    return result


def describe(result, labels):
    """A stable, readable form of one answer, used to detect a change."""
    if isinstance(result, str):
        return result
    if result["rcode"] != "NOERROR":
        return result["rcode"]
    if not result["addresses"]:
        return "EMPTY"
    return " ".join(sorted(labels.get(ip, ip) for ip, _ in result["addresses"]))


def main():
    parser = argparse.ArgumentParser(description="Watch what a steered name resolves to.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--resolver", action="append", required=True, help="resolver address (repeatable)")
    parser.add_argument("--label", action="append", default=[], metavar="IP=NAME", help="name an answer address (repeatable)")
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between rounds")
    parser.add_argument("--duration", type=float, default=0, help="stop after this many seconds; 0 runs until Ctrl-C")
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args()

    labels = {}
    for item in args.label:
        ip, sep, text = item.partition("=")
        if not sep or not text:
            parser.error(f"--label wants IP=NAME, got {item!r}")
        labels[ip] = text

    last = {}
    changed_at = {}
    counts = {resolver: collections.Counter() for resolver in args.resolver}
    started = time.monotonic()

    print(f"# {args.name} every {args.interval}s; a line is printed when an answer changes")
    try:
        while True:
            round_started = time.monotonic()
            for resolver in args.resolver:
                try:
                    result = ask(resolver, args.name, args.timeout)
                except socket.timeout:
                    result = "TIMEOUT"
                except (OSError, ValueError) as error:
                    result = f"ERROR {error}"
                seen = describe(result, labels)
                # Count each address on its own, so shares add up when an
                # answer holds more than one record.
                if isinstance(result, dict) and result["rcode"] == "NOERROR" and result["addresses"]:
                    for ip, _ in result["addresses"]:
                        counts[resolver][labels.get(ip, ip)] += 1
                else:
                    counts[resolver][seen] += 1
                if seen != last.get(resolver):
                    now = time.monotonic()
                    held = f"  (previous answer held {now - changed_at[resolver]:.0f}s)" if resolver in changed_at else ""
                    ttl = ""
                    if isinstance(result, dict) and result["addresses"]:
                        ttl = f"  ttl={min(t for _, t in result['addresses'])}"
                    print(f"{time.strftime('%H:%M:%S')}  via {resolver:<15}  {seen}{ttl}{held}", flush=True)
                    last[resolver], changed_at[resolver] = seen, now
            if args.duration and time.monotonic() - started >= args.duration:
                break
            time.sleep(max(0.0, args.interval - (time.monotonic() - round_started)))
    except KeyboardInterrupt:
        pass

    print("\n# share of answers")
    for resolver, counter in counts.items():
        total = sum(counter.values())
        for answer, count in counter.most_common():
            print(f"via {resolver:<15}  {answer:<28} {count:>6}  {100 * count / total:5.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())

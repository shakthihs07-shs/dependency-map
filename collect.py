"""Look up who runs mail, name service and website for each organisation in private/organisations.json."""
import concurrent.futures
import functools
import json
import pathlib

import dns

DATA = pathlib.Path(__file__).parent / "private"


@functools.lru_cache(None)
def as_name(number):
    name = dns.ask(f"AS{number}.asn.cymru.com", "TXT")
    return name[0].split("|")[-1].strip() if name else ""


@functools.lru_cache(None)
def network(address):
    """The network that announces an address, from Team Cymru's public DNS service."""
    origin = dns.ask(".".join(reversed(address.split("."))) + ".origin.asn.cymru.com", "TXT")
    if not origin:
        return None
    number = origin[0].split("|")[0].split()[0]
    return [int(number), as_name(number)]


@functools.lru_cache(None)
def networks(host):
    return [network(a) for a in dns.ask(host, "A") or []]


def look_up(domain):
    row = {"domain": domain}
    for key, name, kind in (("mx", domain, "MX"), ("ns", domain, "NS"), ("txt", domain, "TXT"), ("a", "www." + domain, "A"), ("autodiscover", "autodiscover." + domain, "CNAME"), ("alias", "www." + domain, "CNAME")):
        try:
            row[key] = dns.ask(name, kind)
        except dns.NoAnswer:
            row[key] = "no answer"
    row["spf"] = [t for t in row.pop("txt") or [] if t.lower().startswith("v=spf1")] if row["txt"] != "no answer" else "no answer"
    try:
        if not row["a"]:
            row["a"] = dns.ask(domain, "A")
        if row["a"] and row["a"] != "no answer":
            row["reverse"] = dns.ask(".".join(reversed(row["a"][0].split("."))) + ".in-addr.arpa", "PTR")
        row["web_networks"] = [network(a) for a in row["a"] or []] if row["a"] != "no answer" else []
        servers = [host for _, host in row["mx"] or [] if host] if row["mx"] != "no answer" else []
        row["mail_networks"] = {host: networks(host) for host in servers}
    except dns.NoAnswer:
        row["incomplete"] = True
    return row


def main():
    domains = sorted({o[k] for o in json.loads((DATA / "organisations.json").read_text(encoding="utf-8")) for k in ("mail", "web")})
    with concurrent.futures.ThreadPoolExecutor(120) as pool:
        rows = list(pool.map(look_up, domains))
    (DATA / "dns.json").write_text(json.dumps(rows, indent=0), encoding="utf-8")
    bad = sum(r.get("incomplete", False) or "no answer" in (r["mx"], r["ns"], r["spf"], r["a"]) for r in rows)
    print(len(rows), "domains,", bad, "with a missing answer,", sum(r["mx"] is None for r in rows), "do not exist")


if __name__ == "__main__":
    main()

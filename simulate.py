"""Who does each organisation depend on, and what stops working if one provider fails?

Rules, on the careful side:
- Mail is down if every mail server depends on the failed provider (by its name or its network), or the mailboxes are at Microsoft.
- The website is down if all its addresses are in the failed provider's network.
- Mail and website are both down if every name server belongs to the failed provider.
"""
import collections
import json
import pathlib
import re

HERE = pathlib.Path(__file__).parent
COMPANIES = json.loads((HERE / "providers.json").read_text(encoding="utf-8"))
BY_NAME = {d: company for company, how in COMPANIES.items() for d in how.get("domains", [])}
BY_NETWORK = [(re.compile(how["network"], re.I), company) for company, how in COMPANIES.items() if "network" in how]


def owner(host):
    return ".".join(host.split(".")[-2:])


def company_of_host(host, domain):
    """None if the organisation runs it under its own name."""
    if ".awsdns-" in host:  # Amazon spreads its name servers over hundreds of domains
        return "Amazon"
    name = owner(host)
    return BY_NAME.get(name) or (None if name == domain else name)


def company_of_network(network):
    if not network:
        return None
    return next((company for pattern, company in BY_NETWORK if pattern.search(network[1])), re.sub(r" - |-AS\b", " ", network[1]).split(",")[0].strip() or None)


def records(row, key):
    return row[key] if isinstance(row.get(key), list) else []


def shared(groups):
    """Companies found in every group: only their failure stops all of them at once."""
    groups = list(groups)
    return set.intersection(*groups) - {None} if groups else set()


def names(row):
    return shared({company_of_host(n, row["domain"])} for n in records(row, "ns"))


def networks(found):
    return shared({company_of_network(n)} for n in found)


def mail(row):
    servers = [host for _, host in records(row, "mx") if host]
    needs = shared({company_of_host(h, row["domain"])} | networks(row["mail_networks"].get(h, [])) for h in servers)
    if any(owner(h) in ("outlook.com", "office365.com") for h in records(row, "autodiscover")):
        needs = needs | {"Microsoft"}
    return needs | names(row)


def website(row):
    # Large content networks answer from a server near the person asking, so a known alias counts more than the address.
    hints = records(row, "alias") + [h for h in records(row, "reverse") if owner(h) in ("akamaitechnologies.com", "cloudfront.net")]
    alias = next((BY_NAME[owner(h)] for h in hints if owner(h) in BY_NAME), None)
    return ({alias} - {None} or networks(row.get("web_networks", []))) | names(row)


def needs(organisation, rows, second_dns=False):
    """second_dns: as if every organisation also had name servers at another company."""
    m, w = rows[organisation["mail"]], rows[organisation["web"]]
    if second_dns:
        m, w = {**m, "ns": []}, {**w, "ns": []}
    return {"mail": mail(m) if records(m, "mx") else None, "web": website(w) if records(w, "a") else None}


def switch_off(company, organisations):
    """organisations: a list of needs(); returns how many lose mail and website"""
    return {service: sum(bool(o[service]) and company in o[service] for o in organisations) for service in ("mail", "web")}


def main():
    rows = {r["domain"]: r for r in json.loads((HERE / "private/dns.json").read_text(encoding="utf-8"))}
    sectors = collections.defaultdict(list)
    for o in json.loads((HERE / "private/organisations.json").read_text(encoding="utf-8")):
        sectors[o["sector"]].append({**o, **{"needs": needs(o, rows)}})
    for sector, group in sectors.items():
        found = [o["needs"] for o in group]
        print(f"\n{sector}: {len(group)}; mail known {sum(n['mail'] is not None for n in found)}, website known {sum(n['web'] is not None for n in found)}")
        for service in ("mail", "web"):
            count = collections.Counter(c for n in found for c in n[service] or ())
            print("  ", service, count.most_common(10))


if __name__ == "__main__":
    main()

"""Write docs/data.json for the page: totals per postcode region, without names of organisations."""
import collections
import json
import statistics
import zipfile

import simulate

SMALLEST = 15  # a provider is named only if at least this many different domains depend on it


def regions():
    places = collections.defaultdict(list)
    with zipfile.ZipFile("private/postcodes.zip") as archive:
        for line in archive.read("DE.txt").decode("utf-8").splitlines():
            f = line.split("\t")
            places[f[1][:2]].append((float(f[9]), float(f[10])))
    return {k: [round(statistics.mean(x), 2) for x in zip(*v)] for k, v in places.items()}


def organisations():
    """Power and gas operators are often one company, so energy counts each mail domain once."""
    seen = set()
    for o in json.load(open("private/organisations.json", encoding="utf-8")):
        if o["sector"].endswith("grid"):
            if o["mail"] in seen:
                continue
            seen.add(o["mail"])
            o["sector"] = "energy"
        yield o


def hide(counts):
    return [-1 if 0 < n < 3 else n for n in counts]


def main():
    rows = {r["domain"]: r for r in json.load(open("private/dns.json", encoding="utf-8"))}
    places = regions()
    totals, beds, region_totals = collections.Counter(), 0, collections.Counter()
    found = collections.defaultdict(lambda: {"domains": set(), "sectors": collections.defaultdict(lambda: [0, 0, 0]), "beds": [0, 0, 0], "dns": [0, 0, 0], "regions": collections.defaultdict(lambda: [0, 0, 0])})
    for o in organisations():
        region = (o["postcode"] or "")[:2]
        region = region if region in places else None
        totals[o["sector"]] += 1
        beds += o.get("beds", 0)
        if region:
            region_totals[region] += 1
        need = {k: v or set() for k, v in simulate.needs(o, rows).items()}
        kept = {k: v or set() for k, v in simulate.needs(o, rows, second_dns=True).items()}
        for company in need["mail"] | need["web"]:
            hit = [company in need["mail"], company in need["web"], True]
            still = [company in kept["mail"], company in kept["web"], company in kept["mail"] | kept["web"]]
            p = found[company]
            p["domains"].add(o["mail"])
            for i in range(3):
                p["sectors"][o["sector"]][i] += hit[i]
                p["dns"][i] += hit[i] and not still[i]
                p["beds"][i] += hit[i] * o.get("beds", 0)
                if region:
                    p["regions"][region][i] += hit[i]
    named = {c: {"sectors": p["sectors"], "beds": p["beds"], "dns": p["dns"], "regions": {r: hide(n) for r, n in sorted(p["regions"].items())}}
             for c, p in sorted(found.items()) if len(p["domains"]) >= SMALLEST}
    shapes = []
    for f in json.load(open("private/states.json", encoding="utf-8"))["features"]:
        g = f["geometry"]
        shapes += [[[round(x, 2), round(y, 2)] for x, y in polygon[0]] for polygon in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]
    data = {"date": "2026-12-29", "totals": totals, "beds": beds, "regions": {r: [*places[r], n] for r, n in sorted(region_totals.items())},
            "providers": named, "shapes": shapes}
    with open("docs/data.json", "w", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, ensure_ascii=False, separators=(",", ":"))
    print(dict(totals), beds, "beds;", len(named), "providers named")
    for service in (0, 1, 2):
        rank = sorted(named, key=lambda c: -sum(v[service] for v in named[c]["sectors"].values()))[:8]
        print(("mail", "web", "either")[service], [(c, sum(v[service] for v in named[c]["sectors"].values()), named[c]["beds"][service]) for c in rank])


if __name__ == "__main__":
    main()

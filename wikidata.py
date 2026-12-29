"""Fetch German banks, insurers and universities with a website from Wikidata into private/wikidata.json."""
import json
import pathlib
import urllib.parse
import urllib.request

KINDS = {"bank": "Q22687", "insurance": "Q2143354", "university": "Q3918"}
QUERY = """SELECT ?i ?iLabel ?w WHERE { ?i wdt:P31/wdt:P279* wd:%s; wdt:P17 wd:Q183; wdt:P856 ?w.
FILTER NOT EXISTS {?i wdt:P576 []} SERVICE wikibase:label {bd:serviceParam wikibase:language "de,en".} }"""


def fetch(kind):
    url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(QUERY % KINDS[kind])
    request = urllib.request.Request(url, headers={"User-Agent": "dependency-map/0.1 (research script)"})
    with urllib.request.urlopen(request, timeout=70) as answer:
        rows = json.load(answer)["results"]["bindings"]
    return [(r["i"]["value"].rsplit("/", 1)[1], r["iLabel"]["value"], r["w"]["value"]) for r in rows]


if __name__ == "__main__":
    found = {kind: fetch(kind) for kind in KINDS}
    pathlib.Path(__file__).with_name("private").joinpath("wikidata.json").write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
    print({kind: len(rows) for kind, rows in found.items()})

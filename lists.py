"""Build private/organisations.json from public lists. Needs openpyxl for the hospital directory.

private/hospitals.xlsx   Destatis, Krankenhausverzeichnis (sheet KHV_2025)
private/wikidata.json    banks, insurers and universities with a website in Germany
energy register          read directly, see register.py
"""
import json
import pathlib
import sys
import urllib.parse

import openpyxl

import register

HERE = pathlib.Path(__file__).parent
SHARED = {"t-online.de", "gmx.de", "gmx.net", "web.de", "gmail.com", "googlemail.com", "freenet.de", "aol.com", "outlook.com", "outlook.de",
          "hotmail.com", "hotmail.de", "yahoo.de", "yahoo.com", "icloud.com", "arcor.de", "online.de", "posteo.de", "mailbox.org",
          "facebook.com", "wikipedia.org", "archive.org", "google.com", "live.de"}


def suffixes(path):
    lines = (l.strip() for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines())
    return {l.encode("idna").decode() for l in lines if l and not l.startswith(("//", "*", "!"))}


def owner(host, rules):
    """www.klinik.example.de -> example.de; None if it cannot be an organisation's own domain"""
    try:
        labels = host.strip().strip(".").lower().encode("idna").decode().split(".")
    except UnicodeError:
        return None
    for i in range(1, len(labels)):
        if ".".join(labels[i:]) in rules:
            name = ".".join(labels[i - 1:])
            return None if name in SHARED else name
    return None


def web(address, rules):
    address = (address or "").strip()
    return owner(urllib.parse.urlsplit(address if "//" in address else "//" + address).hostname or "", rules) if address else None


def mail(address, rules):
    return owner(address.rsplit("@", 1)[1], rules) if address and "@" in address else None


def hospitals(rules):
    rows = openpyxl.load_workbook(HERE / "private/hospitals.xlsx", read_only=True)["KHV_2025"].iter_rows(values_only=True)
    head = next(r for r in rows if r[0] == "KH_ID_Pseudo")
    for row in rows:
        r = dict(zip(head, row))
        if r["KH_Name"]:
            beds = int(r["Betten"]) if str(r["Betten"]).isdigit() else 0
            yield {"sector": "hospital", "name": r["KH_Name"].strip(), "place": r["Ort"], "postcode": str(r["PLZ"]).zfill(5), "beds": beds,
                   "mail": mail(r["E_Mail"], rules), "web": web(r["Internet"], rules)}


def energy(rules):
    copy = HERE / "private/operators.xml"
    if not copy.exists():
        copy.write_text(register.read(register.newest(), "Marktakteure_1.xml"), encoding="utf-8")
    text = copy.read_text(encoding="utf-8")
    for r in register.records(text, "Marktakteur"):
        if r["Marktfunktion"] in ("1", "8") and r.get("Firmenname") and r.get("Taetigkeitsende") is None:
            yield {"sector": "power grid" if r["Marktfunktion"] == "1" else "gas grid", "name": r["Firmenname"], "place": r.get("Ort"),
                   "postcode": r.get("Postleitzahl"), "mail": mail(r.get("Email"), rules), "web": web(r.get("Webseite"), rules)}


def wikidata(rules):
    seen = set()
    for sector, rows in json.loads((HERE / "private/wikidata.json").read_text(encoding="utf-8")).items():
        if sector in ("bank", "insurance", "university"):
            for key, name, site in rows:
                domain = web(site, rules)
                if domain and (sector, domain) not in seen:
                    seen.add((sector, domain))
                    yield {"sector": sector, "name": name, "place": None, "postcode": None, "mail": domain, "web": domain}


def main():
    rules = suffixes(sys.argv[1])
    found = [*hospitals(rules), *energy(rules), *wikidata(rules)]
    for o in found:  # without an own mail address the website's domain is the best guess
        o["guessed"] = o["mail"] is None
        o["mail"] = o["mail"] or o["web"]
        o["web"] = o["web"] or o["mail"]
    kept = [o for o in found if o["mail"]]
    (HERE / "private/organisations.json").write_text(json.dumps(kept, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
    for sector in dict.fromkeys(o["sector"] for o in found):
        every, use = [o for o in found if o["sector"] == sector], [o for o in kept if o["sector"] == sector]
        print(f"{sector}: {len(every)} in the list, {len(use)} with a domain, {len({o['mail'] for o in use})} different mail domains, "
              f"{sum(o['guessed'] for o in use)} guessed, {sum(o.get('beds', 0) for o in use)} of {sum(o.get('beds', 0) for o in every)} beds")


if __name__ == "__main__":
    main()

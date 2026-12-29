# Germany's digital dependency map

Switch off one IT provider and see who loses email or their website.

I checked 4,936 German hospital sites, energy grid operators, banks, insurers and universities on 29 December 2026, using only public internet records. **[Open the live page](https://shakthihs07-shs.github.io/dependency-map/)**

[![The page with Microsoft switched off](docs/page.png)](https://shakthihs07-shs.github.io/dependency-map/)

## What I found

| If this provider fails | This stops | For |
|---|---|---|
| Hetzner | Website | 823 of 2,688 hospital sites (31%), with 140,247 beds |
| Microsoft | Email | 384 of 918 energy grid operators (42%) |
| Deutsche Telekom | Email | 397 of 2,688 hospital sites (15%), with 73,625 beds |
| Finanz Informatik or Atruvia | Email | 537 of 692 banks (78%) |
| DFN, the German research network | Email | 174 of 496 universities (35%) |

The 823 hospital sites use only 327 different web domains, because large hospital groups run many sites. One group accounts for 80 of them.

Finanz Informatik and Atruvia are the shared IT companies of the savings banks and cooperative banks. That is a deliberate choice, not a mistake.

## How it decides

- **Email stops** if every mail server depends on the provider, by its name or its network, or if the mailboxes are at Microsoft.
- **The website stops** if all its addresses are in the provider's network.
- **Both stop** if all name servers belong to the provider.

One server somewhere else is enough to count as safe. The rules are in [`simulate.py`](simulate.py), the provider names in [`providers.json`](providers.json).

## What broke

- **I checked only the first mail server.** 2,022 domains have several under one name, so outages were overstated. Now every server is checked. Hospitals that lose email with Deutsche Telekom fell from 421 to 397.
- **An Indian telecom company seemed to host German hospitals.** Content networks answer from a server near the person asking. The reverse name shows the real operator, Akamai.
- **Amazon was undercounted.** Its name servers use hundreds of domains. They now count as one company.

Each of these has a test. I also asked a second DNS service about 120 random domains, and the mail and name servers matched for all of them.

## Limits

- This covers email and websites. It says nothing about medical care, power supply or payments.
- Public records do not show backup plans, and a real outage rarely stops a whole provider.
- A provider can also be only the internet line in front of an organisation's own server.
- Dependencies hidden from public records are missed. For example, a mail filter can hide where the mailboxes are.
- Banks, insurers and universities come from Wikidata, so those lists are incomplete. Many cooperative banks are missing.
- For 133 entries the official list had no usable email address, so I used the website's domain.
- It is one day's picture.

I publish totals only. No organisation is named, regional counts of one or two are hidden, and a provider appears only if at least 15 email domains depend on it.

## Run it

The code uses only Python's standard library, except `openpyxl` for the hospital list.

1. Save the [hospital directory](https://www.statistikportal.de/de/veroeffentlichungen/krankenhausverzeichnis) as `private/hospitals.xlsx`.
2. Save the [GeoNames postcodes for Germany](https://download.geonames.org/export/zip/DE.zip) as `private/postcodes.zip`, and the [state borders](https://github.com/isellsoap/deutschlandGeoJSON/blob/main/2_bundeslaender/4_niedrig.geo.json) as `private/states.json`.
3. Save the [Public Suffix List](https://publicsuffix.org/list/public_suffix_list.dat).
4. Run:

```
python wikidata.py
python lists.py public_suffix_list.dat
python collect.py
python publish.py
python -m http.server -d docs
```

Tests: `python -m unittest`

## Sources

Hospitals: Krankenhausverzeichnis, Statistische Ämter des Bundes und der Länder. Grid operators: Marktstammdatenregister, Bundesnetzagentur. Postcodes: GeoNames, CC BY 4.0. Other lists: Wikidata. State borders: deutschlandGeoJSON. Network owners: Team Cymru.

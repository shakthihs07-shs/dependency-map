# Germany's digital dependency map

Switch off one IT provider and see who loses email or their website.

The map covers 4,936 German hospital sites, energy grid operators, banks, insurers and universities, checked on 29 December 2026 using only public internet records. **[Open the live page](https://shakthihs07-shs.github.io/dependency-map/)**

[![The page with Microsoft switched off](docs/page.png)](https://shakthihs07-shs.github.io/dependency-map/)

## Findings

| If this provider fails | This stops | For |
|---|---|---|
| Hetzner | Website | 823 of 2,688 hospital sites (31%), with 140,247 beds |
| Microsoft | Email | 384 of 918 energy grid operators (42%) |
| Deutsche Telekom | Email | 397 of 2,688 hospital sites (15%), with 73,625 beds |
| Finanz Informatik or Atruvia | Email | 537 of 692 banks (78%) |
| DFN, the German research network | Email | 174 of 496 universities (35%) |

The 823 hospital sites use only 327 different web domains, because large hospital groups run many sites. One group accounts for 80 of them.

Finanz Informatik and Atruvia are the shared IT companies of the savings banks and cooperative banks. That is a deliberate choice, not a mistake.

## What to do about it

3,245 of the 4,936 organisations (66%) have all name servers for their email domain at one company. If it fails, both email and website can disappear, even when their own servers still run.

| | Before | On the day |
|---|---|---|
| **Name servers** | Add name servers at a second company and keep both in step. Make sure the registrar login works without the first provider. | The second company keeps answering. |
| **Email** | Set up emergency mailboxes with another provider. Keep key phone numbers on paper. | Point the mail record to them. Most senders keep trying for days. |
| **Website** | Keep a simple copy with emergency contacts at another host. Set a short lifetime on the address record. | Point the address to the copy. |

The simulation also measures the first measure. Share of affected organisations that would lose nothing with a second name server company:

| If this provider fails | Would lose nothing |
|---|---|
| InterNetX | 199 of 212 (94%) |
| Host Europe / GoDaddy | 253 of 473 (53%) |
| IONOS | 202 of 492 (41%) |
| Hetzner | 108 of 1,149 (9%) |
| Microsoft | 9 of 1,018 (1%) |

So a second name server company is the easy first step, but it does not replace a second place for email and the website. These are general measures. They have not been tested at any of these organisations.

Further reading: [BSI Standard 200-4](https://www.bsi.bund.de/DE/Themen/Unternehmen-und-Organisationen/Standards-und-Zertifizierung/IT-Grundschutz/BSI-Standards/BSI-Standard-200-4-Business-Continuity-Management/bsi-standard-200-4_Business_Continuity_Management_node.html) on emergency planning, [NIS2, Article 21](https://eur-lex.europa.eu/eli/dir/2022/2555/2022-12-27/eng) on continuity and supplier risk, [RFC 2182](https://www.rfc-editor.org/rfc/rfc2182) on separate name servers, and [RFC 5321, section 4.5.4.1](https://www.rfc-editor.org/rfc/rfc5321#section-4.5.4.1) on how long senders retry.

## Example: supplier risk assessment

What would a hospital do with this? The [example assessment](https://shakthihs07-shs.github.io/dependency-map/risk-assessment.html) ([PDF, two pages](docs/risk-assessment.pdf)) covers a fictional 420-bed hospital: four suppliers, six rated risks, eight measures with owners and deadlines, and the risk that remains. It maps to ISO/IEC 27001:2022, the German NIS2 law (BSIG) and the rules for hospitals (SGB V). The hospital and all ratings are invented.

## How it decides

- **Email stops** if every mail server depends on the provider, by its name or its network, or if the mailboxes are at Microsoft.
- **The website stops** if all its addresses are in the provider's network.
- **Both stop** if all name servers belong to the provider.

One server somewhere else is enough to count as safe. The rules are in [`simulate.py`](simulate.py), the provider names in [`providers.json`](providers.json).

## What broke

- **At first, only the first mail server was checked.** 2,022 domains have several under one name, so outages were overstated. Now every server is checked. Hospitals that lose email with Deutsche Telekom fell from 421 to 397.
- **An Indian telecom company seemed to host German hospitals.** Content networks answer from a server near the person asking. The reverse name shows the real operator, Akamai.
- **Amazon was undercounted.** Its name servers use hundreds of domains. They now count as one company.

Each of these has a test. A second DNS service was also asked about 120 random domains, and the mail and name servers matched for all of them.

## Limits

- This covers email and websites. It says nothing about medical care, power supply or payments.
- Public records do not show backup plans, and a real outage rarely stops a whole provider.
- A provider can also be only the internet line in front of an organisation's own server.
- Dependencies hidden from public records are missed. For example, a mail filter can hide where the mailboxes are.
- Banks, insurers and universities come from Wikidata, so those lists are incomplete. Many cooperative banks are missing.
- For 133 entries the official list had no usable email address, so the website's domain was used.
- It is one day's picture.

Only totals are published. No organisation is named, regional counts of one or two are hidden, and a provider appears only if at least 15 email domains depend on it.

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

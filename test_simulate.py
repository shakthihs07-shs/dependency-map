import unittest

import simulate as s


def row(**more):
    return {"domain": "klinik.de", "mx": [], "ns": [], "a": ["192.0.2.1"], "autodiscover": [], "alias": [], "reverse": [], "mail_networks": {}, "web_networks": [], **more}


HETZNER, STRATO = [24940, "HETZNER-AS, DE"], [6724, "STRATO - Strato AG, DE"]


class Simulation(unittest.TestCase):
    def test_mail_survives_if_one_server_is_elsewhere(self):
        servers = [(10, "mx1.klinik.de"), (20, "mx2.klinik.de")]
        self.assertEqual(s.mail(row(mx=servers, mail_networks={"mx1.klinik.de": [HETZNER], "mx2.klinik.de": [STRATO]})), set())
        self.assertEqual(s.mail(row(mx=servers, mail_networks={"mx1.klinik.de": [HETZNER], "mx2.klinik.de": [HETZNER]})), {"Hetzner"})

    def test_name_and_network_count_together_for_each_server(self):
        servers = [(10, "a.rzone.de"), (20, "mx.klinik.de")]
        self.assertEqual(s.mail(row(mx=servers, mail_networks={"a.rzone.de": [HETZNER], "mx.klinik.de": [STRATO]})), {"Strato"})

    def test_unknown_network_is_no_dependency(self):
        self.assertEqual(s.mail(row(mx=[(10, "mx.klinik.de")], mail_networks={"mx.klinik.de": []})), set())
        self.assertEqual(s.website(row(web_networks=[None])), set())

    def test_mailboxes_behind_a_filter(self):
        found = s.mail(row(mx=[(10, "x.antispameurope.com")], autodiscover=["autodiscover.outlook.com"]))
        self.assertEqual(found, {"Hornetsecurity", "Microsoft"})

    def test_name_servers_take_everything_down_only_if_all_are_there(self):
        self.assertEqual(s.website(row(ns=["a.ns14.net", "b.ns14.net"], web_networks=[HETZNER])), {"InterNetX", "Hetzner"})
        self.assertEqual(s.website(row(ns=["a.ns14.net", "ns.klinik.de"], web_networks=[HETZNER, STRATO])), set())

    def test_amazon_name_servers_are_one_company(self):
        self.assertEqual(s.website(row(ns=["ns-1.awsdns-01.co.uk", "ns-2.awsdns-02.com"])), {"Amazon"})

    def test_content_network_beats_the_address_next_to_me(self):
        self.assertEqual(s.website(row(web_networks=[[9498, "BHARTI Airtel, IN"]], reverse=["a23.deploy.static.akamaitechnologies.com"])), {"Akamai"})

    def test_second_name_server_provider_helps_only_against_that_failure(self):
        rows = {"klinik.de": row(mx=[(10, "mx.klinik.de")], mail_networks={"mx.klinik.de": [STRATO]}, ns=["a.ns14.net", "b.ns14.net"], web_networks=[HETZNER])}
        klinik = {"mail": "klinik.de", "web": "klinik.de"}
        self.assertEqual(s.needs(klinik, rows), {"mail": {"Strato", "InterNetX"}, "web": {"Hetzner", "InterNetX"}})
        self.assertEqual(s.needs(klinik, rows, second_dns=True), {"mail": {"Strato"}, "web": {"Hetzner"}})

    def test_switch_off_counts_each_service(self):
        group = [{"mail": {"Microsoft"}, "web": set()}, {"mail": None, "web": {"Microsoft"}}, {"mail": set(), "web": set()}]
        self.assertEqual(s.switch_off("Microsoft", group), {"mail": 1, "web": 1})


if __name__ == "__main__":
    unittest.main()

"""Read-only catalogue loaded from the Sahulat Data Pack (providers, services, availability, areas)."""
from __future__ import annotations

from functools import lru_cache

import pandas as pd

from . import config


class Catalog:
    def __init__(self):
        d = config.DATA_DIR
        self.services = pd.read_csv(d / "services.csv").set_index("service_id").to_dict("index")
        self.providers = pd.read_csv(d / "providers.csv")
        self.avail = pd.read_csv(d / "provider_availability.csv")
        self.customers = pd.read_csv(d / "customers_min.csv").set_index("customer_id")
        hist = pd.read_csv(d / "bookings.csv")
        self.hist = hist.set_index("booking_id").to_dict("index")
        self.areas = sorted(set(a for s in self.providers.areas_served for a in s.split(";")))
        self.policy_text = (d / "sahulat_policies_faq.md").read_text(encoding="utf-8")

    def customer(self, customer_id: str) -> dict | None:
        return self.customers.loc[customer_id].to_dict() if customer_id in self.customers.index else None

    def service_name(self, sid: str) -> str:
        return self.services[sid]["service_name"]

    def category(self, sid: str) -> str:
        return self.services[sid]["category"]


@lru_cache(maxsize=1)
def catalog() -> Catalog:
    return Catalog()

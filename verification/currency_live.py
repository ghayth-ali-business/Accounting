"""Verify the stored USD-to-EUR rate against a live provider response."""
import json
import os
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from unittest.mock import patch

from odoo import Command, fields
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
company = env.company
usd, eur = env.ref("base.USD"), env.ref("base.EUR")
assert company.currency_id == usd
eur.active = True
company.write({
    "rate_provider": "frankfurter", "rate_fallback_provider": False, "rate_date_policy": "source",
    "rate_max_change": 0.0, "rate_currency_ids": [Command.set(eur.ids)],
})
rate_model = env["res.currency.rate"]
domain = [("company_id", "=", company.id), ("currency_id", "=", eur.id)]
provider_type = type(company._get_rate_provider("frankfurter"))
get_json = provider_type._get_json
payloads = []


def fetch(provider, url, **params):
    assert url == "https://api.frankfurter.dev/v1/latest" and params == {"base": "EUR"}
    payload = get_json(provider, url, **params)
    payloads.append(payload)
    return payload


# The account and invoice data never leave the laptop. The only live request is the public rate.
os.environ["NO_PROXY"] = os.environ.get("NO_PROXY", "") + ",api.frankfurter.dev"
with patch.object(provider_type, "_get_json", fetch):
    assert company._update_currency_rates(), company.rate_last_message
payload, = payloads
source_date = date.fromisoformat(payload["date"])
assert payload["base"] == "EUR" and source_date <= fields.Date.today()
expected = Decimal(1) / Decimal(str(payload["rates"]["USD"]))
row, = rate_model.search(domain + [("name", "=", source_date)])
assert row.rate_source == "Frankfurter"
assert abs(Decimal(str(row.company_rate)) - expected) < Decimal("0.000000001")
rounded = (expected * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
conversion_date = source_date + timedelta(days=1)
assert usd._convert(100, eur, company, conversion_date) == float(rounded)

with patch.object(provider_type, "_get_json", return_value=payload):
    count = rate_model.search_count(domain)
    assert company._update_currency_rates()
    assert rate_model.search_count(domain) == count
    assert row == rate_model.search(domain + [("name", "=", source_date)])

stale_date = source_date - timedelta(days=7)
stale = dict(payload, date=stale_date.isoformat(), rates={"USD": 2})
with patch.object(provider_type, "_get_json", return_value=stale):
    assert company._update_currency_rates()
    stale_row, = rate_model.search(domain + [("name", "=", stale_date)])
    assert stale_row.company_rate == 0.5
    assert usd._convert(100, eur, company, conversion_date) == float(rounded)
    same_day_amount = usd._convert(100, eur, company, source_date)
    has_ghx_policy = env['ir.module.module'].search_count([
        ('name', '=', 'ghx_currency_rate_update'), ('state', '=', 'installed'),
    ])
    assert same_day_amount == (float(rounded) if has_ghx_policy else 50.0)

snapshot = rate_model.search(domain).read(["name", "rate", "rate_source"])
with patch.object(provider_type, "_get_json", return_value={"message": "Simulated provider outage"}):
    assert not company._update_currency_rates()
    assert company.rate_failure_count == 1
    assert "Simulated provider outage" in company.rate_last_message
    assert rate_model.search(domain).read(["name", "rate", "rate_source"]) == snapshot

evidence = {
    "provider": "Frankfurter", "raw_response": payload, "pair": "USD/EUR",
    "effective_date": str(source_date), "stored_rate": row.company_rate,
    "policy": "inclusive GHX" if has_ghx_policy else "reference",
    "conversion_date": str(conversion_date), "eur_per_100_usd": str(rounded),
    "source_day_conversion_after_backfill": same_day_amount, "duplicate_same_row": True,
    "stale_does_not_replace_latest": True, "failed_response_does_not_write": True,
}
Path(config["data_dir"], "currency-live.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
print("Live exchange rate verified against the stored Odoo rate.")

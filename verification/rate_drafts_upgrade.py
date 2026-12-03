"""Verify automatic and manual draft exchange rates across the reviewed upgrade."""
import json
import os
from pathlib import Path

from odoo import Command
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_ghx_"), env.cr.dbname
company = env.company
currency = env.ref("base.EUR")
assert company.currency_id != currency
currency.active = True
date = "2026-12-02"
evidence = Path(config["data_dir"], "rate-drafts-before.json")
move_model = env["account.move"]
if os.environ["GHX_RATE_DRAFTS"] == "seed":
    assert "ghx_manual_invoice_rate" not in move_model._fields
    rate_model = env["res.currency.rate"]
    for day, rate in [("2026-11-25", 2.0), (date, 1.0856)]:
        rows = rate_model.search([("company_id", "=", company.id), ("currency_id", "=", currency.id), ("name", "=", day)])
        if rows:
            rows.write({"rate": rate})
        else:
            rate_model.create({"company_id": company.id, "currency_id": currency.id, "name": day, "rate": rate})
    partner = env["res.partner"].create({"name": "Parity FX draft customer"})
    values = {
        "move_type": "out_invoice", "partner_id": partner.id, "invoice_date": date, "currency_id": currency.id,
        "invoice_line_ids": [Command.create({"name": "Parity FX consulting", "price_unit": 100, "tax_ids": []})],
    }
    automatic, manual = move_model.create([
        dict(values, ref="GHX-RELEASE-FX-AUTO"),
        dict(values, ref="GHX-RELEASE-FX-MANUAL", invoice_currency_rate=2.5),
    ])
    assert (automatic.invoice_currency_rate, manual.invoice_currency_rate) == (2.0, 2.5)
    evidence.write_text(json.dumps({"automatic": automatic.id, "manual": manual.id}), encoding="utf-8")
else:
    ids = json.loads(evidence.read_text(encoding="utf-8"))
    automatic, manual = move_model.browse([ids["automatic"], ids["manual"]])
    assert not automatic.ghx_manual_invoice_rate and manual.ghx_manual_invoice_rate
    assert (automatic.invoice_currency_rate, manual.invoice_currency_rate) == (2.0, 2.5)
    (automatic | manual).action_post()
    assert (automatic.amount_total_signed, manual.amount_total_signed) == (92.11, 40.0)
    assert all(not sum(move.line_ids.mapped("balance")) for move in automatic | manual)
    print("Migrated automatic and manual drafts posted 92.11 and 40.00.")
env.cr.commit()

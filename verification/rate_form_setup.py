"""Prepare a synthetic foreign-currency invoice form in the populated update database."""
import json
from pathlib import Path

from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_ghx_"), env.cr.dbname
company = env.company
currency = env.ref("base.EUR")
assert company.currency_id != currency and currency.active
date = "2026-12-01"
rates = env["res.currency.rate"]
rates.search([
    ("company_id", "=", company.id), ("currency_id", "=", currency.id), ("name", "=", date),
    ("rate_source", "=", "GHX invoice form fixture"),
]).unlink()
assert company.currency_id._get_conversion_rate(company.currency_id, currency, company, date) == 2.0
customer = env["res.partner"].search([("name", "ilike", "Parity Customer")], limit=1)
account = env["account.account"].search([
    ("account_type", "=", "income"), ("company_ids", "in", company.ids),
], limit=1)
assert customer and account
action = env["ir.actions.act_window"].create({
    "name": "Parity FX browser invoice", "res_model": "account.move", "view_mode": "form",
    "view_id": env.ref("account.view_move_form").id,
    "context": repr({
        "default_move_type": "out_invoice", "default_partner_id": customer.id,
        "default_currency_id": currency.id, "default_invoice_date": date,
        "default_invoice_line_ids": [(0, 0, {
            "name": "Parity browser FX fixture", "price_unit": 100, "account_id": account.id,
            "tax_ids": [(6, 0, [])],
        })],
    }),
})
env.cr.commit()
Path(config["data_dir"], "fx-web.json").write_text(json.dumps({
    "port": config["http_port"], "action": action.id, "currency": currency.id, "company": company.id, "date": date,
}), encoding="utf-8")

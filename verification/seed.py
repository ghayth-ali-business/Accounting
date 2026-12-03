"""Seed the isolated parity database through the Odoo shell."""
import json
import os
from pathlib import Path

from odoo import Command, fields
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
password = os.environ["GHX_PARITY_PASSWORD"]
company = env.company
partner_model = env["res.partner"]
assert not partner_model.search_count([("name", "=", "Parity Customer - شركة الأفق")])
company.write({
    "name": "Parity Test Company",
    "email": "accounting@example.invalid",
    "country_id": env.ref("base.us").id,
    "currency_id": env.ref("base.USD").id,
})
chart = env["account.chart.template"]
if not company.chart_template:
    chart.try_loading("generic_coa", company)

journal_model = env["account.journal"]
bank = journal_model.search([("type", "=", "bank"), ("company_id", "=", company.id)], limit=1)
assert bank, "The fixture requires a bank journal"
inbound, outbound = env["account.account"].create([
    {"name": "Parity Outstanding Receipts", "code": "990001",
     "account_type": "asset_current", "reconcile": True},
    {"name": "Parity Outstanding Payments", "code": "990002",
     "account_type": "asset_current", "reconcile": True},
])
bank.inbound_payment_method_line_ids.filtered(
    lambda line: line.code == "manual"
).payment_account_id = inbound
bank.outbound_payment_method_line_ids.filtered(
    lambda line: line.code == "manual"
).payment_account_id = outbound
bank.sequence = 0
company.om_reconcile_auto = False

restricted, accountant = env["res.users"].with_context(no_reset_password=True).create([
    {"name": "Parity Restricted", "login": "parity-restricted", "password": password,
     "email": "restricted@example.invalid",
     "group_ids": [Command.set([env.ref("base.group_user").id])]},
    {"name": "Parity Accountant", "login": "parity-accountant", "password": password,
     "email": "accountant@example.invalid",
     "group_ids": [Command.set([env.ref("base.group_user").id, env.ref("account.group_account_manager").id])]},
])
env.ref("base.user_admin").write({"password": password})
env["res.lang"]._activate_lang("ar_001")

customer, vendor = partner_model.create([
    {"name": "Parity Customer - شركة الأفق", "email": "customer@example.invalid"},
    {"name": "Parity Vendor", "email": "vendor@example.invalid"},
])
today = fields.Date.today()
invoice, bill = env["account.move"].create([
    {"move_type": "out_invoice", "partner_id": customer.id, "invoice_date": today,
     "ref": "PARITY-INVOICE", "invoice_line_ids": [
         Command.create({"name": "Parity consulting", "quantity": 1, "price_unit": 1000, "tax_ids": []}),
     ]},
    {"move_type": "in_invoice", "partner_id": vendor.id, "invoice_date": today,
     "ref": "PARITY-BILL", "invoice_line_ids": [
         Command.create({"name": "Parity office expenses", "quantity": 1, "price_unit": 240, "tax_ids": []}),
     ]},
])
receipt, disbursement = env["account.bank.statement.line"].create([
    {"journal_id": bank.id, "date": today, "amount": 400, "payment_ref": "Parity customer receipt",
     "partner_id": customer.id},
    {"journal_id": bank.id, "date": today, "amount": -240, "payment_ref": "Parity vendor disbursement",
     "partner_id": vendor.id},
])

parameters = env["ir.config_parameter"]
url = f"http://127.0.0.1:{config['http_port']}"
parameters.set_str("web.base.url", url)
parameters.set_bool("web.base.url.freeze", True)
parameters.set_str("report.url", url)
env.cr.commit()
fixture = {
    "invoice": invoice.id, "bill": bill.id, "bank": bank.id, "receipt": receipt.id,
    "disbursement": disbursement.id, "date": str(today), "port": config["http_port"],
}
Path(config["data_dir"], "fixture.json").write_text(json.dumps(fixture, indent=2), encoding="utf-8")
print(json.dumps(fixture))

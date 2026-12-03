"""Create equivalent, fresh bank-fee cases in an isolated parity database."""
import json
import os
import re
from pathlib import Path

from odoo import Command
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
runtime = Path(config["data_dir"])
fixture = json.loads((runtime / "fixture.json").read_text(encoding="utf-8"))
batch = os.environ["GHX_RACE_BATCH"]
assert re.fullmatch(r"[a-z0-9-]+", batch)
outfile = runtime / f"bank-fee-{batch}.json"
assert not outfile.exists(), outfile
count = int(os.environ.get("GHX_RACE_COUNT", "1"))
assert 1 <= count <= 40

bank = env["account.journal"].browse(fixture["bank"])
assert bank.company_id == env.company and not env.company.om_reconcile_auto
charges = env["account.account"].search([("code", "=", "990003")], limit=1)
if not charges:
    charges = env["account.account"].create({
        "code": "990003", "name": "Parity Race Bank Charges", "account_type": "expense",
    })
partner = env["res.partner"].search([("name", "=", "Parity Race Bank Ltd")], limit=1)
if not partner:
    partner = env["res.partner"].create({"name": "Parity Race Bank Ltd"})
rule = env["account.reconcile.model"].search([("name", "=", "Parity Race Bank Fees")], limit=1)
if not rule:
    rule = env["account.reconcile.model"].create({
        "name": "Parity Race Bank Fees", "rule_type": "reco_model",
        "match_partner_ids": [Command.set(partner.ids)],
        "line_ids": [Command.create({
            "account_id": charges.id, "amount_type": "percentage", "amount_string": "100",
        })],
    })

cases = []
for index in range(count):
    prefix = f"Race {batch} {index + 1:02d}"
    customer = env["res.partner"].create({"name": f"{prefix} Customer"})
    invoice = env["account.move"].create({
        "move_type": "out_invoice", "partner_id": customer.id, "invoice_date": "2026-01-10",
        "ref": prefix, "invoice_line_ids": [
            Command.create({"name": "Parity services", "quantity": 1, "price_unit": 420, "tax_ids": []}),
        ],
    })
    invoice.action_post()
    receipt, fee = env["account.bank.statement.line"].create([
        {"journal_id": bank.id, "date": "2026-01-20", "amount": 420,
         "payment_ref": f"{prefix} receipt {invoice.name}"},
        {"journal_id": bank.id, "date": "2026-01-21", "amount": -7, "payment_ref": f"{prefix} bank fee"},
    ])
    cases.append({
        "prefix": prefix, "invoice": invoice.id, "receipt": receipt.id,
        "fee": fee.id, "fee_move": fee.move_id.id,
    })
env.cr.commit()
outfile.write_text(json.dumps({
    "port": fixture["port"], "partner": partner.id, "partner_name": partner.name,
    "account": charges.id, "rule": rule.name, "cases": cases,
}, indent=2), encoding="utf-8")
print(f"Seeded {len(cases)} bank-fee cases in {env.cr.dbname}.")

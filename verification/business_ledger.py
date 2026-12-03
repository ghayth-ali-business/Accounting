"""Independently calculate a taxed sale and its reversal on both suites."""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
today = fields.Date.today()
company = env.company
partner = env["res.partner"].create({"name": "Parity Tax and Reversal"})
tax = env["account.tax"].create({
    "name": "Parity sales 7.25%", "amount": 7.25, "amount_type": "percent",
    "type_tax_use": "sale", "company_id": company.id,
})
invoice = env["account.move"].create({
    "move_type": "out_invoice", "partner_id": partner.id, "invoice_date": today,
    "ref": "PARITY-TAX",
    "invoice_line_ids": [
        Command.create({"name": "Parity taxable line", "quantity": 3, "price_unit": 19.99,
                        "tax_ids": [Command.set(tax.ids)]}),
    ],
})
invoice.action_post()
net = Decimal("19.99") * 3
expected_tax = (net * Decimal("0.0725")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
gross = net + expected_tax
assert (invoice.amount_untaxed, invoice.amount_tax, invoice.amount_total) == tuple(map(float, (net, expected_tax, gross)))
tax_line, = invoice.line_ids.filtered("tax_repartition_line_id")
assert tax_line.credit == float(expected_tax)
assert sum(invoice.line_ids.mapped("debit")) == sum(invoice.line_ids.mapped("credit")) == float(gross)

receivable, = invoice.line_ids.filtered(lambda line: line.account_id.account_type == "asset_receivable")
assert receivable.debit == float(gross)
credit = invoice._reverse_moves([{"date": today, "invoice_date": today}], cancel=True)
assert credit.move_type == "out_refund" and credit.state == "posted" and credit.reversed_entry_id == invoice
assert (invoice.amount_residual, credit.amount_residual) == (0, 0)
account_balances = {}
for line in (invoice | credit).line_ids:
    code = line.account_id.code
    account_balances[code] = account_balances.get(code, Decimal(0)) + Decimal(str(line.balance))
assert all(amount == 0 for amount in account_balances.values()), account_balances

accountant = env["res.users"].search([("login", "=", "parity-accountant")], limit=1)
restricted = env["res.users"].search([("login", "=", "parity-restricted")], limit=1)
assert accountant and restricted
try:
    credit.with_user(restricted).check_access("read")
except AccessError:
    pass
else:
    raise AssertionError("A restricted user can read a customer credit note")

env["change.lock.date"].with_user(accountant).create({"sale_lock_date": today}).update_lock_date()
assert company.sale_lock_date == today
try:
    with env.cr.savepoint():
        credit.with_user(accountant).button_draft()
except UserError as error:
    lock_result = str(error)
    assert "lock" in lock_result.lower()
else:
    raise AssertionError("A locked credit note was reset")
assert credit.state == "posted"

evidence = {
    "untaxed": str(net), "tax": str(expected_tax), "total": str(gross),
    "invoice_residual": invoice.amount_residual, "credit_residual": credit.amount_residual,
    "all_accounts_net_to_zero": True, "restricted_read_denied": True, "locked_reset_denied": lock_result,
}
Path(config["data_dir"], "promotion-business-ledger.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
print("Tax rounding, posted reversal, zero residuals and locked reversal protection verified.")

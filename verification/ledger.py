"""Verify the durable outcome of the browser workflow in the Odoo shell."""
import json
import os
from pathlib import Path

from openpyxl import load_workbook

from odoo.exceptions import AccessError
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
runtime = Path(config["data_dir"])
fixture = json.loads((runtime / "fixture.json").read_text(encoding="utf-8"))
invoice = env["account.move"].browse(fixture["invoice"])
bill = env["account.move"].browse(fixture["bill"])
statements = env["account.bank.statement.line"].browse([fixture["receipt"], fixture["disbursement"]])

assert (invoice.state, invoice.amount_residual, invoice.payment_state) == ("posted", 600, "partial")
assert (bill.state, bill.amount_residual, bill.payment_state) == ("posted", 0, "paid")
assert all(statements.mapped("is_reconciled"))
payments = (invoice | bill).matched_payment_ids
assert sorted(payments.mapped("amount")) == [240, 400]
imported = env["account.bank.statement.line"].search([("payment_ref", "=", "Parity imported fee")])
if os.environ.get("GHX_PARITY_IMPORT") == "1":
    assert len(imported) == 1 and imported.amount == -7.25 and imported.journal_id.id == fixture["bank"]

report_module = "ghx_account_pdf_reports" if env.cr.dbname.startswith("accounting_parity_ghx_") else "accounting_pdf_reports"
wizard = env["account.aged.trial.balance"].create({"date_from": fixture["date"]})
context = {"active_model": wizard._name, "active_id": wizard.id}
action = wizard.with_context(**context).check_report()
aged_report = env[f"report.{report_module}.report_agedpartnerbalance"].with_context(**context)
aged = aged_report._get_report_values(None, action["data"])
aged_customer = next(line for line in aged["get_partner_lines"] if line["partner_id"] == invoice.partner_id.id)
assert aged_customer["total"] == 600, aged_customer

move_set = invoice | bill | statements.move_id | payments.move_id
entries = {}
for move in move_set:
    assert move.state == "posted"
    assert env.company.currency_id.is_zero(sum(move.line_ids.mapped("balance")))
    entries[move.name] = sorted(
        (line.account_id.code, line.debit, line.credit, line.amount_residual)
        for line in move.line_ids
    )

restricted = env["res.users"].search([("login", "=", "parity-restricted")], limit=1)
try:
    invoice.with_user(restricted).check_access("read")
except AccessError:
    pass
else:
    raise AssertionError("The restricted user can read accounting moves")

if (runtime / "customer.xlsx").exists():
    workbook = load_workbook(runtime / "customer.xlsx", read_only=True, data_only=True)
    with_amount = [
        row for row in workbook.active.values
        if len(row) >= 7 and row[1] == invoice.name
    ]
    assert len(with_amount) == 1, with_amount
    assert with_amount[0][5:7] == (1000, 600), with_amount
    workbook.close()

installed = env["ir.module.module"].search([("state", "=", "installed")])
suite_modules = list(Path(config["addons_path"][-1]).glob("*/__manifest__.py"))
expected = {path.parent.name for path in suite_modules}
assert len(expected) == 20 and expected <= set(installed.mapped("name")), expected
inventory = {}
for model in ("ir.ui.menu", "ir.cron", "account.move", "account.move.line", "account.payment"):
    inventory[model] = env[model].with_context(active_test=False).search([], order="id").ids

evidence = {
    "modules": sorted(expected), "inventory": inventory, "entries": entries,
    "residuals": [invoice.amount_residual, bill.amount_residual],
    "aged_customer_total": aged_customer["total"],
    "states": [invoice.payment_state, bill.payment_state],
    "bank_statement_amounts": statements.mapped("amount"),
    "imported_statement_amounts": imported.mapped("amount"),
}
name = os.environ.get("GHX_EVIDENCE", "ledger")
(runtime / f"{name}.json").write_text(json.dumps(evidence, indent=2, sort_keys=True), encoding="utf-8")
print("Verified balanced journal moves, payment balances, aging, access and installed module inventory.")

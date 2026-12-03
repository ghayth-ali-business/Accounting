"""Capture every accounting row and menu/job identity in the isolated database."""
import json
import os
from pathlib import Path

from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_ghx_"), env.cr.dbname
snapshot = {}
for model, columns in {
    "account.move": ["state", "name", "ref", "move_type", "date", "invoice_date", "partner_id",
                     "company_id", "amount_total", "amount_residual", "payment_state", "line_ids"],
    "account.move.line": ["move_id", "account_id", "partner_id", "currency_id", "debit", "credit",
                          "amount_currency", "amount_residual", "amount_residual_currency", "reconciled"],
    "account.partial.reconcile": ["debit_move_id", "credit_move_id", "full_reconcile_id", "amount",
                                  "debit_amount_currency", "credit_amount_currency", "max_date"],
    "account.full.reconcile": ["reconciled_line_ids", "partial_reconcile_ids"],
    "account.bank.statement.line": ["move_id", "partner_id", "is_reconciled", "amount", "payment_ref"],
    "account.payment": ["move_id", "state", "amount", "partner_id", "currency_id"],
    "ir.ui.menu": ["parent_id", "action", "active"],
    "ir.cron": ["ir_actions_server_id", "active", "interval_number", "interval_type"],
}.items():
    dataset = env[model].with_context(active_test=False, lang="en_US")
    snapshot[model] = dataset.search([], order="id").read(columns)
    print(model, len(snapshot[model]))

filename = Path(config["data_dir"], "promotion-" + os.environ["GHX_UPDATE_SNAPSHOT"] + ".json")
filename.write_text(json.dumps(snapshot, sort_keys=True, indent=2, default=str), encoding="utf-8")

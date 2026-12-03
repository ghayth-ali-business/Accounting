from odoo import SUPERUSER_ID, api
from odoo.tools import float_compare

from odoo.addons.ghx_currency_rate_update.models.res_currency import ResCurrency


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    currency_model = env['res.currency']
    legacy_currency = super(ResCurrency, currency_model)
    drafts = env['account.move'].search([
        ('state', '=', 'draft'),
        ('move_type', 'in', env['account.move'].get_invoice_types(include_receipts=True)),
    ])
    manual = drafts.browse()
    for move in drafts:
        if move.currency_id == move.company_currency_id or not move.invoice_currency_rate:
            continue
        # Older GHX releases did not store whether a draft rate was entered manually.
        # Preserve any value that differs from Community's previous automatic rate.
        rates = legacy_currency._get_rates(move.company_id, move._get_default_currency_rate_date())
        company_rate = rates[move.company_currency_id.id][0]
        foreign_rate = rates[move.currency_id.id][0]
        if float_compare(move.invoice_currency_rate, foreign_rate / company_rate, precision_digits=9):
            manual |= move
    manual.write({'ghx_manual_invoice_rate': True})

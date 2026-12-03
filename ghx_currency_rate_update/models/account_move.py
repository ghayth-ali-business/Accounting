from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    ghx_manual_invoice_rate = fields.Boolean(copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [
            {'ghx_manual_invoice_rate': True, **vals} if 'invoice_currency_rate' in vals else vals
            for vals in vals_list
        ]
        return super().create(vals_list)

    def write(self, vals):
        if 'invoice_currency_rate' in vals:
            return super().write({'ghx_manual_invoice_rate': True, **vals})
        if {'currency_id', 'company_id'} & vals.keys():
            changed_pair = self.filtered(lambda move: move.state == 'draft' and move.ghx_manual_invoice_rate and (
                vals.get('currency_id', move.currency_id.id) != move.currency_id.id
                or vals.get('company_id', move.company_id.id) != move.company_id.id
            ))
            if changed_pair:
                super(AccountMove, changed_pair).write(dict(vals, ghx_manual_invoice_rate=False))
                return super(AccountMove, self - changed_pair).write(vals)
        return super().write(vals)

    def _compute_invoice_currency_rate(self):
        automatic = self.filtered(lambda move: not move.ghx_manual_invoice_rate or move.currency_id == move.company_currency_id)
        super(AccountMove, automatic)._compute_invoice_currency_rate()

    def refresh_invoice_currency_rate(self):
        for move in self.filtered(lambda move: move.state == 'draft'):
            move.write({
                'invoice_currency_rate': move._get_expected_currency_rate_at(move._get_invoice_currency_rate_date()),
                'ghx_manual_invoice_rate': False,
            })

    def _post(self, soft=True):
        if not self.env.su and not self.env.user.has_group('account.group_account_invoice'):
            return super()._post(soft=soft)
        today = fields.Date.context_today(self)
        for move in self.filtered(lambda m: (
            m.state == 'draft' and m.is_invoice(include_receipts=True) and m.currency_id != m.company_currency_id
            and not m.ghx_manual_invoice_rate and (not soft or not m.date or m.date <= today)
        )):
            if not move.invoice_date and move.is_purchase_document(include_receipts=True):
                continue  # Let Community request the missing bill date.
            date = move._get_invoice_currency_rate_date()
            rate = move.with_context(ghx_require_historical_rate=True)._get_expected_currency_rate_at(date)
            if move.invoice_currency_rate != rate:
                # Use the normal write path so taxes and payment terms are resynchronized.
                move.with_context(skip_is_manually_modified=True).write({
                    'invoice_currency_rate': rate,
                    'ghx_manual_invoice_rate': False,
                })
        return super()._post(soft=soft)

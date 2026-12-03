from odoo import models


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def _generate_move_vals(self, write_off_line_vals=None, force_balance=None, line_ids=None):
        payment = self
        if not line_ids and (force_balance is None or write_off_line_vals):
            payment = self.with_context(ghx_require_historical_rate=True)
        return super(AccountPayment, payment)._generate_move_vals(write_off_line_vals, force_balance, line_ids)

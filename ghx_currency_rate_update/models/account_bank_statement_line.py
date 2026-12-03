from odoo import models


class AccountBankStatementLine(models.Model):
    _inherit = 'account.bank.statement.line'

    def _prepare_move_line_default_vals(self, counterpart_account_id=None):
        return super(
            AccountBankStatementLine, self.with_context(ghx_require_historical_rate=True),
        )._prepare_move_line_default_vals(counterpart_account_id)

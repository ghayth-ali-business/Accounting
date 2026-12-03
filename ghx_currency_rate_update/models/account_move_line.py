from odoo import models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    def _reconcile_plan_with_sync(self, plan_list, all_amls):
        # Only the branches that need a new conversion use the date policy.
        # Already booked foreign balances and explicit settlement rates stay authoritative.
        lines = self.with_context(ghx_require_historical_rate=True)
        return super(AccountMoveLine, lines)._reconcile_plan_with_sync(plan_list, all_amls)

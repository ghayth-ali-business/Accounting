from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResCurrency(models.Model):
    _inherit = 'res.currency'

    def _get_rates(self, company, date):
        date = fields.Date.to_date(date)
        # Community searches strictly before its cutoff. Advance that cutoff by
        # one day to include the transaction date and keep its company precedence.
        rates = super()._get_rates(company, date + timedelta(days=1))
        # Community falls back to the earliest quote when no older quote exists.
        # An unknown historical rate stays distinguishable from a genuine 1:1 quote.
        return {
            currency_id: (rate, rate_date) if rate_date and rate_date <= date else (1.0, None)
            for currency_id, (rate, rate_date) in rates.items()
        }

    @api.model
    def _ghx_require_rates(self, currencies, company, date):
        foreign = currencies - company.currency_id
        if not foreign:
            return
        rates = foreign._get_rates(company, date)
        for currency in foreign:
            if not rates[currency.id][1]:
                raise ValidationError(self.env._(
                    "No exchange rate for %(currency)s is available on or before %(date)s for %(company)s. "
                    "Add an eligible rate under Accounting → Configuration → Currencies, "
                    "or enter a manual rate on the document if available.",
                    currency=currency.name, date=date, company=company.display_name,
                ))

    @api.model
    def _get_conversion_rate(self, from_currency, to_currency, company=None, date=None):
        if self.env.context.get('ghx_require_historical_rate') and from_currency != to_currency:
            self._ghx_require_rates(
                from_currency | to_currency, company or self.env.company,
                date or fields.Date.context_today(self),
            )
        return super()._get_conversion_rate(from_currency, to_currency, company, date)

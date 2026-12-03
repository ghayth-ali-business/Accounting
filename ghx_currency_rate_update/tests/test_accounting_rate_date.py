from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingWithBanksCommon


RATE_DATE = '2026-12-02'
OLDER_DATE = '2026-11-25'
USD_PER_EUR = 1.0856


@tagged('post_install', '-at_install')
class TestAccountingRateDate(AccountTestInvoicingWithBanksCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.eur = cls.env.ref('base.EUR')
        cls.usd = cls.env.ref('base.USD')
        cls.company.currency_id = cls.eur
        cls.rate_model = cls.env['res.currency.rate']
        cls.rate_model.search([
            ('currency_id', 'in', (cls.eur | cls.usd).ids),
            ('company_id', 'in', [False, cls.company.id]),
        ]).unlink()
        cls._rate(cls.usd, OLDER_DATE, 2.0)

    @classmethod
    def _rate(cls, currency, date, rate, company=None):
        return cls.rate_model.create({
            'currency_id': currency.id, 'name': date, 'rate': rate,
            'company_id': (cls.company if company is None else company).id,
        })

    def _invoice(self, date=RATE_DATE, move_type='out_invoice', currency=None):
        return self.init_invoice(
            move_type, partner=self.partner_a, invoice_date=date, amounts=[100],
            currency=currency or self.usd,
        )

    def _term(self, move):
        return move.line_ids.filtered(lambda line: line.account_type in ('asset_receivable', 'liability_payable'))

    def _assert_booked(self, move, amount):
        self.assertEqual(self._term(move).balance, amount)
        self.assertEqual(abs(self._term(move).amount_currency), 100.0)
        self.assertEqual(sum(move.line_ids.mapped('balance')), 0.0)

    def test_source_day_fallback_and_posting_with_quote_arriving_after_lookup(self):
        booked = self._invoice()
        booked.action_post()
        self._assert_booked(booked, 50.0)
        late = self._invoice()
        self.assertEqual(late.invoice_currency_rate, 2.0)
        self.assertEqual(late.expected_currency_rate, 2.0)
        self.assertEqual(self.usd._convert(100, self.eur, self.company, RATE_DATE), 50.0)

        self._rate(self.usd, RATE_DATE, USD_PER_EUR)
        self.assertEqual(self.usd._convert(100, self.eur, self.company, RATE_DATE), 92.11)
        late.action_post()
        self._assert_booked(late, 92.11)
        self._assert_booked(booked, 50.0)
        for date in (RATE_DATE, '2026-12-05'):
            bill = self._invoice(date=date, move_type='in_invoice')
            bill.action_post()
            self._assert_booked(bill, -92.11)

    def test_future_only_missing_history_manual_rate_and_company_precedence(self):
        foreign = self.env['res.currency'].create({'name': 'XGF', 'symbol': 'XGF'})
        invoice = self._invoice(currency=foreign)
        with self.assertRaisesRegex(ValidationError, 'No exchange rate for XGF'):
            invoice.action_post()
        self._rate(foreign, '2026-12-03', 4.0)
        with self.assertRaisesRegex(ValidationError, 'No exchange rate for XGF'):
            invoice.action_post()
        self.assertEqual(invoice.state, 'draft')
        self.assertEqual(invoice.invoice_currency_rate, 1.0)
        # A manually supplied 1:1 rate remains distinguishable from the display default.
        invoice.invoice_currency_rate = 1.0
        invoice.action_post()
        self._assert_booked(invoice, 100.0)

        other = self.env['res.company'].create({'name': 'FX isolated company', 'currency_id': self.eur.id})
        self._rate(self.usd, RATE_DATE, 4.0, other)
        self._rate(self.usd, RATE_DATE, 5.0, self.env['res.company'])
        self.assertEqual(self.usd._convert(100, self.eur, self.company, RATE_DATE), 50.0)
        self.assertEqual(self.usd._convert(100, self.eur, other, RATE_DATE), 25.0)
        self.rate_model.search([('company_id', '=', other.id), ('currency_id', '=', self.usd.id)]).unlink()
        self.assertEqual(self.usd._convert(100, self.eur, other, RATE_DATE), 20.0)

    def test_manual_rate_can_be_reset_to_the_latest_applicable_quote(self):
        manual = self._invoice()
        manual.invoice_currency_rate = 2.5
        reset = self._invoice()
        reset.invoice_currency_rate = 2.5
        self._rate(self.usd, RATE_DATE, USD_PER_EUR)
        manual.action_post()
        self._assert_booked(manual, 40.0)
        reset.refresh_invoice_currency_rate()
        reset.action_post()
        self._assert_booked(reset, 92.11)

    def test_manual_rate_is_specific_to_the_currency_pair(self):
        manual = self._invoice()
        manual.invoice_currency_rate = 2.5
        currency = self.env['res.currency'].create({'name': 'XGF', 'symbol': 'XGF'})
        self._rate(currency, RATE_DATE, 4.0)
        manual.currency_id = currency
        manual.action_post()
        self._assert_booked(manual, 25.0)

    def test_settlement_uses_payment_quote_and_keeps_invoice_book_value(self):
        invoice = self._invoice(date=OLDER_DATE)
        invoice.action_post()
        self._rate(self.usd, RATE_DATE, USD_PER_EUR)
        wizard = self.env['account.payment.register'].with_context(
            active_model='account.move', active_ids=invoice.ids,
        ).create({'payment_date': RATE_DATE, 'currency_id': self.usd.id})
        payment = wizard._create_payments()
        self._assert_booked(invoice, 50.0)
        self._assert_booked(payment.move_id, -92.11)
        self.assertEqual(invoice.amount_residual, 0.0)
        self.assertEqual(self._term(invoice).amount_residual_currency, 0.0)
        exchange = self._term(invoice).exchange_move_ids
        self.assertEqual(len(exchange), 1)
        gain = self.company.income_currency_exchange_account_id
        self.assertEqual(sum(exchange.line_ids.filtered(lambda line: line.account_id == gain).mapped('balance')), -42.11)
        self.assertEqual(sum(exchange.line_ids.mapped('balance')), 0.0)

    def test_payment_blocks_future_only_quote(self):
        foreign = self.env['res.currency'].create({'name': 'XGF', 'symbol': 'XGF'})
        self._rate(foreign, '2026-12-03', 4.0)
        bank = self.company_data['default_journal_bank']
        payment = self.env['account.payment'].with_context(force_payment_move=True).create({
            'partner_id': self.partner_a.id, 'amount': 100, 'currency_id': foreign.id,
            'date': RATE_DATE, 'journal_id': bank.id, 'payment_type': 'inbound',
        })
        with self.assertRaisesRegex(ValidationError, 'No exchange rate for XGF'):
            payment.action_post()
        self.assertEqual(payment.state, 'draft')
        self.assertFalse(payment.move_id)

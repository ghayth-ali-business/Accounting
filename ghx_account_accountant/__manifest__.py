{
    'name': 'HEXolution Accounting Suite',
    'version': '20.0.1.7.8',
    'category': 'Accounting',
    'summary': 'Annual Report, Bank Reconciliation Statement, Accounting Reports, '
               'Asset Management and Budget, Recurring Payments, '
               'Lock Dates, Fiscal Year, Period Closing, Accounting Dashboard, Financial Reports, '
               'Cash Flow Statement, Cash Forecast, Customer Follow up Management, Bank Reconciliation, '
               'Cheque Printing, Automatic Currency Rates, Currency Revaluation, Bank Statement Import, '
               'Vendor Bill OCR',
    'description': 'Odoo 20 Financial Reports, Asset Management and '
                   'Budget, Financial Reports, Cash Flow Statement, Cash Forecast, '
                   'Recurring Payments, Bank Reconciliation, Customer Follow Up Management, '
                   'Account Lock Date, Fiscal Year and Period Closing, Cheque Printing, '
                   'Automatic Currency Rates, Accounting Dashboard, Vendor Bill OCR',
    'sequence': 1,
    'author': 'HEXolution DX, Odoo Mates, Odoo SA',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'contributors': [
        'Ghayth Ali <ghayth.ali@hex-solution.com>',
        'Moustafe Ali <moustafa.ali.engineer@gmail.com>',
        'Saleh Ali <saleh.ali.engineer@gmail.com>',
    ],
    'depends': [
        'ghx_account_pdf_reports',
        'ghx_print_journal_entry',
        'ghx_account_asset',
        'ghx_account_budget',
        'ghx_account_fiscal_year',
        'ghx_account_recurring_payments',
        'ghx_account_daily_reports',
        'ghx_account_followup',
        'ghx_account_reconcile',
        'ghx_account_cash_forecast',
        'ghx_account_check_printing',
        'ghx_currency_rate_update',
        'ghx_currency_revaluation',
        'ghx_account_bank_statement_import',
        'ghx_account_bill_ocr',
        'ghx_spreadsheet_account',
        'ghx_spreadsheet_account_asset',
        'ghx_spreadsheet_account_budget',
        'ghx_spreadsheet_account_followup',
    ],
    'data': [
        'security/group.xml',
        'security/ir.access.csv',
        'views/menu.xml',
        'views/review_menu.xml',
        'views/settings.xml',
        'views/account_tag.xml',
        'views/res_partner.xml',
        'views/account_bank_statement.xml',
        'views/payment_method.xml',
        'views/reconciliation.xml',
        'views/account_journal.xml',
        'views/invoice_signature.xml',
        'wizard/split_move_line_views.xml',
        'wizard/journal_create_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ghx_account_accountant/static/src/attachment_preview/*',
        ],
    },
    'application': True,
}

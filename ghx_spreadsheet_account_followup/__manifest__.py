{
    'name': 'HEXolution Follow-ups and Cash Forecast Dashboard',
    'version': '20.0.1.0.3',
    'category': 'Accounting',
    'summary': 'Follow-ups and cash forecast dashboard in the Dashboards app: overdue balances and expected '
               'receipts and payments',
    'description': """
The Follow-ups and Cash Forecast dashboard of the Finance section: the overdue receivables and
payables, the receipts and payments due in the next six months, the overdue balance by follow-up level and
the cash forecast items.
    """,
    'sequence': '1',
    'author': 'HEXolution DX, Odoo Mates',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'depends': [
        'ghx_spreadsheet_account',
        'ghx_account_followup',
        'ghx_account_cash_forecast',
    ],
    'data': [
        'data/dashboards.xml',
    ],
    'auto_install': True,
}

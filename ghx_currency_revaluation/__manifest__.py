{
    'name': 'HEXolution Currency Revaluation',
    'version': '20.0.1.0.8',
    'category': 'Accounting',
    'summary': 'Revalue the open foreign currency balances at the closing rate, with unrealized gains and losses',
    'description': """
Restate what is open in a foreign currency at the rate of a chosen date: the unpaid customer invoices, the unpaid
vendor bills and the balances of the accounts held in a foreign currency, such as the bank accounts.

The difference with the amounts in the books is posted as one adjustment entry, on an unrealized gain account and an
unrealized loss account, and reversed at the start of the next period: nothing is gained or lost until the invoices
are paid. Required by IAS 21 and by most local rules at the closing of a period.
    """,
    'sequence': '1',
    'author': 'HEXolution DX',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'depends': ['account', 'ghx_currency_rate_update'],
    'data': [
        'security/ir.access.csv',
        'views/res_config_settings_views.xml',
        'wizard/currency_revaluation_views.xml',
        'views/account_move_views.xml',
    ],
}

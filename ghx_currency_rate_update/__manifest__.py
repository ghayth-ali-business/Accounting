{
    'name': 'HEXolution Automatic Currency Rates',
    'version': '20.0.1.1.4',
    'category': 'Accounting',
    'summary': 'Update the exchange rates automatically from the European Central Bank, Frankfurter, '
               'Open Exchange Rates, ExchangeRate-API or the official rates of 36 central banks',
    'description': """
Update the currency rates of each company automatically, daily, weekly or monthly, from the source of your choice:
European Central Bank, Frankfurter, Open Exchange Rates (every currency, with an App ID), ExchangeRate-API or the
official rates of a central bank (36 countries, among them the United Kingdom, Switzerland, the Nordics, India, Saudi
Arabia, the UAE, Turkey, Poland, Brazil, Canada, Australia and Singapore), with a backup source for the currencies the
main one does not quote.
    """,
    'sequence': '1',
    'author': 'HEXolution DX',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'depends': ['account', 'mail'],
    'data': [
        'data/ir_cron.xml',
        'views/account_move_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_currency_views.xml',
    ],
    'assets': {
        'web.assets_backend': ['ghx_currency_rate_update/static/src/invoice_exchange_rate.js'],
    },
}

{
    'name': 'HEXolution Assets Dashboard',
    'version': '20.0.1.0.3',
    'category': 'Accounting',
    'summary': 'Assets dashboard in the Dashboards app: gross value, depreciation and book value of the assets',
    'description': """
The Assets dashboard of the Finance section: the gross value, the accumulated depreciation and
the book value of the running assets, and the depreciation posted and to post by month and by category.
    """,
    'sequence': '1',
    'author': 'HEXolution DX, Odoo Mates',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'depends': [
        'ghx_spreadsheet_account',
        'ghx_account_asset',
    ],
    'data': [
        'data/dashboards.xml',
    ],
    'auto_install': True,
}

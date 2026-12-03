{
    'name': 'HEXolution Budgets Dashboard',
    'version': '20.0.1.0.2',
    'category': 'Accounting',
    'summary': 'Budgets dashboard in the Dashboards app: planned, expected and actual expenses and revenues',
    'description': """
The Budgets dashboard of the Finance section: the planned, expected and actual expenses and revenues
of the confirmed budgets, the share of the plan used, and the budget by budgetary position.
    """,
    'sequence': '1',
    'author': 'HEXolution DX, Odoo Mates',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'depends': [
        'ghx_spreadsheet_account',
        'ghx_account_budget',
    ],
    'data': [
        'data/dashboards.xml',
    ],
    'auto_install': True,
}

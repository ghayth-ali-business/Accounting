# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Account Assets',
    'version': '17.0.1.0.3',
    'author': 'HEXolution DX',
    'depends': ['account'],
    'description': """Account Assets provides asset management and depreciation workflows for Odoo 17 Community.""",
    'summary': 'Asset management and depreciation workflows for Odoo 17 Community.',
    'category': 'Accounting',
    'sequence': 10,
    'website': 'https://hex-solution.com/',
    'maintainer': 'HEXolution DX',
    'support': 'support@hex-solution.com',
    'contributors': [
        'Ghayth Ali <ghayth.ali@hex-solution.com>',
        'Moustafe Ali <moustafa.ali.engineer@gmail.com>',
        'Saleh Ali <saleh.ali.engineer@gmail.com>',
    ],
    'license': 'LGPL-3',
    'price': 0.0,
    'currency': 'USD',
    'images': [],
    'data': [
        'data/account_asset_data.xml',
        'security/account_asset_security.xml',
        'security/ir.model.access.csv',
        'wizard/asset_depreciation_confirmation_wizard_views.xml',
        'wizard/asset_modify_views.xml',
        'views/account_asset_views.xml',
        'views/account_move_views.xml',
        'views/account_asset_templates.xml',
        'views/asset_category_views.xml',
        'views/product_views.xml',
        'report/account_asset_report_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ghx_account_asset/static/src/scss/account_asset.scss',
        ],
    },
}

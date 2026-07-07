# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Daily Accounting Reports',
    'version': '17.0.1.1',
    'category': 'Invoicing Management',
    'summary': 'Daily accounting reports including day book, cash book, and bank book.',
    'description': 'Daily Accounting Reports provides day book, cash book, and bank book reporting for Odoo 17 Community.',
    'sequence': '10',
    'author': 'HEXolution DX',
    'license': 'LGPL-3',
    'company': 'HEXolution DX',
    'maintainer': 'HEXolution DX',
    'support': 'support@hex-solution.com',
    'contributors': [
        'Ghayth Ali <ghayth.ali@hex-solution.com>',
        'Moustafe Ali <moustafa.ali.engineer@gmail.com>',
        'Saleh Ali <saleh.ali.engineer@gmail.com>',
    ],
    'website': 'https://hex-solution.com/',
    'depends': ['account', 'ghx_account_pdf_reports'],
    'live_test_url': 'https://hex-solution.com/',
    'price': 0.0,
    'currency': 'USD',
    'data': [
        'security/ir.model.access.csv',
        'views/om_daily_reports.xml',
        'wizard/daybook.xml',
        'wizard/cashbook.xml',
        'wizard/bankbook.xml',
        'report/reports.xml',
        'report/report_daybook.xml',
        'report/report_cashbook.xml',
        'report/report_bankbook.xml',
    ],
    'images': [],
}

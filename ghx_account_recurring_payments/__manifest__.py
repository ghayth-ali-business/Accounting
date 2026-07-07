# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Recurring Payments',
    'author': 'HEXolution DX',
    'category': 'Accounting',
    'version': '1.0.0',
    'description': """Recurring Payments provides recurring payment templates and payment scheduling for Odoo 17 Community.""",
    'summary': 'Recurring payment templates and payment scheduling for Odoo 17 Community.',
    'sequence': 11,
    'website': 'https://hex-solution.com/',
    'maintainer': 'HEXolution DX',
    'support': 'support@hex-solution.com',
    'contributors': [
        'Ghayth Ali <ghayth.ali@hex-solution.com>',
        'Moustafe Ali <moustafa.ali.engineer@gmail.com>',
        'Saleh Ali <saleh.ali.engineer@gmail.com>',
    ],
    'depends': ['account'],
    'license': 'LGPL-3',
    'price': 0.0,
    'currency': 'USD',
    'data': [
        'data/sequence.xml',
        'data/recurring_cron.xml',
        'security/ir.model.access.csv',
        'views/recurring_template_view.xml',
        'views/recurring_payment_view.xml'
    ],
    'images': [],
}

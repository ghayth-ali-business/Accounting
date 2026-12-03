{
    'name': 'HEXolution Print Journal Entries',
    'version': '20.0.1.1.2',
    'category': 'Accounting',
    'summary': 'Print Journal Entry, Journal Entries PDF, Print Accounting Entries, Journal Voucher Print, '
               'Print Journal Items, Journal Entry Report, Taxes, Tax Summary',
    'description': 'Print any journal entry, invoice or bill as a PDF: its lines with taxes, debit and credit, '
                   'and a tax summary.',
    'author': 'HEXolution DX, Odoo Mates',
    'maintainer': 'HEXolution DX',
    'website': 'https://hex-solution.com/',
    'support': 'support@hex-solution.com',
    'license': 'LGPL-3',
    'depends': ['account'],
    'data': [
        'report/report_style.xml',
        'report/report.xml',
        'report/report_journal_entries.xml',
    ],
    'pre_init_hook': 'pre_init_hook',
    'installable': True,
    'application': False,
}

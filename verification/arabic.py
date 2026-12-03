"""Install Arabic translations and add an Arabic-speaking test accountant."""
import os

from odoo import Command


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
arabic = env["res.lang"].with_context(active_test=False).search([("code", "=", "ar_001")], limit=1)
assert arabic and arabic.direction == "rtl"
env["base.language.install"].create({"lang_ids": [Command.set(arabic.ids)]}).lang_install()
users = env["res.users"]
if not users.search_count([("login", "=", "parity-arabic")]):
    users.with_context(no_reset_password=True).create({
        "name": "Parity Arabic Accountant",
        "login": "parity-arabic",
        "password": os.environ["GHX_PARITY_PASSWORD"],
        "email": "arabic@example.invalid",
        "lang": arabic.code,
        "group_ids": [Command.set([env.ref("base.group_user").id, env.ref("account.group_account_manager").id])],
    })
env.cr.commit()

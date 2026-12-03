"""Verify the installed Apps metadata without changing existing records."""
import json
import os
from pathlib import Path

from odoo.tools import config
from odoo.modules import Manifest


assert env.cr.dbname.startswith("accounting_parity_ghx_"), env.cr.dbname
modules = env["ir.module.module"].search([("name", "=like", "ghx_%"), ("state", "=", "installed")], order="name")
data = modules.read(["name", "shortdesc", "author", "maintainer", "website", "contributors", "demo"])
assert len(data) == 20
for module in data:
    manifest = Manifest.for_addon(module["name"])
    assert module["author"] == module["maintainer"] == "HEXolution DX", module["name"]
    assert module["website"] == "https://hex-solution.com/", module["name"]
    assert manifest["support"] == "support@hex-solution.com", module["name"]
    assert module["shortdesc"].startswith("HEXolution "), module["name"]
    assert module["contributors"] in (False, "HEXolution DX <support@hex-solution.com>"), module["name"]
if os.environ.get("GHX_CHECK_DEMO") == "1":
    assert env.ref("ghx_account_followup.demo_followup_line4").exists()
    assert env.ref("ghx_account_followup.demo_followup_line5").exists()
    assert all(module["demo"] for module in data)

result = {"port": config["http_port"], "modules": data}
Path(config["data_dir"], "publisher.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print("Verified publisher, support and installed metadata across all 20 GHX modules.")

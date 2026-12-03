"""Render English and Arabic versions of a controlled ledger and voucher."""
import json
import os
from pathlib import Path

from lxml import html
from pypdf import PdfReader

from odoo import Command
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
runtime = Path(config["data_dir"])
fixture = json.loads((runtime / "fixture.json").read_text(encoding="utf-8"))
evidence = runtime / ("locales-" + os.environ.get("GHX_LOCALE_RUN", "current"))
evidence.mkdir(exist_ok=True)
ghx = env.cr.dbname.startswith("accounting_parity_ghx_")
ledger_addon = "ghx_account_pdf_reports" if ghx else "accounting_pdf_reports"
voucher_addon = "ghx_print_journal_entry" if ghx else "om_print_journal_entry"
invoice = env["account.move"].browse(fixture["invoice"])
assert invoice.state == "posted" and invoice.amount_total == 1000
assert invoice.partner_id.name == "Parity Customer - شركة الأفق"


def render(report, ids, data, name):
    source, _ = report._render_qweb_html(report.report_name, ids, data=data)
    pdf, kind = report._render_qweb_pdf(report.report_name, ids, data=data)
    assert kind == "pdf"
    output = evidence / f"{name}.pdf"
    output.write_bytes(pdf)
    (evidence / f"{name}.html").write_bytes(source)
    pages = PdfReader(output).pages
    assert pages and "1,000.00" in "".join(page.extract_text() for page in pages)
    return html.fromstring(source)


results = {}
for lang in ("en_US", "ar_001"):
    wizard = env["account.report.general.ledger"].with_context(lang=lang).create({
        "date_from": invoice.date, "date_to": invoice.date,
        "journal_ids": [Command.set(invoice.journal_id.ids)],
        "partner_ids": [Command.set(invoice.partner_id.ids)],
        "initial_balance": False, "display_account": "movement", "target_move": "posted",
    })
    context = {"lang": lang, "active_model": wizard._name, "active_id": wizard.id, "active_ids": wizard.ids}
    action = wizard.with_context(**context).check_report()
    report = env.ref(ledger_addon + ".action_report_general_ledger").with_context(**context, landscape=True)
    ledger = env[f"report.{ledger_addon}.report_general_ledger"].with_context(**context)
    data = ledger._get_report_values(wizard.ids, action["data"])
    account_totals = sorted((account["debit"], account["credit"], account["balance"]) for account in data["Accounts"])
    assert account_totals == [(0, 1000, -1000), (1000, 0, 1000)], account_totals

    doc = render(report, wizard.ids, action["data"], f"{lang}-general-ledger")
    ledger_labels = [" ".join(label.text_content().split()) for label in doc.xpath(
        "//div[contains(@class,'o_om_report')]/h2 | "
        "//div[contains(@class,'o_om_report')]//strong | "
        "//div[contains(@class,'o_om_report')]//thead//th"
    )]
    assert invoice.partner_id.name in doc.text_content() and invoice.ref in doc.text_content()
    voucher = env.ref(voucher_addon + ".action_report_journal_entries").with_context(lang=lang)
    entry = render(voucher, invoice.ids, {}, f"{lang}-journal-entry")
    voucher_labels = [" ".join(label.text_content().split()) for label in entry.xpath(
        "//div[@id='informations']//strong | //div[contains(@class,'o_om_je')]//thead//th"
    )]
    results[lang] = {
        "ledger_labels": ledger_labels, "voucher_labels": voucher_labels, "move": invoice.name,
        "invoice_date": str(invoice.invoice_date), "currency": invoice.currency_id.name,
        "account_totals": account_totals,
    }

if os.environ.get("GHX_ARABIC_ASSERT") == "1":
    english, arabic = results["en_US"], results["ar_001"]
    for report in ("ledger_labels", "voucher_labels"):
        assert english[report] and arabic[report]
        assert all(any("\u0600" <= char <= "\u06ff" for char in label) for label in arabic[report]), arabic[report]
        assert all(label.isascii() for label in english[report]), english[report]
evidence.joinpath("report-labels.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Matched invoice ledger totals and rendered English and Arabic reports.")

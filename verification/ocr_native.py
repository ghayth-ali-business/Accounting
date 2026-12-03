"""Import the supplied scanned PDF and photographed bill through native OCR."""
import json
import os
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
runtime = Path(config["data_dir"])
tools_root = runtime.parents[1] / "promotion-tools"
poppler, = tools_root.glob("poppler/*/Library/bin/pdftoppm.exe")
tesseract = tools_root / "tesseract/tesseract.exe"
assert tesseract.is_file()
os.environ["PATH"] = os.pathsep.join([str(poppler.parent), str(tesseract.parent), os.environ["PATH"]])
module = "ghx_account_bill_ocr" if "_ghx_" in env.cr.dbname else "om_account_bill_ocr"
samples = Path(config["addons_path"][-1], module, "tests", "samples")

company = env.company
company.om_bill_ocr_mode = "auto"
env.ref("base.EUR").active = True
journal = env["account.journal"].search([("type", "=", "purchase"), ("company_id", "=", company.id)], limit=1)
assert journal
cases = [
    ("scan_northwind_supplies.pdf", "application/pdf", "Northwind Supplies BV",
     "NW-26-0977", "2026-09-29", "EUR", 681.70, 21, 143.16, 824.86),
    ("scan_lakeside_catering.jpg", "image/jpeg", "Lakeside Catering",
     "LC-2026-311", "2026-10-05", "USD", 1820, 8.5, 154.70, 1974.70),
]
evidence = []
for filename, mimetype, vendor, ref, date, currency, untaxed, percent, tax, total in cases:
    partner = env["res.partner"].search([("name", "=", vendor)], limit=1)
    if not partner:
        partner = env["res.partner"].create({"name": vendor, "is_company": True})
    tax_name = f"Parity OCR Purchase {percent}%"
    if not env["account.tax"].search_count([("company_id", "=", company.id), ("name", "=", tax_name)]):
        env["account.tax"].create({
            "name": tax_name, "amount": percent, "amount_type": "percent",
            "type_tax_use": "purchase", "company_id": company.id,
        })
    attachment = env["ir.attachment"].create({
        "name": filename, "raw": (samples / filename).read_bytes(), "mimetype": mimetype,
    })
    bill = journal.with_context(default_move_type="in_invoice")._create_document_from_attachment(attachment.ids)
    evidence.append({
        "input": filename, "expected": {
            "supplier": vendor, "reference": ref, "date": date, "currency": currency,
            "untaxed": untaxed, "tax": tax, "total": total,
        },
        "observed": {
            "supplier": bill.partner_id.name, "reference": bill.ref, "date": str(bill.invoice_date),
            "currency": bill.currency_id.name, "untaxed": bill.amount_untaxed,
            "tax": bill.amount_tax, "total": bill.amount_total,
        },
        "review": bill.om_ocr_to_check, "data": bill.om_ocr_data, "state": bill.state,
        "vendor_matched": bill.partner_id == partner,
    })
    assert bill.om_ocr_data["source"] == "ocr"
    assert bill.state == "draft"

for case in evidence:
    assert case["expected"] == case["observed"], case
assert evidence[1]["review"], evidence[1]

# A separate raster fixture leaves the date order ambiguous and omits the bill number.
image = Image.new("RGB", (1700, 900), "white")
ImageDraw.Draw(image).multiline_text(
    (70, 70), "Lakeside Catering\nINVOICE\nInvoice Date: 04/03/2026\n\n"
    "Description                Amount\nConsulting services          42.00\n\nTotal USD 42.00",
    font=ImageFont.truetype("DejaVuSansMono.ttf", 42) if os.name != "nt" else
    ImageFont.truetype(str(Path(os.environ["WINDIR"], "Fonts", "consola.ttf")), 42),
    fill="black", spacing=18,
)
buffer = BytesIO()
image.save(buffer, format="PNG")
attachment = env["ir.attachment"].create({
    "name": "ambiguous-bill.png", "raw": buffer.getvalue(), "mimetype": "image/png",
})
reviewed = journal.with_context(default_move_type="in_invoice")._create_document_from_attachment(attachment.ids)
assert reviewed.om_ocr_data["source"] == "ocr"
assert reviewed.state == "draft" and not reviewed.ref
assert "Bill Date" in reviewed.om_ocr_to_check, reviewed.om_ocr_to_check
evidence.append({
    "input": "ambiguous-bill.png", "inferred_date": str(reviewed.invoice_date),
    "review": reviewed.om_ocr_to_check, "state": reviewed.state,
})
reviewed.write({"invoice_date": "2026-03-04", "ref": "LC-MANUAL-01"})
assert reviewed.state == "draft" and str(reviewed.invoice_date) == "2026-03-04" and reviewed.ref == "LC-MANUAL-01"
evidence[-1]["reviewed_date"] = str(reviewed.invoice_date)
evidence[-1]["reviewed_reference"] = reviewed.ref
(runtime / "native-ocr.json").write_text(json.dumps(evidence, indent=2, default=str), encoding="utf-8")
print("Scanned PDF and photo matched the source values. An ambiguous date was flagged and corrected in draft.")

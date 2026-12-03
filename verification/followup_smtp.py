"""Send the standard follow-up and verify its MIME delivery and Odoo status."""
import json
from datetime import timedelta
from email import policy
from email.parser import BytesParser
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from odoo import Command, fields
from odoo.tools import config


assert env.cr.dbname.startswith("accounting_parity_"), env.cr.dbname
runtime = Path(config["data_dir"])
sink = runtime.parents[1] / "smtp-sink"
prior = set(sink.glob("*.eml"))
receiver = "parity-followup@example.invalid"
arabic = "ar_001"
customer = env["res.partner"].create({
    "name": "Parity Reminder عميل الاختبار", "email": receiver, "lang": arabic,
})
sender = env.user
sender.email = "accounting@example.invalid"
server = env["ir.mail_server"].create({
    "name": "Parity loopback server", "smtp_host": "127.0.0.1", "smtp_port": 25252,
    "smtp_encryption": "none", "sequence": 0, "from_filter": "example.invalid",
})
invoice = env["account.move"].create({
    "move_type": "out_invoice", "partner_id": customer.id,
    "invoice_date": fields.Date.today() - timedelta(days=30),
    "ref": "PARITY-SMTP",
    "invoice_line_ids": [
        Command.create({"name": "Parity overdue invoice", "quantity": 1, "price_unit": 125, "tax_ids": []}),
    ],
})
invoice.action_post()
assert invoice.invoice_date_due < fields.Date.today()
wizard = env["followup.send"].with_context(mail_notify_force_send=False).create({
    "partner_ids": [Command.set(customer.ids)],
    "send_email": True, "print_letter": False, "attach_invoices": True,
})
assert wizard.template_id.lang == "{{ object.lang }}" and wizard.recipient_ids == customer
wizard.action_send()
mail = env["mail.mail"].search([("recipient_ids", "in", customer.ids), ("state", "=", "outgoing")])
assert len(mail) == 1
message = mail.mail_message_id
assert mail.recipient_ids == customer
mail.write({"mail_server_id": server.id, "auto_delete": False})
mail.send(raise_exception=True)
assert mail.state == "sent"

new_message, = set(sink.glob("*.eml")) - prior
envelope = json.loads(new_message.with_suffix(".json").read_text(encoding="utf-8"))
received = BytesParser(policy=policy.default).parsebytes(new_message.read_bytes())
assert envelope["recipients"] == [receiver] and envelope["status"].startswith("250")
assert receiver in received["To"]
body = received.get_body(preferencelist=("html", "plain")).get_content()
assert "عميل الاختبار" in body and invoice.name in body
attachments = list(received.iter_attachments())
pdf, = [part for part in attachments if part.get_content_type() == "application/pdf"]
values = "".join(page.extract_text() for page in PdfReader(BytesIO(pdf.get_payload(decode=True))).pages)
assert invoice.name in values and "125.00" in values
notifications = env["mail.notification"].search([
    ("mail_message_id", "=", message.id), ("res_partner_id", "=", customer.id),
])
assert notifications.mapped("notification_status") == ["sent"]
evidence = {
    "recipient": receiver, "template_language": customer.lang, "subject": str(received["Subject"]),
    "mime_body_has_arabic": any("\u0600" <= char <= "\u06ff" for char in body),
    "invoice": invoice.name, "total": invoice.amount_total, "attachment": pdf.get_filename(),
    "odoo_delivery": mail.state, "smtp_delivery": envelope["status"], "mime_file": new_message.name,
}
(runtime / "smtp-followup.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
print("Follow-up and overdue invoice PDF accepted by the local SMTP sink.")

"""Accept the single synthetic follow-up recipient on loopback SMTP."""
import json
import sys
import uuid
from pathlib import Path
from threading import Event

from aiosmtpd.controller import Controller


class Sink:
    def __init__(self, directory):
        self.directory = directory

    async def handle_RCPT(self, server, session, envelope, address, options):
        if address.lower() != "parity-followup@example.invalid":
            return "550 Recipient is outside the parity fixture"
        envelope.rcpt_tos.append(address)
        return "250 Accepted"

    async def handle_DATA(self, server, session, envelope):
        name = self.directory / uuid.uuid4().hex
        name.with_suffix(".eml").write_bytes(envelope.original_content)
        name.with_suffix(".json").write_text(json.dumps({
            "sender": envelope.mail_from, "recipients": envelope.rcpt_tos, "status": "250 queued locally",
        }), encoding="utf-8")
        return "250 queued locally"


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    controller = Controller(Sink(directory), hostname="127.0.0.1", port=25252)
    controller.start()
    print("SMTP sink ready on 127.0.0.1:25252", flush=True)
    try:
        Event().wait()
    finally:
        controller.stop()

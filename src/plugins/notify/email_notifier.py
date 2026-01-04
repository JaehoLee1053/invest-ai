from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from typing import List

from src.domain.models import ChartArtifact, Report
from src.plugins.notify.base import Notifier


class EmailNotifier(Notifier):
    def send(self, report: Report, config: dict, logger) -> None:
        email_cfg = config.get("notify", {}).get("email", {})
        enabled = bool(email_cfg.get("enabled"))
        logger.info("Email send attempt: enabled=%s, attachments=%s", enabled, len(report.attachments))
        if not enabled:
            logger.info("Email send skipped: disabled in config")
            return

        password_env = str(email_cfg.get("password_env", ""))
        password = os.getenv(password_env) if password_env else None
        if not password:
            logger.info("Email send skipped: missing SMTP password")
            return

        host = email_cfg.get("host")
        port = email_cfg.get("port")
        username = email_cfg.get("username")
        sender = email_cfg.get("from")
        recipients = email_cfg.get("to", [])
        use_tls = bool(email_cfg.get("use_tls"))

        if not host or not port or not sender or not recipients:
            logger.info("Email send skipped: incomplete SMTP settings")
            return

        message = EmailMessage()
        message["Subject"] = report.subject
        message["From"] = sender
        message["To"] = ", ".join(recipients)
        message.set_content(report.text or "AM report generated.")

        self._attach_artifacts(message, report.attachments)

        with smtplib.SMTP(host, int(port)) as smtp:
            if use_tls:
                smtp.starttls()
            if username:
                smtp.login(username, password)
            smtp.send_message(message)

    def _attach_artifacts(self, message: EmailMessage, artifacts: List[ChartArtifact]) -> None:
        for artifact in artifacts:
            message.add_attachment(
                artifact.png_bytes,
                maintype="image",
                subtype="png",
                filename=artifact.filename,
            )

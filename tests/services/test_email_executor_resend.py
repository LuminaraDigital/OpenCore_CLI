"""Email executor ESP selection."""

from unittest.mock import MagicMock, patch

import pytest

from services.executors.email_executor import EmailExecutor


def test_send_prefers_resend_over_sendgrid(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key")
    monkeypatch.setenv("SENDGRID_API_KEY", "SG.test")
    executor = EmailExecutor()
    with patch.object(executor, "_send_resend", return_value={"channel": "resend"}) as resend:
        with patch.object(executor, "_send_sendgrid") as sg:
            result = executor.send_single_email("a@b.com", "Hi", "Body")
    assert result.success
    resend.assert_called_once()
    sg.assert_not_called()

from io import StringIO
from unittest.mock import Mock

from django.core.management import call_command
from django.db.utils import OperationalError


def test_wait_for_db_retries_until_connection_succeeds(monkeypatch):
    """Retry the connection check once after a transient database failure."""
    connection = Mock()
    connection.ensure_connection.side_effect = [OperationalError, None]
    sleep = Mock()
    output = StringIO()

    monkeypatch.setattr(
        "sg_app.management.commands.wait_for_db.connections",
        {"default": connection},
    )
    monkeypatch.setattr(
        "sg_app.management.commands.wait_for_db.time.sleep",
        sleep,
    )

    call_command("wait_for_db", stdout=output)

    assert connection.ensure_connection.call_count == 2
    sleep.assert_called_once_with(1)
    assert "Database available!" in output.getvalue()

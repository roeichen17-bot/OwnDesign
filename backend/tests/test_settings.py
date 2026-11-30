import pytest
from pydantic import ValidationError

from app.db import Settings


def test_a_settings_error_names_the_field_but_never_prints_values(monkeypatch):
    # A crash on a misconfigured deploy lands in the platform's logs.
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_do-not-log")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_do-not-log")
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    assert "supabase_url" in str(error.value)
    assert "do-not-log" not in str(error.value)

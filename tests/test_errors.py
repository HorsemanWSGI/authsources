from authsources.errors import (
    MagicLinkError, Refused, SourceError, UserExists)


def test_user_exists():
    error = UserExists("email")
    assert isinstance(error, SourceError)
    assert error.field == "email"
    assert "email" in str(error)

    error = UserExists()
    assert error.field is None
    assert str(error) == "The user already exists."

    assert UserExists("email", "Taken.").message == "Taken."


def test_refused():
    error = Refused({"name": "Taken.", "email": "Unknown."})
    assert isinstance(error, SourceError)
    assert error.errors == {"name": "Taken.", "email": "Unknown."}
    assert str(error) == "Taken. Unknown."
    assert str(Refused({}, "Not today.")) == "Not today."


def test_user_exists_is_refused():
    assert isinstance(UserExists(), Refused)
    assert UserExists("email", "Taken.").errors == {"email": "Taken."}
    assert UserExists().errors == {}


def test_magic_link_error():
    error = MagicLinkError("no such user", 404)
    assert isinstance(error, SourceError)
    assert error.detail == "no such user"
    assert error.status == 404
    assert "404" in str(error)

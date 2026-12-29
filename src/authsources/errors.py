"""Source-neutral errors.

Raised by source actions instead of backend specific exceptions, so that
the code using a source does not need to know which backend answers.
"""


class SourceError(Exception):
    """Base class of the errors a source action may raise."""


class Refused(SourceError):
    """The source refuses the data that an action received.

    ``errors`` has a message for each field that is refused. ``message`` is
    for the whole data, and is made of the others if it is not given.
    """

    def __init__(self, errors: dict[str, str], message: str | None = None):
        self.errors = errors
        self.message = message or " ".join(errors.values())
        super().__init__(self.message)


class UserExists(Refused):
    """The source refuses to create a user: it already exists.

    ``field`` names the conflicting property ("username" or "email"),
    if the source could tell.
    """

    def __init__(self, field: str | None = None, message: str | None = None):
        self.field = field
        message = message or (
            f"A user with the same {field} already exists." if field
            else "The user already exists.")
        super().__init__({field: message} if field else {}, message)


class MagicLinkError(SourceError):
    """The source could not issue a magic link.

    ``detail`` is a human readable reason, ``status`` the backend status
    code, if any.
    """

    def __init__(self, detail: str, status: int | None = None):
        self.detail = detail
        self.status = status
        super().__init__(f"Failed to create magic link ({status}): {detail}")

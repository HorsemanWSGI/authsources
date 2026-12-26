import typing as t
import abc
import uuid
from authsources.identity import User
from authsources.source import Source
from authsources.protocols import RequestProtocol


class Authenticator(abc.ABC):

    sources: dict[str, Source]

    @abc.abstractmethod
    def challenge(
            self, request: RequestProtocol, credentials: t.Any
    ) -> tuple[str, User] | tuple[None, None]:
        """The id of the source that knows these credentials, and the user."""

    @abc.abstractmethod
    def identify(
            self, request: RequestProtocol
    ) -> User: ...

    @abc.abstractmethod
    def forget(
            self, request: RequestProtocol
    ) -> None: ...

    @abc.abstractmethod
    def remember(
            self, request: RequestProtocol, source_id: str, user: User
    ) -> None: ...

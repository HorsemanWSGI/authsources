import typing as t
from abc import abstractmethod
from authsources.identity import User, UserID


class RequestProtocol(t.Protocol):
    headers: dict


class Preflight(t.Protocol):

    @abstractmethod
    def preflight(self, request: RequestProtocol):
        pass


class Fetch(t.Protocol):

    @abstractmethod
    def get(self, uid: UserID) -> User | None:
        pass


### backward compatibility
Getter = Fetch


class Create(t.Protocol):

    @abstractmethod
    def create(self, data: dict):
        pass


class Update(t.Protocol):

    @abstractmethod
    def update(self, uid: UserID, data: dict) -> bool:
        pass


class Delete(t.Protocol):

    @abstractmethod
    def delete(self, uid: UserID) -> bool:
        pass


class Search(t.Protocol):

    @abstractmethod
    def search(
            self, criterions: dict, index: int = 0, limit: int = 10
    ) -> t.Iterator[User]:
        pass

    @abstractmethod
    def count(self, criterions: dict) -> int:
        pass


class Challenge(t.Protocol):

    @abstractmethod
    def challenge(self, credentials: dict) -> User | None:
        pass


class ChangePassword(t.Protocol):

    @abstractmethod
    def change_password(
            self, userid: UserID, new_value: str | bytes) -> bool:
        pass


class Groups(t.Protocol):

    @abstractmethod
    def list_groups(self):
        pass

    @abstractmethod
    def list_user_groups(self, userid: UserID):
        pass


class GroupCreate(t.Protocol):

    @abstractmethod
    def create_group(self, data: dict, parent: str | None) -> bool:
        pass


class GroupDelete(t.Protocol):

    @abstractmethod
    def delete_group(self, group_id: str) -> bool:
        pass


class GroupManage(t.Protocol):

    @abstractmethod
    def list_group_users(self, groupid: str):
        pass

    @abstractmethod
    def add_group_user(self, groupid: str, userid: str) -> bool:
        pass

    @abstractmethod
    def remove_group_user(self, groupid: str, userid: str):
        pass


class MagicLink(t.Protocol):
    """Issues a link logging an existing user in without credentials."""

    @abstractmethod
    def create_magic_link(
            self, email: str, redirect_uri: str, *,
            ttl: int | None = None) -> str:
        """Returns the link for the user of ``email``, leading to
        ``redirect_uri`` and valid for ``ttl`` seconds (source default
        if None).  Raises ``authsources.errors.MagicLinkError``.
        """
        pass

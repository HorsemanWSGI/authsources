from typing import TypedDict, Iterable, Iterator
from authsources import protocols
from authsources.source import Source
from authsources.identity import User, UserID
from authsources.source import SourceAction
from authsources.json import JSONSchema


class UserData(TypedDict, total=False):
    password: str


class DictUser(User):

    def __init__(self, id: UserID, data: UserData):
        self.id = id
        self.data = data


class DictSource(Source):

    def __init__(self, users: dict[str, UserData], *,
                 title: str,
                 description: str,
                 usertype: type[DictUser] = DictUser,
                 actions: Iterable[SourceAction] | None = None):
        self.users = users
        super().__init__(
            title=title,
            description=description,
            usertype=usertype,
            actions=actions,
        )


class DictAction(SourceAction):
    __toolset__ = DictSource


class Fetch(DictAction, protocols.Fetch):

    schema = None

    def get(self, uid: UserID) -> User | None:
        if userdata := self.source.users.get(uid):
            return self.source.usertype(id=uid, data=userdata)


class Search(DictAction, protocols.Search):

    schema = JSONSchema({
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "User search",
        "type": "object",
        "properties": {
            "username": {
                "type": "string",
                "description": "User username."
            },
        }
    })

    def matches(self, uid: UserID, userdata: UserData, criterions: dict):
        """Whether the user answers to all the criterions.

        ``username`` is the id, and the others are in the data. A text is
        searched anywhere in the value, in any case.
        """
        for name, wanted in criterions.items():
            if name == "password":
                return False  # It must not be guessed from here.
            value = uid if name == "username" else userdata.get(name)
            if isinstance(wanted, str) and value is not None:
                if wanted.casefold() not in str(value).casefold():
                    return False
            elif value != wanted:
                return False
        return True

    def find(self, criterions: dict) -> list[tuple[UserID, UserData]]:
        return [
            (uid, userdata) for uid, userdata in self.source.users.items()
            if self.matches(uid, userdata, criterions)]

    def count(self, criterions: dict) -> int:
        return len(self.find(criterions))

    def search(
            self, criterions: dict, index: int = 0, limit: int = 10
    ) -> Iterator[User]:
        found = self.find(criterions)[index:index+limit]
        return (
            self.source.usertype(id=uid, data=userdata)
            for uid, userdata in found)


class Login(DictAction, protocols.Challenge):

    schema = JSONSchema({
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Login",
        "type": "object",
        "properties": {
            "username": {
                "type": "string",
                "description": "User name."
            },
            "password": {
                "type": "string",
                "description": "User password"
            }
        },
        "required": ["username", "password"]
    })

    def challenge(self, credentials: dict) -> User | None:
        self.schema.validate(credentials)
        username = credentials["username"]
        password = credentials["password"]
        if username is not None:
            if userdata := self.source.users.get(username):
                if userdata['password'] == password:
                    return self.source.usertype(id=username, data=userdata)

# authsources

Where the users of an application come from: a dict, a database, a directory...
Each source only declares what it can do, such as checking a password or creating
a user. The application adapts to it, and handles all the sources the same way.

```
pip install authsources
```

It needs Python 3.11 or later, and doesn't depend on any framework.

## A source and its actions

A **protocol** is something that a source can do. An **action** does it: it
inherits from `SourceAction` and from its protocol.

```python
from authsources.identity import User
from authsources.protocols import Challenge, Fetch
from authsources.source import Source, SourceAction


class Hero(User):

    def __init__(self, id, data=None):
        self.id = id
        self.data = data


HEROES = {"ana": "secret"}


class FetchHero(SourceAction, Fetch):

    def get(self, uid):
        if uid in HEROES:
            return Hero(uid)


class Login(SourceAction, Challenge):

    def challenge(self, credentials):
        name = credentials["username"]
        if name in HEROES and HEROES[name] == credentials["password"]:
            return Hero(name)


source = Source(
    title="Heroes",
    description="Those who save the world",
    usertype=Hero,
    actions=(FetchHero, Login),
)
```

The source is made of the actions that are useful to the application, and tells
what it can do:

```python
from authsources.protocols import Create

assert Challenge in source
assert Create not in source
assert list(source) == [Fetch, Challenge]

login = source[Challenge]
assert login.challenge({"username": "ana", "password": "secret"}).id == "ana"
assert source.get(Create) is None    # source[Create] is a KeyError
```

If a method of the protocol is missing, Python refuses to create the action, and
names the method. This happens when the action is used, not when the source is
created.

A source is a `Toolset` of
[typed_toolset](https://github.com/WolfSGI/typed_toolset), and its actions are the
tools. `using` replaces an action, or adds one, in a copy of the source:

```python
class AnyCaseLogin(Login):

    def challenge(self, credentials):
        name = credentials["username"].lower()
        return super().challenge({**credentials, "username": name})


other = source.using(AnyCaseLogin)
assert other[Challenge].challenge({"username": "ANA", "password": "secret"})
assert not login.challenge({"username": "ANA", "password": "secret"})
```

An action that needs a special source, such as one with an attribute `users`, can
be restricted to it with `__toolset__ = DictSource`. Another source refuses it when
it is created, with a `TypeError`.

An action can also write its protocols by hand, with
`__protocols__ = (Challenge,)`. It then doesn't have to inherit from them, but
nothing checks its methods.

## The protocols

They are in `authsources.protocols`:

| Protocol         | Methods | |
|------------------|---------|---|
| `Preflight`      | `preflight(request)` | recognizes a user from the request alone, like a token |
| `Challenge`      | `challenge(credentials)` | checks some credentials |
| `Fetch`          | `get(uid)` | finds a user by id. `Getter` is its former name |
| `Search`         | `search(criterions, index=0, limit=10)`, `count(criterions)` | |
| `Create`         | `create(data)` | |
| `Update`         | `update(uid, data)` | |
| `Delete`         | `delete(uid)` | |
| `ChangePassword` | `change_password(userid, new_value)` | |
| `MagicLink`      | `create_magic_link(email, redirect_uri, *, ttl=None)` | a link that logs in without a password |
| `Groups`         | `list_groups()`, `list_user_groups(userid)` | |
| `GroupCreate`    | `create_group(data, parent)` | |
| `GroupDelete`    | `delete_group(group_id)` | |
| `GroupManage`    | `list_group_users(groupid)`, `add_group_user(groupid, userid)`, `remove_group_user(groupid, userid)` | |

An application can have its own. Its methods are only checked if they are
abstract:

```python
from abc import abstractmethod
from typing import Protocol


class Rename(Protocol):

    @abstractmethod
    def rename(self, uid, name) -> bool: ...
```

`authsources.errors` has the errors that an action raises whatever its backend,
such as `Refused`, and `UserExists` that inherits from it.

## Bindings and `deferred`

A source is created with the application, but often needs something from the
current request. `bind` returns a copy of the source that has it, and
`@deferred` tells what an action takes from it:

```python
from authsources.source import deferred


class SQLAction(SourceAction):

    @deferred
    def sqlsession(self, bindings):
        return bindings["request"]["sqlsession"]


class SQLFetch(SQLAction, Fetch):

    def get(self, uid):
        return self.sqlsession.get(uid)


users = Source(
    title="SQL", description="", usertype=Hero, actions=(SQLFetch,))

request = {"sqlsession": {"bob": Hero("bob")}}    # that of your framework
bound = users.bind(request=request)
assert bound[Fetch].get("bob").id == "bob"
```

- The value is computed when it is first used, and the action keeps it. An action
  that doesn't need it doesn't compute it.
- `source[Fetch]` creates an action each time: the value is not shared with the
  others.
- A binding of the same name replaces it, which is practical in a test:

  ```python
  users.bind(sqlsession={"bob": Hero("bob")})[Fetch].get("bob")
  ```
- The function can't be `async`: its coroutine could only be awaited once.

All the bindings are also in `self.source.bindings`. They are read-only.

## The schema of an action

An action can describe what it expects, with a JSON schema. The application
makes a form of it, without knowing the source:

```python
from authsources.json import JSONSchema


class CreateHero(SQLAction, Create):

    @deferred
    def schema(self, bindings):
        return JSONSchema({
            "type": "object",
            "properties": {
                "username": {"type": "string"},
                "group": {"enum": sorted(self.sqlsession)},
            },
            "required": ["username", "group"],
        })

    def create(self, data):
        self.schema.validate(data)
        self.sqlsession[data["username"]] = Hero(data["username"])


users = Source(
    title="SQL", description="", usertype=Hero, actions=(CreateHero,))
bound = users.bind(sqlsession={"admin": None, "staff": None})

if Create in bound:
    create = bound[Create]
    assert create.schema["properties"]["group"]["enum"] == ["admin", "staff"]
    create.create({"username": "ana", "group": "staff"})
```

Here the choices come from the bindings. A schema that is always the same is
simply `schema = JSONSchema({...})`. It is `None` for an action without one.

`validate` raises `authsources.json.ValidationErrors`, with all the errors. The
application or the action has to call it.

**An action that has a schema answers to only one protocol.** With `Create` and
`Update` on the same class, nothing would tell which of them the schema is for:
write two actions, that can share a base class.

## Checking before acting

A schema can't tell that a name is already taken: only the source knows. An action
can answer with `check`, that takes the same arguments as its method. It raises
`Refused`, with a message for each field, and a form can show them at their place:

```python
from authsources.errors import Refused


class CheckedCreateHero(CreateHero):

    def check(self, data):
        if data["username"] in self.sqlsession:
            raise Refused({"username": "This name is already taken."})


users = Source(
    title="SQL", description="", usertype=Hero, actions=(CheckedCreateHero,))
create = users.bind(sqlsession={"admin": None})[Create]

try:
    create.check({"username": "admin", "group": "admin"})
except Refused as refused:
    assert refused.errors == {"username": "This name is already taken."}
```

For an `Update`, it is `check(uid, data)`. All the actions have a `check`, and it
refuses nothing by default: the application can call it without knowing the source.

- **It helps a form, and guarantees nothing.** The action doesn't call it, and can
  still refuse: somebody may take the name in between. It can raise `Refused` too.
- **An action that has a `check` answers to only one protocol**, as with a schema.
- A `Challenge` should not have one: it would tell which accounts exist.

## `DictSource`

A source in memory, for the tests and the examples: its passwords are not hashed.

```python
from authsources.protocols import Search
from authsources.sources import mapping

staff = mapping.DictSource(
    {
        "ana": {"password": "secret", "email": "ana@example.com"},
        "bob": {"password": "secret", "email": "bob@example.com"},
    },
    title="Staff", description="Those who work here",
    actions=(mapping.Login, mapping.Fetch, mapping.Search))

search = staff[Search]
assert [user.id for user in search.search({"username": "A"})] == ["ana"]
assert search.count({"email": "example.com"}) == 2
```

A search needs all its criterions. `username` is the id, and the others are in the
data of the user. A text is searched anywhere in the value, in any case. Without
any criterion, everyone is found.

## `Authenticator`

`authsources.authenticator` has the base class of what a framework provides to
log in with several sources: `challenge`, `identify`, `remember` and `forget`.
`challenge` returns the id of the source that knows the credentials, with the
user, or `(None, None)`.

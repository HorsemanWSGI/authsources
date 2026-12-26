import abc
import typing as t
from copy import copy
from authsources.identity import User, UserID
from authsources.json import JSONSchema
from collections.abc import Hashable, MutableSet


T = t.TypeVar("T")


class deferred(t.Generic[T]):
    """A value of an action, computed from the bindings when it is first used::

        class SQLAction(SourceAction):

            @deferred
            def sqlsession(self, bindings) -> Session:
                return bindings["request"].get(Session)

    A binding of the same name is used instead, if there is one:
    ``source.bind(sqlsession=...)``. The action keeps the value.
    """

    def __init__(self, func: t.Callable[[t.Any, t.Mapping], T]):
        self.func = func
        self.name = func.__name__
        self.__doc__ = func.__doc__

    def __set_name__(self, owner: type, name: str):
        self.name = name

    @t.overload
    def __get__(self, action: None, owner: type) -> t.Self: ...

    @t.overload
    def __get__(self, action: t.Any, owner: type) -> T: ...

    def __get__(self, action, owner):
        if action is None:
            return self
        bindings = action.source.bindings
        if self.name in bindings:
            value = bindings[self.name]
        else:
            value = self.func(action, bindings)
        # There is no `__set__`: next time, this one is found first.
        action.__dict__[self.name] = value
        return value


def find_protocols(action: type) -> t.Iterator[type]:
    """The protocols of the bases of an action, in order."""
    for base in action.__bases__:
        if issubclass(base, SourceAction):
            yield from getattr(base, "__protocols__", ())
        else:
            for cls in base.__mro__:
                if t.Protocol in cls.__bases__:
                    yield cls


class SourceAction:
    """What a source can do. It inherits from the protocols that it answers to::

        class Login(SourceAction, Challenge):

            def challenge(self, credentials): ...

    ``__protocols__`` is deduced from them, unless the class has its own.
    """
    __protocols__: t.ClassVar[t.Iterable[type]]

    source: 'Source'
    schema: JSONSchema | deferred[JSONSchema] | None = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if "__protocols__" not in cls.__dict__:
            # Without any, the source refuses the action, as it has none.
            if protocols := tuple(dict.fromkeys(find_protocols(cls))):
                cls.__protocols__ = protocols

    def __init__(self, source: "Source"):
        self.source = source


class Source:
    title: str
    description: str
    usertype: type[User]
    _actions: dict[type[SourceAction], SourceAction]

    def __init__(self, *,
                 title,
                 description,
                 usertype,
                 actions: t.Iterable[SourceAction] | None = None,
                 bindings: t.Mapping | None = None
                 ):
        self.title = title
        self.description = description
        self.usertype = usertype
        self.bindings = bindings if bindings is not None else {}
        self._actions = {}
        if actions:
            for action in actions:
                for protocol in action.__protocols__:
                    self._actions[protocol] = action

    def get(self, type_: type[SourceAction]):
        if (action := self._actions.get(type_)) is not None:
            return action(self)

    def __getitem__(self, type_: type[SourceAction]) -> SourceAction:
        action = self._actions[type_]
        return action(self)

    def __contains__(self, type_: type[SourceAction]) -> bool:
        return type_ in self._actions

    def __iter__(self):
        return iter(self._actions)

    def bind(self, **bindings):
        bound = copy(self)
        bound.bindings = {**bound.bindings, **bindings}
        return bound

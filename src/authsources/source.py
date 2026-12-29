import typing as t
from authsources.identity import User
from authsources.json import JSONSchema
from typed_toolset import Tool, Toolset, deferred


__all__ = ("Source", "SourceAction", "deferred")


class SourceAction(Tool["Source"]):
    """What a source can do. It inherits from the protocols that it answers to::

        class Login(SourceAction, Challenge):

            def challenge(self, credentials): ...

    ``__protocols__`` is deduced from them, unless the class has its own.
    """
    schema: JSONSchema | deferred[JSONSchema] | None = None

    @property
    def source(self) -> t.Any:
        return self.toolset

    def check(self, *args, **kwargs) -> None:
        """Raises ``authsources.errors.Refused`` if the action would refuse
        these arguments: they are those of its method.

        Nothing is refused by default.
        """


class Source(Toolset):
    title: str
    description: str
    usertype: type[User]

    def __init__(self, *,
                 title,
                 description,
                 usertype,
                 actions: t.Iterable[type[SourceAction]] | None = None,
                 bindings: t.Mapping | None = None
                 ):
        super().__init__(actions or (), bindings)
        self.title = title
        self.description = description
        self.usertype = usertype

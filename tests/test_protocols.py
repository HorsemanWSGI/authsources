import inspect
import pytest
from typing import Protocol
from authsources import protocols
from authsources.protocols import Challenge, Create, Fetch, Getter
from authsources.source import Source, SourceAction


class Get(SourceAction, Fetch):

    def get(self, uid):
        return uid


class OldLogin(SourceAction):
    """As they were written before."""
    __protocols__ = (Challenge,)

    def challenge(self, credentials):
        return credentials


def source_of(*actions):
    return Source(title="", description="", usertype=object, actions=actions)


def test_protocols_are_deduced():
    assert Get.__protocols__ == (Fetch,)
    source = source_of(Get)
    assert list(source) == [Fetch]
    assert Getter in source
    assert Challenge not in source
    assert source[Fetch].get("bob") == "bob"


def test_protocol_first():
    class First(Fetch, SourceAction):

        def get(self, uid):
            return self.source.bindings["prefix"] + uid

    source = source_of(First).bind(prefix="-")
    assert First.__protocols__ == (Fetch,)
    # Twice: a protocol replaces `__init__` the first time.
    assert source[Fetch].get("bob") == source[Fetch].get("bob") == "-bob"


def test_inherited_action_keeps_its_protocols():
    class Other(Get):
        pass

    class OtherLogin(OldLogin):
        pass

    class Both(OldLogin, Get):
        pass

    class More(OldLogin, Fetch):

        def get(self, uid):
            return uid

    assert Other.__protocols__ == (Fetch,)
    assert OtherLogin.__protocols__ == (Challenge,)
    assert Both.__protocols__ == More.__protocols__ == (Challenge, Fetch)


def test_written_protocols_come_first():
    class OnlyFetch(SourceAction, Fetch, Challenge):
        __protocols__ = (Fetch,)

        def get(self, uid):
            return uid

        def challenge(self, credentials):
            pass

    class Other(OnlyFetch):
        pass

    assert OnlyFetch.__protocols__ == Other.__protocols__ == (Fetch,)


def test_protocol_of_the_application():
    class Rename(Fetch, Protocol):

        def rename(self, uid, name):
            pass

    class Action(SourceAction, Rename):

        def get(self, uid):
            pass

    assert Action.__protocols__ == (Rename, Fetch)


def test_missing_method():
    class Forgotten(SourceAction, Create):
        pass

    with pytest.raises(TypeError, match="create"):
        source_of(Forgotten)[Create]


def test_every_method_is_needed():
    for protocol in vars(protocols).values():
        if (inspect.isclass(protocol) and Protocol in protocol.__bases__
                and protocol is not protocols.RequestProtocol):
            methods = {
                name for name, value in vars(protocol).items()
                if inspect.isfunction(value) and not name.startswith("_")}
            assert methods == protocol.__abstractmethods__


def test_action_without_a_protocol():
    class Base(SourceAction):
        pass

    with pytest.raises(AttributeError, match="__protocols__"):
        source_of(Base)

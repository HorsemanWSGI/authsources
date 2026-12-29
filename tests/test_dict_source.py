import pytest
from authsources import protocols
from authsources.source import Source
from authsources.sources.mapping import (
    DictSource, DictUser, Login, Search)


def test_dict_source_base():
    source = DictSource(
        users={
            "test": {
                "password": "test"
            },
        },
        title="test",
        description="Test of DictSource",
    )
    assert source.users == {
        "test": {
            "password": "test"
        },
    }
    assert source.usertype is DictUser


def test_dict_source_bindings():
    source = DictSource(
        users={
            "test": {
                "password": "test"
            },
        },
        title="test",
        description="Test of DictSource",
    )
    assert source.bindings == {}

    bound = source.bind(request="Whatever")
    assert source.bindings == {}
    assert bound.bindings == {"request": "Whatever"}
    assert bound.users is source.users


def test_dict_source_actions():
    source = DictSource(
        users={
            "test": {
                "password": "test"
            },
        },
        title="test",
        description="Test of DictSource",
        actions=(Login,)
    )
    action = source.get(protocols.Challenge)
    assert isinstance(action, Login)

    action = source.get(protocols.Getter)
    assert action is None


def test_actions_need_a_dict_source():
    with pytest.raises(TypeError, match="Login is for DictSource, not Source"):
        Source(
            title="", description="", usertype=DictUser, actions=(Login,))


@pytest.fixture
def search():
    return DictSource(
        users={
            "ana": {"password": "secret", "email": "Ana@example.com"},
            "bob": {"password": "secret", "email": "bob@example.com"},
            "Anatole": {"password": "secret", "age": 42},
            42: {"password": "secret"},
        },
        title="test",
        description="Test of DictSource",
        actions=(Search,)
    )[protocols.Search]


@pytest.mark.parametrize("criterions, expected", (
    ({}, ["ana", "bob", "Anatole", 42]),
    ({"username": ""}, ["ana", "bob", "Anatole", 42]),
    ({"username": "ana"}, ["ana", "Anatole"]),
    ({"username": "BOB"}, ["bob"]),
    ({"username": "4"}, [42]),
    ({"username": "zoe"}, []),
    ({"email": "ana@"}, ["ana"]),
    ({"email": "example"}, ["ana", "bob"]),
    ({"email": "example", "username": "b"}, ["bob"]),
    ({"age": 42}, ["Anatole"]),
    ({"unknown": "a"}, []),
    ({"password": "secret"}, []),
))
def test_search(search, criterions, expected):
    assert [user.id for user in search.search(criterions)] == expected
    assert search.count(criterions) == len(expected)


def test_search_page(search):
    found = search.search({"username": "ana"}, index=1, limit=1)
    assert [user.id for user in found] == ["Anatole"]

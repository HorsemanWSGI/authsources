import pytest
from authsources.json import JSONSchema
from authsources.protocols import Create, Fetch
from authsources.source import Source, SourceAction, deferred


class DBAction(SourceAction):

    @deferred
    def db(self, bindings):
        """The database."""
        bindings["request"].append("opened")
        return {"groups": ["admin", "staff"], "bob": "Bob"}


class Get(DBAction, Fetch):

    def get(self, uid):
        return self.db.get(uid)


class Add(DBAction, Create):

    @deferred
    def schema(self, bindings):
        return JSONSchema({"enum": self.db["groups"]})

    def create(self, data):
        self.schema.validate(data)


@pytest.fixture
def source():
    return Source(
        title="", description="", usertype=object, actions=(Get, Add))


def test_computed_once_and_only_if_used(source):
    opened = []
    action = source.bind(request=opened)[Fetch]
    assert opened == []
    assert action.get("bob") == "Bob"
    assert action.get("ana") is None
    assert opened == ["opened"]


def test_each_binding_has_its_value(source):
    first, second = [], []
    source.bind(request=first)[Fetch].get("bob")
    source.bind(request=second)[Fetch].get("bob")
    assert first == second == ["opened"]


def test_binding_of_the_same_name(source):
    assert source.bind(db={"bob": "Robert"})[Fetch].get("bob") == "Robert"
    # Even an empty one.
    assert source.bind(db={}, request=None)[Fetch].get("bob") is None


def test_missing_binding(source):
    with pytest.raises(KeyError, match="request"):
        source[Fetch].get("bob")


def test_schema(source):
    schema = source.bind(request=[])[Create].schema
    assert schema == {"enum": ["admin", "staff"]}
    schema.validate("staff")


def test_on_the_class():
    assert isinstance(DBAction.db, deferred)
    assert DBAction.db.__doc__ == "The database."

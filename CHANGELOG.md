# Changelog

## 0.7a1 (unreleased)

The existing sources work without a change. It stays an alpha until
[typed_toolset](https://github.com/WolfSGI/typed_toolset) 0.1 is released.

- A `Source` is a `Toolset`, and a `SourceAction` a `Tool`: this is where
  `deferred`, `bind` and the protocols are now. `deferred` can still be imported
  from `authsources.source`.
- `source.using(Action)` gives a copy of the source with another action.
- An action can be restricted to a type of source, with `__toolset__`. Those of
  `DictSource` are.
- The bindings are read-only: `bind` again to add some.
- A type checker knows that `source[Fetch]` is a `Fetch`.

- `SourceAction.check`: tells whether an action would refuse its arguments,
  before it is used. It refuses nothing by default.
- `Refused`, in `authsources.errors`: the source refuses the data, with a message
  for each field. `UserExists` inherits from it.

## 0.6 (2026-12-27)

The existing sources work without a change, but for the search of `DictSource`.

### New

- An action inherits from its protocols: `class Login(SourceAction, Challenge)`.
  `__protocols__` is deduced from them, and a forgotten method is a `TypeError`
  when the action is used. A `__protocols__` written by hand is still accepted.
- `deferred`, in `authsources.source`: a value of an action that is computed from
  the bindings, when it is first used. It can be the `schema`.
- A README and a changelog.

### Changes

- The `Search` action of `DictSource` uses its criterions: `search` and `count`
  used to answer with every user. `username` is searched in the ids, and the
  others in the data of the users.
- The size of a page is `limit` in the `Search` protocol, instead of `size`. This
  is what the sources call it already, `DictSource` included.
- `Authenticator.challenge` returns the id of the source with the user, or
  `(None, None)`. Only the annotation changes.
- The methods of the protocols are abstract.
- `setuptools` and `wrapt` are not installed anymore: nothing used them.

## 0.5 (2026-11-12)

- The `MagicLink` protocol.
- `authsources.errors`: `UserExists` and `MagicLinkError`, whatever the source.

# Testing Rules

Adapted from the oh-my-claudecode rule templates by Yeachan Heo
(https://github.com/Yeachan-Heo/oh-my-claudecode/tree/main/templates/rules), MIT, `LICENSE-oh-my-claudecode` beside this
file. The upstream text is shortened, and its fixed numbers and orders are replaced.

`python -m unittest discover -s tests` runs the tests. They lie in `tests/`, named after the module they cover. Fixtures are
built in the test itself. Nothing measures coverage.

## What gets a test

- Logic: a branch, a loop, a parser, a path with money or access. A trivial line needs none.
- A fixed bug: the test that failed before the fix stays.
- Its edges, where they can occur: empty input, a missing value, a wrong type, the smallest and the largest value, a failure
  of something outside.
- The happy path and the error path.

There is no fixed coverage number. If the project wants one, a check command measures it.

What only a person or a real device can confirm becomes a step for them: what to do, what they should
see, and what means it failed. If the project has the skill `manual-check-steps`, write it with that.

## Proof that a test bites

A test counts once it has been seen to fail for the right reason. Either write it first and watch it fail, or break the code
on purpose afterwards. A test that fails on a missing import proves nothing about the code. Neither does one that passes
because the thing under test never ran.

## Shape

- A test runs the code the app runs. No copy of the logic inside the test, no test of a module nothing imports.
- Outside the code under test is a double. A test never reaches the network, a real account, real user data or a file outside
  its temporary folder.
- Tests do not depend on each other or on their order. A test that fails now and then is broken: fix it or remove it.
- The name of a test says which behaviour it proves.
- Parsers are tested on saved real input, with named expected values, never only "more than zero found".

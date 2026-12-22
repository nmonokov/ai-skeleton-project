---
id: T-0003
title: Store passwords as salted hashes
domain: account
kind: feature
milestone: first sale
touches: [shop/password.py, tests/test_password.py]
branch: task-0003
created: 2026-12-22T04:02:25+02:00
started: 2026-12-22T04:02:35+02:00
finished: 2026-12-22T04:02:38+02:00
---

## Goal

A stolen database does not give away the passwords.

## Context

- `shop/`

## Steps

- [x] Hash a new password
- [x] Compare a password at sign-in
- [x] Test both

## Acceptance

- [x] Two people with the same password have different hashes
- [x] A wrong password is refused

## Result

Passwords are stored as a scrypt hash with a salt of their own and compared in constant time.

Commits: task-0003 at 80389e1
Knowledge: [[account/passwords]]

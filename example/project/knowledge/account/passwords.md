---
title: Passwords
summary: How a password is stored and compared.
domain: account
owns: [password, salt]
sources: [shop/password.py]
tasks: [T-0003]
---

## What it is

The shop keeps no password, only a hash that takes long to reverse.

## How it works

`hash_password` in `shop/password.py` draws a new salt and stores it beside the hash in one text. `matches` hashes the
password typed at sign-in with the same salt and compares the two in constant time.

## Reuse

None yet.

## Decisions

- scrypt from the standard library: it needs much memory for each guess, and no package to install.
- The cost lies in `COST`. Raising it makes stored hashes unreadable, so a change needs a new format first.

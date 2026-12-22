---
title: Sign-in
summary: "How an account is created and opened, and how its password is kept."
domain: account
owns: [sign-in, password, salt]
sources: [shop/account.py]
tasks: [T-0003]
---

## What it is

An account is an address with a password. Signing in ties it to the visitor's token; the cart hangs on the same token.

## How it works

`Accounts` in `shop/account.py` creates, opens and closes. Each refusal is a `Refused` whose text the visitor reads.
`hash_password` stores salt and hash in one text, `matches` compares in constant time. After `ALLOWED_FAILURES` wrong
passwords the account is locked for `LOCK_SECONDS`.

## Reuse

A module that needs the signed-in visitor asks `Accounts.of(token)`.

## Decisions

- scrypt from the standard library: it needs much memory for each guess, and no package to install.
- The cost lies in `COST`. Raising it makes stored hashes unreadable, so a change needs a new format first.
- The lock is per account, not per computer: the shop does not store where a visitor comes from.

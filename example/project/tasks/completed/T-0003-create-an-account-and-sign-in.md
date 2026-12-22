---
id: T-0003
title: Create an account and sign in
domain: account
kind: feature
milestone: first sale
depends_on: [T-0001]
touches: [shop/account.py, shop/app.py, shop/pages.py, shop/store.py, "tests/**"]
branch: task-0003
created: 2026-12-22T10:44:54+02:00
started: 2026-12-22T10:45:18+02:00
finished: 2026-12-22T10:45:21+02:00
---

## Goal

A visitor has an account with address and password, and a stolen database does not give the password away.

## Context

- `CLAUDE.md`

## Details

| Refused because | Message |
|---|---|
| no @ or no dot behind it | This is not an email address. |
| password under 10 characters | A password needs at least 10 characters. |
| address is taken | There is an account with this address already. Sign in instead. |
| address unknown, or password wrong | Address or password is wrong. |
| five wrong passwords in a row | Too many wrong passwords. Try again in 15 minutes. |

- Passwords are hashed with scrypt from the standard library and a salt for each account.
- An unknown address takes as long to refuse as a wrong password.
- The lock counts per account, ends by itself, and holds for the right password as well.
- An address is compared in lower case and without spaces around it. The cart stays after sign-in and sign-out.

## Steps

- [x] Store accounts with hashed passwords
- [x] Sign in, sign out and count wrong passwords
- [x] One page with both forms, and the address in the head of every page

## Acceptance

- [x] Two accounts with the same password have different hashes
- [x] The answers for an unknown address and a wrong password are the same
- [x] The fifth wrong password locks the account, and 15 minutes later the right one opens it
- [x] A refused form keeps the address that was typed
- [x] By hand: the password manager of the browser offers to save the password

## Result

One page creates an account and signs in, every page shows the address and a button to sign out. Passwords are stored as scrypt hashes; five wrong ones lock the account for 15 minutes.

Commits: task-0003 at 189ec6c
Knowledge: [[account/sign-in]]

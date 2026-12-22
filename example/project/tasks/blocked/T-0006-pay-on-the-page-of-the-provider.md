---
id: T-0006
title: Pay on the page of the provider
domain: cart
kind: feature
milestone: first sale
depends_on: [T-0005]
touches: [shop/payment.py, shop/order.py, shop/app.py, shop/pages.py, shop/store.py, "tests/**"]
created: 2026-12-22T10:45:35+02:00
reason: The contract with the payment provider is not signed yet
---

## Goal

A visitor pays for the cart on the provider's page and comes back to an order that the shop has confirmed.

## Context

- [[discovery/discovery/checkout-and-payment]]: rules 4 to 9 and "Open"
- [[cart/cart]]
- [[account/sign-in]]: an order does not need an account
- `shop/app.py`: the routes

## Details

- Before paying, the visitor types name, street, postcode, town and email. All are required; the postcode has 5 digits.
- The address of an order page holds a random number, never the order's number: `/order/<24 letters and digits>`.
- Our key for the provider comes from the environment variable `SHOP_PAYMENT_KEY`. Without it the button "Pay" is off and
  the page says "Payment is not set up."
- A call to the provider ends after 10 seconds. Then the visitor stays in the cart, still holding the books, and reads "The
  payment page does not answer. Nothing was charged."

| The visitor comes back and the order is | The order page says |
|---|---|
| open | We are waiting for the payment. It reloads itself every 5 seconds. |
| paid | Thank you. Your books are on their way. |
| failed | The payment did not go through. The books are on the shelf again. |

## Steps

- [ ] Read the provider's documentation: signature, repeated messages, test cards. Correct the discovery document
- [ ] Store orders with their books, address and state
- [ ] Ask for the address and show books, postage and sum before paying
- [ ] Create the payment and send the visitor there
- [ ] Receive the provider's message, check its signature and move the order
- [ ] Make the order page for the three states

## Acceptance

- [ ] A paid order marks each copy as sold and empties the cart
- [ ] A failed payment frees the copies at once
- [ ] A message with a wrong signature is refused with 400 and changes nothing
- [ ] The same message twice leaves one paid order
- [ ] 39.99 € of books cost postage, 40.00 € do not
- [ ] The order page of another visitor cannot be found by counting numbers
- [ ] By hand: a payment with the provider's test card on a phone ends on the page of a paid order

## Progress

Nothing done yet.

---
title: Checkout and payment
summary: "What happens between a full cart and a parcel, and what the first version leaves out."
status: refined
domain: cart
tasks: [T-0005, T-0006, T-0007, T-0008]
---

## Question

What is the least a visitor needs to buy a used book here, without us handling card numbers?

## What we found

| Way to pay | Gains | Costs |
|---|---|---|
| Page of a payment provider | We never see a card number | The visitor leaves the shop for a minute |
| Card fields in our page | One page | Security audits, which a shop of this size cannot carry |
| Bank transfer | No contract | A copy stays reserved for days, and most are never paid |

We take the page of a provider. A copy can be sold only once, so the order of events matters more than the look of the
page.

## Rules

The tasks below name these rules by number.

Holding a copy:

1. A copy is held by one cart at most. First come, first served.
2. A hold lasts 20 minutes. Putting another book into the cart starts the time again for all its books.
3. A hold that is over needs no clean-up: whoever asks compares the time.
4. Going to the payment sets the hold to 30 minutes, once. We cancel a payment that takes longer.

An order:

5. An order keeps title, author and price of each book as they were at checkout. Later changes do not reach it.
6. Postage is 3.90 €. From 40.00 € of books it is free. We send only within the country.
7. An order moves through these states and never back:

| State | Comes from | The copies |
|---|---|---|
| open | the visitor goes to pay | held |
| paid | the provider reports success | sold |
| failed | the provider reports failure, or the time of rule 4 is over | free again |

8. Only the message from the provider's server changes the state. What the browser brings back is not proof.
9. The same message a second time changes nothing and sends nothing.

## Open

- Shipping abroad. The owner wants to see the first sales at home before deciding.
- How the provider signs its messages and repeats them. Nobody has read its documentation yet; T-0006 starts with that.

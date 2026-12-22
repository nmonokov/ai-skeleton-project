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

A copy can be sold once. So the order of events matters more than the look of the page: hold the copy, take the payment,
mark it as sold. If the payment fails or takes too long, the copy goes back on sale.

## Settled

- The page of a provider. No card number enters the shop.
- A copy in a cart is held for 20 minutes.

## Open

- Shipping abroad. The owner wants to see the first sales at home before deciding.
- Gift cards. See the canceled task: tax rules differ for each country.

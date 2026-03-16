# Payment FAQ

## Supported Payment Methods
We support the following payment types:

| Code | Method | Description |
|---|---|---|
| CR | Credit Card | Visa, Mastercard, Amex |
| AC | Account Credit | Pre-loaded account balance |
| ZD | Digital Wallet | UPI, Paytm, PhonePe |
| BTA | Business Travel Account | Corporate billing account |

## Partial Payments
- Partial payments are supported — pay any amount up to the order total
- The remaining balance must be paid before the order is shipped
- Multiple payment methods can be used for a single order

## Payment Security
- All card transactions are encrypted
- CVV is never stored after payment processing
- Card validation includes expiry date and CVV verification

## Payment Failures
- If payment fails, the order remains in **PENDING** status
- Inventory remains blocked for 30 minutes — retry payment within this window
- After 30 minutes, inventory is released and the order is cancelled

## Void / Refund
- Payments can be voided if the order is cancelled before shipment
- Refunds are issued to the original payment method
- See the Refund Policy for full details

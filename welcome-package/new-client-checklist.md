# New client checklist: from "yes" to first case

For Step. Use this until the online signup page is live.

## One-time Stripe setup (do this once)

- [ ] Stripe Dashboard → **Settings → Billing → Customer portal**
- [ ] Turn on **Customers can update payment methods**
- [ ] Check that **bank accounts (ACH)** and **cards** are both allowed
- [x] Portal login link (https://billing.stripe.com/p/login/4gM7sL6In13vaqggKoeUU00) is in the welcome email (Nov 24, 2026)
- [ ] Test it once in **test mode**: create a test customer with your own email, open the link, add Stripe's test bank account. Confirm ACH shows up.

## For each new practice

1. **They say yes**
   - [ ] Send the welcome email (`email-campaign/emails/template-letter-welcome.html`) with the welcome package PDF attached

2. **Their account form comes back** (page 6, or a reply with the same details)
   - [ ] Signed and dated, with pay per case or retainer chosen
   - [ ] Stripe → **Customers → Add customer**: practice name, **billing email** (exactly as on the form; the portal sign-in only works with this email), phone, shipping address
   - [ ] In the customer's description, note: "Pay per case" or "Retainer", the scanner, and "Terms signed Nov 16 2026 version"
   - [ ] Save the signed form (Dropbox → INVOICES or a client folder)

3. **They add their payment method**
   - [ ] The customer record shows a bank account or card. If nothing appears after 2 days, send a reminder with the link again
   - [ ] Email them: "Your payment method is on file. You're ready to send your first case."
   - [ ] **Retainer clients:** charge the **$2,500** deposit now. Record $2,600 of credit in your tracking sheet

4. **Scanner connected**
   - [ ] Accept their connection request in your portal (iTero, 3Shape, Medit or DS Core)

5. **First case arrives**
   - [ ] Check the scan and Rx (terms sections 2–6). If anything is missing, put it on hold and email them
   - [ ] Email "case accepted". That's when payment is taken
   - [ ] **Pay per case:** customer → **Create payment** for the case fee, **minus 15%** (first case only)
   - [ ] **Retainer:** subtract the fee from their credit. If the credit drops **below $700**, charge another **$2,500** and add $2,600
   - [ ] **Card surcharge:** look at the card on file. **Credit → add 3%**, and say so in the payment description ("includes 3% credit card surcharge"). **Debit or bank account → no surcharge**
   - [ ] Ship within 10 business days

6. **After delivery**
   - [ ] Check in a few days after seating
   - [ ] Retainer clients: send their monthly statement (cases + remaining credit)

## Good to know

- Stripe keeps their bank and card details. Never write numbers down or accept them by email or phone.
- A bank (ACH) payment takes a few business days to clear. If one is returned, the case waits and you ask for another payment method (terms section 9).
- Before charging any surcharge, make sure the card-network notice and state rules are covered (see the notes from Nov 14). Phase 2 of the signup page will handle the surcharge and retainer top-ups automatically.

# Threadly Standard Operating Procedures
**Version 1.4 | Last Updated: March 2026**

---

## Company Overview

Threadly is a curated e-commerce platform specialising in authenticated vintage and pre-loved clothing, operating primarily through our Shopify storefront. Founded in 2021, Threadly sources deadstock and second-hand garments from estate sales, wholesale liquidators, and individual sellers across the UK and US. Our mission is to make premium vintage accessible while reducing fashion waste. All items are individually graded, photographed, and listed by our in-house team before going live.

---

## Team Structure

- **Founder & CEO — Priya Nair**: Sets company strategy, manages supplier relationships, and approves returns above £150.
- **Head of Fulfilment — Marcus Webb**: Oversees the warehouse team, manages ShipStation configuration, and owns fulfilment SLA compliance.
- **Customer Success Lead — Dani Okafor**: Handles all customer-facing communication via Slack (#customer-support), processes RMAs, and maintains the Airtable CRM.
- **Tech & Ops Manager — Sam Liu**: Administers Shopify, manages Notion workspace, handles integrations, and owns the tech stack.

---

## Order Fulfilment Process

1. **Order Receipt**: New orders sync automatically from Shopify into ShipStation within 15 minutes of purchase confirmation.
2. **Pick & Grade Check**: The warehouse team locates the item by SKU in the stockroom. A secondary visual grading check is performed against the listed Grading Scale to confirm condition matches the product page.
3. **Packaging**: Items are folded in tissue paper, placed in a branded Threadly mailer, and sealed. A packing slip printed from ShipStation is included.
4. **Label Generation**: Shipping labels are generated in ShipStation. Standard orders use Royal Mail Tracked 48; express orders use Royal Mail Special Delivery.
5. **Dispatch**: Parcels are handed to the courier by 2pm Monday–Friday. Orders placed after 1pm are processed the following business day.
6. **Customer Notification**: ShipStation automatically triggers a dispatch email with tracking details to the customer.
7. **Fulfilment SLA**: All orders must be dispatched within 2 business days of payment confirmation. Any breach must be logged in Airtable and reported to Marcus Webb.

---

## Return Policy

Customers may request a return within 14 days of delivery. Items must be unworn, unaltered, and in original packaging. Return requests are submitted via the website returns portal. Dani Okafor reviews each request and issues an RMA number within 24 hours. Once the returned item is received and inspected, refunds are processed to the original payment method within 5 business days. Items returned in a condition worse than listed are subject to a restocking fee of up to 20%.

---

## Glossary

- **SKU (Stock Keeping Unit)**: A unique alphanumeric code assigned to each individual item in Threadly's inventory. Format: `TH-[CATEGORY]-[YEAR]-[SEQUENCE]` (e.g., `TH-JKT-23-0041`).
- **Dead Stock**: New-old-stock items that have never been worn or used, typically with original tags attached. Dead stock commands a price premium of 15–25% over comparable graded items.
- **Grading Scale**: Threadly's five-tier condition rating system — Excellent (E), Very Good (VG), Good (G), Fair (F), and Display Only (DO) — applied to every item before listing.
- **RMA (Return Merchandise Authorisation)**: A unique reference number issued to a customer authorising a return shipment. No return will be accepted without a valid RMA number.
- **Fulfilment SLA**: The service-level agreement requiring all paid orders to be dispatched within 2 business days. SLA performance is tracked weekly in Airtable and reviewed in Monday standups.

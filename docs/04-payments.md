# 4. Payments, receipts and corrections

Files: `gym/{models,forms,services,views,urls,tests}.py`, `gym/migrations/0004*.py`, `templates/gym/{receipt,member,members,form}.html`, `static/gym/app.js`.

Run `python manage.py migrate` and `python manage.py test gym.tests.PaymentTests`. Open a membership and record a partial cash payment, then the remainder by UPI or bank transfer with a reference. Print from the receipt screen. Repeat a submission and try exceeding the balance; check that neither creates an extra payment. To correct an entry, void it, enter a reason, and record the corrected payment if necessary. Voiding retains the entry and updates balances and reports; it does not refund money. Duplicate unreferenced cash entries are rejected; genuine equal same-day payments need different owner-assigned references. This is a ledger, not a processor, tax-invoice generator or bank reconciliation service.

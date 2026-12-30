"""Accounting export mapping for EMRS (single-brand multi-branch operational system exporting daily balanced journal summaries).
gen.py verifies every example balances."""
from decimal import Decimal as D

COA = [
    ('1110', 'Cash on hand - USD', 'asset', 'DR', False),
    ('1111', 'Cash on hand - KHR', 'asset', 'DR', False),
    ('1120', 'Bank - USD', 'asset', 'DR', False),
    ('1130', 'Bakong KHQR clearing', 'asset', 'DR', False),
    ('1200', 'Accounts receivable - event hosts', 'asset', 'DR', False),
    ('2150', 'Customer booking deposits (unearned)', 'liability', 'CR', False),
    ('2200', 'VAT output (configurable tax)', 'liability', 'CR', False),
    ('4100', 'Room & hall rental revenue', 'revenue', 'CR', False),
    ('4200', 'Snacks & catering revenue', 'revenue', 'CR', False),
    ('4300', 'AV & digital equipment revenue', 'revenue', 'CR', False),
    ('4900', 'Corporate discounts & refunds', 'revenue', 'DR', False),
    ('6400', 'Bank & KHQR merchant fees', 'expense', 'DR', False),
    ('6890', 'KHR cash rounding differences', 'expense', 'DR', False),
]
NAME = {c: n for c, n, *_ in COA}

# (code, transaction, trigger / boundary, [(side, account, amount)], note)
P = [
    ('EX-01', 'Bakong KHQR 30% booking deposit (BKG-2026-0001)',
     'bil.khqr.callback — KHQR verified, payment posted and booking confirmed in one transaction',
     [('Dr', '1130', '221.10'), ('Cr', '2150', '221.10')],
     '30% deposit on $737.00 total = $221.10 (906,510 KHR at 4,100 KHR/USD; BR-BKG-03).'),
    ('EX-02', 'Unified booking invoice issued (Hall A + Catering + AV, 10% VAT)',
     'bil.invoices.issue — invoice locked with frozen branch exchange_rate 4,100',
     [('Dr', '1200', '737.00'), ('Cr', '4100', '340.00'), ('Cr', '4200', '230.00'), ('Cr', '4300', '100.00'), ('Cr', '2200', '67.00')],
     'Room $340.00 + Pre-order catering $230.00 + AV equipment $100.00 = $670.00 + 10% VAT $67.00 = $737.00 (BR-BIL-01).'),
    ('EX-03', 'Deposit applied to unified invoice',
     'bil.invoices.issue — automatic offset of prior confirmed deposit',
     [('Dr', '2150', '221.10'), ('Cr', '1200', '221.10')],
     'Reduces AR balance from $737.00 to $515.90; no cash movement.'),
    ('EX-04', 'Mid-meeting Table QR snack reorder added to invoice (CAT-2026-0002)',
     'sup.table_hub.order_snacks + bil.invoices.recalculate — 10 Iced Lattes + 10 Water + 10% VAT',
     [('Dr', '1200', '38.50'), ('Cr', '4200', '35.00'), ('Cr', '2200', '3.50')],
     '10 x $2.50 + 10 x $1.00 = $35.00 + $3.50 VAT = $38.50 (157,850 KHR; BR-CAT-04).'),
    ('EX-05', 'Final balance settlement via Bank Transfer USD',
     'bil.payments.create — clears remaining invoice balance ($515.90 + $38.50)',
     [('Dr', '1120', '554.40'), ('Cr', '1200', '554.40')],
     'Total settled across deposit ($221.10) + balance ($554.40) = $775.50 USD.'),
    ('EX-06', 'Walk-in meeting room paid in physical Cash KHR with 100-Riel rounding',
     'bil.payments.create (CASH_KHR) — $10.01 invoice = 41,041 KHR rounded to 41,000 KHR',
     [('Dr', '1111', '10.00'), ('Dr', '6890', '0.01'), ('Cr', '1200', '10.01')],
     '41 KHR (~$0.01) sub-100 KHR cash rounding variance logged per BR-BIL-02.'),
    ('EX-07', '50% cancellation deposit refund (cancelled 30 hours before start)',
     'bil.refunds.refund_post — after two-person approval (BR-BKG-06, BR-IAM-02)',
     [('Dr', '2150', '110.55'), ('Cr', '1120', '110.55')],
     '50% of $221.10 deposit refunded; remaining $110.55 forfeited to cancellation revenue upon closure.'),
    ('EX-08', 'Corporate 10% room discount on Grand Ballroom full-day booking',
     'bil.invoices.issue — $1,050.00 base - $105.00 discount = $945.00 + $94.50 VAT',
     [('Dr', '1200', '1039.50'), ('Dr', '4900', '105.00'), ('Cr', '4100', '1050.00'), ('Cr', '2200', '94.50')],
     'Grand Ballroom full-day $1,050.00 less 10% corporate discount = $945.00 taxable + $94.50 VAT = $1,039.50.'),
]

def check():
    bad = []
    for code, _, _, lines, _ in P:
        dr = sum(D(a) for s, _, a in lines if s == 'Dr')
        cr = sum(D(a) for s, _, a in lines if s == 'Cr')
        if dr != cr:
            bad.append(f'{code}: Dr {dr} != Cr {cr}')
        for _, acct, _ in lines:
            if acct not in NAME:
                bad.append(f'{code}: unknown account {acct}')
    return bad

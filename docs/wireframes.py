"""Wireframes for EMRS (14 screens across frontend-admin and frontend-web).
Helpers shell/tbl/filters/field are provided by scripts/wire.py."""

MENU = ['Dashboard', 'Branches', 'Rooms & Halls', 'Bookings', 'Pantry Queue', 'AV Equipment', 'IT Support', 'Signage', 'Invoices & KHQR', 'Reports & BEO', 'Users & Roles', 'Settings']
BRAND = 'Mekong Pavilion · EMRS'
TOPBAR = '<span class="pill" style="background:#DBEAFE;color:#1E3A8A;font-weight:700">Branch: Phnom Penh Central (BKK1) ▾</span><span class="search">Search booking, room, host, KHQR, ticket… (Ctrl+K)</span><span class="pill">EN | ខ្មែរ</span><span class="pill">🔔 4</span><span class="pill">HQ Admin ▾</span>'

W = {}

W['login'] = """<div style="width:1200px;height:740px;background:#0F172A;display:flex;align-items:center;justify-content:center"><div class="card" style="width:400px;padding:24px">
<div style="font-weight:700;font-size:20px;color:#0F172A">🏛 Mekong Pavilion EMRS</div><div class="k" style="margin-bottom:14px">Staff Operations Console · ប្រព័ន្ធគ្រប់គ្រងការកក់បន្ទប់</div>
<div class="lbl">Email</div><div class="f" style="margin-bottom:8px">manager.pp@mekongpavilion.com.kh</div><div class="lbl">Password</div><div class="f" style="margin-bottom:8px">•••••••••••• 👁</div>
<div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:12px"><span class="k">Single-Brand Multi-Branch</span><span style="color:#0284C7">Forgot password?</span></div>
<div class="btn" style="display:block;text-align:center;margin:0">Sign In</div><div style="text-align:center;margin-top:12px" class="k">Language: <b>English</b> | ខ្មែរ</div>
<hr style="margin:14px 0;border:none;border-top:1px solid #E2E8F0"><div class="lbl">Step 2 — TOTP Authenticator (HQ Admin / Manager / Finance)</div><div class="f">4 8 2 9 1 0</div></div></div>"""

kp = ''.join(f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div><div class="k" style="color:{c}">{d}</div></div>' for k, v, c, d in [
    ("Today's Bookings", '12', '#15803D', '4 checked in · 1 ghost-released'),
    ('Room Occupancy', '78%', '#0284C7', 'Hall A + 3 rooms active'),
    ("Today's Revenue", '$2,840', '#15803D', '៛11,644,000 (@ 4,100)'),
    ('Pantry Queue', '3', '#B45309', 'Next serve: 10:00 (Hall A)'),
    ('Open IT Tickets', '1', '#B91C1C', 'TKT-0001 · SLA 02:14 left'),
    ('Signage Online', '6 / 6', '#15803D', '5 Door Tablets · 1 Lobby TV'),
])
W['dashboard'] = shell('Dashboard', 'Home › Dashboard', 'Executive & Branch Dashboard', ['+ New Booking', 'Daily BEO PDF'],
    filters('Scope: <b>Phnom Penh Central</b> (HQ: All Branches ▾)', 'Today · 30 Dec 2026', 'Currency: <b>USD + KHR</b>') +
    f'<div class="grid" style="grid-template-columns:repeat(6,1fr)">{kp}</div>' +
    '<div class="grid" style="grid-template-columns:2fr 1fr;margin-top:8px"><div class="card ph" style="height:190px">Recharts Area Chart: Revenue Breakdown (Room $1,620 · Catering $790 · AV $430)</div><div class="card"><b>Upcoming 60-Min Alerts</b><br><span class="badge" style="background:#FEF3C7;color:#92400E">09:30 Pantry</span> CAT-2026-0001 Hall A (40 pax, 4 Veg)<br><span class="badge" style="background:#DBEAFE;color:#1E3A8A">09:45 IT Check</span> Angkor Boardroom VC Bar<br><span class="badge" style="background:#FEE2E2;color:#991B1B">Live Ticket</span> TKT-2026-0001 Hall A · No Display</div></div>' +
    '<div class="grid" style="grid-template-columns:1fr 1fr;margin-top:8px"><div class="card"><b>Live Room Status</b>' +
    tbl(['Room / Hall', 'Cap', 'Status', 'Current / Next Slot'], [
        ['Grand Ballroom (Parent)', '200', '<span class="badge">Child-Locked</span>', 'Blocked by Hall A (08:00-12:00)'],
        ['↳ Hall A (Mekong Wing)', '100', '<span class="badge" style="background:#FEE2E2;color:#991B1B">Occupied</span>', 'Bayon Digital Summit (08:00-12:00)'],
        ['↳ Hall B (Tonle Wing)', '100', '<span class="badge" style="background:#DCFCE7;color:#166534">Available</span>', 'Next: 13:00 Mekong NGO Forum'],
        ['Angkor Boardroom', '16', '<span class="badge" style="background:#DCFCE7;color:#166534">Available</span>', 'Next: 10:00 Sprint Review'],
    ]) + '</div><div class="card"><b>Recent Bakong KHQR Payments</b>' +
    tbl(['Booking', 'Host', 'USD', 'KHR', 'Status'], [
        ['BKG-2026-0001', 'Sokha Chan', '$221.10', '៛906,510', '<span class="badge">Deposit Paid</span>'],
        ['BKG-2026-0002', 'Dara Pich', '$120.00', '៛492,000', '<span class="badge">Paid</span>'],
        ['CAT-2026-0002', 'Hall A QR', '$38.50', '៛157,850', '<span class="badge">Billed</span>'],
    ]) + '</div></div>')

W['calendar'] = shell('Bookings', 'Bookings › Visual Calendar & Split-Hall Grid', 'Split-Hall Schedule Grid — Wed 30 Dec 2026', ['+ New Booking', 'Daily BEO', 'Day | Week'],
    filters('Branch: <b>Phnom Penh Central</b>', 'Slots: Morning (08-12) · Afternoon (13-17) · Evening (18-22)', 'Buffers: 30m Setup/Teardown') +
    '<table><tr><th style="width:170px">Room / Hall</th><th>08:00–12:00 (Morning)</th><th>13:00–17:00 (Afternoon)</th><th>18:00–22:00 (Evening)</th></tr>' +
    '<tr><td><b>Grand Ballroom</b><br><span class="k">Parent · Cap 200</span></td><td style="background:#F1F5F9;color:#64748B">🔒 Locked by Child (Hall A)</td><td style="background:#F1F5F9;color:#64748B">🔒 Locked by Child (Hall B)</td><td style="background:#DBEAFE"><b>Gala Dinner</b> · 180 pax<br><span class="badge">Confirmed</span></td></tr>' +
    '<tr><td>↳ <b>Hall A (Mekong)</b><br><span class="k">Child · Cap 100</span></td><td style="background:#DCFCE7"><b>BKG-2026-0001 · Bayon Digital</b><br>40 pax · Checked In · ☕ + 🎥</td><td class="k">Available ($340 half-day)</td><td style="background:#F1F5F9;color:#64748B">🔒 Locked by Parent (Ballroom)</td></tr>' +
    '<tr><td>↳ <b>Hall B (Tonle)</b><br><span class="k">Child · Cap 100</span></td><td class="k">Available ($340 half-day)</td><td style="background:#FEF9C3"><b>BKG-2026-0004 · NGO Forum</b><br>75 pax · Pending KHQR</td><td style="background:#F1F5F9;color:#64748B">🔒 Locked by Parent (Ballroom)</td></tr>' +
    '<tr><td><b>Angkor Boardroom</b><br><span class="k">Meeting · Cap 16</span></td><td style="background:#DBEAFE"><b>10:00-12:00 · Sprint Review</b><br>12 pax · Confirmed (15m Ghost)</td><td style="background:#FEE2E2">🛠 Maintenance Block (13-14)</td><td class="k">Available ($35/hr)</td></tr>' +
    '<tr><td><b>Kulen Room</b><br><span class="k">Meeting · Cap 10</span></td><td style="background:#F3E8FF"><b>09:00-10:00 · Auto-Released</b><br>No check-in @ 09:15</td><td class="k">Available ($25/hr)</td><td class="k">Available ($25/hr)</td></tr></table>' +
    '<div class="card" style="margin-top:8px"><b>Redis Lock Protection:</b> Booking a child hall automatically locks the parent hall (and vice versa) including setup/teardown buffers.</div>')

W['booking_detail'] = shell('Bookings', 'Bookings › BKG-2026-0001', 'BKG-2026-0001 · Bayon Digital Q4 Summit <span class="badge" style="background:#DCFCE7;color:#166534">Checked In</span>', ['Complete', 'Generate BEO', 'Meeting Brief', 'Invoice'],
    '<div class="grid" style="grid-template-columns:repeat(5,1fr)">' +
    field('Branch & Room', 'PP Central · Hall A (100 cap)') + field('Slot & Buffers', 'Morning 08:00–12:00 (±30m)') + field('Host / Company', 'Sokha Chan · Bayon Digital') + field('Headcount / Layout', '40 pax · Classroom') + field('Exchange Rate', '4,100 KHR / USD (Frozen)') + '</div>' +
    '<div class="grid" style="grid-template-columns:2fr 1fr;margin-top:8px"><div class="card"><div class="tabs"><span class="on">Cost Summary</span><span>Catering (2)</span><span>AV Equipment (2)</span><span>Attendees</span><span>Audit History</span></div>' +
    tbl(['Stream', 'Item Description', 'Qty / Hrs', 'USD', 'KHR (@ 4,100)'], [
        ['Room', 'Hall A (Mekong Wing) — Morning Half-Day', '1 slot', '$340.00', '៛1,394,000'],
        ['Pre-Order', 'Khmer Coffee Break Set (10:00, 4 Veg)', '40 pax', '$180.00', '៛738,000'],
        ['Pre-Order', 'Seasonal Fruit Platter (10:00)', '2 trays', '$50.00', '៛205,000'],
        ['AV Add-On', '4K Video Conferencing Bar ($15/hr)', '1 × 4 hrs', '$60.00', '៛246,000'],
        ['AV Add-On', 'Wireless Lapel Microphone ($5/hr)', '2 × 4 hrs', '$40.00', '៛164,000'],
        ['Tax', 'VAT 10% (Configurable Example)', '10%', '$67.00', '៛274,700'],
        ['<b>Total</b>', '<b>Booking Total (excl. $38.50 Table QR)</b>', '—', '<b>$737.00</b>', '<b>៛3,021,700</b>'],
    ]) + '</div><div class="card"><b>Settlement & Check-In</b><br>' +
    field('30% Deposit (KHQR)', '$221.10 / ៛906,510 · PAID ✔') + field('Table QR Add-On', '$38.50 / ៛157,850 (CAT-0002)') + field('Remaining Balance', '$554.40 / ៛2,273,040') +
    '<div class="ph" style="height:85px;margin-top:8px">Check-In QR Token · Checked in 07:52</div></div></div>')

W['pantry_queue'] = shell('Pantry Queue', 'Catering › Live Pantry Prep Queue', 'Live Pantry & Catering Prep Queue — Phnom Penh Central', ['+ Manual Order', 'Menu Availability'],
    filters('Sorted by: <b>Serve Time (ASC)</b>', 'Source: All | Pre-Order | Table QR', 'Telegram Pantry Group: <b>Connected ✔</b>') +
    '<div class="grid" style="grid-template-columns:repeat(3,1fr)">' +
    '<div class="card" style="border-top:4px solid #D97706"><div style="display:flex;justify-content:space-between"><b>CAT-2026-0002</b><span class="badge" style="background:#FEE2E2;color:#991B1B">TABLE QR · NOW</span></div><div class="k">Hall A · 40 pax · BKG-2026-0001</div><hr style="margin:6px 0;border:none;border-top:1px solid #E2E8F0"><div>• 10× Iced Khmer Latte ($25.00)<br>• 10× Bottled Mineral Water ($10.00)</div><div class="k" style="margin:6px 0">Note: Less sugar for 3 lattes</div><div style="margin-top:8px"><span class="btn">Start Preparing</span> <span class="btn2">Cancel</span></div></div>' +
    '<div class="card" style="border-top:4px solid #0284C7"><div style="display:flex;justify-content:space-between"><b>CAT-2026-0001</b><span class="badge" style="background:#DBEAFE;color:#1E3A8A">PRE-ORDER · 10:00</span></div><div class="k">Hall A · 40 pax · T-30m Alert Sent 09:30 ✔</div><hr style="margin:6px 0;border:none;border-top:1px solid #E2E8F0"><div>• 40× Khmer Coffee Break Set ($180.00)<br>• 2× Seasonal Fruit Platter ($50.00)</div><div class="k" style="margin:6px 0;color:#B91C1C"><b>Dietary:</b> 4 Vegetarian, No Peanuts</div><div style="margin-top:8px"><span class="btn">Mark Delivered</span> <span class="btn2">Resend TG</span></div></div>' +
    '<div class="card" style="border-top:4px solid #16A34A"><div style="display:flex;justify-content:space-between"><b>CAT-2026-0003</b><span class="badge" style="background:#DCFCE7;color:#166534">DELIVERED · 09:00</span></div><div class="k">Angkor Boardroom · 12 pax</div><hr style="margin:6px 0;border:none;border-top:1px solid #E2E8F0"><div>• 12× Espresso & Croissant Box ($60.00)</div><div class="k" style="margin:6px 0">Delivered 08:57 by Sreyneath (Kitchen)</div></div></div>')

W['it_board'] = shell('IT Support', 'IT Support › Live Ticket Board & 15-Min Checks', 'IT Support Ticket Board & Pre-Meeting AV Checks', ['+ New Ticket', 'SLA Policies'],
    filters('Branch: <b>Phnom Penh Central</b>', 'Telegram IT Group: <b>Inline Buttons Active ✔</b>', 'SLA Target: Ack <= 3m · Resolve <= 15m') +
    '<div class="grid" style="grid-template-columns:2fr 1fr"><div class="card"><b>Live In-Room Support Tickets</b>' +
    tbl(['Ticket', 'Room', 'Issue Type', 'Source', 'Status', 'SLA Timer', 'Actions'], [
        ['TKT-2026-0001', 'Hall A', 'No Display (av_issue)', 'Table QR', '<span class="badge" style="background:#FEF3C7;color:#92400E">In Progress</span>', '02:14 left', '<span class="btn">Resolve</span>'],
        ['TKT-2026-0002', 'Angkor Room', 'Need Adapter (adapter)', 'Table QR', '<span class="badge" style="background:#FEE2E2;color:#991B1B">Open</span>', '01:40 left', '<span class="btn2">Acknowledge</span>'],
        ['TKT-2026-0003', 'Hall B', 'Wi-Fi Down (wifi)', 'Door Tablet', '<span class="badge" style="background:#DCFCE7;color:#166534">Resolved</span>', 'Met (4m)', 'View Log'],
    ]) + '</div><div class="card"><b>Upcoming 15-Min AV Tech Checks</b>' +
    tbl(['Time', 'Room', 'Equipment', 'Status'], [
        ['07:45', 'Hall A', '4K VC Bar + 2 Mics', '<span class="badge" style="background:#DCFCE7;color:#166534">Verified ✔</span>'],
        ['09:45', 'Angkor Room', '4K VC Bar + USB-C', '<span class="btn2">Verify</span>'],
    ]) + '<div class="k" style="margin-top:8px">Clicking Acknowledge / Resolved in Telegram IT group updates this board in real time.</div></div></div>')

W['public_book'] = """<div style="width:1200px;height:740px;background:#F8FAFC;padding:20px;box-sizing:border-box">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px"><div style="font-weight:700;font-size:20px;color:#0F172A">🏛 Mekong Pavilion — Book a Room or Hall · កក់បន្ទប់ប្រជុំ</div><div><span class="pill">Telegram Mini App Ready ✈</span> <span class="pill">EN | ខ្មែរ</span> <span class="pill">USD / ៛KHR</span></div></div>
<div class="grid" style="grid-template-columns:repeat(5,1fr);margin-bottom:12px"><div class="card" style="background:#DBEAFE"><b>1. Branch</b><div class="k">PP Central (BKK1)</div></div><div class="card" style="background:#DBEAFE"><b>2. Room & Slot</b><div class="k">Hall A · Morning</div></div><div class="card" style="background:#DBEAFE"><b>3. Snacks & AV</b><div class="k">Coffee Break + VC</div></div><div class="card" style="background:#0284C7;color:white"><b>4. Bakong KHQR</b><div style="font-size:11px">30% Deposit $221.10</div></div><div class="card"><b>5. Meeting Brief</b><div class="k">Map + Check-In QR</div></div></div>
<div class="grid" style="grid-template-columns:2fr 1fr"><div class="card"><b>Step 4 — Pay 30% Booking Deposit via Bakong KHQR</b><div class="grid" style="grid-template-columns:1fr 1fr;margin-top:10px"><div class="ph" style="height:260px">Dynamic Bakong KHQR<br>Mekong Pavilion Venues<br><b>$221.10 USD / ៛906,510 KHR</b><br>Expires in 14:32</div><div><div class="lbl">Currency Choice</div><div class="f" style="margin-bottom:8px">● USD ($221.10)  ○ KHR (៛906,510)</div><div class="lbl">Lead-Time Check</div><div class="k" style="color:#15803D;margin-bottom:8px">✔ All catering items meet lead_time_mins</div><div class="lbl">Split-Hall Lock</div><div class="k" style="color:#15803D;margin-bottom:12px">✔ Hall A & Grand Ballroom reserved atomically</div><div class="btn" style="display:block;text-align:center">Simulate Sandbox KHQR Payment</div></div></div></div>
<div class="card"><b>Booking Summary</b><div class="k" style="margin:6px 0">Phnom Penh Central · Hall A<br>Wed 30 Dec 2026 · 08:00–12:00 (40 pax)</div><hr style="border:none;border-top:1px solid #E2E8F0;margin:8px 0">
<div>Hall A Morning: <b>$340.00</b></div><div>Coffee Break + Fruit: <b>$230.00</b></div><div>4K VC Bar + 2 Mics: <b>$100.00</b></div><div>VAT (10%): <b>$67.00</b></div><hr style="border:none;border-top:1px solid #E2E8F0;margin:8px 0">
<div style="font-size:16px"><b>Total: $737.00</b> (៛3,021,700)</div><div style="color:#0284C7;margin-top:4px"><b>Deposit Due Now (30%): $221.10</b></div></div></div></div>"""

W['table_qr_hub'] = """<div style="width:1200px;height:740px;background:#0F172A;display:flex;align-items:center;justify-content:center;gap:24px">
<div class="card" style="width:340px;height:660px;padding:16px"><div style="display:flex;justify-content:space-between"><b>Hall A · Table Hub</b><span class="pill">EN | ខ្មែរ</span></div>
<div class="tabs" style="margin-top:10px"><span class="on">1. Wi-Fi</span><span>2. Snacks</span><span>3. Tech Help</span></div>
<div class="card" style="background:#F8FAFC;margin-top:8px"><b>Current Meeting</b><div class="k">Bayon Digital Q4 Summit<br>08:00 – 12:00 · 40 pax</div></div>
<div class="ph" style="height:220px;margin:10px 0">WIFI:T:WPA;S:MekongPavilion-BKK1;P:••••;;<br><br>Scan with iOS/Android Camera<br>for 1-Tap Guest Wi-Fi</div>
<div class="k">Fixed AV: 85" 4K Display, HDMI 2.1 & USB-C at Podium</div></div>
<div class="card" style="width:340px;height:660px;padding:16px"><div style="display:flex;justify-content:space-between"><b>Hall A · Order Snacks</b><span class="pill">Instant</span></div>
<div class="tabs" style="margin-top:10px"><span>1. Wi-Fi</span><span class="on">2. Snacks</span><span>3. Tech Help</span></div>
<div class="k" style="margin:6px 0">Delivered directly to Hall A (table_qr_enabled items)</div>
<div class="card" style="margin:6px 0"><b>Iced Khmer Latte</b> · $2.50 / ៛10,250<br><span class="k">Lead time: 10 mins</span> · Qty: <b>10</b></div>
<div class="card" style="margin:6px 0"><b>Bottled Mineral Water</b> · $1.00 / ៛4,100<br><span class="k">Lead time: 5 mins</span> · Qty: <b>10</b></div>
<div class="card" style="margin:6px 0;background:#F1F5F9"><b>Subtotal: $35.00 + $3.50 VAT = $38.50</b><br><span class="k">៛157,850 · Bill to BKG-2026-0001</span></div>
<div class="btn" style="display:block;text-align:center;margin-top:12px">Send Order to Pantry</div></div>
<div class="card" style="width:340px;height:660px;padding:16px"><div style="display:flex;justify-content:space-between"><b>Hall A · Tech Help</b><span class="pill">1-Tap IT</span></div>
<div class="tabs" style="margin-top:10px"><span>1. Wi-Fi</span><span>2. Snacks</span><span class="on">3. Tech Help</span></div>
<div class="k" style="margin:6px 0">Instantly pings Phnom Penh IT Telegram Group (SLA 3m)</div>
<div class="grid" style="grid-template-columns:1fr 1fr;gap:8px;margin-top:8px"><div class="card" style="text-align:center;background:#FEE2E2"><b>🖥 No Display</b></div><div class="card" style="text-align:center;background:#FEF3C7"><b>🎤 Audio Issue</b></div><div class="card" style="text-align:center;background:#DBEAFE"><b>🔌 Need Adapter</b></div><div class="card" style="text-align:center;background:#E0E7FF"><b>📶 Wi-Fi Down</b></div><div class="card" style="text-align:center;background:#DCFCE7;grid-column:span 2"><b>❄ AC / Lighting / Catering Issue</b></div></div>
<div class="lbl" style="margin-top:10px">Optional Note</div><div class="f">HDMI cable at podium not detecting MacBook</div>
<div class="btn" style="display:block;text-align:center;margin-top:12px;background:#DC2626">Alert IT Support Now</div></div></div>"""

W['door_tablet'] = """<div style="width:1200px;height:740px;background:#DC2626;color:white;padding:36px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between">
<div style="display:flex;justify-content:space-between;align-items:center"><div style="font-size:28px;font-weight:700">HALL A · MEKONG WING / សាល A</div><div style="font-size:24px">09:42 · Wed 30 Dec 2026</div></div>
<div style="display:flex;justify-content:space-between;align-items:center">
<div><div style="font-size:64px;font-weight:800;letter-spacing:2px">IN MEETING</div><div style="font-size:28px;margin-top:8px">Bayon Digital Q4 Summit (40 Guests)</div><div style="font-size:22px;opacity:0.9;margin-top:6px">08:00 – 12:00 · Checked In ✔ (07:52)</div>
<div style="margin-top:24px"><span style="background:white;color:#DC2626;padding:12px 24px;border-radius:8px;font-weight:700;font-size:18px">Host Check-In / Extend</span></div></div>
<div style="background:white;color:#0F172A;padding:18px;border-radius:12px;width:240px;text-align:center"><div class="ph" style="height:180px">Guest Wi-Fi QR<br>MekongPavilion-BKK1</div><div style="font-weight:700;margin-top:8px">Scan for Guest Wi-Fi</div></div></div>
<div style="background:rgba(0,0,0,0.22);padding:16px 20px;border-radius:10px;display:flex;justify-content:space-between;font-size:18px"><span><b>Next Up:</b> 13:00–17:00 · Available ($340 Half-Day)</span><span>Door Tablet Online · Battery 94% · Green=Available / Red=In Meeting</span></div></div>"""

W['lobby_signage'] = """<div style="width:1200px;height:740px;background:#0F172A;color:white;padding:28px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between">
<div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #334155;padding-bottom:14px"><div><div style="font-size:26px;font-weight:700">🏛 MEKONG PAVILION — PHNOM PENH CENTRAL (BKK1)</div><div style="color:#94A3B8">Today's Events & Room Directions · កាលវិភាគប្រជុំថ្ងៃនេះ</div></div><div style="font-size:28px;font-weight:700;color:#38BDF8">09:42 AM · 30 Dec 2026</div></div>
<div style="background:#1E293B;border-radius:10px;padding:16px"><table style="color:white;width:100%"><tr style="color:#38BDF8"><th>Time</th><th>Event / Meeting</th><th>Room / Hall</th><th>Floor</th><th>Status</th></tr>
<tr><td>08:00 – 12:00</td><td><b>Bayon Digital Q4 Summit</b></td><td>Hall A (Mekong Wing)</td><td>Level 2 → Left</td><td><span class="badge" style="background:#DC2626;color:white">In Meeting</span></td></tr>
<tr><td>10:00 – 12:00</td><td><b>Product Sprint Review</b></td><td>Angkor Boardroom</td><td>Level 3 → Right</td><td><span class="badge" style="background:#0284C7;color:white">Starting Soon</span></td></tr>
<tr><td>13:00 – 17:00</td><td><b>Mekong NGO Regional Forum</b></td><td>Hall B (Tonle Wing)</td><td>Level 2 → Right</td><td><span class="badge" style="background:#475569;color:white">Scheduled</span></td></tr>
<tr><td>18:00 – 22:00</td><td><b>Annual Partner Gala Dinner</b></td><td>Grand Ballroom (Full)</td><td>Level 2 → Main</td><td><span class="badge" style="background:#475569;color:white">Scheduled</span></td></tr></table></div>
<div style="background:#0284C7;padding:12px 18px;border-radius:8px;font-size:16px"><b>Welcome:</b> Free Guest Wi-Fi available via in-room Table QR · សូមស្វាគមន៍មកកាន់ Mekong Pavilion! Scan Table QR for Wi-Fi, Coffee & IT Support.</div></div>"""

W['invoice_khqr'] = shell('Invoices & KHQR', 'Billing › INV-2026-0001', 'Unified Invoice INV-2026-0001 <span class="badge">Partially Paid</span>', ['Generate KHQR', 'Record Cash/Bank', 'Print VAT PDF', 'Void Payment'],
    '<div class="grid" style="grid-template-columns:repeat(4,1fr)">' + field('Booking / Customer', 'BKG-2026-0001 · Bayon Digital') + field('Rate & Tax', '4,100 KHR/USD · VAT 10%') + field('Grand Total', '$775.50 / ៛3,179,550') + field('Paid / Balance', '$221.10 Paid · $554.40 Due') + '</div>' +
    '<div class="grid" style="grid-template-columns:2fr 1fr;margin-top:8px"><div class="card"><b>Itemized Lines (Room + Pre-Order + Table QR + AV)</b>' +
    tbl(['Type', 'Description', 'Qty', 'Unit USD', 'Line USD'], [
        ['Room', 'Hall A Morning Slot (08:00-12:00)', '1', '$340.00', '$340.00'],
        ['Catering', 'CAT-2026-0001 Pre-Order Coffee & Fruit', '1', '$230.00', '$230.00'],
        ['Catering', 'CAT-2026-0002 Table QR Lattes & Water', '1', '$35.00', '$35.00'],
        ['Equipment', '4K Video Bar (4h) + 2 Wireless Mics (4h)', '1', '$100.00', '$100.00'],
        ['Tax', 'VAT 10% on $705.00 Subtotal', '10%', '—', '$70.50'],
    ]) + '</div><div class="card"><b>Bakong KHQR Balance Checkout</b><div class="ph" style="height:160px;margin:8px 0">KHQR · $554.40 USD / ៛2,273,040<br>Mode: SANDBOX</div><div class="btn" style="display:block;text-align:center">Simulate KHQR Paid</div></div></div>')

W['beo_reports'] = shell('Reports & BEO', 'Reports › Analytics & Daily BEO', 'Reports, Analytics & Daily BEO Setup Sheets', ['Generate Daily BEO', 'Run Report'],
    filters('Branch: <b>Phnom Penh Central</b>', 'Date: <b>30 Dec 2026</b>', 'Format: PDF (Noto Sans Khmer) · XLSX · CSV') +
    '<div class="grid" style="grid-template-columns:1fr 1fr"><div class="card"><b>Daily BEO / Setup Sheets</b>' +
    tbl(['BEO No', 'Event Date', 'Ver', 'Status', 'Action'], [
        ['BEO-2026-0030', '30 Dec 2026', 'v2', '<span class="badge">Distributed</span>', 'Download PDF'],
        ['BEO-2026-0031', '31 Dec 2026', 'v1', '<span class="badge">Finalized</span>', 'Download PDF'],
    ]) + '</div><div class="card"><b>Report Catalog (20 Reports)</b>' +
    tbl(['ID', 'Report Name', 'Domain', 'Action'], [
        ['RPT-02', 'Room & Split-Hall Utilization', 'Operations', 'Run'],
        ['RPT-05', 'Daily Pantry Production Schedule', 'Catering', 'Run'],
        ['RPT-10', 'Support Ticket & SLA Compliance', 'IT Support', 'Run'],
        ['RPT-12', 'Bakong KHQR Reconciliation', 'Financial', 'Run'],
        ['RPT-16', 'Daily Balanced Accounting Export', 'Financial', 'Run'],
    ]) + '</div></div>')

W['branch_settings'] = shell('Branches', 'Branches › BCH-PP-01', 'Phnom Penh Central (BKK1) / សាខាភ្នំពេញកណ្តាល', ['Save Changes', 'Rotate Wi-Fi', 'Test Telegram Groups'],
    '<div class="grid" style="grid-template-columns:1fr 1fr"><div class="card"><b>Branch Profile & Exchange Rate</b>' +
    field('Branch Code & Status', 'BCH-PP-01 · Active') + field('Address & Map Pin', 'St 310, BKK1, Phnom Penh · maps.google.com/?q=...') + field('Parking Info (EN/KH)', 'Underground 40 cars free for hosts / ចំណតរថយន្តក្រោមដី ៤០ គ្រឿង') + field('Operating Hours', '07:00 – 22:00 (Asia/Phnom_Penh)') + field('Exchange Rate Override', '4,100.00000000 KHR / USD (Global: 4,100)') + '</div>' +
    '<div class="card"><b>Guest Wi-Fi & Telegram Group Routing</b>' +
    field('Guest Wi-Fi SSID', 'MekongPavilion-BKK1') + field('Guest Wi-Fi Password', '•••••••••••• (Auto-synced to Table QR & Door Tablets)') + field('Booking Alerts Group ID', '-1001928374601 (Verified ✔)') + field('Pantry Prep Group ID', '-1001928374602 (30m Alerts · Verified ✔)') + field('IT Support Group ID', '-1001928374603 (15m AV & 1-Tap Tickets · Verified ✔)') + '</div></div>')

W['roles'] = shell('Users & Roles', 'Access › Staff Users & RBAC Matrix', 'Staff Users, Branch Scoping & RBAC Matrix', ['+ Add Staff User', '+ Custom Role'],
    '<div class="card"><div class="tabs"><span class="on">RBAC Permission Matrix</span><span>Staff Users (12)</span><span>Immutable Audit Log</span></div>' +
    tbl(['Role Code', 'Scope', 'BKG', 'CAT', 'EQP', 'SUP', 'SIG', 'BIL', 'IAM / ADM'], [
        ['hq_admin', 'All Branches', 'VCRUDPXAEM', 'VCRUDPXM', 'VCRUDP', 'VCRUP', 'VCRUDPM', 'VCRUDPJRAXEM', 'Full'],
        ['branch_manager', 'Assigned Branch', 'VCRUDPXAEM', 'VCRUDPX', 'VCRUDP', 'VCRUP', 'VCRUDPM', 'VCRUDPJRAXE', 'View'],
        ['receptionist', 'Assigned Branch', 'VCRUPXE', 'VCRU', 'VCR', 'VCRU', 'VCRU', 'VCRUP', '—'],
        ['kitchen', 'Assigned Branch', 'V', 'VUP', '—', 'VP', '—', '—', '—'],
        ['it_support', 'Assigned Branch', 'V', '—', 'VCRUP', 'VUP', 'VUPM', '—', '—'],
        ['finance_officer', 'Assigned Branch', 'VE', 'V', 'V', '—', '—', 'VCRUDPJRAXE', 'View'],
    ]) + '</div>')

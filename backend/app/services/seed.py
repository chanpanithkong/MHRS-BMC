"""Idempotent Database Seeder — 2 Branches, Split Grand Ballroom + Hall A/B, 6 Roles, 12 Months Sample Data."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbac import ACTIONS, DEFAULT_RBAC_MATRIX, MODULES, ROLE_DEFINITIONS
from app.core.security import generate_secure_token, hash_password
from app.models.billing import Invoice, InvoiceItem, Payment, PaymentMethod
from app.models.bookings import Booking, BookingStatusHistory
from app.models.branches import Branch, BranchHoliday
from app.models.catering import BookingCateringItem, BookingCateringOrder, CateringItem, CateringPackage
from app.models.customers import Customer, DigitalMeetingBrief
from app.models.equipment import EquipmentItem, RoomFixedEquipment
from app.models.iam import Permission, Role, RolePermission, User
from app.models.rooms import Room, RoomLayout
from app.models.signage import SignageAnnouncement, SignageDevice
from app.models.support import SlaPolicy, SupportTicket, SupportTicketEvent
from app.models.system import (
    Currency,
    DocumentTemplate,
    ExchangeRate,
    Notification,
    NotificationTemplate,
    NumberingSequence,
    SystemSetting,
    TaxCode,
)


async def seed_database(db: AsyncSession) -> None:
    existing_branch = (await db.execute(select(Branch).limit(1))).scalar_one_or_none()
    if existing_branch:
        return

    now = datetime.now(timezone.utc)
    today = now.date()

    # 1. Currencies, Global Exchange Rate & Tax Codes
    db.add_all(
        [
            Currency(code="USD", name="US Dollar", symbol="$", decimal_places=2, is_base=True),
            Currency(code="KHR", name="Cambodian Riel", symbol="៛", decimal_places=0, is_base=False),
            ExchangeRate(from_currency="USD", to_currency="KHR", rate=Decimal("4100.00000000"), effective_date=today),
            TaxCode(code="VAT10", name_en="Cambodia Standard VAT (10%)", name_kh="អាករលើតម្លៃបន្ថែម ១០%", rate_pct=Decimal("10.0000"), is_default=True),
            TaxCode(code="EXEMPT0", name_en="Tax Exempt (0%)", name_kh="លើកលែងពន្ធ ០%", rate_pct=Decimal("0.0000"), is_default=False),
        ]
    )

    # 2. Payment Methods & System Settings
    db.add_all(
        [
            PaymentMethod(code="bakong_khqr", name_en="Bakong KHQR", name_kh="បាគង KHQR", supports_khqr=True),
            PaymentMethod(code="cash_usd", name_en="Cash (USD)", name_kh="សាច់ប្រាក់ (ដុល្លារ)", supports_khqr=False),
            PaymentMethod(code="cash_khr", name_en="Cash (KHR)", name_kh="សាច់ប្រាក់ (រៀល)", supports_khqr=False),
            PaymentMethod(code="bank_transfer", name_en="Bank Transfer (ABA / ACLEDA)", name_kh="ផ្ទេរប្រាក់តាមធនាគារ", supports_khqr=False),
            PaymentMethod(code="corporate_credit", name_en="Corporate Credit (Net 15)", name_kh="ឥណទានក្រុមហ៊ុន", supports_khqr=False),
            SystemSetting(key="brand_name", value="Mekong Pavilion Venues", description="Single-brand venue name"),
            SystemSetting(key="default_deposit_pct", value="30", description="Default public booking deposit percentage"),
            SystemSetting(key="default_ghost_release_mins", value="15", description="Minutes before auto-releasing unchecked-in meeting rooms"),
            SystemSetting(key="khqr_mode", value="sandbox", description="Bakong KHQR adapter mode (sandbox | production)"),
            SystemSetting(key="bakong_api_token", value="sandbox-secret-token", description="NBC Bakong Open API Bearer Token", is_secret=True),
            SystemSetting(key="telegram_bot_token", value="sandbox-telegram-token", description="Telegram Bot API Token", is_secret=True),
        ]
    )

    # 3. Document Numbering Sequences
    for doc_type in ("BKG", "CAT", "INV", "PAY", "REF", "TKT", "BEO", "EXP"):
        db.add(NumberingSequence(doc_type=doc_type, prefix=doc_type, year=now.year, last_number=100))

    # 4. Branches (Appendix I.1)
    pp = Branch(
        code="BCH-PP-01",
        name_en="Phnom Penh Central (BKK1)",
        name_kh="សាខាភ្នំពេញកណ្តាល (បឹងកេងកង១)",
        address_en="No. 88 Street 310, Boeung Keng Kang 1, Phnom Penh",
        address_kh="ផ្ទះលេខ ៨៨ ផ្លូវ ៣១០ សង្កាត់បឹងកេងកង១ រាជធានីភ្នំពេញ",
        phone="+855 23 998 410",
        email="bkk1@mekongpavilion.com.kh",
        map_url="https://maps.google.com/?q=11.5515,104.9225",
        parking_info_en="Basement B1–B2 parking (120 cars, complimentary 4-hour validation for event guests).",
        parking_info_kh="ចំណតរថយន្តជាន់ក្រោមដី B1-B2 (១២០ គ្រឿង ឥតគិតថ្លៃ ៤ ម៉ោង)។",
        open_time=time(7, 0),
        close_time=time(22, 0),
        exchange_rate_override=Decimal("4100.00000000"),
        wifi_ssid="MekongPavilion-BKK1",
        wifi_password="MekongBKK1@2026",
        telegram_booking_group_id="-1002026001",
        telegram_pantry_group_id="-1002026002",
        telegram_it_group_id="-1002026003",
    )
    sr = Branch(
        code="BCH-SR-01",
        name_en="Siem Reap Riverside",
        name_kh="សាខាសៀមរាបមាត់ស្ទឹង",
        address_en="Pokambor Ave, Siem Reap Riverside, Siem Reap",
        address_kh="មហាវិថីពោធិ៍កំបោរ មាត់ស្ទឹងសៀមរាប ខេត្តសៀមរាប",
        phone="+855 63 765 210",
        email="siemreap@mekongpavilion.com.kh",
        map_url="https://maps.google.com/?q=13.3633,103.8564",
        parking_info_en="Open courtyard parking (60 cars + 4 tour coaches).",
        parking_info_kh="ចំណតរថយន្តធំទូលាយ (៦០ គ្រឿង និងរថយន្តក្រុង ៤ គ្រឿង)។",
        open_time=time(7, 0),
        close_time=time(22, 0),
        exchange_rate_override=Decimal("4120.00000000"),
        wifi_ssid="MekongPavilion-SR",
        wifi_password="MekongSR@2026",
        telegram_booking_group_id="-1002026101",
        telegram_pantry_group_id="-1002026102",
        telegram_it_group_id="-1002026103",
    )
    db.add_all([pp, sr])
    await db.flush()

    db.add_all(
        [
            BranchHoliday(branch_id=None, holiday_date=date(now.year, 4, 14), name_en="Khmer New Year (Day 1)", name_kh="បុណ្យចូលឆ្នាំខ្មែរ ថ្ងៃទី១", is_closed=True),
            BranchHoliday(branch_id=None, holiday_date=date(now.year, 10, 12), name_en="Pchum Ben Day", name_kh="បុណ្យភ្ជុំបិណ្ឌ", is_closed=True),
        ]
    )

    # 5. Roles & Permissions
    role_objs: dict[str, Role] = {}
    for rd in ROLE_DEFINITIONS:
        r = Role(code=rd["code"], name=rd["name"], description=rd["description"], is_system=True)
        db.add(r)
        role_objs[rd["code"]] = r

    perm_objs: dict[tuple[str, str], Permission] = {}
    for mod in MODULES:
        for act in ACTIONS:
            p = Permission(code=f"{mod['code']}:{act}", module_code=mod["code"], action_code=act, description=f"{act.title()} {mod['name']}")
            db.add(p)
            perm_objs[(mod["code"], act)] = p
    await db.flush()

    for role_code, mod_map in DEFAULT_RBAC_MATRIX.items():
        r = role_objs[role_code]
        for mod_code, flags in mod_map.items():
            for act_code, allowed in flags.items():
                if allowed and (mod_code, act_code) in perm_objs:
                    db.add(RolePermission(role_id=r.id, permission_id=perm_objs[(mod_code, act_code)].id))

    # 6. Staff Demo Users (one per role)
    demo_pw = hash_password("Admin@12345")
    users = [
        User(email="admin@mekongpavilion.com.kh", full_name="Dara Sok (HQ Admin)", phone="+855 12 900 001", password_hash=demo_pw, role_code="hq_admin", branch_id=None, telegram_user_id="900001"),
        User(email="manager.pp@mekongpavilion.com.kh", full_name="Bopha Keo (Branch Manager)", phone="+855 12 900 002", password_hash=demo_pw, role_code="branch_manager", branch_id=pp.id, telegram_user_id="900002"),
        User(email="reception.pp@mekongpavilion.com.kh", full_name="Sreymom Lim (Receptionist)", phone="+855 12 900 003", password_hash=demo_pw, role_code="receptionist", branch_id=pp.id, telegram_user_id="900003"),
        User(email="pantry.pp@mekongpavilion.com.kh", full_name="Vichea Meas (Pantry Lead)", phone="+855 12 900 004", password_hash=demo_pw, role_code="kitchen", branch_id=pp.id, telegram_user_id="900004"),
        User(email="it.pp@mekongpavilion.com.kh", full_name="Rithy Phan (IT Support)", phone="+855 12 900 005", password_hash=demo_pw, role_code="it_support", branch_id=pp.id, telegram_user_id="900005"),
        User(email="finance.pp@mekongpavilion.com.kh", full_name="Nary Chhim (Finance Officer)", phone="+855 12 900 006", password_hash=demo_pw, role_code="finance_officer", branch_id=pp.id, telegram_user_id="900006"),
    ]
    db.add_all(users)
    await db.flush()

    # 7. Rooms & Split-Hall Hierarchy (Grand Ballroom -> Hall A, Hall B)
    ballroom = Room(
        branch_id=pp.id,
        code="PP-BALLROOM",
        name_en="Grand Ballroom (Full Hall)",
        name_kh="សាលប្រជុំធំ មេគង្គ (ពេញសាល)",
        floor="2F",
        room_type="banquet_hall",
        capacity=200,
        hourly_rate_usd=Decimal("180.00"),
        half_day_rate_usd=Decimal("640.00"),
        full_day_rate_usd=Decimal("1180.00"),
        setup_buffer_mins=30,
        teardown_buffer_mins=30,
        ghost_release_eligible=False,
        ghost_release_mins=15,
        status="available",
        qr_token="qr-pp-grand-ballroom-2026",
        amenities_json=["4K LED Wall", "Dual Stage Mics", "Acoustic Partition", "VIP Green Room", "High-Speed Wi-Fi"],
        description_en="Flagship 200-guest pillarless ballroom divisible into Hall A and Hall B.",
        description_kh="សាលប្រជុំធំគ្មានសសរសម្រាប់ភ្ញៀវ ២០០ នាក់ អាចបែងចែកជាសាល A និងសាល B។",
    )
    db.add(ballroom)
    await db.flush()

    hall_a = Room(
        branch_id=pp.id,
        parent_room_id=ballroom.id,
        code="PP-HALL-A",
        name_en="Hall A (Mekong Wing)",
        name_kh="សាល A (ស្លាបមេគង្គ)",
        floor="2F",
        room_type="split_hall",
        capacity=100,
        hourly_rate_usd=Decimal("95.00"),
        half_day_rate_usd=Decimal("340.00"),
        full_day_rate_usd=Decimal("620.00"),
        setup_buffer_mins=30,
        teardown_buffer_mins=30,
        ghost_release_eligible=False,
        ghost_release_mins=15,
        status="occupied",
        qr_token="qr-pp-hall-a-2026",
        amenities_json=["4K Laser Projector", "Wireless Mics", "USB-C Podium", "High-Speed Wi-Fi"],
        description_en="East half of Grand Ballroom ideal for 100-pax workshops and seminars.",
        description_kh="ផ្នែកខាងកើតនៃសាលប្រជុំធំ សម្រាប់សិក្ខាសាលា ១០០ នាក់។",
    )
    hall_b = Room(
        branch_id=pp.id,
        parent_room_id=ballroom.id,
        code="PP-HALL-B",
        name_en="Hall B (Tonle Wing)",
        name_kh="សាល B (ស្លាបទន្លេ)",
        floor="2F",
        room_type="split_hall",
        capacity=100,
        hourly_rate_usd=Decimal("95.00"),
        half_day_rate_usd=Decimal("340.00"),
        full_day_rate_usd=Decimal("620.00"),
        setup_buffer_mins=30,
        teardown_buffer_mins=30,
        ghost_release_eligible=False,
        ghost_release_mins=15,
        status="available",
        qr_token="qr-pp-hall-b-2026",
        amenities_json=["4K Laser Projector", "Wireless Mics", "USB-C Podium", "High-Speed Wi-Fi"],
        description_en="West half of Grand Ballroom with natural daylight and coffee foyer.",
        description_kh="ផ្នែកខាងលិចនៃសាលប្រជុំធំ មានពន្លឺធម្មជាតិ។",
    )
    angkor = Room(
        branch_id=pp.id,
        code="PP-ANGKOR",
        name_en="Angkor Executive Boardroom",
        name_kh="បន្ទប់ប្រជុំប្រតិបត្តិ អង្គរ",
        floor="3F",
        room_type="meeting_room",
        capacity=16,
        hourly_rate_usd=Decimal("45.00"),
        half_day_rate_usd=Decimal("150.00"),
        full_day_rate_usd=Decimal("280.00"),
        setup_buffer_mins=15,
        teardown_buffer_mins=15,
        ghost_release_eligible=True,
        ghost_release_mins=15,
        status="available",
        qr_token="qr-pp-angkor-2026",
        amenities_json=["85-inch 4K Display", "Poly Video Bar", "USB-C One-Cable Dock", "Espresso Bar"],
        description_en="Executive 16-seat boardroom with 15-min ghost auto-release enabled.",
        description_kh="បន្ទប់ប្រជុំថ្នាក់ដឹកនាំ ១៦ កៅអី បំពាក់អេក្រង់ 4K ៨៥ អ៊ីញ។",
    )
    kulen = Room(
        branch_id=pp.id,
        code="PP-KULEN",
        name_en="Kulen Meeting Room",
        name_kh="បន្ទប់ប្រជុំ គូលែន",
        floor="3F",
        room_type="meeting_room",
        capacity=10,
        hourly_rate_usd=Decimal("30.00"),
        half_day_rate_usd=Decimal("100.00"),
        full_day_rate_usd=Decimal("180.00"),
        setup_buffer_mins=15,
        teardown_buffer_mins=15,
        ghost_release_eligible=True,
        ghost_release_mins=15,
        status="available",
        qr_token="qr-pp-kulen-2026",
        amenities_json=["65-inch Smart TV", "Glass Whiteboard", "HDMI & USB-C", "High-Speed Wi-Fi"],
        description_en="Bright 10-seat huddle and client interview room.",
        description_kh="បន្ទប់ប្រជុំ ១០ កៅអី សម្រាប់ក្រុមការងារ។",
    )
    bayon = Room(
        branch_id=sr.id,
        code="SR-BAYON",
        name_en="Bayon Conference Hall",
        name_kh="សាលសន្និសីទ បាយ័ន",
        floor="1F",
        room_type="conference_room",
        capacity=80,
        hourly_rate_usd=Decimal("85.00"),
        half_day_rate_usd=Decimal("300.00"),
        full_day_rate_usd=Decimal("550.00"),
        setup_buffer_mins=30,
        teardown_buffer_mins=30,
        ghost_release_eligible=False,
        ghost_release_mins=15,
        status="available",
        qr_token="qr-sr-bayon-2026",
        amenities_json=["4K Projector", "Surround Audio", "Garden Terrace", "High-Speed Wi-Fi"],
        description_en="Riverside 80-guest conference hall in Siem Reap.",
        description_kh="សាលសន្និសីទមាត់ស្ទឹង ៨០ នាក់ នៅសៀមរាប។",
    )
    apsara = Room(
        branch_id=sr.id,
        code="SR-APSARA",
        name_en="Apsara Meeting Room",
        name_kh="បន្ទប់ប្រជុំ អប្សរា",
        floor="2F",
        room_type="meeting_room",
        capacity=12,
        hourly_rate_usd=Decimal("35.00"),
        half_day_rate_usd=Decimal("120.00"),
        full_day_rate_usd=Decimal("220.00"),
        setup_buffer_mins=15,
        teardown_buffer_mins=15,
        ghost_release_eligible=True,
        ghost_release_mins=15,
        status="available",
        qr_token="qr-sr-apsara-2026",
        amenities_json=["75-inch 4K Display", "Video Conf Camera", "High-Speed Wi-Fi"],
        description_en="Boutique 12-seat meeting room overlooking the Siem Reap river.",
        description_kh="បន្ទប់ប្រជុំ ១២ កៅអី មើលឃើញទេសភាពមាត់ស្ទឹង។",
    )
    db.add_all([hall_a, hall_b, angkor, kulen, bayon, apsara])
    await db.flush()

    db.add_all(
        [
            RoomLayout(room_id=hall_a.id, layout_type="theater", max_capacity=100, setup_mins_override=30),
            RoomLayout(room_id=hall_a.id, layout_type="banquet", max_capacity=80, setup_mins_override=45),
            RoomLayout(room_id=hall_a.id, layout_type="classroom", max_capacity=64, setup_mins_override=30),
            RoomLayout(room_id=angkor.id, layout_type="boardroom", max_capacity=16, setup_mins_override=15),
        ]
    )

    # 8. Catering Items & Packages
    cat_coffee = CateringItem(
        branch_id=pp.id, code="CAT-CB-01", category="coffee_break",
        name_en="Khmer Coffee Break Set", name_kh="ឈុតអាហារសម្រន់ និងកាហ្វេខ្មែរ",
        unit="per_person", unit_price_usd=Decimal("4.50"), min_qty=10, lead_time_mins=120, table_qr_enabled=False,
    )
    cat_fruit = CateringItem(
        branch_id=pp.id, code="CAT-FR-01", category="snack",
        name_en="Seasonal Fruit Platter", name_kh="ថាសផ្លែឈើតាមរដូវ",
        unit="per_tray", unit_price_usd=Decimal("25.00"), min_qty=1, lead_time_mins=60, table_qr_enabled=False,
    )
    cat_latte = CateringItem(
        branch_id=pp.id, code="CAT-DR-01", category="drink",
        name_en="Iced Khmer Latte", name_kh="កាហ្វេទឹកដោះគោទឹកកក",
        unit="per_cup", unit_price_usd=Decimal("2.50"), min_qty=1, lead_time_mins=10, table_qr_enabled=True,
    )
    cat_water = CateringItem(
        branch_id=pp.id, code="CAT-DR-02", category="drink",
        name_en="Bottled Mineral Water", name_kh="ទឹកបរិសុទ្ធដប",
        unit="per_bottle", unit_price_usd=Decimal("1.00"), min_qty=1, lead_time_mins=5, table_qr_enabled=True,
    )
    cat_pastry = CateringItem(
        branch_id=pp.id, code="CAT-SN-01", category="snack",
        name_en="Artisan Croissant & Pastry Box", name_kh="ប្រអប់នំប៉័ងគ្រូសង់",
        unit="per_tray", unit_price_usd=Decimal("18.00"), min_qty=1, lead_time_mins=15, table_qr_enabled=True,
    )
    cat_sr_coffee = CateringItem(
        branch_id=sr.id, code="CAT-SR-01", category="drink",
        name_en="Angkor Iced Coffee", name_kh="កាហ្វេអង្គរទឹកកក",
        unit="per_cup", unit_price_usd=Decimal("2.50"), min_qty=1, lead_time_mins=10, table_qr_enabled=True,
    )
    db.add_all([cat_coffee, cat_fruit, cat_latte, cat_water, cat_pastry, cat_sr_coffee])
    db.add_all(
        [
            CateringPackage(branch_id=pp.id, code="PKG-EXEC-AM", name_en="Executive Morning Coffee Break", name_kh="ឈុតអាហារសម្រន់ពេលព្រឹក", description_en="Khmer coffee, organic tea, 3 savory pastries & tropical fruit", price_per_person_usd=Decimal("6.50"), min_headcount=10, lead_time_mins=120),
            CateringPackage(branch_id=pp.id, code="PKG-FULLDAY", name_en="Full-Day Delegate Package", name_kh="ឈុតសន្និសីទពេញមួយថ្ងៃ", description_en="2 coffee breaks + Executive Khmer/Western Bento Lunch", price_per_person_usd=Decimal("18.00"), min_headcount=15, lead_time_mins=180),
        ]
    )

    # 9. Equipment Items & Fixed Room AV
    eq_vc = EquipmentItem(branch_id=pp.id, code="EQ-VC-4K", category="video_conf", name_en="4K Video Conferencing Bar", name_kh="ឧបករណ៍ប្រជុំវីដេអូ 4K", is_fixed=False, total_qty=4, hourly_fee_usd=Decimal("15.00"), requires_it_check=True)
    eq_mic = EquipmentItem(branch_id=pp.id, code="EQ-MIC-WL", category="av", name_en="Wireless Lapel Microphone", name_kh="មីក្រូហ្វូនឥតខ្សែ", is_fixed=False, total_qty=10, hourly_fee_usd=Decimal("5.00"), requires_it_check=True)
    eq_usbc = EquipmentItem(branch_id=pp.id, code="EQ-ADP-UC", category="adapter", name_en="USB-C to HDMI 4K Adapter", name_kh="ឌុយបម្លែង USB-C ទៅ HDMI", is_fixed=False, total_qty=12, hourly_fee_usd=Decimal("0.00"), requires_it_check=False)
    eq_proj = EquipmentItem(branch_id=pp.id, code="EQ-FIX-PRJ", category="av", name_en="Ceiling 4K Laser Projector", name_kh="ម៉ាស៊ីនបញ្ចាំង 4K", is_fixed=True, total_qty=4, hourly_fee_usd=Decimal("0.00"), requires_it_check=False)
    db.add_all([eq_vc, eq_mic, eq_usbc, eq_proj])
    await db.flush()
    db.add(RoomFixedEquipment(room_id=hall_a.id, equipment_item_id=eq_proj.id, qty=1))
    db.add(RoomFixedEquipment(room_id=angkor.id, equipment_item_id=eq_proj.id, qty=1))

    # 10. SLA Policies & Signage Devices
    db.add_all(
        [
            SlaPolicy(issue_type="av_issue", acknowledge_target_mins=3, resolve_target_mins=15, escalate_to_manager_mins=10),
            SlaPolicy(issue_type="wifi", acknowledge_target_mins=3, resolve_target_mins=15, escalate_to_manager_mins=10),
            SlaPolicy(issue_type="adapter", acknowledge_target_mins=5, resolve_target_mins=10, escalate_to_manager_mins=10),
            SlaPolicy(issue_type="ac_light", acknowledge_target_mins=5, resolve_target_mins=15, escalate_to_manager_mins=12),
            SlaPolicy(issue_type="catering_issue", acknowledge_target_mins=5, resolve_target_mins=15, escalate_to_manager_mins=12),
            SignageDevice(branch_id=pp.id, room_id=hall_a.id, device_name="Hall A Door iPad", device_type="door_tablet", device_token="dev-door-hall-a", status="online", last_heartbeat_at=now, battery_pct=96),
            SignageDevice(branch_id=pp.id, room_id=angkor.id, device_name="Angkor Boardroom Tablet", device_type="door_tablet", device_token="dev-door-angkor", status="online", last_heartbeat_at=now, battery_pct=92),
            SignageDevice(branch_id=pp.id, room_id=None, device_name="BKK1 Main Lobby 65-inch TV", device_type="lobby_tv", device_token="dev-lobby-pp", status="online", last_heartbeat_at=now, battery_pct=100),
            SignageDevice(branch_id=sr.id, room_id=None, device_name="Siem Reap Lobby TV", device_type="lobby_tv", device_token="dev-lobby-sr", status="online", last_heartbeat_at=now, battery_pct=100),
            SignageAnnouncement(branch_id=pp.id, title_en="Welcome to Mekong Pavilion Venues — BKK1", title_kh="សូមស្វាគមន៍មកកាន់ មេគង្គ ប៉ាវីលាន", body_en="Scan any in-room Table QR for instant Wi-Fi, coffee refills & 1-tap AV support.", body_kh="ស្កេន QR លើតុក្នុងបន្ទប់សម្រាប់ Wi-Fi អាហារសម្រន់ និងជំនួយបច្ចេកទេស។"),
            SignageAnnouncement(branch_id=sr.id, title_en="Welcome to Siem Reap Riverside Venues", title_kh="សូមស្វាគមន៍មកកាន់សាខាសៀមរាប", body_en="Complimentary valet parking & lakeside coffee terrace open daily 07:00–22:00.", body_kh="ចំណតរថយន្តឥតគិតថ្លៃ និងហាងកាហ្វេមាត់ស្ទឹងបើកជារៀងរាល់ថ្ងៃ។"),
        ]
    )

    # 11. Customers
    c1 = Customer(branch_id=pp.id, full_name="Sokha Chan", company_name="Bayon Digital Co., Ltd.", phone="+855 12 884 210", email="sokha@bayondigital.com.kh", tax_id="K002-901827364", is_vip=True, discount_pct=Decimal("5.00"))
    c2 = Customer(branch_id=pp.id, full_name="Vannak Seng", company_name="Cambodia FinTech Association", phone="+855 17 552 890", email="vannak@cfa.org.kh", tax_id="K001-552109482", is_vip=True, discount_pct=Decimal("10.00"))
    c3 = Customer(branch_id=sr.id, full_name="Channary Prak", company_name="Angkor Heritage Tours", phone="+855 89 441 200", email="events@angkorheritage.com", tax_id="K004-112094812")
    db.add_all([c1, c2, c3])
    await db.flush()

    # 12. Sample Bookings, Invoices & Payments across 6 months (so charts & reports are rich immediately)
    sample_specs = [
        (0, pp.id, hall_a.id, c1.id, "Q4 Product Strategy & Partner Summit", "morning", 40, "checked_in", Decimal("340.00"), Decimal("230.00"), Decimal("100.00"), "BKG-2026-0001"),
        (0, pp.id, angkor.id, c2.id, "FinTech Regulatory Working Group", "afternoon", 14, "confirmed", Decimal("150.00"), Decimal("45.00"), Decimal("0.00"), "BKG-2026-0002"),
        (1, pp.id, hall_b.id, c2.id, "Annual ASEAN Digital Forum", "full_day", 90, "confirmed", Decimal("620.00"), Decimal("360.00"), Decimal("120.00"), "BKG-2026-0003"),
        (0, sr.id, bayon.id, c3.id, "Siem Reap Tourism Operators Briefing", "morning", 65, "confirmed", Decimal("300.00"), Decimal("180.00"), Decimal("60.00"), "BKG-2026-0004"),
        (-15, pp.id, ballroom.id, c1.id, "Mekong Tech Awards Gala", "full_day", 180, "completed", Decimal("1180.00"), Decimal("720.00"), Decimal("180.00"), "BKG-2026-0005"),
        (-42, pp.id, hall_a.id, c2.id, "Digital Banking Workshop", "full_day", 85, "completed", Decimal("620.00"), Decimal("310.00"), Decimal("90.00"), "BKG-2026-0006"),
        (-75, sr.id, bayon.id, c3.id, "Hospitality Leadership Retreat", "full_day", 70, "completed", Decimal("550.00"), Decimal("280.00"), Decimal("75.00"), "BKG-2026-0007"),
        (-110, pp.id, ballroom.id, c2.id, "National Startup Demo Day", "full_day", 190, "completed", Decimal("1180.00"), Decimal("650.00"), Decimal("160.00"), "BKG-2026-0008"),
        (-140, pp.id, angkor.id, c1.id, "Board Quarterly Review", "morning", 15, "completed", Decimal("150.00"), Decimal("65.00"), Decimal("30.00"), "BKG-2026-0009"),
    ]

    first_bkg: Booking | None = None
    for idx, (day_off, bid, rid, cid, title, slot, pax, st, rfee, cfee, efee, bno) in enumerate(sample_specs, start=1):
        base_dt = (now + timedelta(days=day_off)).replace(hour=8 if slot != "afternoon" else 13, minute=0, second=0, microsecond=0)
        end_dt = base_dt + timedelta(hours=8 if slot == "full_day" else 4)
        ex = Decimal("4100") if bid == pp.id else Decimal("4120")
        sub = rfee + cfee + efee
        tax = (sub * Decimal("0.10")).quantize(Decimal("0.01"))
        tot = (sub + tax).quantize(Decimal("0.01"))
        dep = (tot * Decimal("0.30")).quantize(Decimal("0.01"))
        khr = (tot * ex).quantize(Decimal("1"))

        b = Booking(
            booking_no=bno,
            branch_id=bid,
            room_id=rid,
            customer_id=cid,
            layout_type="theater" if pax > 30 else "boardroom",
            event_title=title,
            slot_type=slot,
            start_time=base_dt,
            end_time=end_dt,
            effective_block_start=base_dt - timedelta(minutes=30),
            effective_block_end=end_dt + timedelta(minutes=30),
            headcount=pax,
            status=st,
            payment_status="paid" if st == "completed" else "deposit_paid",
            source_channel="public_web" if idx % 2 == 0 else "admin",
            checkin_token=f"chk-{bno.lower()}",
            checked_in_at=base_dt if st in ("checked_in", "completed") else None,
            exchange_rate=ex,
            room_fee_usd=rfee,
            catering_fee_usd=cfee,
            equipment_fee_usd=efee,
            tax_usd=tax,
            total_usd=tot,
            deposit_usd=dep,
            total_khr=khr,
            special_notes="4 Vegetarian, No Peanuts" if idx == 1 else "Standard AV setup",
        )
        db.add(b)
        await db.flush()
        if idx == 1:
            first_bkg = b

        db.add(BookingStatusHistory(booking_id=b.id, from_status="pending", to_status=st, reason="Seeded booking"))
        db.add(DigitalMeetingBrief(booking_id=b.id, share_token=f"brief-{bno.lower()}", title_en=title, title_kh=title, agenda_en="08:30 Registration • 09:00 Keynote • 10:00 Khmer Coffee Break • 12:00 Closing"))

        paid_amt = tot if st == "completed" else dep
        inv = Invoice(
            invoice_no=f"INV-2026-{idx:04d}",
            branch_id=bid,
            booking_id=b.id,
            customer_id=cid,
            tax_code="VAT10",
            exchange_rate=ex,
            subtotal_usd=sub,
            tax_usd=tax,
            total_usd=tot,
            total_khr=khr,
            paid_usd=paid_amt,
            balance_usd=(tot - paid_amt).quantize(Decimal("0.01")),
            status="paid" if paid_amt >= tot else "partially_paid",
            issued_at=base_dt,
            due_date=base_dt.date(),
        )
        db.add(inv)
        await db.flush()
        db.add(InvoiceItem(invoice_id=inv.id, source_type="room", source_id=rid, description_en=f"Venue Rental ({slot})", qty=Decimal("1"), unit_price_usd=rfee, line_total_usd=rfee))
        if cfee > 0:
            db.add(InvoiceItem(invoice_id=inv.id, source_type="catering", description_en="Coffee Break & Catering", qty=Decimal("1"), unit_price_usd=cfee, line_total_usd=cfee))
        if efee > 0:
            db.add(InvoiceItem(invoice_id=inv.id, source_type="equipment", description_en="AV & Video Conferencing Add-ons", qty=Decimal("1"), unit_price_usd=efee, line_total_usd=efee))

        db.add(
            Payment(
                payment_no=f"PAY-2026-{idx:04d}",
                branch_id=bid,
                invoice_id=inv.id,
                booking_id=b.id,
                payment_method_code="bakong_khqr" if idx % 2 == 1 else "bank_transfer",
                currency_code="USD",
                amount_tendered=paid_amt,
                exchange_rate=ex,
                amount_usd=paid_amt,
                reference_no=f"KHQR{idx:06d}",
                status="posted",
                paid_at=base_dt,
            )
        )

    # 13. Seed Active Pantry Orders & IT Support Ticket
    if first_bkg:
        co = BookingCateringOrder(
            order_no="CAT-2026-0001",
            branch_id=pp.id,
            booking_id=first_bkg.id,
            room_id=hall_a.id,
            order_source="pre_order",
            serve_time=now + timedelta(minutes=25),
            headcount=40,
            dietary_notes="4 Vegetarian, No Peanuts",
            status="preparing",
            payment_status="billed_to_booking",
            subtotal_usd=Decimal("230.00"),
            tax_usd=Decimal("23.00"),
            total_usd=Decimal("253.00"),
            pantry_alert_sent_at=now - timedelta(minutes=5),
        )
        db.add(co)
        await db.flush()
        db.add_all(
            [
                BookingCateringItem(catering_order_id=co.id, catering_item_id=cat_coffee.id, item_name_en=cat_coffee.name_en, qty=40, unit_price_usd=Decimal("4.50"), line_total_usd=Decimal("180.00")),
                BookingCateringItem(catering_order_id=co.id, catering_item_id=cat_fruit.id, item_name_en=cat_fruit.name_en, qty=2, unit_price_usd=Decimal("25.00"), line_total_usd=Decimal("50.00")),
            ]
        )

        tkt = SupportTicket(
            ticket_no="TKT-2026-0001",
            branch_id=pp.id,
            room_id=hall_a.id,
            booking_id=first_bkg.id,
            issue_type="adapter",
            priority="high",
            source="table_qr",
            description="Need extra USB-C to HDMI adapter at speaker podium",
            status="open",
        )
        db.add(tkt)
        await db.flush()
        db.add(SupportTicketEvent(ticket_id=tkt.id, event_type="created", actor_name="Guest (Table QR)", notes=tkt.description))

    # 14. Templates & Initial Notifications
    db.add_all(
        [
            NotificationTemplate(code="BOOKING_CONFIRMED", channel="telegram", subject_en="Booking Confirmed", body_en="Booking {{booking_no}} confirmed at {{room_name}}.", body_kh="ការកក់ {{booking_no}} ត្រូវបានបញ្ជាក់នៅ {{room_name}}។"),
            NotificationTemplate(code="GHOST_RELEASE", channel="telegram", subject_en="Ghost-Release Notice", body_en="Booking {{booking_no}} auto-released after 15m no-show.", body_kh="ការកក់ {{booking_no}} ត្រូវបានដោះលែងដោយស្វ័យប្រវត្តិក្រោយ ១៥ នាទី។"),
            NotificationTemplate(code="PANTRY_PREP_ALERT", channel="telegram", subject_en="30-Min Pantry Prep", body_en="Prepare {{order_no}} for {{room_name}} ({{headcount}} pax).", body_kh="រៀបចំអាហារសម្រន់ {{order_no}} សម្រាប់ {{room_name}}។"),
            DocumentTemplate(code="BEO_DAILY", name="Daily Banquet Event Order (A4)", paper_size="A4"),
            DocumentTemplate(code="INVOICE_VAT", name="Dual-Currency VAT Invoice (A4)", paper_size="A4"),
            DocumentTemplate(code="TABLE_QR_CARD", name="In-Room Table QR Tent Card (A5)", paper_size="A5"),
            Notification(branch_id=pp.id, category="catering", title="Pantry Prep: CAT-2026-0001", message="Hall A (Mekong Wing) — 40 pax Khmer Coffee Break due in 25 mins.", link_url="/pantry"),
            Notification(branch_id=pp.id, category="support", title="Tech Help: TKT-2026-0001", message="Hall A requested USB-C to HDMI adapter via Table QR.", link_url="/support"),
        ]
    )

    await db.commit()

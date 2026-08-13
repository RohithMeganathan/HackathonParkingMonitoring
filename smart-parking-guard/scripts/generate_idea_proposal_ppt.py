"""Generate Smart Parking Guard hackathon idea proposal PPT."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

OUT = Path(__file__).resolve().parents[1] / "docs" / "Smart_Parking_Guard_Idea_Proposal.pptx"

# Visual system — security ops look (navy + teal), avoid generic AI purple/cream
NAVY = RGBColor(0x0B, 0x1C, 0x2C)
NAVY_MID = RGBColor(0x12, 0x2B, 0x40)
CARD = RGBColor(0x16, 0x32, 0x4A)
TEAL = RGBColor(0x1A, 0xB8, 0xA8)
TEAL_SOFT = RGBColor(0x7D, 0xE2, 0xD8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0xB7, 0xC7, 0xD4)
AMBER = RGBColor(0xF0, 0xB4, 0x29)
DANGER = RGBColor(0xFF, 0x6B, 0x6B)


def set_run(run, text, *, size=18, bold=False, color=WHITE, font="Calibri"):
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font


def add_bg(slide, color=NAVY):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def add_accent_bar(slide):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.12), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()


def add_footer(slide, page: str):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(10), Inches(0.3))
    p = box.text_frame.paragraphs[0]
    set_run(p.add_run(), "Smart Parking Guard  ·  Hackathon Idea Proposal  ·  Confidential", size=11, color=MUTED)
    num = slide.shapes.add_textbox(Inches(12.2), Inches(7.05), Inches(0.8), Inches(0.3))
    np_ = num.text_frame.paragraphs[0]
    np_.alignment = PP_ALIGN.RIGHT
    set_run(np_.add_run(), page, size=11, color=MUTED)


def title_block(slide, eyebrow: str, title: str, subtitle: str | None = None):
    eb = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12), Inches(0.35))
    p = eb.text_frame.paragraphs[0]
    set_run(p.add_run(), eyebrow.upper(), size=12, bold=True, color=TEAL)

    t = slide.shapes.add_textbox(Inches(0.55), Inches(0.7), Inches(12), Inches(0.7))
    p = t.text_frame.paragraphs[0]
    set_run(p.add_run(), title, size=32, bold=True, color=WHITE)

    if subtitle:
        s = slide.shapes.add_textbox(Inches(0.55), Inches(1.35), Inches(12), Inches(0.45))
        p = s.text_frame.paragraphs[0]
        set_run(p.add_run(), subtitle, size=16, color=MUTED)


def bullet_card(slide, left, top, width, height, title, bullets, accent=TEAL):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = CARD
    card.line.fill.background()
    # top accent
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    box = slide.shapes.add_textbox(left + Inches(0.25), top + Inches(0.25), width - Inches(0.4), height - Inches(0.35))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    set_run(p.add_run(), title, size=16, bold=True, color=TEAL_SOFT)
    for b in bullets:
        p = tf.add_paragraph()
        p.level = 0
        set_run(p.add_run(), f"•  {b}", size=14, color=WHITE)
        p.space_before = Pt(6)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # 1. Title
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    hero = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.8), Inches(13.333), Inches(3.2))
    hero.fill.solid()
    hero.fill.fore_color.rgb = NAVY_MID
    hero.line.fill.background()

    t = s.shapes.add_textbox(Inches(0.8), Inches(2.1), Inches(11.5), Inches(0.5))
    p = t.text_frame.paragraphs[0]
    set_run(p.add_run(), "HACKATHON IDEA PROPOSAL", size=14, bold=True, color=TEAL)

    t = s.shapes.add_textbox(Inches(0.8), Inches(2.55), Inches(11.5), Inches(1))
    p = t.text_frame.paragraphs[0]
    set_run(p.add_run(), "Smart Parking Guard", size=44, bold=True, color=WHITE)

    t = s.shapes.add_textbox(Inches(0.8), Inches(3.55), Inches(11.5), Inches(0.9))
    tf = t.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    set_run(
        p.add_run(),
        "Turn existing Wi-Fi / IP cameras into an intelligent, low-cost reserved-parking security system.",
        size=18,
        color=MUTED,
    )

    t = s.shapes.add_textbox(Inches(0.8), Inches(5.4), Inches(11.5), Inches(0.8))
    tf = t.text_frame
    p = tf.paragraphs[0]
    set_run(p.add_run(), "Camera-independent  ·  AI plate recognition  ·  Real-time mobile alerts", size=14, color=TEAL_SOFT)
    p = tf.add_paragraph()
    set_run(p.add_run(), "Team submission for idea evaluation", size=13, color=MUTED)
    add_footer(s, "01")

    # 2. Agenda
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(s, "Overview", "Proposal Contents")
    items = [
        ("01", "Problem Statement"),
        ("02", "Target Users"),
        ("03", "Proposed Solution"),
        ("04", "Key Features"),
        ("05", "Expected Business Impact"),
        ("06", "High-Level Architecture"),
        ("07", "Innovation & Differentiators"),
    ]
    for i, (num, label) in enumerate(items):
        y = 1.9 + i * 0.65
        n = s.shapes.add_textbox(Inches(0.8), Inches(y), Inches(1), Inches(0.45))
        p = n.text_frame.paragraphs[0]
        set_run(p.add_run(), num, size=20, bold=True, color=TEAL)
        l = s.shapes.add_textbox(Inches(1.8), Inches(y), Inches(9), Inches(0.45))
        p = l.text_frame.paragraphs[0]
        set_run(p.add_run(), label, size=20, color=WHITE)
    add_footer(s, "02")

    # 3. Problem
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(
        s,
        "01  Problem Statement",
        "Reserved parking is still secured manually",
        "High cost, weak evidence trails, and delayed response when unauthorized vehicles occupy reserved spots.",
    )
    bullet_card(
        s,
        Inches(0.55),
        Inches(2.1),
        Inches(4.0),
        Inches(4.3),
        "Today’s pain",
        [
            "Security teams rely on guards or CCTV monitoring",
            "Hard to prove who parked and when",
            "No automatic plate verification against allowlists",
            "Repeat offenders go unnoticed",
            "New ANPR cameras are expensive to deploy",
        ],
        accent=DANGER,
    )
    bullet_card(
        s,
        Inches(4.75),
        Inches(2.1),
        Inches(4.0),
        Inches(4.3),
        "Business consequences",
        [
            "Wasted reserved capacity for VIPs / employees",
            "Higher operational staffing cost",
            "Slow incident response",
            "Poor auditability for disputes",
            "Limited scalability across campuses",
        ],
        accent=AMBER,
    )
    bullet_card(
        s,
        Inches(8.95),
        Inches(2.1),
        Inches(3.8),
        Inches(4.3),
        "Opportunity",
        [
            "Reuse cameras already installed",
            "Automate detect → verify → alert",
            "Give security a live mobile console",
            "Build evidence by default",
        ],
        accent=TEAL,
    )
    add_footer(s, "03")

    # 4. Target users
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(s, "02  Target Users", "Who benefits first")
    users = [
        ("Corporate Security Teams", ["Primary operators", "Acknowledge / resolve alerts", "Manage authorized vehicles"]),
        ("Facility / Estate Managers", ["Protect reserved zones", "Reduce parking disputes", "Track repeat violations"]),
        ("Office Parks & Campuses", ["Multi-building lots", "Executive / EV / visitor slots", "Shared security ops"]),
        ("SME / Budget Deployments", ["Cannot buy full ANPR stacks", "Need demo-to-production path", "Use existing IP cameras"]),
    ]
    for i, (title, bullets) in enumerate(users):
        col = i % 2
        row = i // 2
        left = Inches(0.55) + col * Inches(6.3)
        top = Inches(2.0) + row * Inches(2.4)
        bullet_card(s, left, top, Inches(6.0), Inches(2.2), title, bullets)
    add_footer(s, "04")

    # 5. Solution
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(
        s,
        "03  Proposed Solution",
        "AI security layer on cameras you already own",
        "Smart Parking Guard connects to Wi-Fi/IP cameras, detects vehicles in reserved zones, reads plates, checks authorization, and alerts security in real time.",
    )
    steps = [
        ("1", "Capture", "Live frames from demo / HTTP / RTSP cameras"),
        ("2", "Detect", "YOLO vehicle + plate models, zone polygons"),
        ("3", "Read", "EasyOCR normalized plate text"),
        ("4", "Verify", "Allowlist authorization + cooldown"),
        ("5", "Act", "Evidence + WebSocket + mobile alert"),
    ]
    for i, (n, h, d) in enumerate(steps):
        left = Inches(0.45) + i * Inches(2.55)
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, Inches(2.5), Inches(2.4), Inches(3.5))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD
        card.line.fill.background()
        badge = s.shapes.add_shape(MSO_SHAPE.OVAL, left + Inches(0.85), Inches(2.75), Inches(0.7), Inches(0.7))
        badge.fill.solid()
        badge.fill.fore_color.rgb = TEAL
        badge.line.fill.background()
        nb = s.shapes.add_textbox(left + Inches(0.85), Inches(2.88), Inches(0.7), Inches(0.5))
        p = nb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        set_run(p.add_run(), n, size=18, bold=True, color=NAVY)
        hb = s.shapes.add_textbox(left + Inches(0.15), Inches(3.65), Inches(2.1), Inches(0.5))
        p = hb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        set_run(p.add_run(), h, size=18, bold=True, color=WHITE)
        db = s.shapes.add_textbox(left + Inches(0.15), Inches(4.25), Inches(2.1), Inches(1.4))
        tf = db.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        set_run(p.add_run(), d, size=13, color=MUTED)
    add_footer(s, "05")

    # 6. Key features
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(s, "04  Key Features", "Security console, not a toy demo")
    feats = [
        ("Camera Independence", ["ESP32-CAM / HTTP / RTSP", "Tapo, Hikvision, Dahua ready", "Demo mode without hardware"]),
        ("Reserved-Zone Intelligence", ["Polygon parking zones", "Only in-zone vehicles processed", "Configurable per camera"]),
        ("ANPR + Authorization", ["YOLO vehicle + plate models", "EasyOCR plate reading", "Allowlist / deauthorize controls"]),
        ("Evidence & Alerts", ["Frame + plate crops stored", "Cooldown anti-spam", "Acknowledge / resolve workflow"]),
        ("Real-time Mobile Ops", ["Live monitoring overlays", "Push-style in-app banners", "Dashboard + repeat offenders"]),
        ("Ops Controls", ["JWT login", "Runtime AI thresholds", "Camera test & settings"]),
    ]
    for i, (title, bullets) in enumerate(feats):
        col = i % 3
        row = i // 3
        left = Inches(0.45) + col * Inches(4.2)
        top = Inches(2.0) + row * Inches(2.45)
        bullet_card(s, left, top, Inches(4.0), Inches(2.25), title, bullets)
    add_footer(s, "06")

    # 7. Business impact
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(s, "05  Expected Business Impact", "Lower cost, faster response, stronger accountability")
    impacts = [
        ("Cost", "Reuse existing cameras instead of buying dedicated ANPR hardware; reduce guard-hours spent on parking patrol."),
        ("Speed", "Unauthorized vehicles trigger immediate mobile alerts with plate, zone, confidence, and evidence."),
        ("Compliance", "Every violation leaves an auditable trail: detection record, images, alert status history."),
        ("Scale", "One backend + many cameras/zones; works for a single lot or multi-building campus."),
        ("Risk", "Repeat-offender visibility reduces chronic misuse of reserved / EV / executive slots."),
        ("Adoption", "Demo camera mode enables sales pilots and hackathon demos without onsite install day one."),
    ]
    for i, (h, d) in enumerate(impacts):
        col = i % 3
        row = i // 3
        left = Inches(0.45) + col * Inches(4.2)
        top = Inches(2.05) + row * Inches(2.35)
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, Inches(4.0), Inches(2.15))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD
        card.line.fill.background()
        hb = s.shapes.add_textbox(left + Inches(0.25), top + Inches(0.3), Inches(3.5), Inches(0.4))
        p = hb.text_frame.paragraphs[0]
        set_run(p.add_run(), h, size=18, bold=True, color=TEAL)
        db = s.shapes.add_textbox(left + Inches(0.25), top + Inches(0.8), Inches(3.5), Inches(1.1))
        tf = db.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        set_run(p.add_run(), d, size=14, color=WHITE)
    add_footer(s, "07")

    # 8. Architecture
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(s, "06  High-Level Architecture", "End-to-end pipeline from camera to security phone")

    layers = [
        ("Cameras", ["Demo / HTTP / RTSP", "Existing IP cameras"]),
        ("AI Backend", ["FastAPI + YOLO", "Plate model + EasyOCR", "Zones + auth + evidence"]),
        ("Data", ["SQLite / Postgres", "Evidence file store", "Alert cooldown state"]),
        ("Realtime", ["WebSocket /ws/live", "Multi-client broadcast"]),
        ("Mobile App", ["React Native CLI", "Dashboard / Live / Alerts", "Vehicles + Settings"]),
    ]
    for i, (title, bullets) in enumerate(layers):
        left = Inches(0.4) + i * Inches(2.55)
        bullet_card(s, left, Inches(2.05), Inches(2.4), Inches(3.6), title, bullets)
        if i < len(layers) - 1:
            arrow = s.shapes.add_textbox(left + Inches(2.25), Inches(3.5), Inches(0.4), Inches(0.4))
            p = arrow.text_frame.paragraphs[0]
            set_run(p.add_run(), "→", size=22, bold=True, color=TEAL)

    flow = s.shapes.add_textbox(Inches(0.55), Inches(5.9), Inches(12.2), Inches(0.7))
    tf = flow.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    set_run(
        p.add_run(),
        "Flow: Camera Online → Zone Entry → YOLO → Plate → OCR → Authorization → Evidence → Alert → Mobile Ack → History",
        size=14,
        bold=True,
        color=TEAL_SOFT,
    )
    add_footer(s, "08")

    # 9. Innovation
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    title_block(s, "07  Innovation & Differentiators", "Why this wins against generic CCTV or costly ANPR")
    diffs = [
        ("Camera-independent by design", "Works with what customers already bought — not a hardware lock-in."),
        ("Reserved-zone first", "Intelligence focused on protected polygons, not noisy full-lot surveillance."),
        ("Evidence-native alerts", "Every unauthorized event ships with images, confidence, and workflow status."),
        ("Repeat-offender awareness", "Surfaces chronic violators so security can act, not just clear one-off alerts."),
        ("Realtime mobile ops console", "Security officers get live overlays and banners — no desktop dependency."),
        ("Demo-to-deploy path", "Same pipeline runs on demo frames and production streams for fast pilots."),
    ]
    for i, (h, d) in enumerate(diffs):
        y = 1.95 + i * 0.75
        n = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(y), Inches(12.2), Inches(0.65))
        n.fill.solid()
        n.fill.fore_color.rgb = CARD
        n.line.fill.background()
        mark = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(y), Inches(0.12), Inches(0.65))
        mark.fill.solid()
        mark.fill.fore_color.rgb = TEAL
        mark.line.fill.background()
        tb = s.shapes.add_textbox(Inches(0.9), Inches(y + 0.08), Inches(11.5), Inches(0.5))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        set_run(p.add_run(), h + "  —  ", size=15, bold=True, color=WHITE)
        set_run(p.add_run(), d, size=14, color=MUTED)
    add_footer(s, "09")

    # 10. Closing
    s = prs.slides.add_slide(blank)
    add_bg(s)
    add_accent_bar(s)
    hero = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.9), Inches(13.333), Inches(3.4))
    hero.fill.solid()
    hero.fill.fore_color.rgb = NAVY_MID
    hero.line.fill.background()

    t = s.shapes.add_textbox(Inches(0.8), Inches(2.25), Inches(11.5), Inches(0.4))
    p = t.text_frame.paragraphs[0]
    set_run(p.add_run(), "CLOSING MESSAGE", size=13, bold=True, color=TEAL)

    t = s.shapes.add_textbox(Inches(0.8), Inches(2.75), Inches(11.5), Inches(1.4))
    tf = t.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    set_run(
        p.add_run(),
        "Smart Parking Guard turns existing Wi-Fi/IP cameras into an intelligent, low-cost parking security system.",
        size=26,
        bold=True,
        color=WHITE,
    )

    t = s.shapes.add_textbox(Inches(0.8), Inches(4.4), Inches(11.5), Inches(0.6))
    p = t.text_frame.paragraphs[0]
    set_run(
        p.add_run(),
        "Ready for demo: Camera → AI → Authorization → Evidence → Mobile Alert",
        size=16,
        color=TEAL_SOFT,
    )

    t = s.shapes.add_textbox(Inches(0.8), Inches(5.7), Inches(11.5), Inches(0.8))
    tf = t.text_frame
    p = tf.paragraphs[0]
    set_run(p.add_run(), "Thank you — happy to walk through architecture, live demo, and roadmap.", size=15, color=MUTED)
    p = tf.add_paragraph()
    set_run(p.add_run(), "Please reply with any clarification needed before evaluation.", size=14, color=MUTED)
    add_footer(s, "10")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()

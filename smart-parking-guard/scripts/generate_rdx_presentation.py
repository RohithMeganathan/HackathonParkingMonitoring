"""
Generate a modern hackathon PowerPoint for Team RDX — Smart Parking Guard.
Run: python scripts/generate_rdx_presentation.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "Smart_Parking_Guard_Team_RDX.pptx"

# Brand palette — dark security / tech theme
BG_DARK = RGBColor(0x0D, 0x1B, 0x2A)
BG_CARD = RGBColor(0x14, 0x2B, 0x45)
ACCENT = RGBColor(0x00, 0xE5, 0xB0)
ACCENT_2 = RGBColor(0x3B, 0x82, 0xF6)
WARN = RGBColor(0xFF, 0x6B, 0x35)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x94, 0xA3, 0xB8)
BLACK = RGBColor(0x0F, 0x17, 0x2A)


def _set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide, left, top, width, height, color: RGBColor) -> None:
    shape = slide.shapes.add_shape(1, left, top, width, height)  # MSO_SHAPE.RECTANGLE
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def _text_box(slide, left, top, width, height, text, *, size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    run = p.runs[0]
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Segoe UI"
    return box


def title_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    _set_slide_bg(slide, BG_DARK)
    _add_rect(slide, Inches(0), Inches(0), Inches(13.333), Inches(0.12), ACCENT)

    _text_box(slide, Inches(0.9), Inches(1.6), Inches(11), Inches(1.2),
              "SMART PARKING GUARD", size=44, bold=True, color=WHITE)
    _text_box(slide, Inches(0.9), Inches(2.7), Inches(11), Inches(0.8),
              "AI-Powered Parking Security — No New Cameras Needed", size=24, color=ACCENT)
    _text_box(slide, Inches(0.9), Inches(4.2), Inches(5), Inches(0.5),
              "Hackathon 2026", size=18, color=MUTED)

    _add_rect(slide, Inches(0.9), Inches(5.0), Inches(3.2), Inches(1.0), BG_CARD)
    _text_box(slide, Inches(1.1), Inches(5.15), Inches(3), Inches(0.5),
              "TEAM RDX", size=28, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)

    _text_box(slide, Inches(0.9), Inches(6.3), Inches(11), Inches(0.5),
              "Detect  →  Read Plate  →  Authorize  →  Alert Instantly", size=16, color=MUTED)


def section_slide(prs: Presentation, label: str, subtitle: str = "") -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _add_rect(slide, Inches(0), Inches(3.2), Inches(0.15), Inches(1.4), ACCENT)
    _text_box(slide, Inches(0.6), Inches(3.0), Inches(12), Inches(1.0),
              label, size=40, bold=True, color=WHITE)
    if subtitle:
        _text_box(slide, Inches(0.6), Inches(4.1), Inches(12), Inches(0.6),
                  subtitle, size=20, color=ACCENT)


def bullet_slide(prs: Presentation, title: str, bullets: list[str], *, subtitle: str = "") -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _add_rect(slide, Inches(0), Inches(0), Inches(13.333), Inches(0.08), ACCENT)

    _text_box(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
              title, size=32, bold=True, color=WHITE)
    if subtitle:
        _text_box(slide, Inches(0.7), Inches(1.15), Inches(12), Inches(0.5),
                  subtitle, size=16, color=ACCENT)

    top = Inches(1.8) if subtitle else Inches(1.5)
    box = slide.shapes.add_textbox(Inches(0.9), top, Inches(11.5), Inches(5.2))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        clean = line.lstrip("• ").lstrip("0123456789. ")
        is_bullet = line.startswith("•") or (len(line) > 2 and line[0].isdigit() and line[1] in ".)")
        p.text = ("  •  " if is_bullet else "") + clean
        p.space_after = Pt(10)
        p.level = 0
        for run in p.runs:
            run.font.size = Pt(20 if is_bullet else 18)
            run.font.color.rgb = WHITE if is_bullet else MUTED
            run.font.name = "Segoe UI"
            if not is_bullet and line.isupper():
                run.font.bold = True
                run.font.color.rgb = ACCENT


def stats_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _text_box(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
              "Impact at a Glance", size=32, bold=True, color=WHITE)

    cards = [
        ("$0", "Extra camera cost", "Reuse any Android phone as IP Webcam"),
        ("~5 sec", "Detection cycle", "Live scan → plate read → alert"),
        ("100%", "Evidence saved", "Photo + plate stored per incident"),
    ]
    for i, (big, label, desc) in enumerate(cards):
        left = Inches(0.7 + i * 4.1)
        _add_rect(slide, left, Inches(1.8), Inches(3.7), Inches(4.5), BG_CARD)
        _add_rect(slide, left, Inches(1.8), Inches(3.7), Inches(0.08), ACCENT)
        _text_box(slide, left + Inches(0.3), Inches(2.2), Inches(3.2), Inches(0.9),
                  big, size=40, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
        _text_box(slide, left + Inches(0.3), Inches(3.2), Inches(3.2), Inches(0.5),
                  label, size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        _text_box(slide, left + Inches(0.25), Inches(3.9), Inches(3.3), Inches(1.5),
                  desc, size=14, color=MUTED, align=PP_ALIGN.CENTER)


def pipeline_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _text_box(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
              "How It Works — AI Pipeline", size=32, bold=True, color=WHITE)

    steps = [
        ("1", "Camera", "IP Webcam\nsnapshot"),
        ("2", "Detect", "YOLO finds\nvehicle"),
        ("3", "Plate", "Plate YOLO +\nOCR read"),
        ("4", "Validate", "Indian plate\n+ consensus"),
        ("5", "Check", "Match vehicle\nregistry"),
        ("6", "Alert", "Mobile app\nnotification"),
    ]
    for i, (num, title, desc) in enumerate(steps):
        left = Inches(0.5 + i * 2.1)
        _add_rect(slide, left, Inches(2.0), Inches(1.9), Inches(3.8), BG_CARD)
        _text_box(slide, left + Inches(0.15), Inches(2.2), Inches(0.6), Inches(0.5),
                  num, size=22, bold=True, color=ACCENT_2)
        _text_box(slide, left + Inches(0.15), Inches(2.8), Inches(1.6), Inches(0.5),
                  title, size=18, bold=True, color=WHITE)
        _text_box(slide, left + Inches(0.15), Inches(3.5), Inches(1.6), Inches(1.2),
                  desc, size=14, color=MUTED)

    _text_box(slide, Inches(0.7), Inches(6.2), Inches(12), Inches(0.5),
              "Runs every 5 seconds  •  3-frame consensus before alert  •  Evidence photo saved", size=14, color=ACCENT)


def tech_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _text_box(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
              "Technology Stack", size=32, bold=True, color=WHITE)

    cols = [
        ("AI / Computer Vision", ["YOLO11 — vehicle detection", "License Plate YOLO", "EasyOCR + OpenCV", "Indian plate validation"]),
        ("Backend", ["Python 3.11 + FastAPI", "WebSocket live events", "JWT authentication", "SQL Server database"]),
        ("Mobile", ["React Native app", "Live monitoring screen", "Alerts + vehicle registry", "Real-time push via WS"]),
    ]
    for i, (heading, items) in enumerate(cols):
        left = Inches(0.7 + i * 4.1)
        _add_rect(slide, left, Inches(1.5), Inches(3.8), Inches(5.0), BG_CARD)
        _text_box(slide, left + Inches(0.2), Inches(1.7), Inches(3.4), Inches(0.5),
                  heading, size=18, bold=True, color=ACCENT)
        box = slide.shapes.add_textbox(left + Inches(0.2), Inches(2.3), Inches(3.4), Inches(3.8))
        tf = box.text_frame
        for j, item in enumerate(items):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            p.text = "•  " + item
            p.space_after = Pt(8)
            for run in p.runs:
                run.font.size = Pt(16)
                run.font.color.rgb = WHITE
                run.font.name = "Segoe UI"


def demo_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _text_box(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
              "Live Demo Flow", size=32, bold=True, color=WHITE)
    _text_box(slide, Inches(0.7), Inches(1.1), Inches(12), Inches(0.4),
              "What judges will see in 2 minutes", size=16, color=ACCENT)

    steps = [
        "Mount Android phone (IP Webcam) facing parking spot",
        "Backend scans frame every 5 seconds automatically",
        "Unauthorized bike/car enters — YOLO detects vehicle",
        "Plate read: e.g. TN 50 AK 4747 — not in registry",
        "Alert appears on mobile app with photo + plate number",
        "Guard taps Acknowledge → Resolve after verification",
    ]
    for i, step in enumerate(steps):
        y = Inches(1.7 + i * 0.85)
        _add_rect(slide, Inches(0.7), y, Inches(0.45), Inches(0.45), ACCENT if i < 5 else WARN)
        _text_box(slide, Inches(0.78), y + Inches(0.02), Inches(0.4), Inches(0.4),
                  str(i + 1), size=16, bold=True, color=BLACK, align=PP_ALIGN.CENTER)
        _text_box(slide, Inches(1.35), y + Inches(0.05), Inches(11), Inches(0.5),
                  step, size=18, color=WHITE)


def team_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _text_box(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
              "Team RDX", size=36, bold=True, color=WHITE)
    _text_box(slide, Inches(0.7), Inches(1.1), Inches(12), Inches(0.4),
              "Building practical AI security for real-world parking", size=16, color=MUTED)

    roles = [
        ("AI & Backend", "YOLO pipeline, OCR, FastAPI, live worker"),
        ("Mobile App", "React Native — alerts, live monitor, vehicles"),
        ("Database & DevOps", "SQL Server, evidence storage, deployment"),
        ("Integration", "IP Webcam, WebSocket, end-to-end testing"),
    ]
    for i, (role, desc) in enumerate(roles):
        col, row = i % 2, i // 2
        left = Inches(0.7 + col * 6.2)
        top = Inches(1.8 + row * 2.4)
        _add_rect(slide, left, top, Inches(5.8), Inches(2.0), BG_CARD)
        _text_box(slide, left + Inches(0.25), top + Inches(0.2), Inches(5.3), Inches(0.5),
                  role, size=20, bold=True, color=ACCENT)
        _text_box(slide, left + Inches(0.25), top + Inches(0.75), Inches(5.3), Inches(1.0),
                  desc, size=15, color=WHITE)


def thank_you_slide(prs: Presentation) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_bg(slide, BG_DARK)
    _add_rect(slide, Inches(0), Inches(0), Inches(13.333), Inches(0.12), ACCENT)
    _text_box(slide, Inches(0), Inches(2.5), Inches(13.333), Inches(1.0),
              "Thank You!", size=48, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    _text_box(slide, Inches(0), Inches(3.6), Inches(13.333), Inches(0.6),
              "Smart Parking Guard  •  Team RDX", size=24, color=ACCENT, align=PP_ALIGN.CENTER)
    _text_box(slide, Inches(0), Inches(4.8), Inches(13.333), Inches(0.5),
              "Questions?", size=20, color=MUTED, align=PP_ALIGN.CENTER)
    _text_box(slide, Inches(0), Inches(5.6), Inches(13.333), Inches(0.8),
              "GitHub: smart-parking-guard  |  API Docs: :8080/docs  |  Live Demo Ready", size=14, color=MUTED, align=PP_ALIGN.CENTER)


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    title_slide(prs)

    section_slide(prs, "THE PROBLEM", "Why parking security needs AI")
    bullet_slide(prs, "Pain Points Today", [
        "Security guards cannot watch multiple cameras 24/7",
        "Unauthorized vehicles park in reserved / private spots",
        "Manual number-plate checks are slow and unreliable",
        "New CCTV systems cost lakhs — budgets are limited",
        "By the time someone notices, the vehicle may already be gone",
    ], subtitle="Apartments • Offices • Campuses • Gated communities")

    section_slide(prs, "OUR SOLUTION", "Smart Parking Guard by Team RDX")
    bullet_slide(prs, "What We Built", [
        "Turn any Wi-Fi camera or old Android phone into an AI parking guard",
        "Automatically detect vehicles and read Indian license plates",
        "Check plates against an authorized vehicle database",
        "Send instant alerts to the security guard's mobile app",
        "Save photo evidence for every detection — full audit trail",
    ], subtitle="Zero new CCTV hardware  •  Works with IP Webcam")

    stats_slide(prs)
    pipeline_slide(prs)
    tech_slide(prs)

    section_slide(prs, "MOBILE APP", "Security guard command center")
    bullet_slide(prs, "App Screens", [
        "Dashboard — live stats, unauthorized vehicle count",
        "Live Monitor — camera feed with vehicle detection overlay",
        "Alerts — filter Active / Acknowledged / Resolved incidents",
        "Vehicles — register authorized plates (owner, type)",
        "Settings — adjust AI thresholds without code changes",
    ])

    section_slide(prs, "INNOVATION", "What makes Team RDX different")
    bullet_slide(prs, "Key Innovations", [
        "Reuse existing cameras — Android phone + IP Webcam app",
        "Dual YOLO models — separate vehicle and plate detection",
        "Indian plate intelligence — validates TN, KA, MH formats + OCR repair",
        "Multi-pass OCR — 4 image variants, vote on best read",
        "3-frame consensus — ignores single blurry misreads",
        "Smart dedup — same vehicle won't create 4 different alerts",
    ])

    demo_slide(prs)

    bullet_slide(prs, "Results & Validation", [
        "Fully working end-to-end prototype — backend + mobile + database",
        "Real-time detection from live IP Webcam feed",
        "Indian plates: TN 50 AK 4747, KA 01 AB 1234 tested successfully",
        "29 automated backend tests passing",
        "Evidence images stored in SQL Server per detection",
    ], subtitle="Ready for live hackathon demo")

    bullet_slide(prs, "Future Roadmap", [
        "Fine-tuned ANPR model for Indian plates",
        "Multi-camera support for large parking lots",
        "Push notifications (FCM) when app is closed",
        "Web admin dashboard for facility managers",
        "Entry/exit logging and parking duration analytics",
        "Cloud deployment on Azure / AWS",
    ])

    team_slide(prs)
    thank_you_slide(prs)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT))
    print(f"Wrote {OUTPUT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()

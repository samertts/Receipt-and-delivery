"""Arabic PDF receipts for BLS-Track specimen shipments.

The document is a printable custody record, not a substitute for a handwritten
signature or physical institutional stamp.
"""
from __future__ import annotations

import io
import os
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import arabic_reshaper
import qrcode
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A5, A6
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

try:
    BAGHDAD_TZ = ZoneInfo("Asia/Baghdad")
except ZoneInfoNotFoundError:  # minimal containers may omit the system tz database
    BAGHDAD_TZ = timezone(timedelta(hours=3))
FONT_NAME = "BLSReceiptArabic"
BOLD_FONT_NAME = "BLSReceiptArabicBold"


def _register_arabic_fonts() -> None:
    if FONT_NAME in pdfmetrics.getRegisteredFontNames():
        return
    configured = os.environ.get("BLS_ARABIC_FONT", "").strip()
    bold_configured = os.environ.get("BLS_ARABIC_BOLD_FONT", "").strip()
    candidates = [
        configured,
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
    ]
    font_path = next((p for p in candidates if p and Path(p).is_file()), None)
    if not font_path:
        raise RuntimeError(
            "Arabic PDF font is not installed. Install fonts-dejavu-core or set BLS_ARABIC_FONT."
        )
    pdfmetrics.registerFont(TTFont(FONT_NAME, font_path))
    bold_candidates = [
        bold_configured,
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/tahomabd.ttf",
    ]
    bold_path = next((p for p in bold_candidates if p and Path(p).is_file()), None)
    pdfmetrics.registerFont(TTFont(BOLD_FONT_NAME, bold_path or font_path))


def _rtl(value: Any) -> str:
    raw = escape(str(value if value is not None else ""), quote=True)
    try:
        return get_display(arabic_reshaper.reshape(raw))
    except (ValueError, TypeError):
        return raw


def _paragraph(value: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(_rtl(value), style)


def _format_datetime(value: str | datetime | None) -> str:
    if not value:
        return "غير مسجل"
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo("UTC"))
    return parsed.astimezone(BAGHDAD_TZ).strftime("%Y-%m-%d %H:%M")


def _logo_path(storage_root: str | Path, logo_key: str | None) -> Path | None:
    if not logo_key:
        return None
    root = (Path(storage_root).resolve() / "organization-logos").resolve()
    candidate = (Path(storage_root).resolve() / logo_key).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def _image(path: Path | None, width: float = 18 * mm, height: float = 18 * mm):
    if not path:
        return ""
    try:
        return RLImage(str(path), width=width, height=height, kind="proportional")
    except (OSError, ValueError):
        return ""


def generate_shipment_receipt_pdf(
    *,
    shipment: dict[str, Any],
    sender: dict[str, Any],
    receiver: dict[str, Any],
    dispatched_by: dict[str, Any] | None,
    received_by: dict[str, Any] | None,
    items: list[dict[str, Any]],
    storage_root: str | Path,
    paper_size: str = "a5",
) -> bytes:
    """Render a multi-page PDF, preserving readable type and real signature space."""
    _register_arabic_fonts()
    normalized_size = str(paper_size or "a5").lower()
    if normalized_size not in {"a5", "a6", "thermal80"}:
        raise ValueError("Unsupported paper size")
    if normalized_size == "a5":
        page_size = A5
        margin = 8 * mm
        base_font = 8
        title_font = 14
    elif normalized_size == "a6":
        page_size = A6
        margin = 5 * mm
        base_font = 6.5
        title_font = 10
    else:
        page_size = (80 * mm, 210 * mm)
        margin = 4 * mm
        base_font = 6
        title_font = 9

    styles = {
        "title": ParagraphStyle(
            "BLSReceiptTitle", fontName=BOLD_FONT_NAME, fontSize=title_font,
            leading=title_font + 3, alignment=TA_CENTER,
            textColor=colors.HexColor("#143B63"), spaceAfter=2 * mm,
        ),
        "subtitle": ParagraphStyle(
            "BLSReceiptSubtitle", fontName=FONT_NAME, fontSize=base_font,
            leading=base_font + 2, alignment=TA_CENTER, textColor=colors.HexColor("#475569"),
        ),
        "body": ParagraphStyle(
            "BLSReceiptBody", fontName=FONT_NAME, fontSize=base_font,
            leading=base_font + 2, alignment=TA_RIGHT,
        ),
        "body_bold": ParagraphStyle(
            "BLSReceiptBodyBold", fontName=BOLD_FONT_NAME, fontSize=base_font,
            leading=base_font + 2, alignment=TA_RIGHT,
        ),
        "small": ParagraphStyle(
            "BLSReceiptSmall", fontName=FONT_NAME, fontSize=max(5.5, base_font - 1),
            leading=max(7, base_font + 1), alignment=TA_RIGHT,
            textColor=colors.HexColor("#475569"),
        ),
        "table": ParagraphStyle(
            "BLSReceiptTable", fontName=FONT_NAME, fontSize=max(5.5, base_font - 0.5),
            leading=max(7, base_font + 1), alignment=TA_CENTER,
        ),
        "table_bold": ParagraphStyle(
            "BLSReceiptTableBold", fontName=BOLD_FONT_NAME, fontSize=max(5.5, base_font - 0.5),
            leading=max(7, base_font + 1), alignment=TA_CENTER,
        ),
        "signature": ParagraphStyle(
            "BLSReceiptSignature", fontName=FONT_NAME, fontSize=base_font,
            leading=base_font + 3, alignment=TA_RIGHT,
        ),
        "footer": ParagraphStyle(
            "BLSReceiptFooter", fontName=FONT_NAME, fontSize=5.5,
            leading=7, alignment=TA_CENTER, textColor=colors.HexColor("#64748B"),
        ),
    }

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=page_size,
        rightMargin=margin, leftMargin=margin,
        topMargin=margin, bottomMargin=margin + 4 * mm,
        title=f"وصل تسليم واستلام مختبري {shipment.get('shipment_no', '')}",
        author="BLS-Track",
    )
    story: list[Any] = []

    sender_logo = _image(_logo_path(storage_root, sender.get("logo_path")))
    receiver_logo = _image(_logo_path(storage_root, receiver.get("logo_path")))
    header_data = [[
        sender_logo,
        _paragraph("دائرة الصحة / نظام تتبع العينات المختبرية", styles["subtitle"]),
        receiver_logo,
    ]]
    header = Table(header_data, colWidths=[22 * mm, doc.width - 44 * mm, 22 * mm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
    ]))
    story.extend([
        header,
        _paragraph("وصل تسليم واستلام عينات مختبرية", styles["title"]),
        _paragraph(f"رقم الوصل: {shipment.get('shipment_no', '')}", styles["body_bold"]),
        Spacer(1, 2 * mm),
    ])

    status_names = {
        "dispatched": "مرسلة",
        "partially_received": "استلام جزئي",
        "received": "مستلمة",
        "exception": "استثناء",
        "cancelled": "ملغاة",
    }
    meta_rows = [
        [
            _paragraph("حالة الشحنة", styles["body_bold"]),
            _paragraph(status_names.get(shipment.get("status", ""), shipment.get("status", "")), styles["body"]),
            _paragraph("وقت الإرسال", styles["body_bold"]),
            _paragraph(_format_datetime(shipment.get("dispatched_at")), styles["body"]),
        ],
        [
            _paragraph("المؤسسة المسلِّمة", styles["body_bold"]),
            _paragraph(sender.get("name", ""), styles["body"]),
            _paragraph("المؤسسة المستلِمة", styles["body_bold"]),
            _paragraph(receiver.get("name", ""), styles["body"]),
        ],
        [
            _paragraph("المسؤول عن التسليم", styles["body_bold"]),
            _paragraph((dispatched_by or {}).get("full_name", "غير مسجل"), styles["body"]),
            _paragraph("المسؤول عن الاستلام", styles["body_bold"]),
            _paragraph((received_by or {}).get("full_name", "لم يسجل الاستلام بعد"), styles["body"]),
        ],
        [
            _paragraph("وقت الاستلام", styles["body_bold"]),
            _paragraph(_format_datetime(shipment.get("received_at")), styles["body"]),
            _paragraph("الناقل", styles["body_bold"]),
            _paragraph(shipment.get("courier_name") or "غير محدد", styles["body"]),
        ],
        [
            _paragraph("ختم الحاوية", styles["body_bold"]),
            _paragraph(shipment.get("seal_code") or "غير مسجل", styles["body"]),
            _paragraph("وسيلة النقل", styles["body_bold"]),
            _paragraph(shipment.get("transport_mode") or "غير محددة", styles["body"]),
        ],
        [
            _paragraph("حرارة الإرسال °C", styles["body_bold"]),
            _paragraph(shipment.get("temperature_at_dispatch_c") if shipment.get("temperature_at_dispatch_c") is not None else "غير مسجلة", styles["body"]),
            _paragraph("حرارة الاستلام °C", styles["body_bold"]),
            _paragraph(shipment.get("temperature_at_receipt_c") if shipment.get("temperature_at_receipt_c") is not None else "غير مسجلة", styles["body"]),
        ],
    ]
    meta = Table(meta_rows, colWidths=[doc.width * 0.19, doc.width * 0.31, doc.width * 0.19, doc.width * 0.31])
    meta.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5 * mm),
    ]))
    story.extend([meta, Spacer(1, 3 * mm), _paragraph("تفاصيل العينات ضمن الشحنة", styles["body_bold"]), Spacer(1, 1 * mm)])

    columns = [doc.width * 0.28, doc.width * 0.18, doc.width * 0.19, doc.width * 0.27, doc.width * 0.08]
    table_rows = [[
        _paragraph("حالة وبيانات الاستلام", styles["table_bold"]),
        _paragraph("المستلم", styles["table_bold"]),
        _paragraph("نوع العينة", styles["table_bold"]),
        _paragraph("رقم العينة", styles["table_bold"]),
        _paragraph("ت", styles["table_bold"]),
    ]]
    outcome_names = {
        "pending": "لم تستلم",
        "received": "مستلمة",
        "damaged": "متضررة / حجر",
        "quarantined": "محجورة / إحالة للمختبر",
        "rejected": "مرفوضة مختبرياً",
        "missing": "مفقودة",
    }
    counts = {key: 0 for key in outcome_names}
    for index, item in enumerate(items, start=1):
        state = item.get("receipt_status", "pending")
        counts[state] = counts.get(state, 0) + 1
        details = [outcome_names.get(state, state)]
        received_at = item.get("received_at")
        if received_at:
            details.append(f"وقت الاستلام: {_format_datetime(received_at)}")
        temperature = item.get("receipt_temperature_c")
        if temperature is not None:
            details.append(f"الحرارة: {temperature} °C")
        note = item.get("exception_reason") or item.get("condition_note")
        if note:
            details.append(str(note))
        table_rows.append([
            _paragraph(" | ".join(details), styles["table"]),
            _paragraph(item.get("received_by") or "—", styles["table"]),
            _paragraph(item.get("specimen_type", "غير محدد"), styles["table"]),
            _paragraph(item.get("specimen_no", ""), styles["table"]),
            _paragraph(index, styles["table"]),
        ])
    if len(table_rows) == 1:
        table_rows.append([_paragraph("لا توجد تفاصيل", styles["table"])] * 5)
    specimen_table = Table(table_rows, colWidths=columns, repeatRows=1, hAlign="RIGHT")
    specimen_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1.5 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 1.4 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.4 * mm),
    ]))
    story.append(specimen_table)
    summary_text = (
        f"الإجمالي: {len(items)}  |  مستلمة: {counts.get('received', 0)}"
        f"  |  معلقة: {counts.get('pending', 0)}"
        f"  |  متضررة: {counts.get('damaged', 0)}"
        f"  |  محجورة: {counts.get('quarantined', 0)}"
        f"  |  مرفوضة: {counts.get('rejected', 0)}"
        f"  |  مفقودة: {counts.get('missing', 0)}"
    )
    story.extend([Spacer(1, 2 * mm), _paragraph(summary_text, styles["body_bold"])])
    if shipment.get("notes"):
        story.extend([Spacer(1, 1 * mm), _paragraph(f"ملاحظات: {shipment['notes']}", styles["small"])])

    sender_name = (dispatched_by or {}).get("full_name") or "غير مسجل"
    receiver_name = (received_by or {}).get("full_name") or "لم يسجل الاستلام بعد"
    sender_signature = [
        _paragraph("توقيع وختم المسلِّم", styles["body_bold"]),
        Spacer(1, 1.5 * mm),
        _paragraph(f"الاسم: {sender_name}", styles["signature"]),
        Spacer(1, 10 * mm),
        _paragraph("التوقيع: ____________________", styles["signature"]),
        Spacer(1, 2 * mm),
        _paragraph("الختم الرسمي: __________________", styles["signature"]),
    ]
    receiver_signature = [
        _paragraph("توقيع وختم المستلِم", styles["body_bold"]),
        Spacer(1, 1.5 * mm),
        _paragraph(f"الاسم: {receiver_name}", styles["signature"]),
        Spacer(1, 10 * mm),
        _paragraph("التوقيع: ____________________", styles["signature"]),
        Spacer(1, 2 * mm),
        _paragraph("الختم الرسمي: __________________", styles["signature"]),
    ]
    signatures = Table(
        [[sender_signature, receiver_signature]],
        colWidths=[doc.width / 2, doc.width / 2],
    )
    signatures.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#94A3B8")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 3 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3 * mm),
    ]))
    story.extend([
        Spacer(1, 4 * mm),
        KeepTogether([
            signatures,
            Spacer(1, 2 * mm),
            _paragraph("هذا الوصل مستند تتبع إلكتروني؛ لا يُعد توقيعاً إلكترونياً ولا بديلاً عن التوقيع والختم الفعليين.", styles["footer"]),
        ]),
    ])

    qr_payload = f"BLS-TRACK|SHIPMENT|{shipment.get('shipment_no', '')}"
    qr_image = qrcode.make(qr_payload)
    qr_buffer = io.BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    qr_flowable = RLImage(qr_buffer, width=17 * mm, height=17 * mm)
    story.extend([Spacer(1, 2 * mm), qr_flowable, _paragraph(f"تاريخ إنشاء الوصل: {datetime.now(BAGHDAD_TZ).strftime('%Y-%m-%d %H:%M')} بتوقيت العراق", styles["footer"])])

    def draw_page_footer(canvas, document) -> None:
        canvas.saveState()
        canvas.setFont(FONT_NAME, 5.5)
        canvas.setFillColor(colors.HexColor("#64748B"))
        footer = _rtl(f"BLS-Track | {shipment.get('shipment_no', '')} | الصفحة {document.page}")
        canvas.drawCentredString(page_size[0] / 2, 3 * mm, footer)
        canvas.restoreState()

    doc.build(story, onFirstPage=draw_page_footer, onLaterPages=draw_page_footer)
    return buffer.getvalue()

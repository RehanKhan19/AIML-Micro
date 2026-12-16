import io

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

from ..models import Timetable
from .grid import (
    _collect_grids,
    _entry_signature,
    _format_slot_items,
    _format_time_range,
    _to_roman,
)


class _VerticalText(Flowable):
    """Draws rotated vertical text (top-to-bottom) centered inside a merged break column."""

    def __init__(self, text: str, font_name: str = "Times-Bold", font_size: int = 9):
        super().__init__()
        self.text = text
        self.font_name = font_name
        self.font_size = font_size
        self.width = 18
        self.height = 90

    def draw(self):
        canvas = self.canv
        canvas.saveState()
        canvas.setFont(self.font_name, self.font_size)
        canvas.translate(self.width / 2.0, self.height / 2.0)
        canvas.rotate(-90)
        canvas.drawCentredString(0, -self.font_size / 3.0, self.text)
        canvas.restoreState()


def _build_cell_flowable(entries_list, cell_style, subcell_style, col_span_width, is_faculty: bool = False):
    """Format one or more TimetableEntry items for a PDF cell."""
    items = _format_slot_items(entries_list, is_faculty=is_faculty)
    if not items:
        return ""

    if len(items) == 1:
        top_line, room_code = items[0]
        return Paragraph(f"{top_line}<br/><b>({room_code})</b>", cell_style)

    sub_rows = [[Paragraph(f"{top_line} <b>[{room_code}]</b>", subcell_style)] for top_line, room_code in items]
    sub_tbl = Table(sub_rows, colWidths=[max(40, col_span_width - 4)])
    sub_style = [
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]
    for r_idx in range(1, len(sub_rows)):
        sub_style.append(("LINEABOVE", (0, r_idx), (-1, r_idx), 0.5, colors.black))
    sub_tbl.setStyle(TableStyle(sub_style))
    return sub_tbl


def _append_pdf_grid(
    elements,
    left_title: str,
    right_title: str,
    working_days,
    all_periods,
    entry_grid,
    styles_bundle,
    is_faculty: bool = False,
):
    """Append one timetable page (top header + grid table) to PDF elements."""
    avail_width = 797
    day_col_width = 78
    break_col_width = 24

    top_tbl = Table(
        [
            [
                Paragraph(left_title, styles_bundle["header_left"]),
                Paragraph(right_title, styles_bundle["header_right"]),
            ]
        ],
        colWidths=[avail_width * 0.5, avail_width * 0.5],
    )
    top_tbl.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(top_tbl)

    non_break_count = sum(1 for p in all_periods if not p.is_break)
    break_cols = [c_idx for c_idx, p in enumerate(all_periods, start=1) if p.is_break]
    slot_width = max(
        52,
        (avail_width - day_col_width - len(break_cols) * break_col_width) / max(1, non_break_count),
    )
    col_widths = [day_col_width] + [break_col_width if p.is_break else slot_width for p in all_periods]

    header_row = ["DAYS"]
    for p in all_periods:
        if p.is_break:
            header_row.append(_VerticalText(p.label, font_name="Times-Bold", font_size=8.5))
        else:
            header_row.append(_format_time_range(p.start_time, p.end_time))

    table_data = [header_row]
    style_cmds = [
        ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Times-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.6, colors.black),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]

    last_row_idx = len(working_days)
    for bc in break_cols:
        if last_row_idx > 0:
            style_cmds.append(("SPAN", (bc, 0), (bc, last_row_idx)))
        style_cmds.append(("LEFTPADDING", (bc, 0), (bc, last_row_idx), 1))
        style_cmds.append(("RIGHTPADDING", (bc, 0), (bc, last_row_idx), 1))

    for r_idx, d in enumerate(working_days, start=1):
        row = [d.name.upper()]
        p_idx = 0
        while p_idx < len(all_periods):
            p = all_periods[p_idx]
            c_idx = p_idx + 1
            if p.is_break:
                row.append("")
                p_idx += 1
                continue

            cur_entries = entry_grid.get((d.id, p.id), [])
            cur_sig = (
                tuple(sorted(_entry_signature(e, is_faculty=is_faculty) for e in cur_entries))
                if cur_entries
                else None
            )

            span_len = 1
            if cur_sig is not None:
                while p_idx + span_len < len(all_periods):
                    next_p = all_periods[p_idx + span_len]
                    if next_p.is_break:
                        break
                    next_entries = entry_grid.get((d.id, next_p.id), [])
                    next_sig = (
                        tuple(sorted(_entry_signature(e, is_faculty=is_faculty) for e in next_entries))
                        if next_entries
                        else None
                    )
                    if next_sig == cur_sig:
                        span_len += 1
                    else:
                        break

            cell_flowable = _build_cell_flowable(
                cur_entries,
                styles_bundle["cell"],
                styles_bundle["subcell"],
                slot_width * span_len,
                is_faculty=is_faculty,
            )
            row.append(cell_flowable)
            for _ in range(1, span_len):
                row.append("")
            if span_len > 1:
                style_cmds.append(("SPAN", (c_idx, r_idx), (c_idx + span_len - 1, r_idx)))
            p_idx += span_len

        table_data.append(row)

    row_heights = [26] + [44] * len(working_days)
    tbl = Table(table_data, colWidths=col_widths, rowHeights=row_heights)
    tbl.setStyle(TableStyle(style_cmds))
    elements.append(tbl)


def export_timetable_pdf(timetable: Timetable) -> bytes:
    """Generate a landscape PDF report in the classic format for all sections and all faculty."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=22,
        rightMargin=22,
        topMargin=22,
        bottomMargin=22,
    )
    styles = getSampleStyleSheet()
    styles_bundle = {
        "header_left": ParagraphStyle(
            "TTHeaderLeft", parent=styles["Normal"], fontName="Times-Bold", fontSize=11, alignment=TA_LEFT
        ),
        "header_right": ParagraphStyle(
            "TTHeaderRight", parent=styles["Normal"], fontName="Times-Bold", fontSize=10, alignment=TA_RIGHT
        ),
        "cell": ParagraphStyle(
            "TTCell",
            parent=styles["Normal"],
            fontName="Times-Roman",
            fontSize=8.5,
            leading=10.5,
            alignment=TA_CENTER,
        ),
        "subcell": ParagraphStyle(
            "TTSubCell",
            parent=styles["Normal"],
            fontName="Times-Roman",
            fontSize=8,
            leading=9.5,
            alignment=TA_CENTER,
        ),
    }

    working_days, all_periods, sections, faculties, sec_grids, fac_grids = _collect_grids(timetable)
    elements = []
    page_idx = 0

    for sec in sections:
        if page_idx > 0:
            elements.append(PageBreak())
        sem_roman = _to_roman(sec.semester.number)
        left_title = f"CLASS: {sem_roman} SEMESTER ({sec.name})"
        venue_text = sec.theory_room.code if sec.theory_room_id else "Respective Venues mentioned"
        right_title = f"<b>LECTURE HALL :</b> {venue_text}"
        _append_pdf_grid(
            elements,
            left_title,
            right_title,
            working_days,
            all_periods,
            sec_grids[sec.id],
            styles_bundle,
            is_faculty=False,
        )
        page_idx += 1

    for fac in faculties:
        if page_idx > 0:
            elements.append(PageBreak())
        left_title = f"FACULTY: {fac.name.upper()} ({fac.code})"
        right_title = "<b>LECTURE HALL :</b> Respective Venues mentioned"
        _append_pdf_grid(
            elements,
            left_title,
            right_title,
            working_days,
            all_periods,
            fac_grids[fac.id],
            styles_bundle,
            is_faculty=True,
        )
        page_idx += 1

    if page_idx == 0:
        elements.append(Paragraph("No sections in this timetable.", styles["Normal"]))

    doc.build(elements)
    return buf.getvalue()

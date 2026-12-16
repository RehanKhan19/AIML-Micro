import io

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from ..models import Timetable
from .grid import (
    _collect_grids,
    _entry_signature,
    _format_slot_items,
    _format_time_range,
    _to_roman,
)


def _write_excel_sheet(
    wb: openpyxl.Workbook,
    sheet_name: str,
    left_title: str,
    right_title: str,
    working_days,
    all_periods,
    entry_grid,
    is_faculty: bool = False,
):
    """Create one Excel worksheet styled in the classic timetable format."""
    ws = wb.create_sheet(title=sheet_name[:31])
    thin = Side(border_style="thin", color="000000")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    white_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
    bold_font = Font(name="Times New Roman", size=10, bold=True)
    header_title_font = Font(name="Times New Roman", size=11, bold=True)
    cell_font = Font(name="Times New Roman", size=9.5)

    total_cols = 1 + len(all_periods)
    mid_col = max(2, total_cols // 2)

    # Row 1: Top header bar
    ws.cell(row=1, column=1, value=left_title).font = header_title_font
    ws.cell(row=1, column=1).alignment = Alignment(horizontal="left", vertical="center")
    if mid_col > 1:
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=mid_col)
    if mid_col + 1 <= total_cols:
        ws.cell(row=1, column=mid_col + 1, value=right_title).font = header_title_font
        ws.cell(row=1, column=mid_col + 1).alignment = Alignment(horizontal="right", vertical="center")
        if mid_col + 1 < total_cols:
            ws.merge_cells(start_row=1, start_column=mid_col + 1, end_row=1, end_column=total_cols)
    ws.row_dimensions[1].height = 24

    # Row 2: DAYS + time slots
    ws.cell(row=2, column=1, value="DAYS").font = bold_font
    ws.cell(row=2, column=1).alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=2, column=1).border = border
    ws.cell(row=2, column=1).fill = white_fill

    last_day_row = 2 + len(working_days)
    for idx, p in enumerate(all_periods, start=2):
        cell = ws.cell(row=2, column=idx)
        cell.font = bold_font
        cell.border = border
        cell.fill = white_fill
        if p.is_break:
            cell.value = p.label
            cell.alignment = Alignment(horizontal="center", vertical="center", text_rotation=90, wrap_text=True)
            if last_day_row >= 2:
                ws.merge_cells(start_row=2, start_column=idx, end_row=last_day_row, end_column=idx)
                for r in range(2, last_day_row + 1):
                    ws.cell(row=r, column=idx).border = border
                    ws.cell(row=r, column=idx).fill = white_fill
        else:
            cell.value = _format_time_range(p.start_time, p.end_time)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 26

    # Day rows with horizontal merging for consecutive identical sessions
    for r_idx, d in enumerate(working_days, start=3):
        day_cell = ws.cell(row=r_idx, column=1, value=d.name.upper())
        day_cell.font = bold_font
        day_cell.alignment = Alignment(horizontal="center", vertical="center")
        day_cell.border = border
        day_cell.fill = white_fill

        p_idx = 0
        while p_idx < len(all_periods):
            p = all_periods[p_idx]
            col_idx = p_idx + 2
            if p.is_break:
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

            items = _format_slot_items(cur_entries, is_faculty=is_faculty)
            if len(items) == 1:
                text = f"{items[0][0]}\n({items[0][1]})"
            elif len(items) > 1:
                text = "\n---\n".join(f"{top} [{rm}]" for top, rm in items)
            else:
                text = ""

            c = ws.cell(row=r_idx, column=col_idx, value=text)
            c.font = cell_font
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            for offset in range(span_len):
                sc = ws.cell(row=r_idx, column=col_idx + offset)
                sc.border = border
                sc.fill = white_fill
            if span_len > 1:
                ws.merge_cells(
                    start_row=r_idx, start_column=col_idx, end_row=r_idx, end_column=col_idx + span_len - 1
                )
            p_idx += span_len

        ws.row_dimensions[r_idx].height = 46

    ws.column_dimensions["A"].width = 16
    for idx, p in enumerate(all_periods, start=2):
        col_letter = openpyxl.utils.get_column_letter(idx)
        ws.column_dimensions[col_letter].width = 6 if p.is_break else 20


def export_timetable_excel(timetable: Timetable) -> bytes:
    """Generate an Excel (.xlsx) workbook with classic-format sheets for all sections and all faculty."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    working_days, all_periods, sections, faculties, sec_grids, fac_grids = _collect_grids(timetable)

    if not sections and not faculties:
        ws = wb.create_sheet("Empty")
        ws["A1"] = "No sections or entries in this timetable."
    else:
        for sec in sections:
            sem_roman = _to_roman(sec.semester.number)
            left_title = f"CLASS: {sem_roman} SEMESTER ({sec.name})"
            venue = sec.theory_room.code if sec.theory_room_id else "Respective Venues mentioned"
            right_title = f"LECTURE HALL : {venue}"
            sheet_name = f"Sem{sec.semester.number}-{sec.name}"
            _write_excel_sheet(
                wb,
                sheet_name,
                left_title,
                right_title,
                working_days,
                all_periods,
                sec_grids[sec.id],
                is_faculty=False,
            )

        for fac in faculties:
            left_title = f"FACULTY: {fac.name.upper()} ({fac.code})"
            right_title = "LECTURE HALL : Respective Venues mentioned"
            sheet_name = f"FAC-{fac.code}"
            _write_excel_sheet(
                wb,
                sheet_name,
                left_title,
                right_title,
                working_days,
                all_periods,
                fac_grids[fac.id],
                is_faculty=True,
            )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

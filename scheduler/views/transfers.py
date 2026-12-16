from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render

from ..exporter import export_timetable_excel, export_timetable_pdf
from ..forms import CSVImportForm
from ..importer import SAMPLE_CSVS, generate_sample_csv, import_csv_data
from ..models import Timetable


@login_required
def csv_import_view(request):
    import_result = None
    if request.method == "POST":
        form = CSVImportForm(request.POST, request.FILES)
        if form.is_valid():
            entity_type = form.cleaned_data["entity_type"]
            csv_file = form.cleaned_data["csv_file"]
            count, errors = import_csv_data(entity_type, csv_file)
            import_result = {"count": count, "errors": errors, "entity_type": entity_type}
            if count and not errors:
                messages.success(request, f"Successfully imported {count} {entity_type} record(s).")
            elif errors:
                messages.warning(request, f"Imported {count} record(s) with {len(errors)} row error(s).")
    else:
        form = CSVImportForm()

    sample_entities = [(k, k.title()) for k in SAMPLE_CSVS.keys()]
    return render(
        request,
        "scheduler/csv_import.html",
        {"form": form, "sample_entities": sample_entities, "import_result": import_result},
    )


@login_required
def csv_sample_download(request, entity_type: str):
    if entity_type not in SAMPLE_CSVS:
        raise Http404("Unknown sample CSV entity.")
    csv_text = generate_sample_csv(entity_type)
    response = HttpResponse(csv_text, content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="sample_{entity_type}.csv"'
    return response


@login_required
def export_excel_view(request, pk: int):
    tt = get_object_or_404(Timetable, pk=pk)
    data = export_timetable_excel(tt)
    response = HttpResponse(
        data,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="timetable_v{tt.version_number}.xlsx"'
    return response


@login_required
def export_pdf_view(request, pk: int):
    tt = get_object_or_404(Timetable, pk=pk)
    data = export_timetable_pdf(tt)
    response = HttpResponse(data, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="timetable_v{tt.version_number}.pdf"'
    return response

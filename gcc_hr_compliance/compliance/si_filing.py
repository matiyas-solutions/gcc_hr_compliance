"""Social insurance filing file: one row per employee and month, in the column layout set on
the GCC Country Rule (Filing File Columns), so it can match whatever template the authority's
portal provides. Pure functions."""

import csv
import io

# values a column can take; "Fixed Value" repeats the column's fixed text on every row
SOURCES = [
	"Employer No",
	"Scheme",
	"Period (YYYY-MM)",
	"Period (MM/YYYY)",
	"Insurance No",
	"National / Residence ID",
	"Employee Name",
	"Nationality",
	"Category",
	"Contributory Wage",
	"Employee Share",
	"Employer Share",
	"Total",
	"Fixed Value",
]

# extra values for the bank salary layout (Custom Bank Layout WPS format)
SALARY_SOURCES = ["Employee ID", "IBAN / Account", "Bank Name / BIC", "Net Pay", "Currency"]

DEFAULT_COLUMNS = [
	{"column_header": s, "source": s}
	for s in ("Employer No", "Scheme", "Period (YYYY-MM)", "Insurance No", "National / Residence ID", "Employee Name",
			  "Nationality", "Category", "Contributory Wage", "Employee Share", "Employer Share", "Total")
]


# header words -> value, checked in order (first match wins); English and Arabic
SALARY_KEYWORDS = [
	("IBAN / Account", ("iban", "account", "حساب")),
	("Bank Name / BIC", ("bank", "bic", "swift", "بنك")),
	("Net Pay", ("net", "amount", "salary", "المبلغ", "صافي")),
	("Currency", ("currency", "ccy", "العملة")),
	("Employee ID", ("employee no", "employee id", "staff", "emp code", "الرقم الوظيفي")),
]

KEYWORDS = [
	("Employer Share", ("employer share", "employer contribution", "حصة صاحب العمل", "حصة المنشأة")),
	("Employee Share", ("employee share", "employee contribution", "insured share", "حصة الموظف", "حصة المؤمن", "حصة العامل")),
	("Total", ("total", "الإجمالي", "المجموع")),
	("Contributory Wage", ("wage", "salary", "contributory", "الأجر", "الراتب")),
	("Employee Name", ("name", "الاسم", "اسم")),
	("Insurance No", ("insurance", "insured", "social security", "pension no", "رقم المؤمن", "رقم التأمين", "رقم الاشتراك")),
	("National / Residence ID", ("civil", "national id", "iqama", "cpr", "qid", "emirates id", "resident", "id no", "الرقم المدني", "الهوية", "الإقامة")),
	("Nationality", ("nationality", "الجنسية")),
	("Employer No", ("employer", "establishment", "صاحب العمل", "المنشأة")),
	("Period (YYYY-MM)", ("month", "period", "الشهر", "الفترة")),
	("Category", ("category", "الفئة")),
	("Scheme", ("scheme", "branch", "النظام")),
]


def guess_source(header: str, salary: bool = False) -> str:
	"""Best value for a template column header; "Fixed Value" when nothing matches."""
	text = (header or "").strip().lower()
	for source, words in (SALARY_KEYWORDS + KEYWORDS if salary else KEYWORDS):
		if any(w in text for w in words):
			return source
	return "Fixed Value"


def columns_from_headers(headers: list, salary: bool = False) -> list[dict]:
	return [{"column_header": str(h).strip(), "source": guess_source(str(h), salary)} for h in headers if str(h or "").strip()]


def build_rows(records: list[dict], columns: list[dict] | None = None) -> tuple[list[str], list[list]]:
	"""Header and rows for `records` (dicts keyed by SOURCES) in the given column layout."""
	columns = columns or DEFAULT_COLUMNS
	header = [c["column_header"] for c in columns]
	rows = [
		[(c.get("fixed_value") or "") if c["source"] == "Fixed Value" else r.get(c["source"], "") for c in columns]
		for r in records
	]
	return header, rows


def write_file(header: list[str], rows: list[list], file_type: str = "CSV", places: int = 2) -> bytes:
	"""Excel keeps amounts as numbers; CSV writes them with a fixed number of decimals."""
	if file_type == "Excel":
		from openpyxl import Workbook

		wb = Workbook()
		ws = wb.active
		ws.append(header)
		for row in rows:
			ws.append(row)
		buf = io.BytesIO()
		wb.save(buf)
		return buf.getvalue()
	out = io.StringIO()
	writer = csv.writer(out)
	writer.writerow(header)
	writer.writerows([[f"{v:.{places}f}" if isinstance(v, float) else v for v in row] for row in rows])
	return out.getvalue().encode("utf-8")

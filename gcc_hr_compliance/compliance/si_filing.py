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

DEFAULT_COLUMNS = [
	{"column_header": s, "source": s}
	for s in ("Employer No", "Scheme", "Period (YYYY-MM)", "Insurance No", "National / Residence ID", "Employee Name",
			  "Nationality", "Category", "Contributory Wage", "Employee Share", "Employer Share", "Total")
]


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

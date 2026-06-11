"""
exporter.py — Export scraped data to Excel (.xlsx) or CSV
"""

import io
from datetime import datetime
import pandas as pd


def get_filename(area_name: str, ext: str = "xlsx") -> str:
    """Generate a timestamped filename for the export."""
    clean_area = area_name.replace(" ", "_").replace("/", "-")
    date_str = datetime.now().strftime("%Y%m%d")
    return f"SPEEDHOME_{clean_area}_{date_str}.{ext}"


def export_to_excel(listings_df: pd.DataFrame, summary_df: pd.DataFrame,
                    area_name: str) -> bytes:
    """
    Export listings and summary to a multi-sheet Excel file.
    Returns bytes for Streamlit download.
    """
    buf = io.BytesIO()

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        # Sheet 1: All Listings (first = default view when opened)
        if not listings_df.empty:
            listings_df.to_excel(writer, sheet_name="All Listings", index=False)
            ws = writer.sheets["All Listings"]
            _auto_column_width(ws)

        # Sheet 2: Price Summary
        if not summary_df.empty:
            summary_df.to_excel(writer, sheet_name="Price Summary", index=False)
            ws = writer.sheets["Price Summary"]
            _auto_column_width(ws)

        # Sheet 3: Metadata
        meta = pd.DataFrame([
            {"Field": "Area", "Value": area_name},
            {"Field": "Listings Exported", "Value": len(listings_df)},
            {"Field": "Exported At", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            {"Field": "Source", "Value": "SPEEDHOME.com"},
            {"Field": "Note", "Value": "Listings sheet reflects active filters applied at time of export."},
        ])
        meta.to_excel(writer, sheet_name="Metadata", index=False)
        ws = writer.sheets["Metadata"]
        _auto_column_width(ws)

    return buf.getvalue()


def export_to_csv(listings_df: pd.DataFrame) -> bytes:
    """Export listings to CSV. Returns bytes for Streamlit download."""
    return listings_df.to_csv(index=False).encode("utf-8")


def _auto_column_width(ws):
    """Auto-fit column widths in an openpyxl worksheet."""
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)

"""
processor.py — Data processing and statistics for SPEEDHOME listings
"""

import statistics
from collections import Counter
from typing import Optional
import pandas as pd


ROOM_ORDER = ["Studio", "1BR", "2BR", "3BR", "4BR", "5BR", "Room", "Unknown"]


def classify_room_type(room_type: str) -> str:
    """Normalize and validate room type label."""
    if room_type in ROOM_ORDER:
        return room_type
    return "Unknown"


def fair_price(prices: list[float]) -> Optional[float]:
    """
    Estimate a representative 'fair price' — trimmed mean (drop top/bottom 10%).
    More robust than simple average against outliers.
    """
    if not prices:
        return None
    if len(prices) < 5:
        return round(statistics.mean(prices), 2)
    sorted_p = sorted(prices)
    trim = max(1, len(sorted_p) // 10)
    trimmed = sorted_p[trim:-trim]
    return round(statistics.mean(trimmed), 2) if trimmed else None


def mode_price(prices: list[float]) -> Optional[float]:
    """Return most common price (rounded to nearest 50 for grouping)."""
    if not prices:
        return None
    rounded = [round(p / 50) * 50 for p in prices]
    counter = Counter(rounded)
    return counter.most_common(1)[0][0]


def compute_summary(listings: list[dict]) -> pd.DataFrame:
    """
    Compute price summary table grouped by room type.
    Returns a DataFrame with stats per room type.
    """
    if not listings:
        return pd.DataFrame()

    # Group by room type
    groups: dict[str, list[float]] = {}
    sqft_groups: dict[str, list[float]] = {}

    for listing in listings:
        rt = listing.get("room_type", "Unknown")
        price = listing.get("price_monthly")
        sqft = listing.get("sqft")

        if rt not in groups:
            groups[rt] = []
            sqft_groups[rt] = []

        if price and price > 0:
            groups[rt].append(price)
        if sqft and sqft > 0:
            sqft_groups[rt].append(sqft)

    rows = []
    for rt in ROOM_ORDER:
        if rt not in groups:
            continue
        prices = groups[rt]
        sqfts = sqft_groups[rt]

        if not prices:
            continue

        rows.append({
            "Room Type": rt,
            "Units Found": len(prices),
            "Avg Price (RM)": round(statistics.mean(prices), 0),
            "Median Price (RM)": round(statistics.median(prices), 0),
            "Mode Price (RM)": mode_price(prices),
            "Fair Price (RM)": fair_price(prices),
            "Min Price (RM)": min(prices),
            "Max Price (RM)": max(prices),
            "Avg Size (sqft)": round(statistics.mean(sqfts), 0) if sqfts else "N/A",
        })

    return pd.DataFrame(rows)


def listings_to_dataframe(listings: list[dict]) -> pd.DataFrame:
    """Convert raw listings list to a clean display DataFrame."""
    if not listings:
        return pd.DataFrame()

    rows = []
    for l in listings:
        price = l.get("price_monthly")
        sqft  = l.get("sqft")
        price_per_sqft = round(price / sqft, 2) if price and sqft and sqft > 0 else None
        rows.append({
            "Title": l.get("title", ""),
            "Property / Area": l.get("property_name", "") + (
                f", {l['area']}" if l.get("area") else ""
            ),
            "Room Type": l.get("room_type", "Unknown"),
            "Price/Month (RM)": price,
            "Price/Year (RM)": l.get("price_yearly"),
            "Price/sqft (RM)": price_per_sqft,
            "Size (sqft)": sqft,
            "Furnish Status": l.get("furnish_status", "Unknown"),
            "Bathrooms": l.get("bathrooms", ""),
            "Parking": l.get("parking", ""),
            "Listing URL": l.get("listing_url", ""),
        })

    df = pd.DataFrame(rows)

    # Sort by room type then price
    type_order = {rt: i for i, rt in enumerate(ROOM_ORDER)}
    df["_sort_type"] = df["Room Type"].map(lambda x: type_order.get(x, 99))
    df = df.sort_values(["_sort_type", "Price/Month (RM)"]).drop(columns=["_sort_type"])
    df = df.reset_index(drop=True)

    # Best Value flag — listings priced below fair price for their room type
    summary = compute_summary(listings)
    fair_price_map = {}
    if not summary.empty and "Fair Price (RM)" in summary.columns:
        for _, row in summary.iterrows():
            fp = row["Fair Price (RM)"]
            if fp != "N/A" and pd.notna(fp):
                fair_price_map[row["Room Type"]] = float(fp)

    def _best_value_flag(row):
        fp    = fair_price_map.get(row["Room Type"])
        price = row["Price/Month (RM)"]
        if fp and price and price < fp:
            return "✅ Below Fair Price"
        return ""

    df["Best Value"] = df.apply(_best_value_flag, axis=1)

    return df


def get_rent_type_coverage(listings: list[dict]) -> dict:
    """
    SPEEDHOME is monthly/yearly dominant.
    Returns coverage info for daily/monthly/yearly rent types.
    We infer: all standard listings = monthly. Daily = not typically listed.
    """
    monthly_count = sum(1 for l in listings if l.get("price_monthly"))
    return {
        "Daily": {
            "available": False,
            "count": 0,
            "note": "Daily rentals are not typically listed on SPEEDHOME. "
                    "Platform focuses on long-term rentals.",
        },
        "Monthly": {
            "available": monthly_count > 0,
            "count": monthly_count,
            "note": f"{monthly_count} listings with monthly pricing found.",
        },
        "Yearly": {
            "available": monthly_count > 0,
            "count": monthly_count,
            "note": f"Yearly price estimated from monthly × 12 for {monthly_count} listings.",
        },
    }

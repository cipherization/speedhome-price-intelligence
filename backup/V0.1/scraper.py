"""
scraper.py — SPEEDHOME scraper with local JSON fallback
"""

import json
import os
import time
import re
from typing import Optional

BASE_URL = "https://speedhome.com"

FURNISH_MAP = {
    "FULL": "Fully Furnished",
    "PARTIAL": "Partially Furnished",
    "NONE": "Unfurnished",
}


def parse_room_type(bedroom: int, room_type: Optional[str]) -> str:
    if room_type:
        return "Room"
    if bedroom == 0:
        return "Studio"
    return f"{bedroom}BR"


def parse_listing(raw: dict) -> dict:
    bedroom = raw.get("bedroom") or 0
    room_type_raw = raw.get("roomType")
    price = raw.get("price") or 0
    slug = raw.get("slug") or raw.get("ref", "").lower()

    furnish_raw = raw.get("furnishType", "")
    furnish_status = FURNISH_MAP.get(furnish_raw, "Unknown")

    return {
        "title": raw.get("name", ""),
        "property_name": raw.get("name", "").split(",")[0].strip(),
        "area": raw.get("city") or raw.get("state") or "",
        "room_type": parse_room_type(bedroom, room_type_raw),
        "beds_raw": str(bedroom),
        "bathrooms": str(raw.get("bathroom") or ""),
        "parking": str(raw.get("carpark") or ""),
        "price_monthly": float(price) if price else None,
        "price_yearly": float(price * 12) if price else None,
        "sqft": float(raw.get("sqft") or 0) or None,
        "furnish_status": furnish_status,
        "listing_url": f"{BASE_URL}/details/{slug}",
        "listing_id": str(raw.get("ref") or raw.get("id") or ""),
    }


def load_from_json_file(filepath: str) -> list[dict]:
    """Load listings from a locally saved SPEEDHOME JSON response file."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Handle both response formats:
    # 1. Direct search response: {"content": [...], "totalElements": ...}
    # 2. Next.js page data: {"pageProps": {"propertyList": {"content": [...]}}}
    if "content" in data:
        raw_listings = data["content"]
    elif "pageProps" in data:
        raw_listings = data["pageProps"]["propertyList"]["content"]
    else:
        raise ValueError("Unrecognized JSON structure")

    return [parse_listing(r) for r in raw_listings if r.get("active")]


def find_local_json(area_slug: str) -> Optional[str]:
    """
    Look for a local JSON file matching the area slug.
    Checks common naming patterns.
    """
    candidates = [
        f"{area_slug}.json",
        f"{area_slug.replace('-', '_')}.json",
        f"mont_kiara.json" if "mont" in area_slug else None,
    ]
    search_dirs = [
        os.getcwd(),
        os.path.expanduser("~\\Documents\\Jendela"),
        os.path.expanduser("~\\Documents"),
    ]

    for d in search_dirs:
        for name in candidates:
            if name:
                path = os.path.join(d, name)
                if os.path.exists(path):
                    return path
    return None


def scrape_area(url: str, fetch_furnish_details: bool = False,
                max_pages: int = 5, progress_callback=None) -> list[dict]:
    """
    Main scraping function.
    First tries to find a local JSON file, then falls back to live scraping.
    """
    url = url.rstrip("/")
    area_slug = url.split("/")[-1]

    if progress_callback:
        progress_callback(0, 1, "Looking for local data file...")

    # Try local JSON first
    local_file = find_local_json(area_slug)
    if local_file:
        if progress_callback:
            progress_callback(1, 1, f"Loading from local file: {os.path.basename(local_file)}")
        try:
            listings = load_from_json_file(local_file)
            if progress_callback:
                progress_callback(1, 1, f"Loaded {len(listings)} listings from local file.")
            return listings
        except Exception as e:
            if progress_callback:
                progress_callback(0, 1, f"Local file error: {e}. Trying live scrape...")

    # Fallback: try live scraping
    if progress_callback:
        progress_callback(0, 1, "No local file found. Attempting live scrape...")

    try:
        from curl_cffi import requests as cf_requests

        resp = cf_requests.get(url, impersonate="chrome120", timeout=20)
        with open("_tmp_page.html", "w", encoding="utf-8") as f:
            f.write(resp.text)
        with open("_tmp_page.html", "r", encoding="utf-8") as f:
            html = f.read()

        build_match = re.search(r'"buildId"\s*:\s*"([^"]+)"', html)
        if not build_match:
            return []

        build_id = build_match.group(1)
        json_url = f"https://speedhome.com/_next/data/{build_id}/en/rent/{area_slug}.json"

        resp2 = cf_requests.get(json_url, impersonate="chrome120", timeout=20)
        with open("_tmp_listings.json", "w", encoding="utf-8") as f:
            f.write(resp2.text)
        with open("_tmp_listings.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        raw_listings = data["pageProps"]["propertyList"]["content"]
        listings = [parse_listing(r) for r in raw_listings if r.get("active")]

        if progress_callback:
            progress_callback(1, 1, f"Live scrape: {len(listings)} listings found.")
        return listings

    except Exception as e:
        if progress_callback:
            progress_callback(0, 1, f"Live scrape failed: {e}")
        return []


def url_to_area_name(url: str) -> str:
    slug = url.rstrip("/").split("/")[-1]
    return slug.replace("-", " ").title()
"""
areas.py — Known SPEEDHOME area slugs for autocomplete suggestions.
Sourced from SPEEDHOME's public sitemap and navigation.
"""

# List of (display_name, url_slug) tuples
KNOWN_AREAS = [
    # Kuala Lumpur
    ("Ampang, KL", "ampang"),
    ("Bangsar, KL", "bangsar"),
    ("Bangsar South, KL", "bangsar-south"),
    ("Brickfields, KL", "brickfields"),
    ("Bukit Bintang, KL", "bukit-bintang"),
    ("Bukit Jalil, KL", "bukit-jalil"),
    ("Cheras, KL", "cheras"),
    ("City Centre, KL", "city-centre"),
    ("Damansara Heights, KL", "damansara-heights"),
    ("Desa ParkCity, KL", "desa-parkcity"),
    ("KLCC, KL", "klcc"),
    ("Kepong, KL", "kepong"),
    ("KL City, KL", "kuala-lumpur"),
    ("Midvalley, KL", "mid-valley"),
    ("Mont Kiara, KL", "mont-kiara"),
    ("Pandan Indah, KL", "pandan-indah"),
    ("Petaling Jaya, KL", "petaling-jaya"),
    ("Segambut, KL", "segambut"),
    ("Sentul, KL", "sentul"),
    ("Seputeh, KL", "seputeh"),
    ("Sri Hartamas, KL", "sri-hartamas"),
    ("Sri Petaling, KL", "sri-petaling"),
    ("Titiwangsa, KL", "titiwangsa"),
    ("Wangsa Maju, KL", "wangsa-maju"),
    # Selangor
    ("Ara Damansara, Selangor", "ara-damansara"),
    ("Cyberjaya, Selangor", "cyberjaya"),
    ("Damansara Damai, Selangor", "damansara-damai"),
    ("Damansara Jaya, Selangor", "damansara-jaya"),
    ("Damansara Perdana, Selangor", "damansara-perdana"),
    ("Gombak, Selangor", "gombak"),
    ("Kelana Jaya, Selangor", "kelana-jaya"),
    ("Kota Damansara, Selangor", "kota-damansara"),
    ("Petaling Jaya, Selangor", "petaling-jaya"),
    ("Puchong, Selangor", "puchong"),
    ("Rawang, Selangor", "rawang"),
    ("Seri Kembangan, Selangor", "seri-kembangan"),
    ("Shah Alam, Selangor", "shah-alam"),
    ("Subang Jaya, Selangor", "subang-jaya"),
    ("Subang, Selangor", "subang"),
    ("Sunway, Selangor", "sunway"),
    ("USJ, Selangor", "usj"),
    # Penang
    ("Georgetown, Penang", "george-town"),
    ("Bayan Lepas, Penang", "bayan-lepas"),
    ("Butterworth, Penang", "butterworth"),
    # Johor
    ("JB City, Johor", "johor-bahru"),
    ("Iskandar Puteri, Johor", "iskandar-puteri"),
    ("Skudai, Johor", "skudai"),
]

# Quick lookup: slug → display name
SLUG_TO_NAME = {slug: name for name, slug in KNOWN_AREAS}
NAME_TO_SLUG = {name.lower(): slug for name, slug in KNOWN_AREAS}


def search_areas(query: str, limit: int = 8) -> list[tuple[str, str]]:
    """
    Fuzzy search areas by query string.
    Returns list of (display_name, url_slug) tuples.
    """
    if not query or len(query) < 2:
        return []
    q = query.lower().strip()
    results = []
    for name, slug in KNOWN_AREAS:
        if q in name.lower() or q in slug.lower():
            results.append((name, slug))
        if len(results) >= limit:
            break
    return results


def slug_to_full_url(slug: str) -> str:
    """Convert area slug to full SPEEDHOME URL."""
    return f"https://speedhome.com/rent/{slug}"


def url_to_slug(url: str) -> str:
    """Extract slug from a SPEEDHOME URL."""
    return url.rstrip("/").split("/")[-1]

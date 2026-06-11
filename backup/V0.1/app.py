"""
app.py — SPEEDHOME Property Price Intelligence App
"""

from datetime import datetime
import streamlit as st
import pandas as pd

from scraper import scrape_area, url_to_area_name
from processor import compute_summary, listings_to_dataframe, get_rent_type_coverage
from exporter import export_to_excel, export_to_csv, get_filename
from areas import search_areas, slug_to_full_url, KNOWN_AREAS

st.set_page_config(
    page_title="SPEEDHOME Price Intelligence",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500;9..40,600&display=swap');
  html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
  .stat-card {
    background: var(--secondary-background-color, #ffffff);
    border: 1px solid rgba(0,0,0,0.08); border-radius: 14px;
    padding: 1.1rem 1.3rem; box-shadow: 0 1px 4px rgba(0,0,0,0.06); height: 100%;
  }
  .stat-label {
    font-size: 0.7rem; color: var(--text-color, #0f172a); opacity: 0.5;
    text-transform: uppercase; letter-spacing: 0.9px; font-weight: 600; margin-bottom: 0.35rem;
  }
  .stat-value { font-family: 'DM Serif Display', serif; font-size: 1.55rem; color: var(--text-color, #0f172a); line-height: 1.1; }
  .stat-sub { font-size: 0.75rem; color: var(--text-color, #0f172a); opacity: 0.45; margin-top: 0.2rem; }
  .section-header {
    font-family: 'DM Serif Display', serif; font-size: 1.2rem;
    color: var(--text-color, #0f172a); border-bottom: 2px solid rgba(0,0,0,0.07);
    padding-bottom: 0.45rem; margin: 1.8rem 0 0.9rem 0;
  }
  .coverage-card { border-radius: 12px; padding: 1rem 1.15rem; height: 100%; }
  .coverage-avail   { background: #ecfdf5; border: 1px solid #6ee7b7; color: #064e3b; }
  .coverage-unavail { background: #fef2f2; border: 1px solid #fca5a5; color: #7f1d1d; }
  .coverage-title  { font-weight: 600; font-size: 0.95rem; margin-bottom: 0.3rem; }
  .coverage-status { font-weight: 500; font-size: 0.82rem; margin-bottom: 0.3rem; opacity: 0.8; }
  .coverage-note   { font-size: 0.78rem; line-height: 1.45; opacity: 0.7; }
  .data-badge {
    display: inline-flex; align-items: center; gap: 5px;
    background: #ecfdf5; color: #065f46; border: 1px solid #6ee7b7;
    border-radius: 20px; padding: 4px 13px; font-size: 0.74rem; font-weight: 600;
  }
  .dl-info {
    font-size: 0.78rem; color: var(--text-color, #0f172a); opacity: 0.55;
    margin-top: 0.35rem; text-align: center; line-height: 1.5;
  }
  .dl-info code { font-size: 0.7rem; background: rgba(0,0,0,0.06); padding: 1px 5px; border-radius: 4px; }
  .main-title {
    font-family: 'DM Serif Display', serif; font-size: 2rem;
    color: var(--text-color, #0f172a); line-height: 1.2; margin-bottom: 0.1rem;
  }
  .main-subtitle { font-size: 0.9rem; color: var(--text-color, #0f172a); opacity: 0.5; font-weight: 300; }
  .suggest-label { font-size: 0.78rem; opacity: 0.5; margin-bottom: 0.3rem; }
  div[data-testid="stButton"] button {
    background: #2563eb; color: white; border: none; border-radius: 9px;
    padding: 0.55rem 1.5rem; font-weight: 500; font-size: 0.95rem; transition: background 0.18s;
  }
  div[data-testid="stButton"] button:hover { background: #1d4ed8; color: white; }
  .stDownloadButton > button {
    background: var(--secondary-background-color, #ffffff); color: var(--text-color, #0f172a);
    border: 1.5px solid rgba(0,0,0,0.15); border-radius: 9px; font-weight: 500; width: 100%;
  }
  .stDownloadButton > button:hover { border-color: #2563eb; color: #2563eb; }
  div[data-testid="stTextInput"] input {
    border-radius: 9px; border: 1.5px solid rgba(0,0,0,0.15);
    font-family: 'DM Sans', sans-serif; font-size: 0.95rem;
  }
  div[data-testid="stTextInput"] input:focus {
    border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37,99,235,0.1);
  }
</style>
""", unsafe_allow_html=True)


def do_search(url: str, name: str, fetch_furnish: bool) -> bool:
    pb     = st.progress(0)
    status = st.empty()

    def on_progress(current, total, message):
        if total > 0:
            pb.progress(min(current / total, 1.0))
        status.caption(message)

    with st.spinner("Loading listings..."):
        listings = scrape_area(url, fetch_furnish_details=fetch_furnish,
                               max_pages=5, progress_callback=on_progress)
    pb.empty()
    status.empty()

    if not listings:
        return False

    st.session_state["listings"]   = listings
    st.session_state["area_name"]  = name or url_to_area_name(url)
    st.session_state["scraped_at"] = datetime.now().strftime("%d %b %Y, %H:%M")
    st.session_state["source_url"] = url
    return True


def is_valid_input(text: str) -> bool:
    """True if text looks like a real area name or URL, not random chars."""
    import re
    cleaned = text.strip()
    if not cleaned:
        return False
    # Must contain at least one letter
    if not re.search(r'[a-zA-Z]', cleaned):
        return False
    return True


def resolve_exact_match(text: str):
    """
    Try to find an exact or close match from known areas.
    Returns (url, name) or (None, None).
    """
    t = text.strip().lower()
    # Check all known areas for exact/close name match
    for name, slug in KNOWN_AREAS:
        if t == name.lower() or t == slug.lower() or t == slug.replace("-", " "):
            return slug_to_full_url(slug), name
    # Fallback: partial match that is unambiguous (only 1 result)
    matches = search_areas(text, limit=2)
    if len(matches) == 1:
        return slug_to_full_url(matches[0][1]), matches[0][0]
    return None, None


# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown('<p class="main-title">🏠 SPEEDHOME Price Intelligence</p>', unsafe_allow_html=True)
st.markdown('<p class="main-subtitle">Automated rental price data from SPEEDHOME.com · Malaysia</p>', unsafe_allow_html=True)
st.divider()

# ─── Search ───────────────────────────────────────────────────────────────────
col_input, col_opts = st.columns([4, 1])
with col_input:
    user_input = st.text_input(
        "Search",
        placeholder="Type area name (e.g. Mont Kiara, Bangsar) or paste a SPEEDHOME URL",
        label_visibility="collapsed",
        key="search_input",
    )
with col_opts:
    fetch_furnish = st.checkbox("Fetch furnish details", value=False,
                                help="Visits each listing page for furnish status. Slower.")

# ── Helper text + suggestions ──
if not user_input:
    st.caption("Type an area name or URL above, then click **Search** to load data.")
elif user_input.startswith("http"):
    st.caption("URL detected — click **Search** to load listings.")
else:
    suggestions = search_areas(user_input, limit=8)
    if suggestions:
        st.markdown('<div class="suggest-label">💡 Click a suggestion to search immediately — or click <strong>Search</strong> for the closest match</div>',
                    unsafe_allow_html=True)
        cols = st.columns(min(len(suggestions), 5))
        for i, (name, slug) in enumerate(suggestions):
            with cols[i % 5]:
                if st.button(name, key=f"sug_{slug}"):
                    st.session_state["_auto_search_url"]  = slug_to_full_url(slug)
                    st.session_state["_auto_search_name"] = name
                    st.rerun()
    else:
        st.caption("No matching areas found — click **Search** to try anyway, or check your spelling.")

# ── Search button — disabled when input is empty ──
_, btn_col, _ = st.columns([4, 1, 4])
with btn_col:
    search_clicked = st.button(
        "Search",
        use_container_width=True,
        disabled=not bool(user_input),
    )

st.divider()

# ─── Search execution logic ───────────────────────────────────────────────────

# Case 1: suggestion pill was clicked → auto search
if "_auto_search_url" in st.session_state:
    url  = st.session_state.pop("_auto_search_url")
    name = st.session_state.pop("_auto_search_name")
    for k in ["listings", "area_name", "scraped_at", "source_url"]:
        st.session_state.pop(k, None)
    do_search(url, name, fetch_furnish)

# Case 2: Search button clicked
elif search_clicked and user_input:
    raw = user_input.strip()

    # Always clear previous results before attempting new search
    st.session_state.pop("listings", None)
    st.session_state.pop("area_name", None)
    st.session_state.pop("scraped_at", None)
    st.session_state.pop("source_url", None)

    if raw.startswith("http"):
        # Direct URL
        do_search(raw, url_to_area_name(raw), fetch_furnish)

    elif not is_valid_input(raw):
        # Garbage input
        st.warning(
            f"⚠️ **\"{raw}\"** doesn't look like a valid area name or URL. "
            "Try something like **Mont Kiara**, **Bangsar**, or paste a SPEEDHOME link directly."
        )

    else:
        # Try to find a match
        url, name = resolve_exact_match(raw)
        if url:
            do_search(url, name, fetch_furnish)
        else:
            matches = search_areas(raw, limit=8)
            if matches:
                st.warning(
                    f"⚠️ **\"{raw}\"** matches multiple areas. "
                    "Please click one of the suggestions above to search."
                )
            else:
                st.warning(
                    f"⚠️ No area found matching **\"{raw}\"**. "
                    "Try a different keyword or paste the SPEEDHOME URL directly."
                )

# ─── Results ──────────────────────────────────────────────────────────────────
if "listings" in st.session_state and st.session_state["listings"]:
    listings   = st.session_state["listings"]
    area_name  = st.session_state.get("area_name", "Unknown Area")
    scraped_at = st.session_state.get("scraped_at", "")
    source_url = st.session_state.get("source_url", "")

    listings_df = listings_to_dataframe(listings)
    summary_df  = compute_summary(listings)
    coverage    = get_rent_type_coverage(listings)

    prices       = [l["price_monthly"] for l in listings if l.get("price_monthly")]
    total_units  = len(listings)
    avg_price    = round(sum(prices) / len(prices)) if prices else 0
    median_price = sorted(prices)[len(prices) // 2] if prices else 0
    min_price    = min(prices) if prices else 0
    max_price    = max(prices) if prices else 0

    hc1, hc2 = st.columns([3, 1])
    with hc1:
        st.markdown(f'<p class="section-header">📍 {area_name}</p>', unsafe_allow_html=True)
    with hc2:
        if scraped_at:
            st.markdown(f'<div class="data-badge">✓ Data loaded · {scraped_at}</div>', unsafe_allow_html=True)
    if source_url:
        st.caption(f"Source: [{source_url}]({source_url})")

    # Metrics
    for col, label, value, sub in zip(
        st.columns(5),
        ["Total Listings", "Avg Price / Month", "Median Price", "Lowest Price", "Highest Price"],
        [str(total_units), f"RM {avg_price:,}", f"RM {int(median_price):,}",
         f"RM {int(min_price):,}", f"RM {int(max_price):,}"],
        ["active units found", "across all room types", "middle value",
         "cheapest listing", "most expensive"],
    ):
        with col:
            st.markdown(f"""
            <div class="stat-card">
              <div class="stat-label">{label}</div>
              <div class="stat-value">{value}</div>
              <div class="stat-sub">{sub}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("")

    # Coverage
    st.markdown('<p class="section-header">Rental Type Coverage</p>', unsafe_allow_html=True)
    for col, icon, label, cls, status_text, note in zip(
        st.columns(3),
        ["🚫", "✅", "✅"],
        ["Daily", "Monthly", "Yearly"],
        ["coverage-unavail", "coverage-avail", "coverage-avail"],
        ["Not available",
         f"{coverage['Monthly']['count']} listings available",
         f"{coverage['Yearly']['count']} listings available"],
        ["Daily rentals are not listed on SPEEDHOME. Platform is built for long-term tenancies.",
         "All listings include monthly pricing. This is SPEEDHOME's primary rental format.",
         "Yearly price = monthly × 12. Included automatically in all exports."],
    ):
        with col:
            st.markdown(f"""
            <div class="coverage-card {cls}">
              <div class="coverage-title">{icon} {label}</div>
              <div class="coverage-status">{status_text}</div>
              <div class="coverage-note">{note}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("")

    # Summary table
    st.markdown('<p class="section-header">Price Summary by Room Type</p>', unsafe_allow_html=True)
    st.caption("Fair Price uses a trimmed mean (excludes top/bottom 10% to reduce outlier skew).")
    if not summary_df.empty:
        disp = summary_df.copy()
        for c in ["Avg Price (RM)", "Median Price (RM)", "Mode Price (RM)",
                  "Fair Price (RM)", "Min Price (RM)", "Max Price (RM)"]:
            if c in disp.columns:
                disp[c] = disp[c].apply(lambda x: f"RM {int(x):,}" if pd.notna(x) and x != "N/A" else "N/A")
        disp["Avg Size (sqft)"] = disp["Avg Size (sqft)"].apply(
            lambda x: f"{int(x):,} sqft" if x != "N/A" else "N/A")
        st.dataframe(disp, use_container_width=True, hide_index=True)

    # Chart
    st.markdown('<p class="section-header">Avg vs Median Price by Room Type</p>', unsafe_allow_html=True)
    st.caption("Large gaps between avg and median indicate price outliers in that segment.")
    if not summary_df.empty and len(summary_df) > 1:
        st.bar_chart(
            summary_df[["Room Type", "Avg Price (RM)", "Median Price (RM)"]].set_index("Room Type"),
            color=["#2563eb", "#93c5fd"]
        )

    # Listings table
    st.markdown('<p class="section-header">All Listings</p>', unsafe_allow_html=True)
    f1, f2, f3 = st.columns(3)
    room_types    = ["All"] + sorted(listings_df["Room Type"].unique().tolist())
    furnish_types = ["All"] + sorted(listings_df["Furnish Status"].unique().tolist())
    with f1: filter_room    = st.selectbox("Room Type",      room_types,    key="filter_room")
    with f2: filter_furnish = st.selectbox("Furnish Status", furnish_types, key="filter_furnish")
    with f3:
        pmin = int(min_price) if min_price else 0
        pmax = int(max_price) if max_price else 10000
        price_range = st.slider("Price Range (RM/month)", pmin, pmax, (pmin, pmax), step=100, key="price_range")

    filtered_df = listings_df.copy()
    if filter_room    != "All": filtered_df = filtered_df[filtered_df["Room Type"]      == filter_room]
    if filter_furnish != "All": filtered_df = filtered_df[filtered_df["Furnish Status"] == filter_furnish]
    filtered_df = filtered_df[
        filtered_df["Price/Month (RM)"].apply(
            lambda x: price_range[0] <= x <= price_range[1] if pd.notna(x) else False)
    ]

    st.caption(
        f"Showing **{len(filtered_df)}** of **{len(listings_df)}** listings · "
        f"Room: {filter_room} · Furnish: {filter_furnish} · "
        f"Price: RM {price_range[0]:,} – RM {price_range[1]:,}"
    )
    st.dataframe(
        filtered_df, use_container_width=True, hide_index=True,
        column_config={
            "Listing URL":      st.column_config.LinkColumn("View",          display_text="Open ↗"),
            "Price/Month (RM)": st.column_config.NumberColumn("Price/Month", format="RM %d"),
            "Price/Year (RM)":  st.column_config.NumberColumn("Price/Year",  format="RM %d"),
            "Size (sqft)":      st.column_config.NumberColumn("Size",        format="%.0f sqft"),
        },
    )

    # Downloads
    st.markdown('<p class="section-header">Download Data</p>', unsafe_allow_html=True)

    filtered_count = len(filtered_df)
    is_filtered = filtered_count < len(listings_df)
    filter_note = (
        f"Filtered: Room={filter_room}, Furnish={filter_furnish}, Price=RM {price_range[0]:,}–{price_range[1]:,}"
        if is_filtered else "All listings (no active filters)"
    )

    xlsx_fn, csv_fn = get_filename(area_name, "xlsx"), get_filename(area_name, "csv")
    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label=f"⬇  Download Excel (.xlsx)",
            data=export_to_excel(filtered_df, summary_df, area_name),
            file_name=xlsx_fn,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
        st.markdown(
            f'<div class="dl-info">📊 {filtered_count} listings · Price summary · Metadata<br>'
            f'{filter_note}<br><code>{xlsx_fn}</code></div>',
            unsafe_allow_html=True
        )
    with dl2:
        st.download_button(
            label=f"⬇  Download CSV",
            data=export_to_csv(filtered_df),
            file_name=csv_fn,
            mime="text/csv",
            use_container_width=True,
        )
        st.markdown(
            f'<div class="dl-info">📄 {filtered_count} listings · All columns · Raw data<br>'
            f'{filter_note}<br><code>{csv_fn}</code></div>',
            unsafe_allow_html=True
        )

else:
    st.markdown("""
    <div style="text-align:center; padding: 4rem 1rem;">
      <div style="font-size: 2.5rem; margin-bottom: 1rem;">🔍</div>
      <div style="font-size: 1.05rem; font-weight: 600; margin-bottom: 0.5rem;">
        Search for a rental area to get started
      </div>
      <div style="font-size: 0.88rem; opacity: 0.6; line-height: 1.8;">
        Type a partial name like <strong>mont</strong> and click a suggestion<br>
        — or type the full name and press <strong>Search</strong>
      </div>
    </div>
    """, unsafe_allow_html=True)

st.divider()
st.markdown('<div style="text-align:center; font-size:0.76rem; opacity:0.4;">Data sourced from '
            '<a href="https://speedhome.com" target="_blank">SPEEDHOME.com</a> · '
            'Respects robots.txt · For informational use only</div>', unsafe_allow_html=True)

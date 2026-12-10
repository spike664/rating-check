"""Localhost-only interactive Streamlit explorer for Rating Check.

Run from the repository root after building processed tables and results:
    streamlit run app/streamlit_app.py
"""

from pathlib import Path

import streamlit as st

from ratingcheck import explorer, explorer_html

PROCESSED = Path("data/processed")
RESULTS = Path("results")


@st.cache_data
def _build_page_html() -> str:
    summary, lolo = explorer.load_summary_bundle(RESULTS)
    player_table = None
    player_records = []
    if (PROCESSED / "player_season.csv").exists():
        player_table, _ = explorer.load_explorer_data(PROCESSED, RESULTS)
        player_records = explorer_html.build_player_records(player_table)
    rating_records = explorer_html.build_rating_records(summary, lolo, player_table)
    return explorer_html.render_explorer_html(rating_records, player_records)


def main() -> None:
    st.set_page_config(page_title="Rating Check Explorer", layout="wide")
    st.markdown(
        """
        <style>
        #MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; }
        [data-testid="stHeader"] { height: 0; min-height: 0; }
        .block-container { padding: 0.25rem 0.5rem 1rem 0.5rem; max-width: 1240px; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    if not (RESULTS / "results_table.csv").exists() or not (RESULTS / "lolo_cells.csv").exists():
        st.error("Result tables not found in `results/`. Run `python scripts/run_all.py` first.")
        return

    html = _build_page_html()
    st.iframe(html, width="stretch", height="content", alt="Rating Check interactive explorer")


if __name__ == "__main__":
    main()

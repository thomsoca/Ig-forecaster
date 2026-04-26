"""IG Forecaster — main UI router.

Sets up:
  • Top strip: scenario toggle, Run Forecast button, snapshot label, MC progress
  • Sidebar: page nav, snapshot manager, DB admin
  • Page dispatch: Inputs, Calculations, Output, Tender & Tolling

Page modules live in ui/pages/ and expose `render(state)`.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from modules import db
from modules import snapshots as snap
from modules import scenarios as scn

st.set_page_config(
    page_title="IG Forecaster",
    page_icon="💉",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─── BOOTSTRAP ─────────────────────────────────────────────

if not db.db_exists():
    with st.spinner("First run — seeding dummy database (one-time, ~5 seconds)..."):
        from data import seed_dummy_data
        seed_dummy_data.main(reset=False)
        db.init_schema()
        scn.seed_default_scenarios()
    st.success("Database ready.")
else:
    db.ensure_migrations()
    scn.seed_default_scenarios()


# ─── SESSION STATE DEFAULTS ────────────────────────────────

DEFAULTS = {
    "scenario": "Base",                    # 'Low' | 'Base' | 'High' | 'Simulated'
    "active_run_id": None,
    "active_run_label": None,
    "mc_iterations": 10000,
    "mc_seed": 42,
    "mc_sampling": "lhs",
    "forecast_horizon_years": 5,
    "page": "Inputs",
    "selected_market": "US",
    "selected_indication": "PID",
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


# ─── TOP STRIP ─────────────────────────────────────────────

def render_top_strip():
    """Persistent header: scenario toggle, run button, active snapshot, MC config."""
    bar = st.container()
    with bar:
        c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 3, 2])

        with c1:
            st.markdown("### 💉 IG Forecaster")
            st.caption("Pilot · 7 markets · Dummy data")

        with c2:
            scenario = st.radio(
                "Scenario",
                ["Low", "Base", "High", "Simulated"],
                index=["Low", "Base", "High", "Simulated"].index(st.session_state.scenario),
                horizontal=True,
                key="scenario_toggle",
            )
            if scenario != st.session_state.scenario:
                st.session_state.scenario = scenario

        with c3:
            if st.session_state.scenario == "Simulated":
                with st.expander("⚙️ MC settings", expanded=False):
                    st.session_state.mc_iterations = st.number_input(
                        "Iterations", min_value=100, max_value=50000,
                        value=st.session_state.mc_iterations, step=1000,
                    )
                    st.session_state.mc_seed = st.number_input(
                        "Seed", min_value=0, value=st.session_state.mc_seed, step=1,
                    )
                    st.session_state.mc_sampling = st.selectbox(
                        "Sampling", ["lhs", "mc"],
                        index=0 if st.session_state.mc_sampling == "lhs" else 1,
                    )
            else:
                st.markdown("**Mode:** Deterministic")
                st.caption(f"{st.session_state.scenario} scenario, point estimates")

        with c4:
            label = st.text_input(
                "Snapshot label (optional)",
                value="",
                placeholder="e.g. 'Aug-Forecast-Submission'",
                key="snapshot_label_input",
            )
            run_clicked = st.button(
                f"▶ Run Forecast ({st.session_state.scenario})",
                type="primary",
                width='stretch',
            )

        with c5:
            st.metric(
                "Active snapshot",
                st.session_state.active_run_label or "(none yet)",
                help="The snapshot currently displayed in Output and Calculations.",
            )

    if run_clicked:
        _trigger_run(label)

    st.divider()


def _trigger_run(user_label: str):
    """Wire-stub: create a run, freeze inputs, mark complete.

    Engine wiring (M3-M12) replaces the calculation step in later phases.
    For Phase 1 of the rebuild we just persist a stub so snapshot UX works.
    """
    scenario = st.session_state.scenario
    run_mode = "simulated" if scenario == "Simulated" else "deterministic"

    scenario_id_map = {
        "Low": "SCEN_LOW", "Base": "SCEN_BASE", "High": "SCEN_HIGH", "Simulated": "SCEN_BASE",
    }

    with st.status(f"Running {scenario} forecast...", expanded=True) as status:
        st.write("Creating run header...")
        run_id = snap.create_run(
            scenario_name=scenario,
            run_mode=run_mode,
            scenario_id=scenario_id_map[scenario],
            iterations=st.session_state.mc_iterations if run_mode == "simulated" else 1,
            mc_seed=st.session_state.mc_seed if run_mode == "simulated" else None,
            sampling_method=st.session_state.mc_sampling if run_mode == "simulated" else None,
            user_label=user_label or None,
            forecast_horizon_years=st.session_state.forecast_horizon_years,
        )
        st.write("Freezing input snapshot...")
        snap.freeze_inputs(run_id)

        st.write("⏸ Calculation engine not wired yet (Phase 2-6 of rebuild). Snapshot saved as stub.")
        snap.mark_run_complete(run_id)

        st.session_state.active_run_id = run_id
        st.session_state.active_run_label = user_label or run_id.split("_")[-1]
        status.update(label=f"Run complete: {run_id}", state="complete")
    st.rerun()


# ─── SIDEBAR ───────────────────────────────────────────────

def render_sidebar():
    st.sidebar.title("Navigation")
    pages = ["Inputs", "Calculations", "Output Dashboard", "Tender & Tolling"]
    st.session_state.page = st.sidebar.radio(
        "Page", pages, index=pages.index(st.session_state.page) if st.session_state.page in pages else 0,
    )

    st.sidebar.divider()
    st.sidebar.subheader("📁 Snapshots")

    runs_df = snap.list_runs(limit=20)
    if len(runs_df) == 0:
        st.sidebar.caption("No snapshots yet. Run a forecast to create one.")
    else:
        runs_df["display"] = runs_df.apply(
            lambda r: f"{r['user_label'] or r['run_id'][-6:]} · {r['scenario_name']} · {str(r['run_timestamp'])[:16]}",
            axis=1,
        )
        chosen = st.sidebar.selectbox(
            "Active snapshot",
            options=runs_df["run_id"].tolist(),
            format_func=lambda rid: runs_df[runs_df.run_id == rid]["display"].iloc[0],
            index=0 if st.session_state.active_run_id is None else (
                runs_df["run_id"].tolist().index(st.session_state.active_run_id)
                if st.session_state.active_run_id in runs_df["run_id"].tolist() else 0
            ),
        )
        if chosen and chosen != st.session_state.active_run_id:
            st.session_state.active_run_id = chosen
            row = runs_df[runs_df.run_id == chosen].iloc[0]
            st.session_state.active_run_label = row["user_label"] or chosen[-6:]

        col_a, col_b = st.sidebar.columns(2)
        with col_a:
            if st.button("⬇ Download", width='stretch', key="dl_snap"):
                if st.session_state.active_run_id:
                    payload = snap.export_run_to_json(st.session_state.active_run_id)
                    st.sidebar.download_button(
                        "Save JSON",
                        data=payload,
                        file_name=f"{st.session_state.active_run_id}.json",
                        mime="application/json",
                        width='stretch',
                        key="dl_snap_btn",
                    )
        with col_b:
            if st.button("🗑 Delete", width='stretch', key="del_snap"):
                if st.session_state.active_run_id:
                    snap.delete_run(st.session_state.active_run_id)
                    st.session_state.active_run_id = None
                    st.session_state.active_run_label = None
                    st.rerun()

    st.sidebar.divider()
    with st.sidebar.expander("⬆ Upload snapshot"):
        upload = st.file_uploader("Snapshot JSON", type=["json"], key="snap_upload")
        if upload is not None:
            try:
                rid = snap.import_run_from_json(upload.read().decode("utf-8"))
                st.success(f"Imported: {rid}")
                st.session_state.active_run_id = rid
                st.rerun()
            except Exception as e:
                st.error(f"Import failed: {e}")

    st.sidebar.divider()
    with st.sidebar.expander("🔧 Database admin"):
        st.caption("Reset wipes edits and snapshots, reloads dummy data.")
        if st.button("Reset to dummy data", type="secondary"):
            from data import seed_dummy_data
            seed_dummy_data.main(reset=True)
            db.init_schema()
            scn.seed_default_scenarios()
            st.session_state.active_run_id = None
            st.session_state.active_run_label = None
            st.success("Database reset.")
            st.rerun()


# ─── PAGE DISPATCH ─────────────────────────────────────────

def dispatch():
    page = st.session_state.page
    if page == "Inputs":
        from ui.pages import inputs_page
        inputs_page.render()
    elif page == "Calculations":
        from ui.pages import calculations_page
        calculations_page.render()
    elif page == "Output Dashboard":
        from ui.pages import output_page
        output_page.render()
    elif page == "Tender & Tolling":
        from ui.pages import tender_tolling_page
        tender_tolling_page.render()


# ─── MAIN ──────────────────────────────────────────────────

render_top_strip()
render_sidebar()
dispatch()

import io
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Student Performance Dashboard", page_icon="🎓", layout="wide")

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "Student_performance.db"
TABLE = "students"

REQUIRED_COLUMNS = [
    "Hours_Studied",
    "Attendance",
    "Gender",
    "Parental_Involvement",
    "Access_to_Resources",
    "Motivation_Level",
    "Exam_Score",
]

DB_FIELDS = [
    "Gender",
    "Age",
    "Hours_Studied",
    "Attendance",
    "Parental_Involvement",
    "Access_to_Resources",
    "Motivation_Level",
    "Exam_Score",
]

INDIGO = "#4f46e5"
VIOLET = "#7c3aed"
PINK = "#db2777"
GREEN = "#10b981"
AMBER = "#f59e0b"
RED = "#ef4444"
SKY = "#0ea5e9"
CATEGORY_COLORS = {"Excellent": GREEN, "Good": INDIGO, "Needs Improvement": RED}

CSS = """
<style>
.block-container {padding-top: 3.6rem; max-width: 1350px;}
.hero {
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%);
    border-radius: 20px;
    padding: 1.7rem 2.1rem;
    margin-bottom: 1.3rem;
    box-shadow: 0 10px 30px rgba(79, 70, 229, 0.28);
}
.hero h1 {color: #ffffff !important; margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800;}
.hero p {color: rgba(255, 255, 255, 0.88); margin: 0.35rem 0 0 0; font-size: 1rem;}
.hero .chips {margin-top: 0.9rem;}
.hero .chip {
    display: inline-block;
    background: rgba(255, 255, 255, 0.18);
    color: #ffffff;
    border-radius: 999px;
    padding: 0.2rem 0.85rem;
    margin-right: 0.45rem;
    font-size: 0.82rem;
    font-weight: 600;
}
.kpi {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-left: 6px solid var(--accent);
    border-radius: 14px;
    padding: 0.95rem 1.1rem;
    margin-bottom: 0.8rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}
.kpi-icon {
    font-size: 1.55rem;
    width: 2.7rem;
    height: 2.7rem;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: color-mix(in srgb, var(--accent) 14%, white);
}
.kpi-label {color: #6b7280; font-size: 0.74rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;}
.kpi-value {color: #111827; font-size: 1.55rem; font-weight: 800; line-height: 1.2;}
.section-title {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    font-size: 1.25rem;
    font-weight: 800;
    margin: 1.4rem 0 0.7rem 0;
}
.section-title::before {
    content: "";
    width: 6px;
    height: 1.4rem;
    border-radius: 4px;
    background: linear-gradient(180deg, #4f46e5, #db2777);
}
.legend-row {display: flex; align-items: center; gap: 0.55rem; margin: 0.3rem 0; font-size: 0.9rem;}
.legend-dot {width: 0.8rem; height: 0.8rem; border-radius: 50%; display: inline-block;}
.side-card {
    background: rgba(127, 127, 127, 0.1);
    border-radius: 12px;
    padding: 0.7rem 0.9rem;
    margin: 0.5rem 0;
    font-size: 0.88rem;
}
button[data-baseweb="tab"] {font-weight: 700; padding: 0.55rem 1.1rem;}
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: 10px;
    font-weight: 700;
    padding: 0.45rem 1.2rem;
}
div[data-testid="stForm"] {border-radius: 14px; border: 1px solid rgba(127, 127, 127, 0.25);}
.footer {text-align: center; opacity: 0.6; font-size: 0.82rem; margin-top: 2.5rem;}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


def show_df(data, **kwargs):
    try:
        st.dataframe(data, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(data, use_container_width=True, **kwargs)


def section(title: str, icon: str = ""):
    st.markdown(f'<div class="section-title"><span>{icon}</span><span>{title}</span></div>', unsafe_allow_html=True)


def kpi_row(items):
    cols = st.columns(len(items))
    for col, (icon, label, value, accent) in zip(cols, items):
        col.markdown(
            f'<div class="kpi" style="--accent:{accent}"><div class="kpi-icon">{icon}</div>'
            f'<div><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div></div>',
            unsafe_allow_html=True,
        )


def new_chart(title: str, size=(5.6, 4.0)):
    fig, ax = plt.subplots(figsize=size)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_title(title, fontsize=12, fontweight="bold", color="#111827", pad=12)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#d1d5db")
    ax.tick_params(colors="#4b5563", labelsize=9)
    ax.xaxis.label.set_color("#374151")
    ax.yaxis.label.set_color("#374151")
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax


def find_csv_files() -> list:
    return sorted(p.name for p in APP_DIR.glob("*.csv"))


@st.cache_data(show_spinner=False)
def read_csv_from_path(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    return df


def clean_data(df: pd.DataFrame):
    before = df.isna().sum()
    cleaned = df.ffill().bfill()
    report_df = pd.DataFrame(
        {
            "Column": before[before > 0].index,
            "Missing values filled": before[before > 0].values,
            "Method": "Forward fill, then backward fill",
        }
    )
    return cleaned.reset_index(drop=True), before, report_df


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    hours = df["Hours_Studied"].astype(float)
    df["Study_Efficiency"] = np.where(hours > 0, df["Exam_Score"] / hours.where(hours > 0), 0.0).round(3)

    score = df["Exam_Score"]
    df["Performance_Category"] = np.select(
        [score > 80, score >= 60],
        ["Excellent", "Good"],
        default="Needs Improvement",
    )
    return df


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABLE} (
                Student_ID           INTEGER PRIMARY KEY AUTOINCREMENT,
                Gender               TEXT,
                Age                  INTEGER,
                Hours_Studied        REAL,
                Attendance           REAL,
                Parental_Involvement TEXT,
                Access_to_Resources  TEXT,
                Motivation_Level     TEXT,
                Exam_Score           REAL
            )
            """
        )


def db_count() -> int:
    with get_conn() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]


def load_csv_into_db(df: pd.DataFrame, replace: bool = False) -> int:
    data = pd.DataFrame({c: df[c] if c in df.columns else None for c in DB_FIELDS})
    data = data.astype(object).where(data.notna(), None)
    placeholders = ",".join("?" * len(DB_FIELDS))
    with get_conn() as conn:
        if replace:
            conn.execute(f"DELETE FROM {TABLE}")
            conn.execute("DELETE FROM sqlite_sequence WHERE name = ?", (TABLE,))
        conn.executemany(
            f"INSERT INTO {TABLE} ({','.join(DB_FIELDS)}) VALUES ({placeholders})",
            data.values.tolist(),
        )
    return len(data)


def fetch_students(student_id=None, limit=None) -> pd.DataFrame:
    query = f"SELECT * FROM {TABLE}"
    params = []
    if student_id is not None:
        query += " WHERE Student_ID = ?"
        params.append(int(student_id))
    query += " ORDER BY Student_ID DESC" if student_id is None else ""
    if limit:
        query += f" LIMIT {int(limit)}"
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)


def query_students(filters: dict, limit: int, newest_first: bool = True):
    clauses = []
    params = []
    for column, values in filters.items():
        if not values:
            clauses.append("1 = 0")
            continue
        clauses.append(f"{column} IN ({','.join('?' * len(values))})")
        params.extend(values)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    direction = "DESC" if newest_first else "ASC"
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM {TABLE}{where}", params).fetchone()[0]
        rows = pd.read_sql_query(
            f"SELECT * FROM {TABLE}{where} ORDER BY Student_ID {direction} LIMIT ?",
            conn,
            params=params + [int(limit)],
        )
    return rows, total


def insert_student(rec: dict) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            f"INSERT INTO {TABLE} ({','.join(DB_FIELDS)}) VALUES ({','.join('?' * len(DB_FIELDS))})",
            [rec[f] for f in DB_FIELDS],
        )
        return cur.lastrowid


def update_student(student_id: int, rec: dict) -> bool:
    assignments = ", ".join(f"{f} = ?" for f in DB_FIELDS)
    with get_conn() as conn:
        cur = conn.execute(
            f"UPDATE {TABLE} SET {assignments} WHERE Student_ID = ?",
            [rec[f] for f in DB_FIELDS] + [int(student_id)],
        )
        return cur.rowcount > 0


def delete_student(student_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute(f"DELETE FROM {TABLE} WHERE Student_ID = ?", (int(student_id),))
        return cur.rowcount > 0


def category_options(column: str, defaults: list) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT DISTINCT {column} FROM {TABLE} WHERE {column} IS NOT NULL"
        ).fetchall()
    values = sorted({r[0] for r in rows})
    return values or defaults


def draw_pie_with_arrows(ax, labels, values, colors):
    total = float(sum(values))
    wedges, _ = ax.pie(
        values,
        colors=colors,
        startangle=90,
        counterclock=True,
        wedgeprops=dict(edgecolor="white", linewidth=2, width=0.62),
    )

    items = []
    for wedge, label, value in zip(wedges, labels, values):
        angle = (wedge.theta1 + wedge.theta2) / 2.0
        x = np.cos(np.deg2rad(angle))
        y = np.sin(np.deg2rad(angle))
        items.append({"label": label, "pct": value / total * 100, "x": x, "y": y})

    min_gap = 0.38
    for side in (1, -1):
        group = sorted((i for i in items if (i["x"] >= 0) == (side == 1)), key=lambda i: i["y"])
        last_y = -np.inf
        for item in group:
            text_y = max(item["y"] * 1.35, last_y + min_gap)
            item["text_y"] = text_y
            last_y = text_y

    for item in items:
        side = 1 if item["x"] >= 0 else -1
        ax.annotate(
            f"{item['label']}\n{item['pct']:.1f}%",
            xy=(item["x"] * 0.95, item["y"] * 0.95),
            xytext=(side * 1.6, item["text_y"]),
            ha="left" if side == 1 else "right",
            va="center",
            fontsize=9,
            fontweight="bold",
            color="#111827",
            arrowprops=dict(arrowstyle="-|>", color="#6b7280", lw=1, shrinkA=2, shrinkB=0),
        )

    ax.set_xlim(-2.6, 2.6)
    ax.set_ylim(-1.5, 1.7)
    ax.set_aspect("equal")
    ax.axis("off")


csv_files = find_csv_files()
raw_df = None

with st.sidebar:
    st.markdown("### 📂 Data source")
    if csv_files:
        chosen = st.selectbox("Dataset found in the folder", csv_files)
        raw_df = read_csv_from_path(str(APP_DIR / chosen))
    else:
        st.warning("No CSV file found next to app.py.")

if raw_df is None:
    st.markdown(
        '<div class="hero"><h1>🎓 Student Performance Dashboard</h1>'
        "<p>Add your dataset CSV to the same folder as app.py to get started.</p></div>",
        unsafe_allow_html=True,
    )
    st.info("Put your dataset (for example `StudentPerformanceFactors.csv`) in the same folder as `app.py`.")
    st.stop()

missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw_df.columns]
if missing_cols:
    st.error(f"The dataset is missing required column(s): {', '.join(missing_cols)}")
    st.stop()

df_clean, missing_before, cleaning_report = clean_data(raw_df)
df = add_features(df_clean)

init_db()
imported_now = 0
if db_count() == 0:
    imported_now = load_csv_into_db(df_clean)

with st.sidebar:
    st.markdown(
        f'<div class="side-card">📄 <b>{chosen}</b><br>{raw_df.shape[0]:,} rows · {raw_df.shape[1]} columns</div>',
        unsafe_allow_html=True,
    )
    st.markdown("### 🏷️ Performance categories")
    st.markdown(
        '<div class="legend-row"><span class="legend-dot" style="background:%s"></span>Excellent: score above 80</div>'
        '<div class="legend-row"><span class="legend-dot" style="background:%s"></span>Good: score 60 to 80</div>'
        '<div class="legend-row"><span class="legend-dot" style="background:%s"></span>Needs Improvement: below 60</div>'
        % (GREEN, INDIGO, RED),
        unsafe_allow_html=True,
    )
    st.markdown("### 🗄️ Database")
    st.markdown(
        f'<div class="side-card">🗂️ <b>Student_performance.db</b><br>Table: {TABLE}<br>Records: {db_count():,}</div>',
        unsafe_allow_html=True,
    )

st.markdown(
    f"""
    <div class="hero">
        <h1>🎓 Student Performance Dashboard</h1>
        <p>Analytics, insights and record management for student exam results.</p>
        <div class="chips">
            <span class="chip">👩‍🎓 {len(df):,} students</span>
            <span class="chip">📊 Avg score {df['Exam_Score'].mean():.1f}</span>
            <span class="chip">🗄️ SQLite connected</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_data, tab_dash, tab_db = st.tabs(["📋 Data Overview", "📊 Dashboard", "🗄️ SQLite & CRUD"])

with tab_data:
    section("First 10 records", "👀")
    show_df(raw_df.head(10))

    section("Dataset information", "ℹ️")
    kpi_row(
        [
            ("🧾", "Rows", f"{raw_df.shape[0]:,}", INDIGO),
            ("🧱", "Columns", f"{raw_df.shape[1]}", VIOLET),
            ("⚠️", "Missing values", f"{int(raw_df.isna().sum().sum()):,}", AMBER),
        ]
    )

    info_df = pd.DataFrame(
        {
            "Column": raw_df.columns,
            "Non-Null Count": raw_df.notna().sum().values,
            "Null Count": raw_df.isna().sum().values,
            "Dtype": raw_df.dtypes.astype(str).values,
            "Unique Values": raw_df.nunique().values,
        }
    )
    show_df(info_df, hide_index=True)

    with st.expander("Raw `df.info()` output"):
        buf = io.StringIO()
        raw_df.info(buf=buf)
        st.code(buf.getvalue())

    with st.expander("Summary statistics (numeric columns)"):
        show_df(raw_df.describe().T)

    section("Missing value handling", "🩹")
    missing_series = missing_before[missing_before > 0]
    if missing_series.empty:
        st.success("No missing values were found, so no cleaning was necessary.")
    else:
        left, right = st.columns([1, 2])
        with left:
            st.write("Missing values per column (before cleaning):")
            show_df(missing_series.rename("Missing").to_frame())
        with right:
            st.write(
                "Strategy: every missing value is filled using **forward fill** (copy the previous "
                "row's value), then **backward fill** (copy the next row's value) for any gaps left "
                "at the very start of the data."
            )
            show_df(cleaning_report, hide_index=True)
            st.success(f"After cleaning, remaining missing values: {int(df_clean.isna().sum().sum())}")

    section("New columns", "✨")
    st.markdown(
        "- **Study_Efficiency** = `Exam_Score / Hours_Studied` (0 when no hours were studied)\n"
        "- **Performance_Category**: *Excellent* (> 80), *Good* (60 to 80), *Needs Improvement* (< 60)"
    )
    show_df(df[["Hours_Studied", "Exam_Score", "Study_Efficiency", "Performance_Category"]].head(10))

    section("NumPy analysis", "🧮")
    scores = df["Exam_Score"].to_numpy(dtype=float)
    hours = df["Hours_Studied"].to_numpy(dtype=float)

    kpi_row(
        [
            ("📈", "Mean exam score", f"{np.mean(scores):.2f}", INDIGO),
            ("🎯", "Median exam score", f"{np.median(scores):.2f}", VIOLET),
            ("📏", "Std. dev. exam score", f"{np.std(scores):.2f}", PINK),
        ]
    )
    kpi_row(
        [
            ("⏬", "Min hours studied", f"{np.min(hours):.0f}", SKY),
            ("⏫", "Max hours studied", f"{np.max(hours):.0f}", AMBER),
            ("🏆", "Students scoring above 80", f"{int(np.sum(scores > 80)):,}", GREEN),
        ]
    )
    st.caption("Standard deviation uses the population formula (`np.std`, ddof=0).")

with tab_dash:
    section("Filters", "🎛️")
    filter_cols = {
        "Gender": "Gender",
        "Parental_Involvement": "Parental involvement",
        "Access_to_Resources": "Access to resources",
        "Motivation_Level": "Motivation level",
    }
    mask = pd.Series(True, index=df.index)
    with st.container(border=True):
        fcols = st.columns(4)
        for (col, label), holder in zip(filter_cols.items(), fcols):
            options = sorted(df[col].dropna().unique().tolist())
            selected = holder.multiselect(label, options, default=options, key=f"flt_{col}")
            mask &= df[col].isin(selected)
    filtered = df[mask]

    st.caption(f"Showing **{len(filtered):,}** of {len(df):,} students")

    if filtered.empty:
        st.warning("No students match the selected filters. Please widen your selection.")
    else:
        section("Overall student statistics", "📌")
        kpi_row(
            [
                ("👩‍🎓", "Students", f"{len(filtered):,}", INDIGO),
                ("📝", "Average exam score", f"{filtered['Exam_Score'].mean():.2f}", GREEN),
                ("🗓️", "Average attendance", f"{filtered['Attendance'].mean():.2f}%", AMBER),
                ("⏱️", "Average study hours", f"{filtered['Hours_Studied'].mean():.2f}", PINK),
            ]
        )

        section("Visualisations", "📊")
        row1_a, row1_b = st.columns(2)

        with row1_a:
            with st.container(border=True):
                avg_by_gender = filtered.groupby("Gender")["Exam_Score"].mean().sort_index()
                fig, ax = new_chart("Average Exam Score by Gender")
                bars = ax.bar(
                    avg_by_gender.index,
                    avg_by_gender.values,
                    color=[INDIGO, PINK, AMBER][: len(avg_by_gender)],
                    width=0.55,
                )
                ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=10, fontweight="bold", color="#111827")
                ax.set_xlabel("Gender")
                ax.set_ylabel("Average Exam Score")
                ax.set_ylim(0, max(avg_by_gender.max() * 1.15, 1))
                st.pyplot(fig)
                plt.close(fig)

        with row1_b:
            with st.container(border=True):
                order = ["Excellent", "Good", "Needs Improvement"]
                cat_counts = filtered["Performance_Category"].value_counts().reindex(order).fillna(0)
                cat_counts = cat_counts[cat_counts > 0]
                fig, ax = new_chart("Students by Performance Category")
                draw_pie_with_arrows(
                    ax,
                    list(cat_counts.index),
                    list(cat_counts.values),
                    [CATEGORY_COLORS[c] for c in cat_counts.index],
                )
                st.pyplot(fig)
                plt.close(fig)

        row2_a, row2_b = st.columns(2)

        with row2_a:
            with st.container(border=True):
                fig, ax = new_chart("Distribution of Exam Scores")
                ax.hist(filtered["Exam_Score"], bins=20, color=VIOLET, edgecolor="white")
                ax.axvline(filtered["Exam_Score"].mean(), color=PINK, linestyle="--", linewidth=1.6, label="Mean")
                ax.legend(frameon=False, fontsize=9)
                ax.set_xlabel("Exam Score")
                ax.set_ylabel("Number of Students")
                st.pyplot(fig)
                plt.close(fig)

        with row2_b:
            with st.container(border=True):
                fig, ax = new_chart("Hours Studied vs Exam Score")
                ax.scatter(
                    filtered["Hours_Studied"],
                    filtered["Exam_Score"],
                    alpha=0.45,
                    s=16,
                    color=SKY,
                    edgecolors="none",
                )
                ax.set_xlabel("Hours Studied")
                ax.set_ylabel("Exam Score")
                st.pyplot(fig)
                plt.close(fig)

        section("Average exam score by parental involvement", "👪")
        level_order = {"Low": 0, "Medium": 1, "High": 2}
        summary = (
            filtered.groupby("Parental_Involvement")
            .agg(
                Students=("Exam_Score", "size"),
                Average_Exam_Score=("Exam_Score", "mean"),
                Median_Exam_Score=("Exam_Score", "median"),
                Average_Attendance=("Attendance", "mean"),
                Average_Hours_Studied=("Hours_Studied", "mean"),
            )
            .round(2)
            .reset_index()
        )
        summary = summary.sort_values(
            "Parental_Involvement", key=lambda s: s.map(level_order).fillna(99)
        )
        show_df(
            summary,
            hide_index=True,
            column_config={
                "Average_Exam_Score": st.column_config.ProgressColumn(
                    "Average_Exam_Score", min_value=0, max_value=100, format="%.2f"
                )
            },
        )

        section("Filtered records", "🧾")
        show_df(filtered, hide_index=True)

        st.download_button(
            "⬇️ Download filtered records (CSV)",
            data=filtered.to_csv(index=False).encode("utf-8"),
            file_name="filtered_students.csv",
            mime="text/csv",
            type="primary",
        )

with tab_db:
    if imported_now:
        st.success(f"Database was empty, so {imported_now:,} records from the CSV were inserted.")
        if "Age" not in df_clean.columns:
            st.info("The CSV has no `Age` column, so existing records have Age stored as NULL.")

    d1, d2 = st.columns([4, 1])
    with d1:
        kpi_row([("🗄️", "Records in database", f"{db_count():,}", INDIGO)])
    with d2:
        st.write("")
        if st.button("🔄 Reset DB from CSV", help="Deletes all database records and re-imports the CSV"):
            n = load_csv_into_db(df_clean, replace=True)
            st.success(f"Database reset. {n:,} records imported.")
            st.rerun()

    gender_opts = category_options("Gender", ["Male", "Female"])
    parent_opts = category_options("Parental_Involvement", ["Low", "Medium", "High"])
    access_opts = category_options("Access_to_Resources", ["Low", "Medium", "High"])
    motiv_opts = category_options("Motivation_Level", ["Low", "Medium", "High"])

    def record_form(prefix: str, defaults: dict, submit_label: str):

        def idx(options, value):
            return options.index(value) if value in options else 0

        with st.form(f"{prefix}_form"):
            a, b, c = st.columns(3)
            gender = a.selectbox("Gender", gender_opts, index=idx(gender_opts, defaults.get("Gender")))
            age = b.number_input("Age", 5, 100, int(defaults.get("Age") or 18))
            hours = c.number_input("Hours studied (per week)", 0.0, 100.0, float(defaults.get("Hours_Studied") or 20.0), step=1.0)
            d, e, f = st.columns(3)
            attendance = d.number_input("Attendance (%)", 0.0, 100.0, float(defaults.get("Attendance") or 80.0), step=1.0)
            score = e.number_input("Exam score", 0.0, 100.0, float(defaults.get("Exam_Score") or 70.0), step=1.0)
            parent = f.selectbox("Parental involvement", parent_opts, index=idx(parent_opts, defaults.get("Parental_Involvement")))
            g, h, _ = st.columns(3)
            access = g.selectbox("Access to resources", access_opts, index=idx(access_opts, defaults.get("Access_to_Resources")))
            motiv = h.selectbox("Motivation level", motiv_opts, index=idx(motiv_opts, defaults.get("Motivation_Level")))
            submitted = st.form_submit_button(submit_label, type="primary")
        record = {
            "Gender": gender,
            "Age": int(age),
            "Hours_Studied": float(hours),
            "Attendance": float(attendance),
            "Parental_Involvement": parent,
            "Access_to_Resources": access,
            "Motivation_Level": motiv,
            "Exam_Score": float(score),
        }
        return submitted, record

    t_create, t_read, t_update, t_delete, t_search = st.tabs(
        ["➕ Create", "📖 Read", "✏️ Update", "🗑️ Delete", "🔍 Search"]
    )

    with t_create:
        section("Add a new student record", "➕")
        submitted, rec = record_form("create", {}, "➕ Add student")
        if submitted:
            new_id = insert_student(rec)
            st.toast(f"Student {new_id} added", icon="✅")
            st.success(f"Student added with Student_ID **{new_id}**.")
            st.write("Newly added record:")
            show_df(fetch_students(new_id), hide_index=True)

    with t_read:
        section("Student records from SQLite", "📖")
        total = db_count()
        with st.container(border=True):
            rf = st.columns(4)
            read_filters = {
                "Gender": rf[0].multiselect("Gender", gender_opts, default=gender_opts, key="rd_gender"),
                "Parental_Involvement": rf[1].multiselect("Parental involvement", parent_opts, default=parent_opts, key="rd_parent"),
                "Access_to_Resources": rf[2].multiselect("Access to resources", access_opts, default=access_opts, key="rd_access"),
                "Motivation_Level": rf[3].multiselect("Motivation level", motiv_opts, default=motiv_opts, key="rd_motiv"),
            }
            r1, r2 = st.columns([1, 3])
            n_rows = r1.number_input("Rows to display", 1, max(total, 1), min(50, max(total, 1)), key="read_n")
            order = r2.radio("Order", ["Newest first", "Oldest first"], horizontal=True, key="read_order")
        recs, matched = query_students(read_filters, n_rows, order == "Newest first")
        show_df(recs, hide_index=True)
        st.caption(f"Showing {len(recs):,} of {matched:,} matching records ({total:,} in database).")

    with t_update:
        section("Modify a student by Student_ID", "✏️")
        upd_id = st.number_input("Student_ID to update", min_value=1, step=1, key="upd_id")
        existing = fetch_students(upd_id)
        if existing.empty:
            st.warning(f"No student found with Student_ID {int(upd_id)}.")
        else:
            st.write("Current record:")
            show_df(existing, hide_index=True)
            defaults = existing.iloc[0].to_dict()
            submitted, rec = record_form(f"update_{int(upd_id)}", defaults, "💾 Update student")
            if submitted:
                if update_student(upd_id, rec):
                    st.toast(f"Student {int(upd_id)} updated", icon="✅")
                    st.success(f"Student {int(upd_id)} updated.")
                    st.write("Updated record:")
                    show_df(fetch_students(upd_id), hide_index=True)
                else:
                    st.error("Update failed. The record may have been deleted.")

    with t_delete:
        section("Delete a student by Student_ID", "🗑️")
        del_id = st.number_input("Student_ID to delete", min_value=1, step=1, key="del_id")
        target = fetch_students(del_id)
        if target.empty:
            st.warning(f"No student found with Student_ID {int(del_id)}.")
        else:
            show_df(target, hide_index=True)
            confirm = st.checkbox("I understand this cannot be undone", key="del_confirm")
            if st.button("🗑️ Delete student", type="primary", disabled=not confirm):
                if delete_student(del_id):
                    st.toast(f"Student {int(del_id)} deleted", icon="🗑️")
                    st.success(f"Student {int(del_id)} deleted.")
                    st.write("Most recent remaining records:")
                    show_df(fetch_students(limit=10), hide_index=True)
                else:
                    st.error("Delete failed. The record may already be gone.")

    with t_search:
        section("Find a student by Student_ID", "🔍")
        s_id = st.number_input("Student_ID", min_value=1, step=1, key="search_id")
        if st.button("🔍 Search", type="primary"):
            found = fetch_students(s_id)
            if found.empty:
                st.warning(f"No student found with Student_ID {int(s_id)}.")
            else:
                st.success("Student found:")
                show_df(found, hide_index=True)



import streamlit as st
import pandas as pd
from pathlib import Path
from io import BytesIO

# --------------------------------------------------
# PAGE SETTINGS
# --------------------------------------------------
st.set_page_config(
    page_title="Station Assessment Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("STATION ASSESSMENT DASHBOARD")
st.caption(
    "Dashboard data is read from the original WPI Excel workbook."
)

# --------------------------------------------------
# EXCEL FILE LOCATION
# Keep the workbook in the same folder as app.py
# --------------------------------------------------
DEFAULT_FILE = (
    Path(__file__).parent
    / "WPI Implementation at TVR - Time Line.xlsx"
)

# --------------------------------------------------
# SIDEBAR: DATA SOURCE
# --------------------------------------------------
with st.sidebar:
    st.header("Data source")

    uploaded_file = st.file_uploader(
        "Upload updated WPI Excel file",
        type=["xlsx"]
    )

    st.caption(
        "Upload a newer workbook to display updated data."
    )

# --------------------------------------------------
# LOAD WORKBOOK
# Read the workbook into memory once
# --------------------------------------------------
@st.cache_data(show_spinner=False)
def load_sheet_data(file_bytes, sheet_name, header=0):
    """Read one worksheet from the supplied workbook bytes."""
    with pd.ExcelFile(
        BytesIO(file_bytes),
        engine="openpyxl"
    ) as workbook:
        if sheet_name not in workbook.sheet_names:
            return None

        return pd.read_excel(
            workbook,
            sheet_name=sheet_name,
            header=header
        )


def clean_table(df):
    """Remove completely empty rows and columns."""
    if df is None or df.empty:
        return pd.DataFrame()

    return (
        df.dropna(how="all")
        .dropna(axis=1, how="all")
        .copy()
    )


def show_table(title, df, height=None):
    """Display a table safely."""
    st.subheader(title)

    if df is None or df.empty:
        st.info("No data is available for this section.")
        return

    options = {
        "use_container_width": True,
        "hide_index": True
    }

    if height is not None:
        options["height"] = height

    st.dataframe(df, **options)


def load_sheet(file_bytes, sheet_name, header=0):
    """Load one worksheet and report errors for that sheet."""
    try:
        result = load_sheet_data(
            file_bytes,
            sheet_name,
            header
        )

        if result is None:
            st.warning(
                f"Worksheet '{sheet_name}' was not found."
            )
            return pd.DataFrame()

        return clean_table(result)

    except Exception as error:
        st.error(
            f"Could not read worksheet '{sheet_name}'."
        )
        st.code(f"{type(error).__name__}: {error}")
        return pd.DataFrame()


# --------------------------------------------------
# GET EXCEL FILE BYTES
# --------------------------------------------------
try:
    if uploaded_file is not None:
        excel_bytes = uploaded_file.getvalue()
        source_name = uploaded_file.name

    else:
        if not DEFAULT_FILE.exists():
            st.error("Excel workbook not found.")
            st.code(str(DEFAULT_FILE))
            st.info(
                "Place the Excel workbook in the same "
                "folder as app.py."
            )
            st.stop()

        excel_bytes = DEFAULT_FILE.read_bytes()
        source_name = DEFAULT_FILE.name

    # Check that the file can be opened and list worksheets.
    with pd.ExcelFile(
        BytesIO(excel_bytes),
        engine="openpyxl"
    ) as workbook:
        sheet_names = workbook.sheet_names

    st.success(f"Excel workbook loaded: {source_name}")

    with st.expander("Available worksheets"):
        st.write(sheet_names)

except Exception as error:
    st.error("Could not open the Excel workbook.")
    st.code(f"{type(error).__name__}: {error}")
    st.info(
        "Check that the file is a valid .xlsx workbook "
        "and that Windows permits Python to access it."
    )
    st.stop()


# --------------------------------------------------
# READ SOURCE SHEETS
# --------------------------------------------------
station = load_sheet(
    excel_bytes, "STATION WISE PROGRESS", header=0
)

observations = load_sheet(
    excel_bytes, "OBSERVATION TRACKER", header=0
)

pivot = load_sheet(
    excel_bytes, "Sheet1", header=None
)

high_plan = load_sheet(
    excel_bytes, "WPI HIGH LEVEL PLAN", header=None
)

detail_plan = load_sheet(
    excel_bytes, "WPI IMPLEMENTATION DETAIL PLAN",
    header=None
)


# --------------------------------------------------
# 1. STATION ASSESSMENT OVERVIEW
# --------------------------------------------------
st.subheader("1. Station Assessment Overview")

if not station.empty:
    first_column = station.columns[0]

    station_rows = station[
        station[first_column].notna()
    ].copy()

    station_rows = station_rows[
        ~station_rows[first_column]
        .astype(str)
        .str.contains("Station #", case=False, na=False)
    ]

    completion_column = next(
        (
            column for column in station.columns
            if "completion" in str(column).lower()
        ),
        None
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Stations listed",
        len(station_rows)
    )

    col2.metric(
        "Columns in source",
        len(station.columns)
    )

    if completion_column is not None:
        completion_values = pd.to_numeric(
            station_rows[completion_column],
            errors="coerce"
        )

        completed = int(
            completion_values.ge(100).sum()
        )

        col3.metric(
            "At 100% completion",
            completed
        )
    else:
        col3.metric(
            "Observation records",
            len(observations)
        )

    st.dataframe(
        station_rows,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No station data is available.")


# --------------------------------------------------
# 2. WPI HIGH-LEVEL PLAN
# --------------------------------------------------
show_table(
    "2. WPI High-Level Plan",
    high_plan
)


# --------------------------------------------------
# 3. WPI IMPLEMENTATION DETAIL PLAN
# --------------------------------------------------
st.subheader("3. WPI Implementation Detail Plan")

st.caption(
    "Displays the source sheet, including its "
    "implementation and date columns."
)

show_table(
    "Implementation Detail Data",
    detail_plan,
    height=400
)


# --------------------------------------------------
# 4. OBSERVATION STATUS SUMMARY
# --------------------------------------------------
st.subheader("4. Observation Status Summary")

if not pivot.empty:
    pivot_view = pivot.iloc[2:10].copy()

    if not pivot_view.empty:
        st.dataframe(
            pivot_view,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info(
            "The summary sheet has no rows in the expected range."
        )
else:
    st.info("No summary data is available.")


# --------------------------------------------------
# 5. OBSERVATION CATEGORIES
# --------------------------------------------------
st.subheader("5. Observation Categories")

if not observations.empty:
    criteria_column = next(
        (
            column for column in observations.columns
            if (
                "standard creteria" in str(column).lower()
                or "standard criteria" in str(column).lower()
            )
        ),
        None
    )

    if criteria_column is not None:
        categories = (
            observations[criteria_column]
            .fillna("(Blank)")
            .astype(str)
            .value_counts()
            .rename_axis("Standard criteria")
            .reset_index(name="Observation count")
        )

        st.dataframe(
            categories,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info(
            "No standard-criteria column was found "
            "in the observation tracker."
        )
else:
    st.info("No observation records are available.")


# --------------------------------------------------
# 6. ACTION CATEGORY SUMMARY
# --------------------------------------------------
st.subheader("6. Action Category Summary")

if not observations.empty:
    action_column = next(
        (
            column for column in observations.columns
            if "categ" in str(column).lower()
        ),
        None
    )

    if action_column is not None:
        action_summary = (
            observations[action_column]
            .fillna("(Blank)")
            .astype(str)
            .value_counts()
            .rename_axis("Action category")
            .reset_index(name="Observation count")
        )

        st.dataframe(
            action_summary,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No action-category column was found.")
else:
    st.info("No observation records are available.")


# --------------------------------------------------
# 7. FULL OBSERVATION TRACKER
# --------------------------------------------------
st.subheader("7. Observation Tracker — Full Source Data")

if not observations.empty:
    st.caption(
        f"{len(observations)} rows and "
        f"{len(observations.columns)} columns "
        "read from the source tracker."
    )

    st.dataframe(
        observations,
        use_container_width=True,
        hide_index=True,
        height=520
    )

    csv_data = observations.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="Download observation tracker as CSV",
        data=csv_data,
        file_name="observation_tracker.csv",
        mime="text/csv"
    )
else:
    st.info("The observation tracker is empty.")

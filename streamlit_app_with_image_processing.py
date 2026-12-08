# CAP776 MAJOR PROJECT - STREAMLIT DASHBOARD
# Run: python -m streamlit run streamlit_app.py

from pathlib import Path
from io import BytesIO

import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw, ImageFont, ImageOps

st.set_page_config(page_title="Personal Routine Dashboard | CAP776",
                   page_icon="📊", layout="wide")

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_FILE = BASE_DIR / "12618140.xlsx"
SHEET_NAME = "Daily Log"

ACTIVITY_COLS = [
    "Sleep (min)", "Fitness (min)", "Study (min)",
    "Coding (min)", "Class (min)", "Other Activities (min)"
]
CATEGORY_COLS = ["Day's Feeling", "Satisfaction Level", "Energy Level"]


@st.cache_data
def load_data(file_bytes=None):
    if file_bytes is not None:
        data = pd.read_excel(BytesIO(file_bytes), sheet_name=SHEET_NAME, header=4)
    else:
        data = pd.read_excel(DEFAULT_FILE, sheet_name=SHEET_NAME, header=4)

    data.columns = data.columns.astype(str).str.strip()
    required = ["Date"] + ACTIVITY_COLS + ["Classes Attended"] + CATEGORY_COLS
    missing = [c for c in required if c not in data.columns]
    if missing:
        raise ValueError(f"Missing required Excel columns: {missing}")

    data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    data = data.dropna(subset=["Date"]).copy()

    for col in ACTIVITY_COLS + ["Classes Attended"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
        median = data[col].median()
        data[col] = data[col].fillna(0 if pd.isna(median) else median)

    for col in ACTIVITY_COLS:
        data = data[data[col].between(0, 1440)]

    for col in CATEGORY_COLS:
        data[col] = data[col].fillna("Not recorded").astype(str).str.strip()
        data[col] = data[col].replace("", "Not recorded")

    data = data.sort_values("Date").drop_duplicates("Date", keep="last").copy()
    data["Sleep (hours)"] = data["Sleep (min)"] / 60
    data["Calculated Tracked (min)"] = data[ACTIVITY_COLS].sum(axis=1)
    data["Calculated Free (min)"] = 1440 - data["Calculated Tracked (min)"]
    data["Week"] = data["Date"].dt.to_period("W").astype(str)
    data["Month"] = data["Date"].dt.to_period("M").astype(str)
    return data.reset_index(drop=True)


def process_personal_image(uploaded_image, student_name, registration_number,
                           brightness, contrast, edge_strength, rotation):
    """Crop, resize, rotate, enhance, detect edges and permanently watermark."""
    image = Image.open(uploaded_image)
    image = ImageOps.exif_transpose(image).convert("RGB")

    # 1. Rotation
    if rotation:
        image = image.rotate(rotation, expand=True,
                             resample=Image.Resampling.BICUBIC)

    # 2. Crop and resize to a standard 4:3 frame
    image = ImageOps.fit(image, (1200, 900),
                         method=Image.Resampling.LANCZOS)

    # 3. Brightness and 4. contrast
    image = ImageEnhance.Brightness(image).enhance(brightness)
    image = ImageEnhance.Contrast(image).enhance(contrast)

    # 5. Edge detection overlay
    edges = image.filter(ImageFilter.FIND_EDGES).convert("RGB")
    image = Image.blend(image, edges, edge_strength)

    # 6. Permanent watermark (drawn into image pixels)
    draw = ImageDraw.Draw(image)
    watermark = f"{student_name.strip()} | Reg. No.: {registration_number.strip()}"
    try:
        font = ImageFont.truetype("arial.ttf", 30)
    except OSError:
        font = ImageFont.load_default()

    draw.rectangle((0, 825, 1200, 900), fill=(0, 0, 0))
    draw.text((25, 850), watermark, fill=(255, 255, 255), font=font)
    return image


st.title("📊 Personal Routine Dashboard")
st.caption("CAP776 Major Project | Comprehensive Personal Data Story: Analysis, Insights & Visual Identity")
st.write("Explore sleep, fitness, study, coding, class attendance, daily feelings, satisfaction and energy.")

uploaded_excel = st.sidebar.file_uploader(
    "Upload your Daily Activity Tracker (.xlsx)", type=["xlsx"]
)

try:
    if uploaded_excel is not None:
        df = load_data(uploaded_excel.getvalue())
    elif DEFAULT_FILE.exists():
        df = load_data()
        st.sidebar.success("Using 12618140.xlsx")
    else:
        st.info("Upload 12618140.xlsx in the sidebar or put it beside streamlit_app.py.")
        st.stop()
except Exception as error:
    st.error(f"Could not load the dataset: {error}")
    st.stop()

if df.empty:
    st.error("No valid dated records were found in the Daily Log worksheet.")
    st.stop()

# Date filter
min_date, max_date = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input(
    "Select date range", value=(min_date, max_date),
    min_value=min_date, max_value=max_date
)
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
    view = df[df["Date"].dt.date.between(start_date, end_date)].copy()
else:
    view = df[df["Date"].dt.date == date_range].copy()

if view.empty:
    st.warning("No records found for this date range.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.write(f"**Records shown:** {len(view)}")
st.sidebar.write(f"**Date range:** {view['Date'].min().date()} to {view['Date'].max().date()}")

# KPI cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Days logged", len(view))
c2.metric("Average sleep", f"{view['Sleep (min)'].mean()/60:.1f} hrs")
c3.metric("Average study", f"{view['Study (min)'].mean():.0f} min")
c4.metric("Average coding", f"{view['Coding (min)'].mean():.0f} min")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Dashboard", "🔍 Deep Analysis", "📋 Data Table",
    "💡 Insights", "🖼️ Image Processing"
])

# TAB 1 - DASHBOARD
with tab1:
    left, right = st.columns(2)
    with left:
        st.subheader("Sleep trend")
        st.line_chart(view.set_index("Date")["Sleep (hours)"], use_container_width=True)
    with right:
        st.subheader("Average time by activity")
        averages = view[ACTIVITY_COLS].mean()
        averages.index = [x.replace(" (min)", "") for x in averages.index]
        st.bar_chart(averages, use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Sleep vs study relationship")
        st.scatter_chart(view, x="Sleep (min)", y="Study (min)",
                         color="Energy Level", use_container_width=True)
    with right:
        st.subheader("Daily feeling distribution")
        counts = view["Day's Feeling"].value_counts()
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90)
        ax.set_title("Distribution of daily feelings")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    left, right = st.columns(2)
    with left:
        st.subheader("Coding time variation")
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.boxplot(y=view["Coding (min)"], ax=ax)
        ax.set_ylabel("Coding minutes")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    with right:
        st.subheader("Sleep duration distribution")
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.hist(view["Sleep (hours)"], bins=10, edgecolor="black")
        ax.set_xlabel("Sleep hours")
        ax.set_ylabel("Number of days")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# TAB 2 - DEEP ANALYSIS
with tab2:
    st.subheader("Correlation analysis")
    numeric_cols = ACTIVITY_COLS + ["Classes Attended", "Calculated Free (min)"]
    corr = view[numeric_cols].corr()
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.heatmap(corr, annot=True, cmap="coolwarm", center=0, fmt=".2f", ax=ax)
    ax.set_title("Correlation between routine activities")
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

    sleep_study_corr = view["Sleep (min)"].corr(view["Study (min)"])
    sleep_coding_corr = view["Sleep (min)"].corr(view["Coding (min)"])
    a, b = st.columns(2)
    a.metric("Sleep–study correlation",
             "Not available" if pd.isna(sleep_study_corr) else f"{sleep_study_corr:.2f}")
    b.metric("Sleep–coding correlation",
             "Not available" if pd.isna(sleep_coding_corr) else f"{sleep_coding_corr:.2f}")
    st.caption("Correlation shows association, not proof of causation.")

    st.subheader("Weekly summary")
    weekly = view.groupby("Week").agg(
        Average_Sleep_min=("Sleep (min)", "mean"),
        Average_Study_min=("Study (min)", "mean"),
        Total_Coding_min=("Coding (min)", "sum"),
        Days_Logged=("Date", "count"),
    ).round(1)
    st.dataframe(weekly, use_container_width=True)

    st.subheader("Unusual days (IQR method)")
    selected_metric = st.selectbox(
        "Choose an activity", ["Sleep (min)", "Study (min)", "Coding (min)"]
    )
    q1, q3 = view[selected_metric].quantile([0.25, 0.75])
    iqr = q3 - q1
    unusual = view[
        (view[selected_metric] < q1 - 1.5 * iqr) |
        (view[selected_metric] > q3 + 1.5 * iqr)
    ]
    st.write(f"Potential unusual records for **{selected_metric}**: {len(unusual)}")
    st.dataframe(unusual[["Date", selected_metric] + CATEGORY_COLS],
                 use_container_width=True)

# TAB 3 - DATA TABLE
with tab3:
    st.subheader("Cleaned daily records")
    st.dataframe(view, use_container_width=True, hide_index=True)
    csv_data = view.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download filtered data as CSV", data=csv_data,
                       file_name="12618140_filtered_cleaned_data.csv",
                       mime="text/csv")

# TAB 4 - INSIGHTS
with tab4:
    st.subheader("Insights generated from the selected data")
    for column, label in [
        ("Day's Feeling", "Most common feeling"),
        ("Satisfaction Level", "Most common satisfaction"),
        ("Energy Level", "Most common energy level"),
    ]:
        modes = view[column].mode()
        if not modes.empty:
            st.write(f"- **{label}:** {modes.iloc[0]}.")

    st.write(f"- **Average sleep:** {view['Sleep (min)'].mean()/60:.2f} hours per day.")
    st.write(f"- **Average study:** {view['Study (min)'].mean():.1f} minutes per day.")
    st.write(f"- **Average coding:** {view['Coding (min)'].mean():.1f} minutes per day.")
    if pd.notna(sleep_study_corr):
        st.write(f"- **Sleep and study correlation:** {sleep_study_corr:.2f}.")
    st.info("Interpret results using your own context. Correlation does not establish causation.")

# TAB 5 - IMAGE PROCESSING
with tab5:
    st.header("Personal Photo Image Processing")
    st.write(
        "Upload your own original photograph. The app will crop and resize it, "
        "adjust brightness and contrast, apply edge detection, and add a permanent watermark."
    )
    st.warning("Use your own photograph taken at a location of your choice, as required by the project.")

    photo_file = st.file_uploader(
        "Upload original photograph", type=["jpg", "jpeg", "png"],
        key="personal_photo_uploader"
    )

    name_col, reg_col = st.columns(2)
    with name_col:
        student_name = st.text_input("Student name", key="photo_student_name")
    with reg_col:
        registration_number = st.text_input(
            "Registration number", value="12618140", key="photo_registration_number"
        )

    c1, c2 = st.columns(2)
    with c1:
        brightness = st.slider("Brightness", 0.5, 2.0, 1.08, 0.05)
        contrast = st.slider("Contrast", 0.5, 2.0, 1.12, 0.05)
    with c2:
        edge_strength = st.slider("Edge overlay strength", 0.0, 0.5, 0.18, 0.02)
        rotation = st.selectbox("Rotation", [0, 90, 180, 270],
                                format_func=lambda x: f"{x} degrees")

    if photo_file is not None:
        try:
            photo_file.seek(0)
            original = ImageOps.exif_transpose(Image.open(photo_file)).convert("RGB")
            st.subheader("Original photograph")
            st.image(original, caption=f"Original: {original.width} × {original.height}",
                     use_container_width=True)

            if st.button("✨ Process my photograph", type="primary"):
                if not student_name.strip() or not registration_number.strip():
                    st.error("Enter both your name and registration number.")
                else:
                    photo_file.seek(0)
                    with st.spinner("Processing photograph..."):
                        result = process_personal_image(
                            photo_file, student_name, registration_number,
                            brightness, contrast, edge_strength, rotation
                        )
                        output = BytesIO()
                        result.save(output, format="JPEG", quality=95)
                        st.session_state["processed_photo_bytes"] = output.getvalue()

            if "processed_photo_bytes" in st.session_state:
                st.subheader("Processed photograph")
                st.image(st.session_state["processed_photo_bytes"],
                         caption="Processed image with permanent watermark",
                         use_container_width=True)
                st.download_button(
                    "⬇️ Download processed photograph",
                    data=st.session_state["processed_photo_bytes"],
                    file_name="12618140_processed_personal_photo.jpg",
                    mime="image/jpeg",
                    key="download_processed_photo"
                )
                st.success("Image processing completed successfully.")
        except Exception as image_error:
            st.error(f"Could not process this image: {image_error}")
    else:
        st.info("Upload your original photograph to begin.")

st.markdown("---")
st.caption(
    "CAP776 Major Project | Registration No. 12618140 | "
    "Python, Pandas, NumPy, Matplotlib, Seaborn, Streamlit and Pillow"
)

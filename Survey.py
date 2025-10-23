# This creates the page for users to input data.
# The collected data should be appended to the 'data.csv' file.

import streamlit as st
import pandas as pd
import os
from datetime import datetime

st.set_page_config(page_title="Survey", page_icon="📝")

st.title("Data Collection Survey 📝")
st.write("Fill out this short form to add your data to **data.csv**. "
         "You can later visualize this data on the Visuals page.")

with st.form("survey_form"):
    category_input = st.text_input("Enter a category (e.g., CS 1301, Sleep, Ultimate):")
    value_input = st.text_input("Enter a corresponding value (string or number):")
    notes_input = st.text_area("Notes (optional)", height=60)
    submitted = st.form_submit_button("Submit Data")

if submitted:
    if not category_input.strip() or not value_input.strip():
        st.error("Please fill out both the category and value fields.")
    else:
        try:
            numeric_value = float(value_input)
        except ValueError:
            numeric_value = None

        new_row = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "category": category_input.strip(),
            "value": value_input.strip(),
            "numeric_value": numeric_value,
            "notes": notes_input.strip()
        }

        if not os.path.exists("data.csv"):
            df = pd.DataFrame(columns=["timestamp", "category", "value", "numeric_value", "notes"])
        else:
            df = pd.read_csv("data.csv")

        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv("data.csv", index=False)

        st.success("✅ Your data has been added to data.csv!")
        st.write(f"**Category:** {category_input} | **Value:** {value_input}")

st.divider()
st.header("Current Data in data.csv")

if os.path.exists("data.csv") and os.path.getsize("data.csv") > 0:
    current_df = pd.read_csv("data.csv")
    st.dataframe(current_df, use_container_width=True)
    st.caption(f"{len(current_df)} total rows")
else:
    st.info("The 'data.csv' file is empty or does not exist yet. Add some data above to create it!")

import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

st.title("📅 Smart Irrigation Scheduler 📱")

# Add a file uploader widget
uploaded_file = st.file_uploader("Upload your CSV data file", type=["csv"]) 

if uploaded_file is not None:
    # Read the uploaded CSV file into a pandas DataFrame
    df = pd.read_csv(uploaded_file)
    st.success("File uploaded successfully!")
else:
    # Connect to Google Drive and load default CSV if no file is uploaded
    path = '/content/drive/MyDrive/AGST316_SP24_SharedGoogleDr/Python/Week 12/AWDN_ET_Memphis4N_2021.csv'
    try:
        df = pd.read_csv(path)
        st.info("No file uploaded. Using default data from Google Drive.")
    except FileNotFoundError:
        st.error("Default CSV file not found. Please upload a file.")
        st.stop() # Stop the app if no default file and no upload

###############################################################################
# Organize and reformat the date columns for streamlit dropdown selection
df['Date_String'] = df['Year'].astype(str) + '-' + df['Month'].astype(str) + '-' + df['Date'].astype(str)
df['Date_YMD'] = pd.to_datetime(df['Date_String'], format='%Y-%m-%d')
df['Month'] = df['Date_YMD'].dt.strftime('%B')
df['Day'] = df['Date_YMD'].dt.day
df.drop('Date_String', axis=1, inplace=True)
df.drop('Date', axis=1, inplace=True)
df.drop('Time', axis=1, inplace=True)
df = df.reindex(columns=['Date_YMD', 'Day'] + [col for col in df.columns if col not in ['Date_YMD', 'Day']])

df.insert(6, 'Temp_Avg', (df['Temperature_High_F'] + df['Temperature_Low_F'])/2)
df.insert(13, 'Precip_Cum', df['Precipitation_inches'].cumsum())
df.insert(14, 'ET_Cum', df['ET_inches'].cumsum())


fig1, ax1 = plt.subplots()

# Precipitation data (bar and line)
ax1.bar(df.index, df['Precipitation_inches'], label='daily precipitation', color='green')
ax1.plot(df['Precip_Cum'], label='cumulative precipitation', color='blue')
ax1.set_xlabel('Day in a year')
ax1.set_ylabel('Precipitation (inches)', color='green')
ax1.tick_params(axis='y', labelcolor='green')
# ax1.set_ylim(bottom=0)  # Set lower limit of y-axis to 0 for ax1
ax1.set_ylim(0, 60)
ax1.set_xlim(0, 400)

# Create a second y-axis (ax2) sharing the same x-axis
ax12 = ax1.twinx()

# ET data (lines)
ax12.plot(df.index, df['ET_Cum'], label='cumulative ET', color='red')
ax12.plot(df.index, df['ET_inches'], label='daily ET', color='orange')
ax12.set_ylabel('ET (inches)', color='red')
ax12.tick_params(axis='y', labelcolor='red')
# ax12.set_ylim(bottom=0)  # Set lower limit of y-axis to 0 for ax2
ax12.set_ylim(0, 60)
ax12.set_xlim(0, 400)

# Title and legend
plt.title('Daily & Cumulative Precipitation and ET')
fig1.legend(loc="upper left", bbox_to_anchor=(0,1), bbox_transform=ax1.transAxes)

ax1.grid(True)  # Turn on grid for ax1 (precipitation)
ax12.grid(True)  # Turn on grid for ax2 (ET)

plt.show()
# st.pyplot(fig1)


##############################################################################
# Irrigation decision making block here (Custom Logic)
# Goal is to add a 'Decision' column to the 'selected_day_data' dataframe for irrigate or not (0 or 1 inch)

# --- Custom Irrigation Logic Parameters ---
# management_allowed_depletion: The threshold of soil moisture deficit (in inches)
# before irrigation is triggered.
management_allowed_depletion = 1.0 # inches

# max_irrigation_per_event: The maximum amount of irrigation (in inches)
# to apply in a single event.
max_irrigation_per_event = 1.0 # inches

# --- Initialize irrigation columns ---
df['Irrigation_daily'] = 0.0 # Initialize daily irrigation to 0.0 inches
df['Irrigation_Cum'] = 0.0   # Initialize cumulative irrigation to 0.0 inches

# --- Soil Moisture Deficit Tracking ---
# current_deficit: Tracks the current soil moisture deficit based on ET and precipitation.
# Starts at 0, assuming the soil is at field capacity initially.
current_deficit = 0.0

# Iterate through each day to make irrigation decisions
for i in range(len(df)):
    # Get daily ET and Precipitation values
    daily_et = df.loc[df.index[i], 'ET_inches']
    daily_precip = df.loc[df.index[i], 'Precipitation_inches']

    # Update the current soil moisture deficit: ET increases deficit, Precipitation decreases it.
    current_deficit += daily_et - daily_precip

    # If the deficit exceeds the management's allowed depletion, trigger irrigation
    if current_deficit > management_allowed_depletion:
        # Calculate the amount of irrigation needed to bring the deficit back to 0
        irrigation_amount_needed = current_deficit
        # Apply irrigation, but cap it at `max_irrigation_per_event`
        applied_irrigation = min(irrigation_amount_needed, max_irrigation_per_event)

        # Record the daily irrigation amount
        df.loc[df.index[i], 'Irrigation_daily'] = applied_irrigation
        # Reduce the deficit by the applied irrigation amount
        current_deficit -= applied_irrigation
        # Ensure the deficit does not become negative (soil cannot hold more than field capacity in this simple model)
        if current_deficit < 0:
            current_deficit = 0.0 # Reset deficit if over-irrigated or heavy rain

    # Update cumulative irrigation for the day
    if i > 0:
        df.loc[df.index[i], 'Irrigation_Cum'] = df.loc[df.index[i-1], 'Irrigation_Cum'] + df.loc[df.index[i], 'Irrigation_daily']
    else: # For the first day, cumulative is just the daily irrigation
        df.loc[df.index[i], 'Irrigation_Cum'] = df.loc[df.index[i], 'Irrigation_daily']

# --- End Custom Irrigation Logic ---

df.insert(17, 'Irrig_Precip_Cum', (df['Precip_Cum'] + df['Irrigation_Cum']))

## Second graph of Cumulative Precipitation & Irrigation VS. ET

fig2, ax21 = plt.subplots()

# Precipitation data (bar and line)
ax21.plot(df.index, df['Irrig_Precip_Cum'], label='Sum of precipitation & irrigation', color='blue')
ax21.bar(df.index, df['Irrigation_daily'], label='Daily irrigation', color='green')
ax21.bar(df.index, df['Precipitation_inches'], label='Daily precipitation', color='orange')
ax21.set_xlabel('Day in a year')
ax21.set_ylabel('inches', color='blue')
ax21.tick_params(axis='y', labelcolor='blue')
# ax21.set_ylim(bottom=0)  # Set lower limit of y-axis to 0 for ax1
ax21.set_ylim(0, 60)
ax21.set_xlim(0, 400)

# Create a second y-axis (ax2) sharing the same x-axis
ax22 = ax21.twinx()

# ET data (lines)
ax22.plot(df.index, df['ET_Cum'], label='cumulative ET', color='red')
# ax22.plot(df.index, df['ET_inches'], label='daily ET', color='orange')
ax22.set_ylabel('ET (inches)', color='red')
ax22.tick_params(axis='y', labelcolor='red')
# ax22.set_ylim(bottom=0)  # Set lower limit of y-axis to 0 for ax2
ax22.set_ylim(0, 60)
ax22.set_xlim(0, 400)

# Title and legend
plt.title('Cumulative Precipitation & Irrigation VS. ET')
fig2.legend(loc="upper left", bbox_to_anchor=(0,1), bbox_transform=ax1.transAxes)

ax21.grid(True)  # Turn on grid for ax1 (precipitation)
ax22.grid(True)  # Turn on grid for ax2 (ET)

plt.show()
# st.pyplot(fig2)


st.title("📅 Smart Irrigation Scheduler 📱")

with st.sidebar:
    st.header("Input Controls")
    selected_month = st.selectbox("Select a month:", df['Month'].unique())
    filtered_df = df[df['Month'] == selected_month]
    selected_day = st.selectbox("Select a day:", filtered_df['Day'].unique())

# Filter the dataframe for the selected date
selected_day_data = filtered_df[filtered_df['Day'] == selected_day].iloc[0]

st.subheader("💧 Irrigation Decision for Selected Day")
st.info(f"For **{selected_month} {selected_day}**, the decision is to apply **{selected_day_data['Irrigation_daily']:.2f}** inches of irrigation.")
st.write(f"Today's ET: **{selected_day_data['ET_inches']:.2f}** inches, Today's Precipitation: **{selected_day_data['Precipitation_inches']:.2f}** inches")

st.markdown("--- ---")

st.header("📊 Daily & Cumulative Precipitation and ET")
st.pyplot(fig1)

st.header("📊 Cumulative Precipitation & Irrigation VS. ET")
st.pyplot(fig2)
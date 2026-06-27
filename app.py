import streamlit as st
import pandas as pd
from traffic_engine import (
    ElevatorSpec,
    TrafficConfig,
    calculate_up_peak,
    evaluate_against_targets,
    select_configurations,
    run_simulation,
    compare_control_systems,
    make_default_building,
    dataframe_to_building,
    export_to_excel_bytes,
)

st.set_page_config(
    page_title="Elevator Traffic Designer",
    page_icon="🏢",
    layout="wide",
)

st.title("🏢 Elevator Traffic Designer & Simulator")
st.caption(
    "Prototype software for elevator design selection, up-peak analysis, general simulation, "
    "and conventional vs destination control comparison."
)

with st.sidebar:
    st.header("Project Information")
    project_name = st.text_input("Project Name", value="Radiant Tower")
    company_name = st.text_input("Company Name", value="ATGC")
    engineer_name = st.text_input("Engineer", value="Sadam Hussain")
    study_title = st.text_input("Study Title", value="Preliminary Elevator Traffic Study")

    st.divider()
    st.header("Quick Building Setup")
    floor_count = st.number_input("Number of floors served", min_value=2, max_value=100, value=20, step=1)
    typical_height = st.number_input("Typical floor height (m)", min_value=2.5, max_value=8.0, value=3.4, step=0.1)
    default_population = st.number_input("Population per typical floor", min_value=0, max_value=1000, value=60, step=5)

    if st.button("Reset floor table"):
        st.session_state["floor_df"] = make_default_building(
            int(floor_count), float(typical_height), int(default_population)
        ).to_dataframe()

if "floor_df" not in st.session_state:
    st.session_state["floor_df"] = make_default_building(
        int(floor_count), float(typical_height), int(default_population)
    ).to_dataframe()

tab_building, tab_elevator, tab_uppeak, tab_selection, tab_sim, tab_report = st.tabs(
    [
        "1. Building Data",
        "2. Elevator Data",
        "3. Up-Peak Analysis",
        "4. Select & Specify",
        "5. Simulation & Dispatch",
        "6. Report / Export",
    ]
)

with tab_building:
    st.subheader("Building Data")
    st.write(
        "Edit floor names, levels, population, and entrance floors. "
        "For Elevate Express-style studies, keep only the lowest floor as entrance. "
        "For full Elevate-style studies, you may mark multiple entrance floors."
    )

    edited_floor_df = st.data_editor(
        st.session_state["floor_df"],
        num_rows="dynamic",
        use_container_width=True,
        key="floor_editor",
    )
    st.session_state["floor_df"] = edited_floor_df

    building = dataframe_to_building(edited_floor_df)
    col1, col2, col3 = st.columns(3)
    col1.metric("Floors Served", building.served_floors_count)
    col2.metric("Total Population", building.total_population)
    col3.metric("Entrance Floors", ", ".join([building.floors[i].name for i in building.entrance_indices]))

with tab_elevator:
    st.subheader("Elevator Group Data")

    c1, c2, c3, c4 = st.columns(4)
    number_of_elevators = c1.number_input("Number of elevators in group", 1, 12, 4, 1)
    capacity_kg = c2.number_input("Capacity (kg)", 320, 5000, 1050, 50)
    passenger_mass = c3.number_input("Passenger mass (kg)", 50.0, 120.0, 75.0, 1.0)
    capacity_factor = c4.number_input("Capacity factor", 0.10, 1.00, 0.80, 0.05)

    c5, c6, c7 = st.columns(3)
    speed_mps = c5.number_input("Speed (m/s)", 0.5, 12.0, 2.5, 0.25)
    acceleration = c6.number_input("Acceleration (m/s²)", 0.3, 3.0, 1.0, 0.1)
    jerk = c7.number_input("Jerk (m/s³)", 0.3, 5.0, 1.2, 0.1)

    c8, c9, c10, c11 = st.columns(4)
    door_open = c8.number_input("Door open time (s)", 0.5, 10.0, 2.0, 0.1)
    door_close = c9.number_input("Door close time (s)", 0.5, 10.0, 3.0, 0.1)
    loading = c10.number_input("Passenger loading time (s)", 0.2, 5.0, 1.2, 0.1)
    unloading = c11.number_input("Passenger unloading time (s)", 0.2, 5.0, 1.0, 0.1)

    spec = ElevatorSpec(
        number_of_elevators=int(number_of_elevators),
        capacity_kg=int(capacity_kg),
        passenger_mass_kg=float(passenger_mass),
        speed_mps=float(speed_mps),
        acceleration_mps2=float(acceleration),
        jerk_mps3=float(jerk),
        door_open_time_s=float(door_open),
        door_close_time_s=float(door_close),
        passenger_loading_time_s=float(loading),
        passenger_unloading_time_s=float(unloading),
        capacity_factor=float(capacity_factor),
    )

    col1, col2 = st.columns(2)
    col1.metric("Rated Passengers", spec.rated_passengers)
    col2.metric("Effective Car Load", spec.effective_passengers)

with tab_uppeak:
    st.subheader("Up-Peak Analysis")
    building = dataframe_to_building(st.session_state["floor_df"])
    spec = ElevatorSpec(
        number_of_elevators=int(number_of_elevators),
        capacity_kg=int(capacity_kg),
        passenger_mass_kg=float(passenger_mass),
        speed_mps=float(speed_mps),
        acceleration_mps2=float(acceleration),
        jerk_mps3=float(jerk),
        door_open_time_s=float(door_open),
        door_close_time_s=float(door_close),
        passenger_loading_time_s=float(loading),
        passenger_unloading_time_s=float(unloading),
        capacity_factor=float(capacity_factor),
    )

    target_col1, target_col2 = st.columns(2)
    target_hc = target_col1.number_input("Target handling capacity (%)", 1.0, 30.0, 12.0, 0.5)
    target_interval = target_col2.number_input("Target interval (s)", 10.0, 120.0, 30.0, 1.0)

    up_peak_result = calculate_up_peak(building, spec)
    status = evaluate_against_targets(up_peak_result, target_hc, target_interval)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Round Trip Time", f"{up_peak_result['Round Trip Time (s)']} s")
    m2.metric("Interval", f"{up_peak_result['Interval (s)']} s")
    m3.metric("Handling Capacity", f"{up_peak_result['Handling Capacity (%)']} %")
    m4.metric("Status", status["Overall Status"])

    st.write("### Calculation Details")
    details_df = pd.DataFrame(
        [{"Metric": k, "Value": v} for k, v in {**up_peak_result, **status}.items()]
    )
    st.dataframe(details_df, use_container_width=True)

    if status["Overall Status"] == "PASS":
        st.success("The selected elevator group meets the target handling capacity and interval.")
    else:
        st.warning("The selected elevator group does not meet one or more target criteria.")

with tab_selection:
    st.subheader("SELECT and SPECIFY Study")
    st.write(
        "Run multiple configurations in one calculation and automatically reject options "
        "that do not meet the selected criteria."
    )

    c1, c2, c3 = st.columns(3)
    count_text = c1.text_input("Elevator counts", value="2,3,4,5,6,7,8")
    capacity_text = c2.text_input("Capacities (kg)", value="800,1000,1050,1275,1350,1600,1800")
    speed_text = c3.text_input("Speeds (m/s)", value="1.75,2.5,3.0,3.5,4.0,5.0,6.0")

    def parse_int_list(text):
        values = []
        for item in text.split(","):
            item = item.strip()
            if item:
                values.append(int(float(item)))
        return values

    def parse_float_list(text):
        values = []
        for item in text.split(","):
            item = item.strip()
            if item:
                values.append(float(item))
        return values

    try:
        selection_df = select_configurations(
            building=building,
            base_spec=spec,
            capacities_kg=parse_int_list(capacity_text),
            speeds_mps=parse_float_list(speed_text),
            elevator_counts=parse_int_list(count_text),
            target_hc_percent=float(target_hc),
            target_interval_s=float(target_interval),
        )
        st.session_state["selection_df"] = selection_df
        st.dataframe(selection_df, use_container_width=True, height=500)
        pass_df = selection_df[selection_df["Status"] == "PASS"]
        if not pass_df.empty:
            st.success("Recommended first passing option:")
            st.dataframe(pass_df.head(1), use_container_width=True)
        else:
            st.error("No passing configuration found with the current search range.")
    except Exception as exc:
        selection_df = pd.DataFrame()
        st.error(f"Selection calculation failed: {exc}")

with tab_sim:
    st.subheader("General Simulation and Dispatch Comparison")
    st.write(
        "This simulation models passenger arrivals and elevator trips. "
        "It can compare conventional dispatch with simplified destination control grouping."
    )

    c1, c2, c3, c4 = st.columns(4)
    duration_min = c1.number_input("Simulation duration (min)", 5.0, 180.0, 30.0, 5.0)
    demand_percent = c2.number_input("Demand (% of population per 5 min)", 0.5, 50.0, 12.0, 0.5)
    traffic_pattern = c3.selectbox("Traffic pattern", ["Up Peak", "Down Peak", "Two Way", "Lunch", "General"])
    control_system = c4.selectbox("Control system", ["Conventional", "Destination Control"])

    c5, c6, c7 = st.columns(3)
    seed = c5.number_input("Random seed", 1, 999999, 42, 1)
    zone_count = c6.number_input("Destination control zones", 1, 12, 4, 1)
    compare = c7.checkbox("Compare both control systems", value=True)

    traffic = TrafficConfig(
        duration_min=float(duration_min),
        demand_percent_per_5min=float(demand_percent),
        pattern=traffic_pattern,
        control_system=control_system,
        random_seed=int(seed),
        destination_zone_count=int(zone_count),
    )

    if st.button("Run Simulation", type="primary"):
        with st.spinner("Running simulation..."):
            sim_result = run_simulation(building, spec, traffic)
            st.session_state["sim_summary"] = sim_result["summary"]
            st.session_state["sim_passengers"] = sim_result["passengers"]
            st.session_state["sim_trips"] = sim_result["trips"]
            st.session_state["sim_message"] = sim_result["message"]

            if compare:
                st.session_state["comparison_df"] = compare_control_systems(building, spec, traffic)
            else:
                st.session_state["comparison_df"] = pd.DataFrame()

    if "sim_summary" in st.session_state:
        st.info(st.session_state.get("sim_message", "Simulation result"))
        st.write("### Simulation Summary")
        st.dataframe(st.session_state["sim_summary"], use_container_width=True)

        comparison_df = st.session_state.get("comparison_df", pd.DataFrame())
        if not comparison_df.empty:
            st.write("### Conventional vs Destination Control")
            st.dataframe(comparison_df, use_container_width=True)

            chart_df = comparison_df.set_index("Control System")[["Avg Wait (s)", "P95 Wait (s)", "Avg Time to Destination (s)"]]
            st.bar_chart(chart_df)

        passengers_df = st.session_state.get("sim_passengers", pd.DataFrame())
        trips_df = st.session_state.get("sim_trips", pd.DataFrame())

        c1, c2 = st.columns(2)
        with c1:
            st.write("### Trip Log")
            st.dataframe(trips_df.head(500), use_container_width=True, height=350)
        with c2:
            st.write("### Passenger Log")
            st.dataframe(passengers_df.head(500), use_container_width=True, height=350)

        if not passengers_df.empty:
            st.write("### Waiting Time by Origin Floor")
            wait_by_floor = passengers_df.groupby("Origin")["Wait (s)"].mean().sort_values(ascending=False)
            st.bar_chart(wait_by_floor)

with tab_report:
    st.subheader("Report and Excel Export")

    building_df = st.session_state["floor_df"]
    up_peak_result = calculate_up_peak(building, spec)
    status = evaluate_against_targets(up_peak_result, target_hc, target_interval)

    project_df = pd.DataFrame(
        [
            {"Item": "Project Name", "Value": project_name},
            {"Item": "Company Name", "Value": company_name},
            {"Item": "Engineer", "Value": engineer_name},
            {"Item": "Study Title", "Value": study_title},
        ]
    )

    elevator_df = pd.DataFrame(
        [
            {"Parameter": "Number of elevators", "Value": spec.number_of_elevators},
            {"Parameter": "Capacity (kg)", "Value": spec.capacity_kg},
            {"Parameter": "Passenger mass (kg)", "Value": spec.passenger_mass_kg},
            {"Parameter": "Rated passengers", "Value": spec.rated_passengers},
            {"Parameter": "Effective car load", "Value": spec.effective_passengers},
            {"Parameter": "Speed (m/s)", "Value": spec.speed_mps},
            {"Parameter": "Acceleration (m/s²)", "Value": spec.acceleration_mps2},
            {"Parameter": "Jerk (m/s³)", "Value": spec.jerk_mps3},
            {"Parameter": "Door open time (s)", "Value": spec.door_open_time_s},
            {"Parameter": "Door close time (s)", "Value": spec.door_close_time_s},
            {"Parameter": "Capacity factor", "Value": spec.capacity_factor},
        ]
    )

    uppeak_df = pd.DataFrame(
        [{"Metric": k, "Value": v} for k, v in {**up_peak_result, **status}.items()]
    )

    sheets = {
        "Project": project_df,
        "Building": building_df,
        "Elevator Data": elevator_df,
        "Up Peak": uppeak_df,
        "Selection": st.session_state.get("selection_df", pd.DataFrame()) if "selection_df" in st.session_state else pd.DataFrame(),
        "Simulation Summary": st.session_state.get("sim_summary", pd.DataFrame()),
        "Dispatch Comparison": st.session_state.get("comparison_df", pd.DataFrame()),
        "Passenger Log": st.session_state.get("sim_passengers", pd.DataFrame()),
        "Trip Log": st.session_state.get("sim_trips", pd.DataFrame()),
    }

    excel_bytes = export_to_excel_bytes(sheets)
    st.download_button(
        label="Download Excel Report",
        data=excel_bytes,
        file_name=f"{project_name.replace(' ', '_')}_elevator_traffic_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    st.write("### Engineering Notes")
    st.markdown(
        """
        - This app is for preliminary design, option comparison, and learning.
        - Up-peak results are approximate and should be reviewed by a qualified vertical transportation specialist.
        - Destination control in this prototype is simplified by grouping passengers by origin, direction, and destination zone.
        - For formal submission, calibrate passenger demand, door times, loading times, and control logic with project-specific data.
        """
    )

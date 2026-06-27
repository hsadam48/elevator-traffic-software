# Elevator Traffic Designer & Simulator

This is a Python Streamlit prototype for elevator traffic analysis and preliminary design selection.

## Features

- Building data input up to 100 floors
- Floor population and entrance floor setup
- Elevator group data:
  - Number of elevators
  - Capacity
  - Speed
  - Acceleration
  - Jerk
  - Door times
  - Passenger loading/unloading time
  - Capacity factor
- Up-peak handling capacity calculation
- Interval calculation
- Target handling-capacity check
- SELECT and SPECIFY option search
- General simulation:
  - Up peak
  - Down peak
  - Two way
  - Lunch
  - General mixed traffic
- Conventional dispatch model
- Simplified destination control model
- Excel report export

## Important Limitation

This is an engineering prototype for learning, preliminary design, and comparison.  
It is not a certified replacement for commercial elevator traffic analysis software.

## Installation

1. Install Python 3.10 or later.

2. Open terminal inside this folder.

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the app:

```bash
streamlit run app.py
```

## Suggested Engineering Targets

Common initial targets for office/residential preliminary studies:

- Average interval: 30 to 40 seconds, depending on building type and grade
- Handling capacity: 10% to 15% of population in 5 minutes, depending on building type and peak demand
- Average waiting time: should be reviewed according to project type and client requirement

Always verify final criteria with the project specification, consultant, local code, and vertical transportation specialist.


## Version 2 Engineering Improvements

This package includes several corrections based on code review:

- Jerk is now used in the travel-time model through a jerk-aware S-curve approximation.
- Runtime validation was added for building data and elevator mechanical inputs.
- Editable floor-table conversion is more defensive against blank rows, strings, NaN values, and missing entrance floors.
- The conventional dispatch simulation now uses a nearest-car style scoring rule with waiting-time priority.
- Destination control remains a simplified transparent grouping model, not a proprietary OEM dispatcher.
- The Excel report now correctly includes the latest Select & Specify result table.

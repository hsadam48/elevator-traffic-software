"""
Elevator Traffic Software - Core Engine
Author: Generated for engineering study / prototype use

Important:
This is an engineering prototype for concept design, learning, comparison,
and preliminary traffic studies. It is not a certified replacement for
commercial elevator traffic analysis software or a formal consultant report.

Main features:
- Up-peak calculation
- Enhanced up-peak target check
- Automatic option selection
- General passenger simulation
- Conventional group control
- Simplified destination control grouping
- Metric input/output
- Excel-ready result tables
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
import math
import random
import statistics
import pandas as pd


@dataclass
class Floor:
    name: str
    level_m: float
    population: int
    is_entrance: bool = False


@dataclass
class Building:
    floors: List[Floor]

    @property
    def total_population(self) -> int:
        return sum(max(0, f.population) for f in self.floors)

    @property
    def served_floors_count(self) -> int:
        return len(self.floors)

    @property
    def entrance_indices(self) -> List[int]:
        items = [i for i, f in enumerate(self.floors) if f.is_entrance]
        return items or [0]

    @property
    def main_entrance_index(self) -> int:
        return min(self.entrance_indices)

    def level(self, floor_index: int) -> float:
        return self.floors[floor_index].level_m

    def distance(self, a: int, b: int) -> float:
        return abs(self.level(a) - self.level(b))

    def upper_floor_indices(self) -> List[int]:
        entrance = self.main_entrance_index
        return [i for i in range(len(self.floors)) if i != entrance]

    def validate(self) -> None:
        if not self.floors:
            raise ValueError("At least one floor is required.")
        if len(self.floors) > 100:
            raise ValueError("Maximum 100 floors are allowed per group in this prototype.")
        if len({f.name for f in self.floors}) != len(self.floors):
            raise ValueError("Floor names must be unique.")
        if not any(f.is_entrance for f in self.floors):
            raise ValueError("At least one entrance floor must be selected.")
        for f in self.floors:
            if f.population < 0:
                raise ValueError(f"Population cannot be negative: {f.name}")

    def population_weights(self, floors: Optional[List[int]] = None) -> List[float]:
        if floors is None:
            floors = list(range(len(self.floors)))
        if not floors:
            return []
        values = [max(0, self.floors[i].population) for i in floors]
        total = sum(values)
        if total <= 0:
            return [1 / len(floors)] * len(floors)
        return [v / total for v in values]

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "Floor": [f.name for f in self.floors],
                "Level (m)": [f.level_m for f in self.floors],
                "Population": [f.population for f in self.floors],
                "Entrance": [f.is_entrance for f in self.floors],
            }
        )


@dataclass
class ElevatorSpec:
    number_of_elevators: int = 4
    capacity_kg: int = 1050
    passenger_mass_kg: float = 75.0
    speed_mps: float = 2.5
    acceleration_mps2: float = 1.0
    jerk_mps3: float = 1.2
    door_open_time_s: float = 2.0
    door_close_time_s: float = 3.0
    passenger_loading_time_s: float = 1.2
    passenger_unloading_time_s: float = 1.0
    capacity_factor: float = 0.80

    @property
    def rated_passengers(self) -> int:
        return max(1, int(self.capacity_kg // max(1.0, self.passenger_mass_kg)))

    @property
    def effective_passengers(self) -> int:
        return max(1, int(math.floor(self.rated_passengers * self.capacity_factor)))

    @property
    def door_cycle_time_s(self) -> float:
        return self.door_open_time_s + self.door_close_time_s

    def validate(self) -> None:
        if self.number_of_elevators < 1:
            raise ValueError("Number of elevators must be at least 1.")
        if self.capacity_kg <= 0:
            raise ValueError("Elevator capacity must be greater than zero.")
        if self.passenger_mass_kg <= 0:
            raise ValueError("Passenger mass must be greater than zero.")
        if self.speed_mps <= 0:
            raise ValueError("Elevator speed must be greater than zero.")
        if self.acceleration_mps2 <= 0:
            raise ValueError("Acceleration must be greater than zero.")
        if self.jerk_mps3 <= 0:
            raise ValueError("Jerk must be greater than zero.")
        if not 0 < self.capacity_factor <= 1:
            raise ValueError("Capacity factor must be between 0 and 1.")
        if self.door_open_time_s < 0 or self.door_close_time_s < 0:
            raise ValueError("Door times cannot be negative.")
        if self.passenger_loading_time_s < 0 or self.passenger_unloading_time_s < 0:
            raise ValueError("Passenger transfer times cannot be negative.")

    def travel_time_s(self, distance_m: float) -> float:
        """
        Jerk-aware S-curve travel-time approximation.

        The calculation handles three cases:
        1. Very short run: max acceleration and full speed are not reached.
        2. Medium run: max acceleration is reached but rated speed is not reached.
        3. Long run: rated speed is reached and the car cruises.

        This is still a preliminary engineering model, but it is more realistic
        than a pure trapezoidal speed/acceleration-only profile.
        """
        distance_m = abs(float(distance_m))
        if distance_m <= 1e-9:
            return 0.0

        self.validate()

        v = max(1e-6, float(self.speed_mps))
        a = max(1e-6, float(self.acceleration_mps2))
        j = max(1e-6, float(self.jerk_mps3))

        t_j = a / j

        # Minimum full move distance where max acceleration is just reached
        # but no constant-acceleration segment exists.
        min_distance_to_reach_max_acc = 2.0 * (a ** 3) / (j ** 2)

        if distance_m <= min_distance_to_reach_max_acc:
            # Jerk-only triangular acceleration profile.
            # distance = 2 * j * tj^3 for complete accelerate/decelerate move.
            t = (distance_m / (2.0 * j)) ** (1.0 / 3.0)
            return max(0.0, 4.0 * t)

        # Distance and time to accelerate from 0 to rated speed using S-curve,
        # provided rated speed is high enough to include max-acc plateau.
        if v >= (a ** 2) / j:
            t_a = (v - (a ** 2) / j) / a
            accel_distance_to_v = (
                a * t_j ** 2
                + 1.5 * a * t_j * t_a
                + 0.5 * a * t_a ** 2
            )
            accel_time_to_v = 2.0 * t_j + t_a

            if distance_m >= 2.0 * accel_distance_to_v:
                cruise_distance = max(0.0, distance_m - 2.0 * accel_distance_to_v)
                return max(0.0, 2.0 * accel_time_to_v + cruise_distance / v)

        # Medium run: max acceleration is reached but rated speed is not reached.
        # Solve half-distance = a*tj^2 + 1.5*a*tj*ta + 0.5*a*ta^2 for ta.
        half_distance = distance_m / 2.0
        c = a * t_j ** 2 - half_distance
        b = 1.5 * a * t_j
        A = 0.5 * a
        discriminant = max(0.0, b ** 2 - 4.0 * A * c)
        t_a_medium = max(0.0, (-b + math.sqrt(discriminant)) / (2.0 * A))
        return max(0.0, 4.0 * t_j + 2.0 * t_a_medium)


@dataclass
class TrafficConfig:
    duration_min: float = 30.0
    demand_percent_per_5min: float = 12.0
    pattern: str = "Up Peak"
    control_system: str = "Conventional"
    random_seed: int = 42
    stair_factor: float = 0.0
    destination_zone_count: int = 4
    arrival_batch_window_s: float = 15.0


@dataclass
class Passenger:
    id: int
    arrival_time_s: float
    origin: int
    destination: int
    kind: str = "Passenger"


@dataclass
class ElevatorState:
    id: int
    available_time_s: float = 0.0
    current_floor: int = 0


@dataclass
class TripResult:
    elevator_id: int
    departure_time_s: float
    pickup_floor: int
    end_floor: int
    passenger_count: int
    stops: int
    direction: str
    control_system: str
    passenger_ids: List[int]


def expected_unique_stops(probabilities: List[float], passengers: int) -> float:
    """
    Expected number of unique destination stops when P passengers choose
    from a floor distribution.
    """
    p = max(1, passengers)
    return sum(1 - ((1 - max(0.0, min(1.0, x))) ** p) for x in probabilities)


def expected_highest_floor_distance(building: Building, passengers: int) -> float:
    """
    Expected highest reversal distance for up-peak from the main entrance.
    Uses weighted destination probabilities by floor population.
    """
    entrance = building.main_entrance_index
    dest_floors = building.upper_floor_indices()
    if not dest_floors:
        return 0.0

    weights = building.population_weights(dest_floors)
    # Sort destinations by distance from entrance
    pairs = sorted(
        [(building.distance(entrance, f), weights[i]) for i, f in enumerate(dest_floors)],
        key=lambda x: x[0],
    )

    expected = 0.0
    cumulative_below_or_equal = 0.0
    previous_cdf = 0.0
    p = max(1, passengers)

    # Probability highest selected destination is exactly at this distance.
    for distance, prob in pairs:
        cumulative_below_or_equal += prob
        cdf = cumulative_below_or_equal ** p
        highest_probability_at_this_distance = max(0.0, cdf - previous_cdf)
        expected += distance * highest_probability_at_this_distance
        previous_cdf = cdf

    return expected


def calculate_up_peak(building: Building, spec: ElevatorSpec) -> Dict[str, float]:
    """
    Classical approximate up-peak calculation.
    Outputs are intentionally transparent and easy to review.
    """
    building.validate()
    spec.validate()
    entrance = building.main_entrance_index
    dest_floors = building.upper_floor_indices()
    passengers = spec.effective_passengers
    num_elevators = max(1, int(spec.number_of_elevators))

    if not dest_floors:
        return {
            "Round Trip Time (s)": 0,
            "Interval (s)": 0,
            "Handling Capacity (persons / 5 min)": 0,
            "Handling Capacity (%)": 0,
            "Expected Stops": 0,
            "Expected Highest Reversal (m)": 0,
            "Effective Car Load (persons)": passengers,
            "Rated Passengers": spec.rated_passengers,
        }

    weights = building.population_weights(dest_floors)
    expected_stops = expected_unique_stops(weights, passengers)
    highest_distance = expected_highest_floor_distance(building, passengers)

    # Door operations at destination stops plus main entrance loading.
    door_time = (expected_stops + 1) * spec.door_cycle_time_s

    # Passenger transfer time.
    transfer_time = passengers * spec.passenger_loading_time_s + passengers * spec.passenger_unloading_time_s

    # Two-way travel to highest reversal floor.
    pure_travel = 2 * spec.travel_time_s(highest_distance)

    # Start/stop and controller allowance. This is a simplified engineering allowance.
    start_stop_allowance = expected_stops * 1.5

    round_trip_time = pure_travel + door_time + transfer_time + start_stop_allowance
    interval = round_trip_time / num_elevators if num_elevators else 0

    handling_capacity_persons = (300.0 * num_elevators * passengers) / round_trip_time if round_trip_time > 0 else 0
    population = max(1, building.total_population)
    handling_capacity_percent = 100 * handling_capacity_persons / population

    return {
        "Round Trip Time (s)": round(round_trip_time, 2),
        "Interval (s)": round(interval, 2),
        "Handling Capacity (persons / 5 min)": round(handling_capacity_persons, 2),
        "Handling Capacity (%)": round(handling_capacity_percent, 2),
        "Expected Stops": round(expected_stops, 2),
        "Expected Highest Reversal (m)": round(highest_distance, 2),
        "Effective Car Load (persons)": passengers,
        "Rated Passengers": spec.rated_passengers,
    }


def evaluate_against_targets(
    result: Dict[str, float],
    target_hc_percent: float = 12.0,
    target_interval_s: float = 30.0,
) -> Dict[str, object]:
    hc_ok = result.get("Handling Capacity (%)", 0) >= target_hc_percent
    interval_ok = result.get("Interval (s)", 999999) <= target_interval_s
    return {
        "Target HC (%)": target_hc_percent,
        "Target Interval (s)": target_interval_s,
        "HC Status": "PASS" if hc_ok else "FAIL",
        "Interval Status": "PASS" if interval_ok else "FAIL",
        "Overall Status": "PASS" if hc_ok and interval_ok else "FAIL",
    }


def select_configurations(
    building: Building,
    base_spec: ElevatorSpec,
    capacities_kg: List[int],
    speeds_mps: List[float],
    elevator_counts: List[int],
    target_hc_percent: float,
    target_interval_s: float,
) -> pd.DataFrame:
    rows = []

    for count in elevator_counts:
        for cap in capacities_kg:
            for speed in speeds_mps:
                spec = ElevatorSpec(
                    number_of_elevators=count,
                    capacity_kg=cap,
                    passenger_mass_kg=base_spec.passenger_mass_kg,
                    speed_mps=speed,
                    acceleration_mps2=base_spec.acceleration_mps2,
                    jerk_mps3=base_spec.jerk_mps3,
                    door_open_time_s=base_spec.door_open_time_s,
                    door_close_time_s=base_spec.door_close_time_s,
                    passenger_loading_time_s=base_spec.passenger_loading_time_s,
                    passenger_unloading_time_s=base_spec.passenger_unloading_time_s,
                    capacity_factor=base_spec.capacity_factor,
                )
                result = calculate_up_peak(building, spec)
                status = evaluate_against_targets(result, target_hc_percent, target_interval_s)
                rows.append(
                    {
                        "Elevators": count,
                        "Capacity (kg)": cap,
                        "Rated Passengers": spec.rated_passengers,
                        "Effective Load": spec.effective_passengers,
                        "Speed (m/s)": speed,
                        "RTT (s)": result["Round Trip Time (s)"],
                        "Interval (s)": result["Interval (s)"],
                        "HC persons / 5 min": result["Handling Capacity (persons / 5 min)"],
                        "HC (%)": result["Handling Capacity (%)"],
                        "Status": status["Overall Status"],
                    }
                )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df["Pass Rank"] = df["Status"].map({"PASS": 0, "FAIL": 1})
    df = df.sort_values(
        by=["Pass Rank", "Elevators", "Capacity (kg)", "Speed (m/s)", "Interval (s)"],
        ascending=[True, True, True, True, True],
    ).drop(columns=["Pass Rank"])
    return df.reset_index(drop=True)


def weighted_choice_index(rng: random.Random, weights: List[float]) -> int:
    if not weights:
        return 0
    total = sum(max(0, w) for w in weights)
    if total <= 0:
        return rng.randrange(len(weights))
    value = rng.random() * total
    cumulative = 0.0
    for i, w in enumerate(weights):
        cumulative += max(0, w)
        if value <= cumulative:
            return i
    return len(weights) - 1


def generate_passengers(building: Building, traffic: TrafficConfig) -> List[Passenger]:
    rng = random.Random(traffic.random_seed)
    population = max(1, building.total_population)
    duration_s = max(60.0, traffic.duration_min * 60.0)

    # Convert demand percentage per 5 minutes into persons per second.
    persons_per_5min = population * max(0.0, traffic.demand_percent_per_5min) / 100.0
    rate_per_second = persons_per_5min / 300.0
    if rate_per_second <= 0:
        return []

    entrance = building.main_entrance_index
    upper = building.upper_floor_indices() or [entrance]
    upper_weights = building.population_weights(upper)
    passengers: List[Passenger] = []

    t = 0.0
    pid = 1
    pattern = traffic.pattern.lower()

    while t < duration_s:
        # Exponential inter-arrival for Poisson demand.
        t += rng.expovariate(rate_per_second)
        if t > duration_s:
            break

        r = rng.random()

        if "up" in pattern and "down" not in pattern and "two" not in pattern and "lunch" not in pattern:
            origin = entrance
            destination = upper[weighted_choice_index(rng, upper_weights)]
        elif "down" in pattern:
            origin = upper[weighted_choice_index(rng, upper_weights)]
            destination = entrance
        elif "lunch" in pattern:
            if r < 0.40:
                origin = upper[weighted_choice_index(rng, upper_weights)]
                destination = entrance
            elif r < 0.80:
                origin = entrance
                destination = upper[weighted_choice_index(rng, upper_weights)]
            else:
                origin = upper[weighted_choice_index(rng, upper_weights)]
                destination = upper[weighted_choice_index(rng, upper_weights)]
                while destination == origin and len(upper) > 1:
                    destination = upper[weighted_choice_index(rng, upper_weights)]
        elif "two" in pattern:
            if r < 0.50:
                origin = entrance
                destination = upper[weighted_choice_index(rng, upper_weights)]
            else:
                origin = upper[weighted_choice_index(rng, upper_weights)]
                destination = entrance
        else:
            # General mixed traffic.
            if r < 0.45:
                origin = entrance
                destination = upper[weighted_choice_index(rng, upper_weights)]
            elif r < 0.90:
                origin = upper[weighted_choice_index(rng, upper_weights)]
                destination = entrance
            else:
                all_floors = list(range(len(building.floors)))
                origin = rng.choice(all_floors)
                destination = rng.choice(all_floors)
                while destination == origin and len(all_floors) > 1:
                    destination = rng.choice(all_floors)

        if origin != destination:
            passengers.append(Passenger(pid, t, origin, destination))
            pid += 1

    return passengers


def passenger_direction(p: Passenger) -> str:
    if p.destination > p.origin:
        return "Up"
    if p.destination < p.origin:
        return "Down"
    return "None"


def destination_zone(floor_index: int, floor_count: int, zone_count: int) -> int:
    zone_count = max(1, zone_count)
    if floor_count <= 1:
        return 0
    return min(zone_count - 1, int((floor_index / max(1, floor_count - 1)) * zone_count))


def build_waiting_groups(
    waiting: List[Passenger],
    spec: ElevatorSpec,
    control_system: str,
    floor_count: int,
    destination_zone_count: int,
) -> List[List[Passenger]]:
    """
    Create candidate passenger groups.

    Conventional:
        same origin + same direction.

    Destination control:
        same origin + same direction + same destination zone.

    This is not a proprietary dispatcher. It is a transparent study model
    suitable for comparing the expected effect of grouping logic.
    """
    if not waiting:
        return []

    groups: Dict[Tuple[int, str, int], List[Passenger]] = {}
    dcs = control_system.lower().startswith("destination")

    for p in waiting:
        direction = passenger_direction(p)
        zone = destination_zone(p.destination, floor_count, destination_zone_count) if dcs else -1
        key = (p.origin, direction, zone)
        groups.setdefault(key, []).append(p)

    capacity = spec.effective_passengers
    result = []
    for group in groups.values():
        result.append(sorted(group, key=lambda p: p.arrival_time_s)[:capacity])

    return result


def choose_best_batch_for_elevator(
    waiting: List[Passenger],
    building: Building,
    spec: ElevatorSpec,
    elevator: ElevatorState,
    now_s: float,
    control_system: str,
    destination_zone_count: int,
) -> List[Passenger]:
    """
    Nearest-car style allocation with waiting-time priority.

    Score = travel time from current elevator position to pickup floor
            - waiting-time priority allowance

    This is a practical conventional/DCS comparison model. It is not intended
    to reproduce any specific OEM proprietary group-control algorithm.
    """
    groups = build_waiting_groups(
        waiting=waiting,
        spec=spec,
        control_system=control_system,
        floor_count=len(building.floors),
        destination_zone_count=destination_zone_count,
    )
    if not groups:
        return []

    best_group: List[Passenger] = []
    best_score = float("inf")

    for group in groups:
        origin = group[0].origin
        oldest_arrival = min(p.arrival_time_s for p in group)
        waiting_age_s = max(0.0, now_s - oldest_arrival)
        travel_to_pickup_s = spec.travel_time_s(building.distance(elevator.current_floor, origin))

        # Waiting priority prevents a far but very old call being ignored forever.
        score = travel_to_pickup_s - 0.15 * waiting_age_s

        if score < best_score:
            best_score = score
            best_group = group

    return best_group


def calculate_trip_time(
    building: Building,
    spec: ElevatorSpec,
    elevator: ElevatorState,
    batch: List[Passenger],
    service_start_time_s: float,
) -> Tuple[float, float, int, int]:
    """
    Returns:
    pickup_time, finish_time, stops, end_floor
    """
    if not batch:
        return service_start_time_s, service_start_time_s, 0, elevator.current_floor

    origin = batch[0].origin
    direction = passenger_direction(batch[0])

    travel_to_origin = spec.travel_time_s(building.distance(elevator.current_floor, origin))
    pickup_time = service_start_time_s + travel_to_origin

    destinations = sorted(set(p.destination for p in batch), reverse=(direction == "Down"))
    stops = len(destinations)
    end_floor = destinations[-1] if destinations else origin

    # Distance travelled in service route.
    route = [origin] + destinations
    route_distance = 0.0
    for a, b in zip(route, route[1:]):
        route_distance += building.distance(a, b)

    run_time = spec.travel_time_s(route_distance)
    door_time = (stops + 1) * spec.door_cycle_time_s
    transfer_time = len(batch) * (spec.passenger_loading_time_s + spec.passenger_unloading_time_s)

    finish_time = pickup_time + run_time + door_time + transfer_time
    return pickup_time, finish_time, stops, end_floor


def run_simulation(building: Building, spec: ElevatorSpec, traffic: TrafficConfig) -> Dict[str, object]:
    building.validate()
    spec.validate()
    if traffic.duration_min <= 0:
        raise ValueError("Simulation duration must be greater than zero.")
    if traffic.demand_percent_per_5min < 0:
        raise ValueError("Demand percentage cannot be negative.")

    passengers = generate_passengers(building, traffic)
    if not passengers:
        return {
            "summary": pd.DataFrame(),
            "passengers": pd.DataFrame(),
            "trips": pd.DataFrame(),
            "message": "No passengers were generated. Increase demand or duration.",
        }

    waiting: List[Passenger] = []
    arrivals = sorted(passengers, key=lambda p: p.arrival_time_s)
    arrival_index = 0

    elevators = [
        ElevatorState(id=i + 1, available_time_s=0.0, current_floor=building.main_entrance_index)
        for i in range(max(1, spec.number_of_elevators))
    ]

    passenger_records: Dict[int, Dict[str, object]] = {}
    trip_records: List[TripResult] = []

    duration_s = traffic.duration_min * 60.0
    end_guard_s = duration_s + 7200.0
    time_s = 0.0

    while (arrival_index < len(arrivals) or waiting or any(e.available_time_s > time_s for e in elevators)) and time_s <= end_guard_s:
        while arrival_index < len(arrivals) and arrivals[arrival_index].arrival_time_s <= time_s:
            waiting.append(arrivals[arrival_index])
            arrival_index += 1

        available_elevators = [e for e in elevators if e.available_time_s <= time_s]
        assigned_any = False

        for elevator in available_elevators:
            if not waiting:
                break

            batch = choose_best_batch_for_elevator(
                waiting=waiting,
                building=building,
                spec=spec,
                elevator=elevator,
                now_s=time_s,
                control_system=traffic.control_system,
                destination_zone_count=traffic.destination_zone_count,
            )
            if not batch:
                continue

            service_start = max(time_s, elevator.available_time_s)
            pickup_time, finish_time, stops, end_floor = calculate_trip_time(
                building, spec, elevator, batch, service_start
            )

            for p in batch:
                wait_s = max(0.0, pickup_time - p.arrival_time_s)
                destination_time_s = finish_time - p.arrival_time_s
                passenger_records[p.id] = {
                    "Passenger ID": p.id,
                    "Arrival (s)": round(p.arrival_time_s, 2),
                    "Origin": building.floors[p.origin].name,
                    "Destination": building.floors[p.destination].name,
                    "Direction": passenger_direction(p),
                    "Elevator": elevator.id,
                    "Pickup (s)": round(pickup_time, 2),
                    "Wait (s)": round(wait_s, 2),
                    "Time to Destination (s)": round(destination_time_s, 2),
                    "Control": traffic.control_system,
                }

            trip_records.append(
                TripResult(
                    elevator_id=elevator.id,
                    departure_time_s=pickup_time,
                    pickup_floor=batch[0].origin,
                    end_floor=end_floor,
                    passenger_count=len(batch),
                    stops=stops,
                    direction=passenger_direction(batch[0]),
                    control_system=traffic.control_system,
                    passenger_ids=[p.id for p in batch],
                )
            )

            batch_ids = {p.id for p in batch}
            waiting = [p for p in waiting if p.id not in batch_ids]
            elevator.available_time_s = finish_time
            elevator.current_floor = end_floor
            assigned_any = True

        if assigned_any:
            # Continue same timestamp to use other available elevators, if any.
            continue

        next_times = []
        if arrival_index < len(arrivals):
            next_times.append(arrivals[arrival_index].arrival_time_s)
        if waiting:
            next_times.extend(e.available_time_s for e in elevators if e.available_time_s > time_s)
        if not next_times:
            break
        time_s = max(time_s + 0.01, min(next_times))

    passenger_df = pd.DataFrame(list(passenger_records.values()))
    trips_df = pd.DataFrame(
        [
            {
                "Elevator": t.elevator_id,
                "Departure (s)": round(t.departure_time_s, 2),
                "Pickup Floor": building.floors[t.pickup_floor].name,
                "End Floor": building.floors[t.end_floor].name,
                "Passengers": t.passenger_count,
                "Stops": t.stops,
                "Direction": t.direction,
                "Control": t.control_system,
            }
            for t in trip_records
        ]
    )

    served = len(passenger_df)
    generated = len(passengers)
    unserved = generated - served

    if served:
        avg_wait = passenger_df["Wait (s)"].mean()
        p95_wait = passenger_df["Wait (s)"].quantile(0.95)
        max_wait = passenger_df["Wait (s)"].max()
        avg_destination = passenger_df["Time to Destination (s)"].mean()
    else:
        avg_wait = p95_wait = max_wait = avg_destination = 0.0

    entrance_departures = []
    entrance_names = {building.floors[i].name for i in building.entrance_indices}
    if not trips_df.empty:
        entrance_departures = trips_df.loc[
            trips_df["Pickup Floor"].isin(entrance_names), "Departure (s)"
        ].tolist()

    if len(entrance_departures) > 1:
        intervals = [
            b - a for a, b in zip(sorted(entrance_departures), sorted(entrance_departures)[1:])
            if b - a >= 0
        ]
        avg_interval = statistics.mean(intervals) if intervals else 0.0
    else:
        avg_interval = 0.0

    first_5min_served = 0
    if not passenger_df.empty:
        first_5min_served = int((passenger_df["Pickup (s)"] <= 300).sum())

    hc_percent = 100 * first_5min_served / max(1, building.total_population)

    summary = pd.DataFrame(
        [
            {"Metric": "Generated passengers", "Value": generated},
            {"Metric": "Served passengers", "Value": served},
            {"Metric": "Unserved passengers", "Value": unserved},
            {"Metric": "Average waiting time (s)", "Value": round(avg_wait, 2)},
            {"Metric": "95th percentile waiting time (s)", "Value": round(p95_wait, 2)},
            {"Metric": "Maximum waiting time (s)", "Value": round(max_wait, 2)},
            {"Metric": "Average time to destination (s)", "Value": round(avg_destination, 2)},
            {"Metric": "Average departure interval from entrance (s)", "Value": round(avg_interval, 2)},
            {"Metric": "First 5-minute handling capacity (%)", "Value": round(hc_percent, 2)},
            {"Metric": "Control system", "Value": traffic.control_system},
            {"Metric": "Traffic pattern", "Value": traffic.pattern},
        ]
    )

    return {
        "summary": summary,
        "passengers": passenger_df.sort_values("Passenger ID") if not passenger_df.empty else passenger_df,
        "trips": trips_df,
        "message": "Simulation completed.",
    }


def compare_control_systems(building: Building, spec: ElevatorSpec, traffic: TrafficConfig) -> pd.DataFrame:
    rows = []
    for control in ["Conventional", "Destination Control"]:
        cfg = TrafficConfig(
            duration_min=traffic.duration_min,
            demand_percent_per_5min=traffic.demand_percent_per_5min,
            pattern=traffic.pattern,
            control_system=control,
            random_seed=traffic.random_seed,
            stair_factor=traffic.stair_factor,
            destination_zone_count=traffic.destination_zone_count,
            arrival_batch_window_s=traffic.arrival_batch_window_s,
        )
        result = run_simulation(building, spec, cfg)
        summary = result["summary"]
        if summary.empty:
            continue
        data = dict(zip(summary["Metric"], summary["Value"]))
        rows.append(
            {
                "Control System": control,
                "Generated": data.get("Generated passengers", 0),
                "Served": data.get("Served passengers", 0),
                "Avg Wait (s)": data.get("Average waiting time (s)", 0),
                "P95 Wait (s)": data.get("95th percentile waiting time (s)", 0),
                "Max Wait (s)": data.get("Maximum waiting time (s)", 0),
                "Avg Time to Destination (s)": data.get("Average time to destination (s)", 0),
                "Entrance Interval (s)": data.get("Average departure interval from entrance (s)", 0),
                "HC First 5 min (%)": data.get("First 5-minute handling capacity (%)", 0),
            }
        )
    return pd.DataFrame(rows)


def make_default_building(
    floor_count: int = 20,
    typical_floor_height_m: float = 3.4,
    population_per_floor: int = 60,
) -> Building:
    floors = []
    for i in range(floor_count):
        if i == 0:
            name = "GF"
            population = 0
            is_entrance = True
        else:
            name = f"L{i:02d}"
            population = population_per_floor
            is_entrance = False
        floors.append(
            Floor(
                name=name,
                level_m=round(i * typical_floor_height_m, 2),
                population=population,
                is_entrance=is_entrance,
            )
        )
    return Building(floors=floors)


def dataframe_to_building(df: pd.DataFrame) -> Building:
    """
    Convert editable UI table to a Building safely.

    Handles blank rows, missing names, string numbers, NaN, and missing
    entrance selections. Raises clear errors for truly invalid structures.
    """
    if df is None or df.empty:
        raise ValueError("Floor table is empty.")

    clean_df = df.copy()
    clean_df = clean_df.dropna(how="all")

    floors = []
    used_names = set()

    for idx, row in clean_df.iterrows():
        raw_name = row.get("Floor", "")
        name = str(raw_name).strip() if pd.notna(raw_name) else ""
        if not name:
            name = f"F{len(floors)}"

        if name in used_names:
            base = name
            counter = 2
            while f"{base}_{counter}" in used_names:
                counter += 1
            name = f"{base}_{counter}"
        used_names.add(name)

        level_value = pd.to_numeric(pd.Series([row.get("Level (m)", 0.0)]), errors="coerce").iloc[0]
        population_value = pd.to_numeric(pd.Series([row.get("Population", 0)]), errors="coerce").iloc[0]

        level = float(level_value) if pd.notna(level_value) else 0.0
        population = int(max(0, population_value)) if pd.notna(population_value) else 0

        entrance_value = row.get("Entrance", False)
        if isinstance(entrance_value, str):
            is_entrance = entrance_value.strip().lower() in {"true", "yes", "1", "y"}
        else:
            is_entrance = bool(entrance_value) if pd.notna(entrance_value) else False

        floors.append(
            Floor(
                name=name,
                level_m=level,
                population=population,
                is_entrance=is_entrance,
            )
        )

    if not floors:
        raise ValueError("At least one valid floor row is required.")

    if not any(f.is_entrance for f in floors):
        floors[0].is_entrance = True

    building = Building(floors=floors)
    building.validate()
    return building


def export_to_excel_bytes(sheets: Dict[str, pd.DataFrame]) -> bytes:
    from io import BytesIO

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, df in sheets.items():
            safe_name = name[:31].replace("/", "-").replace("\\", "-")
            if df is None or df.empty:
                pd.DataFrame({"Message": ["No data"]}).to_excel(writer, sheet_name=safe_name, index=False)
            else:
                df.to_excel(writer, sheet_name=safe_name, index=False)

        workbook = writer.book
        for worksheet in workbook.worksheets:
            worksheet.freeze_panes = "A2"
            for column_cells in worksheet.columns:
                max_length = 10
                column_letter = column_cells[0].column_letter
                for cell in column_cells:
                    try:
                        max_length = max(max_length, len(str(cell.value)))
                    except Exception:
                        pass
                worksheet.column_dimensions[column_letter].width = min(max_length + 2, 45)

    return output.getvalue()

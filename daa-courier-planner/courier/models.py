"""Data model: parcels, locations and the delivery plan."""

from dataclasses import dataclass, field


# How much a parcel's priority level is worth when the knapsack chooses
# what to load. HIGH parcels are worth far more, so DP prefers them.
PRIORITY_NAMES = {1: "HIGH", 2: "MEDIUM", 3: "LOW"}
PRIORITY_WEIGHT = {1: 10, 2: 5, 3: 2}


@dataclass
class Parcel:
    """One parcel to be delivered.

    parcel_id   : unique id, e.g. "P01"
    destination : id of the delivery point (a node in the road graph)
    weight      : weight in whole kilograms (DP needs integer weights)
    deadline    : latest delivery time in minutes after the trip starts
    priority    : 1 = HIGH, 2 = MEDIUM, 3 = LOW
    """

    parcel_id: str
    destination: str
    weight: int
    deadline: int
    priority: int

    @property
    def value(self) -> int:
        """Benefit of loading this parcel on the current trip.

        Priority sets the base worth; an urgent deadline adds a bonus so
        that, between two parcels of equal priority, the one due sooner is
        preferred.  Range: 2 (low, due in 10+ h) to 30 (high, due within the hour).
        """
        urgency_bonus = 2 * max(0, 10 - self.deadline // 60)  # due within 10 h
        return PRIORITY_WEIGHT[self.priority] + urgency_bonus

    @property
    def priority_name(self) -> str:
        return PRIORITY_NAMES[self.priority]


@dataclass
class Location:
    """A delivery point (or the depot) with map coordinates in km."""

    node_id: str
    name: str
    x: float
    y: float


@dataclass
class Stop:
    """One delivery stop on the final route."""

    node_id: str
    parcels: list           # Parcel objects dropped at this stop
    arrival_min: float      # arrival time, minutes after trip start
    leg_km: float           # road distance from the previous stop
    on_time: bool           # every parcel here arrives before its deadline


@dataclass
class Trip:
    """One vehicle trip: what is loaded and the order it is delivered in."""

    number: int
    van: int                         # which van drives it (1-based)
    depart_min: float                # departure time from the depot
    loaded: list                     # Parcel objects chosen by knapsack
    load_kg: int
    total_value: int
    stop_order: list                 # node ids, depot ... depot
    full_path: list                  # every road node actually driven through
    stops: list = field(default_factory=list)   # Stop objects
    route_km: float = 0.0
    route_km_before_2opt: float = 0.0

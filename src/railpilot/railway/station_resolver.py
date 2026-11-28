"""Deterministic railway station resolver with development dataset."""

from railpilot.exceptions import StationNotFoundError
from railpilot.railway.schemas import Station

# Deterministic Development Station Registry
STATIONS_DATABASE: list[Station] = [
    Station(code="ED", name="Erode Junction", city="Erode", state="Tamil Nadu"),
    Station(code="MAS", name="MGR Chennai Central", city="Chennai", state="Tamil Nadu"),
    Station(code="MS", name="Chennai Egmore", city="Chennai", state="Tamil Nadu"),
    Station(code="CBE", name="Coimbatore Junction", city="Coimbatore", state="Tamil Nadu"),
    Station(code="SBC", name="KSR Bengaluru City", city="Bengaluru", state="Karnataka"),
    Station(code="NDLS", name="New Delhi", city="New Delhi", state="Delhi"),
    Station(code="MMCT", name="Mumbai Central", city="Mumbai", state="Maharashtra"),
]

# Aliases and search terms mapping to station code
STATION_ALIASES: dict[str, str] = {
    # Erode
    "ed": "ED",
    "erd": "ED",
    "erode": "ED",
    "erode junction": "ED",
    "erode jn": "ED",
    # Chennai Central
    "mas": "MAS",
    "chennai": "MAS",
    "chennai central": "MAS",
    "mgr chennai central": "MAS",
    "madras": "MAS",
    # Chennai Egmore
    "ms": "MS",
    "chennai egmore": "MS",
    "egmore": "MS",
    # Coimbatore
    "cbe": "CBE",
    "coimbatore": "CBE",
    "coimbatore junction": "CBE",
    "coimbatore jn": "CBE",
    "kovai": "CBE",
    # Bengaluru
    "sbc": "SBC",
    "bengaluru": "SBC",
    "bangalore": "SBC",
    "bangalore city": "SBC",
    "ksr bengaluru": "SBC",
    # New Delhi
    "ndls": "NDLS",
    "delhi": "NDLS",
    "new delhi": "NDLS",
    # Mumbai
    "mmct": "MMCT",
    "mumbai": "MMCT",
    "mumbai central": "MMCT",
    "bombay": "MMCT",
}


class StationResolver:
    """Resolves station queries, abbreviations, and informal names deterministically."""

    def __init__(self, stations: list[Station] | None = None) -> None:
        self._stations = {s.code: s for s in (stations or STATIONS_DATABASE)}
        self._aliases = dict(STATION_ALIASES)

    def resolve(self, query: str) -> Station:
        """Resolve a station code, name, or alias to a Station entity.

        Raises StationNotFoundError if the station cannot be resolved.
        """
        cleaned = query.strip().lower()
        if not cleaned:
            raise StationNotFoundError("Station query cannot be empty.")

        # 1. Exact alias match
        if cleaned in self._aliases:
            code = self._aliases[cleaned]
            return self._stations[code]

        # 2. Match uppercase code directly
        upper_code = query.strip().upper()
        if upper_code in self._stations:
            return self._stations[upper_code]

        # 3. Substring match across station name and city
        for station in self._stations.values():
            if cleaned == station.name.lower() or cleaned == station.city.lower():
                return station

        raise StationNotFoundError(
            f"Station '{query}' could not be resolved. Please provide a valid railway station name or code."
        )

    def get_by_code(self, code: str) -> Station | None:
        """Lookup station directly by uppercase code."""
        return self._stations.get(code.strip().upper())

    def list_all(self) -> list[Station]:
        """Return all registered stations."""
        return list(self._stations.values())


# Default singleton instance
default_station_resolver = StationResolver()

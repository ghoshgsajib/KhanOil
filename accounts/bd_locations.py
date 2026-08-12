"""Bangladesh location constants and helpers for signup forms."""

from __future__ import annotations

from typing import Dict, List


BD_DIVISION_DISTRICTS: Dict[str, List[str]] = {
    "Dhaka": [
        "Dhaka",
        "Faridpur",
        "Gazipur",
        "Gopalganj",
        "Kishoreganj",
        "Madaripur",
        "Manikganj",
        "Munshiganj",
        "Narayanganj",
        "Narsingdi",
        "Rajbari",
        "Shariatpur",
        "Tangail",
        "Jamalpur",
        "Mymensingh",
        "Netrokona",
        "Sherpur",
    ],
    "Chattogram": [
        "Bandarban",
        "Brahmanbaria",
        "Chandpur",
        "Chattogram",
        "Cumilla",
        "Cox's Bazar",
        "Feni",
        "Khagrachhari",
        "Lakshmipur",
        "Noakhali",
        "Rangamati",
    ],
    "Rajshahi": [
        "Bogra",
        "Joypurhat",
        "Naogaon",
        "Natore",
        "Chapainawabganj",
        "Pabna",
        "Rajshahi",
        "Sirajganj",
    ],
    "Khulna": [
        "Bagerhat",
        "Chuadanga",
        "Jashore",
        "Jhenaidah",
        "Khulna",
        "Kushtia",
        "Magura",
        "Meherpur",
        "Narail",
        "Satkhira",
    ],
    "Barishal": [
        "Barguna",
        "Barishal",
        "Bhola",
        "Jhalokati",
        "Patuakhali",
        "Pirojpur",
    ],
    "Sylhet": [
        "Habiganj",
        "Moulvibazar",
        "Sunamganj",
        "Sylhet",
    ],
    "Rangpur": [
        "Dinajpur",
        "Gaibandha",
        "Kurigram",
        "Lalmonirhat",
        "Nilphamari",
        "Panchagarh",
        "Rangpur",
        "Thakurgaon",
    ],
}


COMMON_AREAS_30: List[str] = [
    "Sadar",
    "Bazar Area",
    "Industrial Area",
    "Bus Stand",
    "Railway Station",
    "Town Hall",
    "Court Area",
    "Hospital Road",
    "College Gate",
    "New Market",
    "Old Market",
    "Main Road",
    "Station Road",
    "Lake Side",
    "Kachari Road",
    "Kalibari",
    "Madarsha Road",
    "College Para",
    "Police Line",
    "Shapla Chattar",
    "Notun Para",
    "Puraton Para",
    "Dakbangla",
    "South Para",
    "North Para",
    "East Para",
    "West Para",
    "Cantonment",
    "Bypass Road",
    "Uposhohor",
]


def normalize_text(value: str | None) -> str:
    return (value or "").strip()


def district_belongs_to_division(division: str, district: str) -> bool:
    if not division or not district:
        return False
    valid_districts = BD_DIVISION_DISTRICTS.get(division, [])
    return district in valid_districts

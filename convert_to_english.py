#!/usr/bin/env python
"""Convert all database content to English"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from products.models import Category
from location.models import Division, District, Area

print("🧹 Clearing old data...")

# Clear old data
Category.objects.all().delete()
Area.objects.all().delete()
District.objects.all().delete()
Division.objects.all().delete()

print("✅ Old data cleared")

print("\n📝 Creating categories in English...")

categories_data = [
    ("Rice", "🍚", "White, brown, jasmine rice and variants"),
    ("Lentil", "🫘", "Red, yellow, black lentils and pulses"),
    ("Oil", "🫒", "Vegetable, soybean, palm, and cooking oils"),
    ("Spice", "🧂", "Turmeric, cumin, coriander, chili powder"),
    ("Sugar", "🍬", "White sugar, brown sugar, molasses"),
    ("Flour", "🥄", "Wheat flour, rice flour, corn flour"),
    ("Ghee", "🧈", "Pure ghee, clarified butter products"),
    ("Grain", "🌾", "Wheat, corn, barley and other grains"),
]

for name, icon, desc in categories_data:
    cat = Category.objects.create(
        name=name,
        icon=icon,
        description=desc,
        is_active=True
    )
    print(f"  ✅ {icon} {name}")

print("\n📍 Creating locations in English...")

divisions_data = {
    "Dhaka": {
        "Dhaka": ["Gulshan", "Dhanmondi", "Motijheel", "Bongshal"],
        "Narayanganj": ["Siddeshwari", "Araihazar", "Rupganj"]
    },
    "Chattogram": {
        "Chattogram": ["Halishahar", "Panchlaish", "Bayazid", "Kotwali"],
        "Sylhet": ["Zindabazar", "Surma", "Chowhatta"]
    },
    "Rajshahi": {
        "Rajshahi": ["Motihar", "Kathjuri", "Boalia"],
        "Natore": ["Singra", "Baraigram"]
    },
    "Khulna": {
        "Khulna": ["Sonadanga", "Boyra", "Daukazipara"],
        "Bagerhat": ["Mongla", "Kachua"]
    },
    "Sylhet": {
        "Sylhet": ["Zindabazar", "Surma", "Chowhatta"],
        "Moulvibazar": ["Kulaura", "Barlekha"]
    },
    "Rangpur": {
        "Rangpur": ["Kotwali", "Mithapukur", "Pirganj"],
        "Dinajpur": ["Birampur", "Phulbari"]
    },
    "Barisal": {
        "Barisal": ["Kotwali", "Hizla", "Bakerganj"],
        "Bhola": ["Char Fasson", "Daulkandi"]
    },
    "Mymensingh": {
        "Mymensingh": ["Kotwali", "Fillim", "Trishal"],
        "Jamalpur": ["Sarisab", "Melandaha"]
    }
}

for div_name, districts in divisions_data.items():
    div = Division.objects.create(name=div_name, code=div_name[:3].upper(), is_active=True)
    print(f"  📍 Division: {div_name}")
    
    for dist_name, areas in districts.items():
        dist = District.objects.create(
            division=div,
            name=dist_name,
            code=dist_name[:3].upper(),
            is_active=True
        )
        print(f"    📍 District: {dist_name}")
        
        for area_name in areas:
            area = Area.objects.create(
                district=dist,
                name=area_name,
                code=area_name[:3].upper(),
                is_active=True
            )
            print(f"      📍 Area: {area_name}")

print("\n✅ All data converted to English successfully!")
print(f"  Total Categories: {Category.objects.count()}")
print(f"  Total Divisions: {Division.objects.count()}")
print(f"  Total Districts: {District.objects.count()}")
print(f"  Total Areas: {Area.objects.count()}")

from django.core.management.base import BaseCommand
from django.db import transaction

from location.models import Area, District, Division


DIVISION_DATA = [
    {
        "name": "Dhaka",
        "bn_name": "ঢাকা",
        "code": "DHA",
        "districts": [
            {"name": "Dhaka", "bn_name": "ঢাকা", "areas": [
                ("Gulshan", "গুলশান"),
                ("Banani", "বনানী"),
                ("Uttara", "উত্তরা"),
                ("Mirpur", "মিরপুর"),
                ("Dhanmondi", "ধানমন্ডি"),
                ("Mohammadpur", "মোহাম্মদপুর"),
                ("Tejgaon", "তেজগাঁও"),
                ("Motijheel", "মতিঝিল"),
                ("Paltan", "পল্টন"),
                ("Shahbag", "শাহবাগ"),
                ("Ramna", "রমনা"),
                ("Khilgaon", "খিলগাঁও"),
                ("Shyampur", "শ্যামপুর"),
                ("Jatrabari", "যাত্রাবাড়ী"),
                ("Demra", "ডেমরা"),
                ("Sabujbagh", "সবুজবাগ"),
                ("Hazaribagh", "হাজারীবাগ"),
                ("Kafrul", "কাফরুল"),
                ("Kamrangirchar", "কামরাঙ্গীরচর"),
                ("Lalbagh", "লালবাগ"),
                ("Kadamtali", "কদমতলী"),
            ]},
            {"name": "Gazipur", "bn_name": "গাজীপুর", "areas": [
                ("Gazipur Sadar", "গাজীপুর সদর"),
                ("Tongi", "টঙ্গী"),
                ("Kaliakair", "কালিয়াকৈর"),
                ("Kapasia", "কাপাসিয়া"),
                ("Sreepur", "শ্রীপুর"),
                ("Kaliganj", "কালীগঞ্জ"),
            ]},
            {"name": "Narayanganj", "bn_name": "নারায়ণগঞ্জ", "areas": [
                ("Narayanganj Sadar", "নারায়ণগঞ্জ সদর"),
                ("Siddhirganj", "সিদ্ধিরগঞ্জ"),
                ("Fatullah", "ফতুল্লা"),
                ("Bandar", "বন্দর"),
                ("Rupganj", "রূপগঞ্জ"),
                ("Araihazar", "আড়াইহাজার"),
                ("Sonargaon", "সোনারগাঁও"),
            ]},
            {"name": "Manikganj", "bn_name": "মানিকগঞ্জ"},
            {"name": "Munshiganj", "bn_name": "মুন্সীগঞ্জ"},
            {"name": "Narsingdi", "bn_name": "নরসিংদী"},
            {"name": "Kishoreganj", "bn_name": "কিশোরগঞ্জ"},
            {"name": "Tangail", "bn_name": "টাঙ্গাইল"},
            {"name": "Faridpur", "bn_name": "ফরিদপুর"},
            {"name": "Gopalganj", "bn_name": "গোপালগঞ্জ"},
            {"name": "Madaripur", "bn_name": "মাদারীপুর"},
            {"name": "Shariatpur", "bn_name": "শরীয়তপুর"},
            {"name": "Rajbari", "bn_name": "রাজবাড়ী"},
        ],
    },
    {
        "name": "Mymensingh",
        "bn_name": "ময়মনসিংহ",
        "code": "MYM",
        "districts": [
            {"name": "Mymensingh", "bn_name": "ময়মনসিংহ"},
            {"name": "Jamalpur", "bn_name": "জামালপুর"},
            {"name": "Netrokona", "bn_name": "নেত্রকোনা"},
            {"name": "Sherpur", "bn_name": "শেরপুর"},
        ],
    },
    {
        "name": "Chattogram",
        "bn_name": "চট্টগ্রাম",
        "code": "CTG",
        "districts": [
            {"name": "Chattogram", "bn_name": "চট্টগ্রাম", "areas": [
                ("Chattogram City Corporation", "চট্টগ্রাম সিটি কর্পোরেশন"),
                ("Karnaphuli", "কর্ণফুলী"),
                ("Patenga", "পতেঙ্গা"),
                ("Bandar", "বন্দর"),
                ("Halishahar", "হালিশহর"),
                ("Pachlaish", "পাঁচলাইশ"),
                ("Chandgaon", "চান্দগাঁও"),
                ("Bakalia", "বাকলিয়া"),
                ("Kotwali", "কোতোয়ালী"),
                ("New Market", "নিউমার্কেট"),
                ("Chawkbazar", "চকবাজার"),
                ("Rangunia", "রাঙ্গুনিয়া"),
                ("Raujan", "রাউজান"),
                ("Sitakunda", "সীতাকুণ্ড"),
                ("Mirsarai", "মীরসরাই"),
                ("Sandwip", "সন্দ্বীপ"),
                ("Banshkhali", "বাঁশখালী"),
                ("Anwara", "আনোয়ারা"),
                ("Boalkhali", "বোয়ালখালী"),
                ("Patiya", "পটিয়া"),
                ("Chandanaish", "চন্দনাইশ"),
            ]},
            {"name": "Cox's Bazar", "bn_name": "কক্সবাজার"},
            {"name": "Rangamati", "bn_name": "রাঙ্গামাটি"},
            {"name": "Bandarban", "bn_name": "বান্দরবান"},
            {"name": "Khagrachhari", "bn_name": "খাগড়াছড়ি"},
            {"name": "Cumilla", "bn_name": "কুমিল্লা", "areas": [
                ("Cumilla Sadar", "কুমিল্লা সদর"),
                ("Laksham", "লাকসাম"),
                ("Chandina", "চান্দিনা"),
                ("Daudkandi", "দাউদকান্দি"),
                ("Muradnagar", "মুরাদনগর"),
                ("Debidwar", "দেবিদ্বার"),
                ("Burichang", "বুড়িচং"),
                ("Barura", "বরুড়া"),
                ("Monoharganj", "মনোহরগঞ্জ"),
                ("Titas", "তিতাস"),
                ("Meghna", "মেঘনা"),
                ("Nangalkot", "নাঙ্গলকোট"),
            ]},
            {"name": "Feni", "bn_name": "ফেনী"},
            {"name": "Noakhali", "bn_name": "নোয়াখালী"},
            {"name": "Lakshmipur", "bn_name": "লক্ষ্মীপুর"},
            {"name": "Chandpur", "bn_name": "চাঁদপুর"},
            {"name": "Brahmanbaria", "bn_name": "ব্রাহ্মণবাড়িয়া"},
        ],
    },
    {
        "name": "Rajshahi",
        "bn_name": "রাজশাহী",
        "code": "RAJ",
        "districts": [
            {"name": "Rajshahi", "bn_name": "রাজশাহী", "areas": [
                ("Rajshahi Sadar", "রাজশাহী সদর"),
                ("Boalia", "বোয়ালিয়া"),
                ("Motihar", "মতিহার"),
                ("Shah Makhdum", "শাহ মখদুম"),
                ("Paba", "পবা"),
                ("Godagari", "গোদাগাড়ী"),
                ("Tanore", "তানোর"),
                ("Bagmara", "বাগমারা"),
                ("Charghat", "চারঘাট"),
                ("Durgapur", "দুর্গাপুর"),
                ("Puthia", "পুঠিয়া"),
            ]},
            {"name": "Naogaon", "bn_name": "নওগাঁ"},
            {"name": "Chapainawabganj", "bn_name": "চাঁপাইনবাবগঞ্জ"},
            {"name": "Natore", "bn_name": "নাটোর"},
            {"name": "Pabna", "bn_name": "পাবনা"},
            {"name": "Sirajganj", "bn_name": "সিরাজগঞ্জ"},
            {"name": "Bogura", "bn_name": "বগুড়া"},
            {"name": "Joypurhat", "bn_name": "জয়পুরহাট"},
        ],
    },
    {
        "name": "Khulna",
        "bn_name": "খুলনা",
        "code": "KHU",
        "districts": [
            {"name": "Khulna", "bn_name": "খুলনা", "areas": [
                ("Khulna Sadar", "খুলনা সদর"),
                ("Sonadanga", "সোনাডাঙ্গা"),
                ("Khalishpur", "খালিশপুর"),
                ("Labanchara", "লবণচরা"),
                ("Daulatpur", "দৌলতপুর"),
                ("Fultala", "ফুলতলা"),
                ("Dumuria", "ডুমুরিয়া"),
                ("Paikgacha", "পাইকগাছা"),
                ("Batiaghata", "বটিয়াঘাটা"),
                ("Dighalia", "দিঘলিয়া"),
                ("Rupsha", "রূপসা"),
                ("Terokhada", "তেরখাদা"),
            ]},
            {"name": "Bagerhat", "bn_name": "বাগেরহাট"},
            {"name": "Satkhira", "bn_name": "সাতক্ষীরা"},
            {"name": "Jashore", "bn_name": "যশোর"},
            {"name": "Jhenaidah", "bn_name": "ঝিনাইদহ"},
            {"name": "Magura", "bn_name": "মাগুরা"},
            {"name": "Narail", "bn_name": "নড়াইল"},
            {"name": "Kushtia", "bn_name": "কুষ্টিয়া"},
            {"name": "Chuadanga", "bn_name": "চুয়াডাঙ্গা"},
            {"name": "Meherpur", "bn_name": "মেহেরপুর"},
        ],
    },
    {
        "name": "Barishal",
        "bn_name": "বরিশাল",
        "code": "BAR",
        "districts": [
            {"name": "Barishal", "bn_name": "বরিশাল", "areas": [
                ("Barishal Sadar", "বরিশাল সদর"),
                ("Kaunia", "কাউনিয়া"),
                ("Bakergonj", "বাকেরগঞ্জ"),
                ("Banaripara", "বানারীপাড়া"),
                ("Uzirpur", "উজিরপুর"),
                ("Agailjhara", "আগৈলঝাড়া"),
                ("Gournadi", "গৌরনদী"),
                ("Hijla", "হিজলা"),
                ("Mehendiganj", "মেহেন্দিগঞ্জ"),
                ("Muladi", "মুলাদী"),
            ]},
            {"name": "Patuakhali", "bn_name": "পটুয়াখালী"},
            {"name": "Bhola", "bn_name": "ভোলা"},
            {"name": "Jhalokathi", "bn_name": "ঝালকাঠি"},
            {"name": "Pirojpur", "bn_name": "পিরোজপুর"},
            {"name": "Barguna", "bn_name": "বরগুনা"},
        ],
    },
    {
        "name": "Sylhet",
        "bn_name": "সিলেট",
        "code": "SYL",
        "districts": [
            {"name": "Sylhet", "bn_name": "সিলেট", "areas": [
                ("Sylhet Sadar", "সিলেট সদর"),
                ("Dakshin Surma", "দক্ষিণ সুরমা"),
                ("Airport", "বিমানবন্দর"),
                ("Shahparan", "শাহপরাণ"),
                ("Jalalabad", "জালালাবাদ"),
                ("Kanaighat", "কানাইঘাট"),
                ("Jaintapur", "জৈন্তাপুর"),
                ("Gowainghat", "গোয়াইনঘাট"),
                ("Bishwanath", "বিশ্বনাথ"),
                ("Fenchuganj", "ফেঞ্চুগঞ্জ"),
                ("Balaganj", "বালাগঞ্জ"),
                ("Osmaninagar", "ওসমানীনগর"),
                ("Dakshin Sunamganj", "দক্ষিণ সুনামগঞ্জ"),
            ]},
            {"name": "Moulvibazar", "bn_name": "মৌলভীবাজার"},
            {"name": "Habiganj", "bn_name": "হবিগঞ্জ"},
            {"name": "Sunamganj", "bn_name": "সুনামগঞ্জ"},
        ],
    },
    {
        "name": "Rangpur",
        "bn_name": "রংপুর",
        "code": "RAN",
        "districts": [
            {"name": "Rangpur", "bn_name": "রংপুর", "areas": [
                ("Rangpur Sadar", "রংপুর সদর"),
                ("Kaunia", "কাউনিয়া"),
                ("Mithapukur", "মিঠাপুকুর"),
                ("Pirgacha", "পীরগাছা"),
                ("Pirganj", "পীরগঞ্জ"),
                ("Taraganj", "তারাগঞ্জ"),
                ("Gangachara", "গংগাচড়া"),
                ("Badarganj", "বদরগঞ্জ"),
            ]},
            {"name": "Dinajpur", "bn_name": "দিনাজপুর"},
            {"name": "Gaibandha", "bn_name": "গাইবান্ধা"},
            {"name": "Kurigram", "bn_name": "কুড়িগ্রাম"},
            {"name": "Lalmonirhat", "bn_name": "লালমনিরহাট"},
            {"name": "Nilphamari", "bn_name": "নীলফামারী"},
            {"name": "Panchagarh", "bn_name": "পঞ্চগড়"},
            {"name": "Thakurgaon", "bn_name": "ঠাকুরগাঁও"},
        ],
    },
]


def _default_area(district_name, district_bn_name):
    return [(f"{district_name} Sadar", f"{district_bn_name} সদর")]


class Command(BaseCommand):
    help = 'Populate Bangladesh locations (Division, District, Area)'

    def handle(self, *args, **options):
        with transaction.atomic():
            Division.objects.update(is_active=False)
            District.objects.update(is_active=False)
            Area.objects.update(is_active=False)

            self.stdout.write('Marked existing location data inactive')

            division_count = 0
            district_count = 0
            area_count = 0

            for division_entry in DIVISION_DATA:
                division, _ = Division.objects.update_or_create(
                    name=division_entry['name'],
                    defaults={
                        'bn_name': division_entry['bn_name'],
                        'code': division_entry['code'],
                        'is_active': True,
                    },
                )
                division_count += 1

                for district_index, district_entry in enumerate(division_entry['districts'], start=1):
                    district_code = f"{division_entry['code']}-{district_index:02d}"
                    district, _ = District.objects.update_or_create(
                        division=division,
                        name=district_entry['name'],
                        defaults={
                            'bn_name': district_entry['bn_name'],
                            'code': district_code,
                            'is_active': True,
                        },
                    )
                    district_count += 1

                    areas = district_entry.get('areas') or _default_area(
                        district_entry['name'],
                        district_entry['bn_name'],
                    )
                    for area_index, (area_name, area_bn_name) in enumerate(areas, start=1):
                        Area.objects.update_or_create(
                            district=district,
                            name=area_name,
                            defaults={
                                'bn_name': area_bn_name,
                                'code': f"{district_code}-{area_index:02d}",
                                'is_active': True,
                            },
                        )
                        area_count += 1

            self.stdout.write(self.style.SUCCESS(
                f'Successfully populated location data: {division_count} divisions, '
                f'{district_count} districts, {area_count} areas'
            ))

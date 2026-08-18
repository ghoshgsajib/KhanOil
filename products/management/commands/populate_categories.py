from django.core.management.base import BaseCommand
from products.models import Category


class Command(BaseCommand):
    help = 'Populate product categories'

    def handle(self, *args, **options):
        # Clear existing data
        Category.objects.all().delete()
        self.stdout.write('Cleared existing category data')

        categories_data = [
            {'name': '🍚 চাল', 'code': 'chal', 'icon': '🍚', 'description': 'বিভিন্ন ধরণের চাল'},
            {'name': '🫘 ডাল', 'code': 'dal', 'icon': '🫘', 'description': 'বিভিন্ন ধরণের ডাল'},
            {'name': '🛢️ তেল', 'code': 'oil', 'icon': '🛢️', 'description': 'বিভিন্ন ধরণের তেল'},
        ]

        for cat_data in categories_data:
            category = Category.objects.create(
                name=cat_data['name'],
                code=cat_data['code'],
                icon=cat_data['icon'],
                description=cat_data['description'],
                is_active=True
            )
            self.stdout.write(f'✓ Created Category: {cat_data["name"]}')

        self.stdout.write(self.style.SUCCESS('Successfully populated category data ✓'))

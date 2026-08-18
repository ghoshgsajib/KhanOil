from datetime import date

from django.db import migrations, models


def create_company_profile(apps, schema_editor):
    CompanyProfile = apps.get_model('accounts', 'CompanyProfile')
    if CompanyProfile.objects.exists():
        return
    CompanyProfile.objects.create(
        company_name='Standard Vegetable Oil',
        location='Bhatiari, Chattogram, Bangladesh',
        business_type='Edible Vegetable Oil',
        products='Soybean Oil, Super Palm Olein',
        email='standardvegetableoil@gmail.com',
        website='standardvegetableoil.com',
        hotline='+88 01866-241225',
        price_list_date=date(2026, 7, 27),
        chairman_name='Chairman Sir',
        chairman_message=(
            'Welcome to Standard Vegetable Oil. We are committed to providing safe, '
            'nutritious, and affordable edible oils to families, shops, dealers, and sellers across the region.'
        ),
        chairman_image='products/images/charirman.jpeg',
        footer_text='© 2026 Standard Vegetable Oil. All rights reserved.',
        is_active=True,
    )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0005_alter_profile_area_alter_profile_district_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='CompanyProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('company_name', models.CharField(default='Standard Vegetable Oil', max_length=200)),
                ('location', models.CharField(default='Bhatiari, Chattogram, Bangladesh', max_length=255)),
                ('business_type', models.CharField(default='Edible Vegetable Oil', max_length=200)),
                ('products', models.CharField(default='Soybean Oil, Super Palm Olein', max_length=255)),
                ('email', models.EmailField(default='standardvegetableoil@gmail.com', max_length=254)),
                ('website', models.CharField(default='standardvegetableoil.com', max_length=255)),
                ('hotline', models.CharField(default='+88 01866-241225', max_length=50)),
                ('price_list_date', models.DateField(blank=True, null=True)),
                ('chairman_name', models.CharField(default='Chairman Sir', max_length=200)),
                ('chairman_message', models.TextField(default='Welcome to Standard Vegetable Oil. We are committed to providing safe, nutritious, and affordable edible oils to families, shops, dealers, and sellers across the region.')),
                ('chairman_image', models.ImageField(default='products/images/charirman.jpeg', upload_to='products/images/')),
                ('footer_text', models.CharField(default='© 2026 Standard Vegetable Oil. All rights reserved.', max_length=255)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Company Profile',
                'verbose_name_plural': 'Company Profiles',
            },
        ),
        migrations.RunPython(create_company_profile, noop_reverse),
    ]

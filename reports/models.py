from django.db import models
from django.contrib.auth.models import User


class SalesReport(models.Model):
    start_date = models.DateField()
    end_date = models.DateField()
    total_orders = models.IntegerField(default=0)
    total_sales_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Sales Report {self.start_date} to {self.end_date}"


class StockReport(models.Model):
    report_date = models.DateField()
    total_products = models.IntegerField(default=0)
    total_cartons = models.IntegerField(default=0)
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Stock Report {self.report_date}"

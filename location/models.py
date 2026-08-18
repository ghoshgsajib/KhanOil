from django.db import models


class Division(models.Model):
    """বিভাগ (Divisions of Bangladesh)"""
    name = models.CharField(max_length=100, unique=True)
    bn_name = models.CharField(max_length=100, blank=True, default='')
    code = models.CharField(max_length=10, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        if self.bn_name:
            return f"{self.bn_name} ({self.name})"
        return self.name


class District(models.Model):
    """জেলা (Districts within Division)"""
    division = models.ForeignKey(Division, on_delete=models.CASCADE, related_name='districts')
    name = models.CharField(max_length=100)
    bn_name = models.CharField(max_length=100, blank=True, default='')
    code = models.CharField(max_length=10)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['division', 'name']
        unique_together = ['division', 'name']

    def __str__(self):
        label = f"{self.bn_name} ({self.name})" if self.bn_name else self.name
        return f"{label} ({self.division.name})"


class Area(models.Model):
    """এলাকা/থানা (Areas within District)"""
    district = models.ForeignKey(District, on_delete=models.CASCADE, related_name='areas')
    name = models.CharField(max_length=100)
    bn_name = models.CharField(max_length=100, blank=True, default='')
    code = models.CharField(max_length=10)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['district', 'name']
        unique_together = ['district', 'name']

    def __str__(self):
        label = f"{self.bn_name} ({self.name})" if self.bn_name else self.name
        return f"{label} ({self.district.name})"

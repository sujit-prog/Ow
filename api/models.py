from django.db import models
import mongoengine as me
from django.db import models

class User(models.Model):
    email = models.CharField(max_length=255, unique=True)
    password = models.CharField(max_length=255)

    def __str__(self):
        return self.email



# Create your models here.
class Product(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    price = models.IntegerField()
    meta = {'collection': 'products'}
    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
    

class Order(models.Model):
    product_ids = models.ManyToManyField(Product)
    total_amount = models.IntegerField()
    created_at = models.DateTimeField()
    status = models.CharField(max_length=50, default='Placed')
    meta = {'collection': 'orders'}
    class Meta:
        ordering = ['-created_at']
    def __str__(self):
        return f"Order {self.id} - {self.status}"

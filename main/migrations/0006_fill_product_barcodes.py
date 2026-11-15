from django.db import migrations

from main.barcode import barcode_from_pk


def fill_barcodes(apps, schema_editor):
    Product = apps.get_model('main', 'Product')
    products = list(Product.objects.filter(barcode__isnull=True))
    for product in products:
        product.barcode = barcode_from_pk(product.pk)
    if products:
        Product.objects.bulk_update(products, ['barcode'], batch_size=500)


def clear_barcodes(apps, schema_editor):
    Product = apps.get_model('main', 'Product')
    Product.objects.update(barcode=None)


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0005_product_barcode_sale_saleitem'),
    ]

    operations = [
        migrations.RunPython(fill_barcodes, clear_barcodes),
    ]

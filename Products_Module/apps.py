from django.apps import AppConfig


class ProductConfig(AppConfig):
    # Existing migrations were generated with AutoField; keep model state aligned
    # with the deployed schema until a deliberate BigAutoField migration.
    default_auto_field = 'django.db.models.AutoField'
    name = 'Products_Module'
    verbose_name = 'فروشگاه و محصولات'

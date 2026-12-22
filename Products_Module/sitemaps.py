from Core_Module.sitemaps import PinnedOriginSitemap
from .models import Product, Category


class ProductSitemap(PinnedOriginSitemap):
    changefreq = 'daily'
    priority = 0.8

    def items(self):
        return Product.objects.filter(is_active=True, is_available=True)

    def lastmod(self, obj):
        return obj.updated_at


class CategorySitemap(PinnedOriginSitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Category.objects.filter(
            is_active=True,
            products__is_active=True,
        ).distinct()

    def lastmod(self, obj):
        return obj.updated_at

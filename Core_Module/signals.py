"""Invalidate the full-page cache whenever storefront content changes."""
from django.db.models.signals import post_delete, post_save

from .page_cache import bump_page_cache_version

_CONTENT_MODELS = (
    'Products_Module.Product',
    'Products_Module.Category',
    'Products_Module.Brand',
    'Products_Module.ProductImage',
    'Products_Module.ProductColor',
    'Products_Module.ProductSize',
    'Products_Module.ProductReview',
    'Menu_Module.MenuItem',
    'Core_Module.SiteSetting',
    'Contact_Module.ContactInfo',
    'AboutUs_Module.AboutPage',
    'AboutUs_Module.Brand',
    'AboutUs_Module.TeamMember',
    'AboutUs_Module.Testimonial',
    'Cart_Module.DiscountCode',
)


def _bump(sender, **kwargs):
    bump_page_cache_version()


def register_cache_invalidation():
    from django.apps import apps

    for label in _CONTENT_MODELS:
        try:
            model = apps.get_model(label)
        except LookupError:
            continue
        uid = f'ario_pagecache_{label.replace(".", "_")}'
        post_save.connect(_bump, sender=model, dispatch_uid=uid + '_save', weak=False)
        post_delete.connect(_bump, sender=model, dispatch_uid=uid + '_delete', weak=False)

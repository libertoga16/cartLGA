# -*- coding: utf-8 -*-
{
    'name': 'Website Payment Discounts & Loyalty Points',
    'version': '19.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Apply discounts based on payment method and earn loyalty points on purchases.',
    'description': """
Payment Method Discounts & Loyalty Points
==========================================

Features:
- Adds a "Discounts" tab to payment provider configuration.
- Supports fixed amount or percentage-based discounts per payment provider.
- Dynamically updates the checkout cart summary when a payment method is selected.
- Loyalty points system: customers earn points on confirmed purchases.
- Points are NOT earned when a purchase is paid using loyalty points.
- Backend views for managing loyalty points transactions and customer balances.
    """,
    'author': 'Liberto',
    'depends': ['website_sale', 'payment', 'sale', 'website'],
    'data': [
        'security/ir.model.access.csv',
        'data/loyalty_data.xml',
        'views/payment_provider_views.xml',
        'views/cartlga_loyalty_points_views.xml',
        'views/res_partner_views.xml',
        'views/website_sale_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'cartLGA/static/src/js/checkout_payment_discount.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}

# -*- coding: utf-8 -*-

from odoo import fields, models


class PaymentProvider(models.Model):
    """Extends payment.provider to store and configure checkout discount rules."""
    _inherit = 'payment.provider'

    discount_product_id = fields.Many2one(
        'product.product',
        string="Discount Product",
        domain=[('type', '=', 'service')],
        help=(
            "The product used as the discount line in the cart. "
            "A 'Service' type product is recommended."
        ),
    )
    discount_type = fields.Selection(
        [
            ('fixed', 'Fixed Amount'),
            ('percentage', 'Percentage'),
        ],
        string="Discount Type",
        help="Choose between a fixed monetary amount or a percentage-based discount.",
    )
    discount_fixed = fields.Float(
        string="Fixed Amount",
        help="The exact monetary amount to deduct from the order total.",
    )
    discount_percentage = fields.Float(
        string="Percentage Amount",
        help="The percentage (e.g., 10 for 10%%) to deduct from the order base total.",
    )

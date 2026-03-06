# -*- coding: utf-8 -*-

from odoo import fields, models


class CartlgaLoyaltyPoints(models.Model):
    """Tracks atomic loyalty points transactions (earn/redeem) for customers."""
    _name = 'cartlga.loyalty.points'
    _description = 'Loyalty Points Transaction'
    _order = 'date desc, id desc'

    partner_id = fields.Many2one(
        'res.partner',
        string="Customer",
        required=True,
        ondelete='cascade',
        index=True,
    )
    order_id = fields.Many2one(
        'sale.order',
        string="Sale Order",
        ondelete='set null',
    )
    points = fields.Integer(
        string="Points",
        required=True,
    )
    transaction_type = fields.Selection(
        [
            ('earn', 'Earned'),
            ('redeem', 'Redeemed'),
            ('manual', 'Manual Adjustment'),
        ],
        string="Type",
        required=True,
        default='earn',
    )
    state = fields.Selection(
        [
            ('valid', 'Valid'),
            ('cancelled', 'Cancelled'),
        ],
        string="Status",
        required=True,
        default='valid',
        help="Cancelled transactions do not affect the customer's balance.",
    )
    description = fields.Char(string="Description")
    date = fields.Datetime(
        string="Date",
        default=fields.Datetime.now,
        required=True,
    )

    def action_cancel(self):
        """Invalidates the points transaction. Called securely by the system."""
        self.write({'state': 'cancelled'})

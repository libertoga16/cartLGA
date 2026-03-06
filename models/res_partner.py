# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ResPartner(models.Model):
    """Extends res.partner to track and compute real-time loyalty points balances."""
    _inherit = 'res.partner'

    loyalty_points_ids = fields.One2many(
        'cartlga.loyalty.points',
        'partner_id',
        string="Loyalty Points History",
    )
    loyalty_points_balance = fields.Integer(
        string="Loyalty Points Balance",
        compute='_compute_loyalty_points_balance',
        store=True,
    )

    @api.depends('loyalty_points_ids.points', 'loyalty_points_ids.state')
    def _compute_loyalty_points_balance(self):
        """Sums only valid transactions into a single balance."""
        for partner in self:
            valid_transactions = partner.loyalty_points_ids.filtered(lambda p: p.state == 'valid')
            partner.loyalty_points_balance = sum(valid_transactions.mapped('points'))

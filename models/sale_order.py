# -*- coding: utf-8 -*-

from odoo import api, fields, models


class SaleOrder(models.Model):
    """Extends sale.order to inject payment provider discounts and loyalty rewards into the checkout flow."""
    _inherit = 'sale.order'

    paid_with_points = fields.Boolean(
        string="Paid with Points",
        default=False,
        help="Indicates whether this order was paid using loyalty points.",
    )
    payment_discount_amount = fields.Monetary(
        string="Payment Discount Amount",
        compute='_compute_discount_amounts',
        help="Total amount of payment method discounts applied to this order.",
    )
    loyalty_discount_amount = fields.Monetary(
        string="Loyalty Discount Amount",
        compute='_compute_discount_amounts',
        help="Total amount of loyalty points discounts applied to this order.",
    )

    @api.depends('order_line.price_total', 'order_line.is_payment_discount', 'order_line.is_loyalty_discount')
    def _compute_discount_amounts(self):
        """Calculates total applied payment and loyalty discounts."""
        for order in self:
            payment_lines = order.order_line.filtered('is_payment_discount')
            loyalty_lines = order.order_line.filtered('is_loyalty_discount')
            order.payment_discount_amount = sum(payment_lines.mapped('price_total'))
            order.loyalty_discount_amount = sum(loyalty_lines.mapped('price_total'))

    @api.depends('order_line')
    def _compute_website_order_line(self):
        """Hides technical discount lines from the visual website cart product list."""
        super()._compute_website_order_line()
        for order in self:
            order.website_order_line = order.website_order_line.filtered(
                lambda line: not line.is_payment_discount and not line.is_loyalty_discount
            )

    def apply_payment_method_discount(self, provider_id):
        """Calculates and applies configured discounts for the selected payment provider."""
        self.ensure_one()

        # Eliminar siempre las líneas de descuento de pago previas
        discount_lines = self.order_line.filtered('is_payment_discount')
        commands = [(2, line.id) for line in discount_lines]

        if not provider_id:
            if commands:
                self.write({'order_line': commands})
            return True

        provider = self.env['payment.provider'].browse(provider_id)

        if not provider.exists() or not provider.discount_product_id or not provider.discount_type:
            if commands:
                self.write({'order_line': commands})
            return True

        discount_amount = 0.0
        if provider.discount_type == 'fixed' and provider.discount_fixed > 0:
            discount_amount = -provider.discount_fixed

        elif provider.discount_type == 'percentage' and provider.discount_percentage > 0:
            # BUG FIX #5: Calcular el descuento sobre la base LIMPIA (sin líneas
            # de descuento previas) para evitar que el porcentaje se aplique
            # sobre un total que ya incluía otro descuento, produciendo un
            # resultado incorrecto (menor del esperado).
            base_lines = self.order_line.filtered(
                lambda l: not l.is_payment_discount and not l.is_loyalty_discount
            )
            base_amount = sum(base_lines.mapped('price_subtotal'))
            if base_amount > 0:
                discount_amount = -(base_amount * (provider.discount_percentage / 100.0))

        if discount_amount != 0.0:
            commands.append((0, 0, {
                'product_id': provider.discount_product_id.id,
                'is_payment_discount': True,
                'price_unit': discount_amount,
                'product_uom_qty': 1.0,
                'tax_ids': [(5, 0, 0)],
            }))

        if commands:
            self.write({'order_line': commands})

        return True

    def action_confirm(self):
        """Awards or debits loyalty points upon successful order confirmation."""
        result = super().action_confirm()
        for order in self:
            if not order.partner_id:
                continue

            # 1. Debitar puntos si el cliente los usó para pagar
            if order.paid_with_points and order.loyalty_discount_amount < 0:
                points_spent = int(order.loyalty_discount_amount)
                self.env['cartlga.loyalty.points'].sudo().create({
                    'partner_id': order.partner_id.id,
                    'order_id': order.id,
                    'points': points_spent,
                    'transaction_type': 'redeem',
                    'description': f'Points redeemed on order {order.name}',
                })

            # 2. Acreditar puntos por compra normal (no pagada con puntos)
            elif not order.paid_with_points:
                points_earned = int(order.amount_total)
                if points_earned > 0:
                    self.env['cartlga.loyalty.points'].sudo().create({
                        'partner_id': order.partner_id.id,
                        'order_id': order.id,
                        'points': points_earned,
                        'transaction_type': 'earn',
                        'description': f'Points earned from order {order.name}',
                    })
        return result

    def _action_cancel(self):
        """Intercepts cancellation to revoke awarded points or refund spent points."""
        result = super()._action_cancel()
        for order in self:
            point_txs = self.env['cartlga.loyalty.points'].sudo().search([
                ('order_id', '=', order.id)
            ])
            if point_txs:
                point_txs.action_cancel()
        return result

# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request


class PaymentDiscountController(http.Controller):
    """Gestiona los endpoints JSON-RPC y HTTP para descuentos y puntos de fidelidad."""

    @http.route(
        ['/shop/update_payment_provider'],
        type='jsonrpc',
        auth="public",
        website=True,
        methods=['POST'],
    )
    def update_payment_provider(self, provider_id=None, **kwargs):
        """Aplica los descuentos del método de pago seleccionado al carrito activo."""
        order_sudo = request.cart
        if not order_sudo:
            return {'amount_changed': False}

        # Capturar el importe ANTES de modificar el pedido.
        # Esto nos permite decirle al JS si el total cambió o no, para que
        # solo recargue la página cuando sea estrictamente necesario y así
        # evitar tanto el error "The cart has been updated" como los bucles.
        old_amount = order_sudo.amount_total

        if provider_id:
            order_sudo.sudo().apply_payment_method_discount(int(provider_id))
        else:
            order_sudo.sudo().apply_payment_method_discount(False)

        # Limpiar cache del ORM para obtener el nuevo importe real tras los cambios.
        order_sudo.invalidate_recordset(['amount_total', 'payment_discount_amount'])
        new_amount = order_sudo.amount_total

        result = self._order_summary_values(order_sudo)
        # True → el JS recargará la página para que el formulario de pago de
        # Odoo se reinicialice con el importe correcto.
        # False → solo actualiza el DOM (sin recarga), importe no cambió.
        result['amount_changed'] = (old_amount != new_amount)
        return result

    def _order_summary_values(self, order_sudo):
        """Construye los valores monetarios HTML que el JS necesita para actualizar el DOM."""
        Monetary = request.env['ir.qweb.field.monetary']
        currency = order_sudo.currency_id

        return {
            'amount_untaxed': Monetary.value_to_html(
                order_sudo.amount_untaxed, {'display_currency': currency}
            ),
            'amount_tax': Monetary.value_to_html(
                order_sudo.amount_tax, {'display_currency': currency}
            ),
            'amount_total': Monetary.value_to_html(
                order_sudo.amount_total, {'display_currency': currency}
            ),
            'payment_discount_raw': order_sudo.payment_discount_amount,
            'payment_discount': Monetary.value_to_html(
                order_sudo.payment_discount_amount, {'display_currency': currency}
            ),
            'loyalty_discount_raw': order_sudo.loyalty_discount_amount,
            'loyalty_discount': Monetary.value_to_html(
                order_sudo.loyalty_discount_amount, {'display_currency': currency}
            ),
        }

    @http.route(
        ['/shop/use_loyalty_points'],
        type='http',
        auth="user",
        website=True,
        methods=['POST'],
        csrf=True,
    )
    def use_loyalty_points(self, **post):
        """Activa o desactiva el descuento por puntos de fidelidad en el carrito activo."""
        order_sudo = request.cart
        if not order_sudo or not request.env.user.partner_id:
            return request.redirect('/shop/payment')

        # BUG FIX B: sudo() obligatorio en TODOS los write() sobre sale.order.
        # Un usuario de tienda web no tiene permisos de escritura directa sobre
        # el modelo sale.order ni sobre los campos personalizados añadidos
        # (paid_with_points, is_loyalty_discount). Sin sudo(), el write() falla
        # silenciosamente y el redirect ocurre sin aplicar ningún cambio,
        # haciendo que el descuento parezca que "no se aplica".
        order_sudo = order_sudo.sudo()

        partner = request.env.user.partner_id

        # Si ya está aplicado → quitar el descuento y resetear el flag
        if order_sudo.paid_with_points:
            loyalty_lines = order_sudo.order_line.filtered('is_loyalty_discount')
            order_sudo.write({
                'order_line': [(2, line.id) for line in loyalty_lines],
                'paid_with_points': False,
            })
            return request.redirect('/shop/payment')

        # Aplicar descuento solo si el cliente tiene saldo positivo
        balance = partner.loyalty_points_balance
        if balance <= 0:
            return request.redirect('/shop/payment')

        # El descuento es el mínimo entre el saldo de puntos y el total del pedido
        # para no generar un importe negativo en el pedido.
        current_total = order_sudo.amount_total
        discount_amount = min(balance, current_total)

        if discount_amount > 0:
            loyalty_product = request.env.ref(
                'cartLGA.product_loyalty_discount', raise_if_not_found=False
            )
            if not loyalty_product:
                return request.redirect('/shop/payment')

            order_sudo.write({
                'order_line': [(0, 0, {
                    'product_id': loyalty_product.id,
                    'is_loyalty_discount': True,
                    'price_unit': -discount_amount,
                    'product_uom_qty': 1.0,
                    'tax_ids': [(5, 0, 0)],
                })],
                'paid_with_points': True,
            })

        return request.redirect('/shop/payment')

# -*- coding: utf-8 -*-

from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    is_payment_discount = fields.Boolean(
        string="Is Payment Discount",
        default=False,
    )
    is_loyalty_discount = fields.Boolean(
        string="Is Loyalty Discount",
        default=False,
    )

    def _compute_price_unit(self):
        """
        En Odoo 19 los métodos compute se invocan sin argumentos: self es el
        recordset completo. No se puede pasar un subconjunto al super().

        Estrategia: dejamos que el super() calcule TODAS las líneas normalmente,
        y después restauramos el price_unit de las líneas de descuento al valor
        que tenían antes (el negativo asignado explícitamente al crearlas).
        Así el compute nativo no machaca nuestros valores.
        """
        # Guardar los price_unit de las líneas técnicas ANTES del compute nativo.
        # read() accede directamente a la BD, evitando el cache del ORM que
        # podría devolvernos el valor que el propio compute acaba de calcular.
        discount_lines = self.filtered(
            lambda l: l.is_payment_discount or l.is_loyalty_discount
        )
        saved = {}
        if discount_lines.ids:
            rows = discount_lines.sudo().read(['id', 'price_unit'])
            saved = {r['id']: r['price_unit'] for r in rows}

        # Ejecutar el compute estándar de Odoo para todas las líneas.
        super()._compute_price_unit()

        # Restaurar el price_unit negativo de las líneas técnicas.
        for line in discount_lines:
            if line.id and line.id in saved:
                line.price_unit = saved[line.id]

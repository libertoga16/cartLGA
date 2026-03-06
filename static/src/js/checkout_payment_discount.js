/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";

/**
 * Intercepta la selección de método de pago en el checkout para aplicar
 * descuentos configurados en el proveedor y actualizar el resumen del carrito.
 *
 * ─── POR QUÉ SE RECARGA LA PÁGINA ────────────────────────────────────────────
 * El formulario de pago de Odoo 17+ es un componente OWL que captura
 * `amount_total` en su `setup()` inicial. Si modificamos el pedido vía RPC
 * después de que OWL se inicializó, el componente sigue manejando el importe
 * antiguo. Cuando el usuario pulsa "Pagar", Odoo envía ese importe viejo al
 * backend, que compara con el pedido actualizado y responde con:
 *   "The cart has been updated. Please refresh the page."
 *
 * La solución es hacer `window.location.reload()` SOLO cuando el importe del
 * pedido cambió efectivamente (el backend nos lo indica con `amount_changed`).
 * La recarga hace que OWL se inicialice con el importe correcto (ya descontado).
 *
 * ─── POR QUÉ NO HAY BUCLE INFINITO ──────────────────────────────────────────
 * Tras la recarga, el descuento YA está en el pedido. Si OWL vuelve a
 * seleccionar el mismo proveedor al inicializarse, nuestro RPC elimina y
 * re-añade exactamente la misma línea de descuento → importe no cambia →
 * `amount_changed: false` → solo actualización de DOM, sin recarga. Fin del ciclo.
 *
 * ─── GUARD _isUpdating ───────────────────────────────────────────────────────
 * Odoo's OWL puede disparar eventos `change` adicionales durante el re-render
 * interno del componente de pagos. El flag `_isUpdating` evita que una petición
 * en vuelo genere llamadas RPC adicionales.
 */
publicWidget.registry.PaymentDiscountUpdate = publicWidget.Widget.extend({
    // Odoo 17+ usa class="o_payment_form". Se incluye el id para versiones anteriores.
    selector: ".o_payment_form, #o_payment_form",
    events: {
        'change input[type="radio"][name="o_payment_radio"]':
            "_onPaymentMethodChange",
    },

    /**
     * @override
     */
    init() {
        this._super(...arguments);
        this._isUpdating = false;
        this._lastProviderId = null;
    },

    /**
     * Recalcula el descuento cuando el usuario cambia el método de pago.
     * @private
     * @param {Event} ev
     */
    async _onPaymentMethodChange(ev) {
        if (this._isUpdating) {
            return;
        }

        const checkedRadio = ev.currentTarget;
        if (checkedRadio.disabled) {
            return;
        }

        const providerId = parseInt(checkedRadio.dataset.providerId, 10) || 0;

        // Evitar RPC duplicado si se vuelve a pinchar la misma opción
        if (providerId === this._lastProviderId) {
            return;
        }
        this._lastProviderId = providerId;

        this._isUpdating = true;

        const cartSummaryContainers = document.querySelectorAll(
            "#o_cart_summary, #o_cart_summary_offcanvas, div.o_total_card"
        );

        cartSummaryContainers.forEach((el) => {
            el.style.opacity = "0.5";
            el.style.pointerEvents = "none";
        });

        try {
            const result = await rpc("/shop/update_payment_provider", {
                provider_id: providerId || null,
            });

            if (!result) {
                return;
            }

            if (result.amount_changed) {
                // El importe del pedido cambió → recargar para que el formulario
                // de pago de Odoo se reinicialice con el importe correcto.
                // Sin esto aparece "The cart has been updated. Please refresh."
                window.location.reload();
            } else {
                // El importe no cambió (ej. proveedor sin descuento, o mismo
                // descuento tras una recarga) → solo actualizar el DOM.
                cartSummaryContainers.forEach((el) =>
                    this._updateCartSummary(result, el)
                );
            }
        } catch (error) {
            console.error("[PaymentDiscountUpdate] Error RPC:", error);
            this._lastProviderId = null;
        } finally {
            cartSummaryContainers.forEach((el) => {
                el.style.opacity = "1";
                el.style.pointerEvents = "";
            });
            this._isUpdating = false;
        }
    },

    /**
     * Actualiza el DOM del resumen del carrito sin recargar la página.
     * Solo se invoca cuando el importe NO cambió.
     * @private
     * @param {Object} result    Respuesta JSON-RPC con los totales en HTML.
     * @param {Element} targetEl Contenedor del resumen del carrito.
     */
    _updateCartSummary(result, targetEl) {
        const amountUntaxed = targetEl.querySelector(
            'tr[name="o_order_total_untaxed"] .monetary_field'
        );
        if (amountUntaxed) {
            amountUntaxed.innerHTML = result.amount_untaxed;
        }

        const amountTax = targetEl.querySelector(
            'tr[name="o_order_total_taxes"] .monetary_field'
        );
        if (amountTax) {
            amountTax.innerHTML = result.amount_tax;
        }

        targetEl
            .querySelectorAll(
                'tr[name="o_order_total"] .monetary_field, ' +
                "#amount_total_summary .monetary_field"
            )
            .forEach((el) => {
                el.innerHTML = result.amount_total;
            });

        const paymentDiscountRow = targetEl.querySelector("#order_payment_discount");
        if (paymentDiscountRow) {
            const hasDiscount =
                result.payment_discount_raw !== undefined &&
                result.payment_discount_raw < 0;
            paymentDiscountRow.style.display = hasDiscount ? "" : "none";
            if (hasDiscount) {
                const discountField = paymentDiscountRow.querySelector(".monetary_field");
                if (discountField) {
                    discountField.innerHTML = result.payment_discount;
                }
            }
        }
    },
});

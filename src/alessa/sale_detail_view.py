from collections.abc import Callable, Coroutine
from datetime import datetime
from uuid import uuid4

import flet as ft

from alessa.catalog_view import CatalogView, amount_field
from alessa.domain.catalog import parse_amount
from alessa.domain.dates import BUSINESS_ZONE
from alessa.domain.finance.money import from_minor_units
from alessa.domain.sales import SaleMode
from alessa.purchases import Purchases
from alessa.purchases_view import date_field, read_date
from alessa.sales import CollectionDate, PaymentEntry, PaymentHistory, SaleCost, SaleDetail, Sales


def money(cents: int) -> str:
    sign = "−" if cents < 0 else ""
    return f"{sign}${from_minor_units(abs(cents)):,.2f}"


def mode_name(mode: SaleMode) -> str:
    return "Contado" if mode == "cash" else "Abonos"


def audit_label(timestamp: datetime) -> str:
    return timestamp.astimezone(BUSINESS_ZONE).strftime("%d/%m/%Y %H:%M")


class NextCollectionFields:
    def __init__(self, target: CollectionDate | None = None) -> None:
        self.due_on = ft.TextField(
            label="Nueva fecha de cobro", value=target.due_on.isoformat() if target else "", hint_text="AAAA-MM-DD"
        )
        self.expected = amount_field("Importe esperado (MXN, opcional)", target.expected_minor if target else None)
        self.controls: list[ft.Control] = [self.due_on, self.expected]

    def read(self) -> CollectionDate:
        value = (self.expected.value or "").strip()
        return CollectionDate(read_date(self.due_on), parse_amount(value) if value else None)

    def read_if_entered(self) -> CollectionDate | None:
        if (self.due_on.value or "").strip() or (self.expected.value or "").strip():
            return self.read()
        return None


class SaleDetailView:
    def __init__(
        self,
        screen: CatalogView,
        sales: Sales,
        purchases: Purchases,
        go_back: Callable[[], None],
        *,
        back_label: str = "Volver a ventas",
    ) -> None:
        self.screen = screen
        self.sales = sales
        self.purchases = purchases
        self.go_back = go_back
        self.back_label = back_label

    def open_sale(self, sale_id: str) -> Callable[[ft.Event], Coroutine[None, None, None]]:
        async def open_detail(_event: ft.Event) -> None:
            self.show(sale_id)

        return open_detail

    def show(self, sale_id: str) -> None:
        sale = self.sales.detail(sale_id)
        balance = sale.balance

        async def back(_event: ft.Event) -> None:
            self.go_back()

        controls: list[ft.Control] = [
            ft.TextButton(self.back_label, on_click=back),
            ft.Text(f"{sale.customer} · {sale.sold_on:%d/%m/%Y} · {mode_name(sale.mode)}"),
            ft.Text(
                f"Precio original {money(sale.original_total_minor)} · Total acordado {money(balance.total_minor)}"
            ),
            ft.Text(f"Cobrado {money(balance.paid_minor)} · Saldo pendiente {money(sale.outstanding_minor)}"),
        ]
        if sale.next_collection is not None:
            controls.append(ft.Text(f"Próximo cobro · {self.target_label(sale.next_collection)}"))
        if sale.cancellation is not None:
            event = sale.cancellation
            controls.append(ft.Text(f"Cancelada el {event.on:%d/%m/%Y} · {event.reason}"))
            if event.refunded_on is not None:
                controls.append(ft.Text(f"Reembolso {money(event.refund_minor)} · {event.refunded_on:%d/%m/%Y}"))
            elif event.refund_due_minor:
                controls.append(ft.Text(f"Reembolso pendiente {money(event.refund_due_minor)}"))
        elif balance.is_settled:
            controls.append(ft.Text("Liquidada"))
        actions = self.sale_actions(sale)
        if actions:
            controls.append(ft.Row(actions, wrap=True))
        controls.extend([*self.history(sale), *self.cost_history(sale)])
        self.screen.show("Detalle de venta", *controls)

    def sale_actions(self, sale: SaleDetail) -> list[ft.Control]:
        async def payment(_event: ft.Event) -> None:
            self.payment_form(sale)

        async def reschedule(_event: ft.Event) -> None:
            self.schedule_form(sale)

        async def adjust(_event: ft.Event) -> None:
            self.adjustment_form(sale)

        async def cancel(_event: ft.Event) -> None:
            self.cancellation_form(sale)

        async def refund(_event: ft.Event) -> None:
            self.refund_form(sale)

        actions: list[ft.Control] = []
        if sale.cancellation is not None:
            if sale.cancellation.refund_due_minor and sale.cancellation.refunded_on is None:
                actions.append(ft.FilledButton("Registrar reembolso", on_click=refund))
            return actions
        actions.extend(
            [
                ft.TextButton("Ajustar total", on_click=adjust),
                ft.TextButton("Cancelar venta", on_click=cancel),
            ]
        )
        if not sale.balance.is_settled:
            actions[:0] = [
                ft.FilledButton("Registrar pago", on_click=payment),
                ft.TextButton("Reprogramar cobro", on_click=reschedule),
            ]
        return actions

    @staticmethod
    def target_label(target: CollectionDate) -> str:
        expected = f" · Esperado {money(target.expected_minor)}" if target.expected_minor is not None else ""
        return f"{target.due_on:%d/%m/%Y}{expected}"

    def history(self, sale: SaleDetail) -> list[ft.Control]:
        rows: list[ft.Control] = [ft.Text("Pagos", weight=ft.FontWeight.BOLD)]
        rows.extend(self.payment_history(sale, payment) for payment in sale.payments)
        if not sale.payments:
            rows.append(ft.Text("Aún no hay pagos."))
        if sale.schedule:
            rows.append(ft.Text("Fechas de cobro", weight=ft.FontWeight.BOLD))
        for entry in sale.schedule:
            state = f"Cerrado el {audit_label(entry.superseded_at)}" if entry.superseded_at else "Vigente"
            rows.append(ft.Text(f"{self.target_label(entry.target)} · {state}"))
        if sale.adjustments:
            rows.append(ft.Text("Ajustes al total", weight=ft.FontWeight.BOLD))
        for adjustment in sale.adjustments:
            previous = f"{money(adjustment.previous_total_minor)} en {mode_name(adjustment.previous_mode).lower()}"
            current = f"{money(adjustment.new_total_minor)} en {mode_name(adjustment.new_mode).lower()}"
            delta = ("+" if adjustment.delta_minor > 0 else "") + money(adjustment.delta_minor)
            rows.append(
                ft.Text(f"{previous} → {current} · {delta}\n{adjustment.reason} · {audit_label(adjustment.created_at)}")
            )
        return rows

    def payment_history(self, sale: SaleDetail, payment: PaymentHistory) -> ft.Control:
        async def correct(_event: ft.Event) -> None:
            self.correction_form(sale, payment)

        def label(entry: PaymentEntry) -> str:
            return f"{money(entry.amount_minor)} · Recibido el {entry.received_on:%d/%m/%Y}"

        title = "Pago inicial" if payment.initial else "Pago"
        rows: list[ft.Control] = [ft.Text(f"{title} · {label(payment.effective)}")]
        if payment.corrections:
            rows.append(ft.Text(f"Captura original · {label(payment.original)}"))
            rows.extend(
                ft.Text(f"Corrección {number} · {label(entry)} · Registrada el {audit_label(entry.created_at)}")
                for number, entry in enumerate(payment.corrections, start=1)
            )
        if sale.cancellation is None:
            rows.append(ft.TextButton("Corregir pago", on_click=correct))
        return ft.Card(ft.Container(ft.Column(rows), padding=12))

    def cost_history(self, sale: SaleDetail) -> list[ft.Control]:
        rows: list[ft.Control] = [ft.Text("Costo de productos", weight=ft.FontWeight.BOLD)]
        for cost in sale.costs:
            current = "Costo pendiente" if cost.unit_cost_minor is None else money(cost.unit_cost_minor)
            detail = f"{cost.product} · {cost.quantity} × {current}"
            if cost.prior_unit_cost_minor is not None:
                detail += f" · Costo histórico {money(cost.prior_unit_cost_minor)} por unidad"
            if cost.revised_at is not None:
                detail += f" · Costo real vinculado el {audit_label(cost.revised_at)}"
            rows.append(ft.Text(detail))
            if cost.unit_cost_minor is None and sale.cancellation is None:
                rows.append(ft.TextButton("Vincular compra registrada", on_click=self.open_cost_link(sale, cost)))
        return rows

    def open_cost_link(self, sale: SaleDetail, cost: SaleCost) -> Callable[[ft.Event], Coroutine[None, None, None]]:
        async def open_form(_event: ft.Event) -> None:
            self.cost_link_form(sale, cost)

        return open_form

    def cost_link_form(self, sale: SaleDetail, cost: SaleCost) -> None:
        key = str(uuid4())
        candidates = self.purchases.cost_candidates(cost.id)
        if not candidates:

            async def back(_event: ft.Event) -> None:
                self.show(sale.id)

            self.screen.show(
                "Vincular compra registrada",
                ft.Text("No hay unidades libres de compras recibidas hasta la fecha de venta."),
                ft.TextButton("Volver al detalle", on_click=back),
            )
            return
        lot_field = ft.Dropdown(
            label="Lote recibido",
            options=[
                ft.DropdownOption(
                    key=lot.lot_id,
                    text=f"{lot.received_on:%d/%m/%Y} · {money(lot.unit_cost_minor)} por unidad · "
                    f"{lot.quantity_to_link} para vincular · {lot.lot_id[:8]}",
                )
                for lot in candidates
            ],
        )

        def save() -> None:
            if not lot_field.value:
                raise ValueError("Selecciona la compra real de estas unidades.")
            self.purchases.link_cost(key, cost.id, lot_field.value)

        self.screen.form(
            "Vincular compra registrada",
            [ft.Text(f"{cost.product} · {cost.quantity} unidades"), lot_field],
            save,
            lambda: self.show(sale.id),
        )

    def cancellation_form(self, sale: SaleDetail) -> None:
        key = str(uuid4())
        today = self.sales.today()
        cancelled = date_field("Fecha de cancelación", today)
        reason = ft.TextField(label="Motivo de cancelación")
        refunded = date_field("Fecha del reembolso", today)
        paid = sale.balance.paid_minor
        confirmation = ft.Checkbox(label=f"Registrar ahora el reembolso de {money(paid)}")
        refunded.visible = False

        async def toggle_refund(_event: ft.Event) -> None:
            refunded.visible = bool(confirmation.value)
            self.screen.page.update()

        confirmation.on_change = toggle_refund
        fields: list[ft.Control] = [
            ft.Text("Se cierran los cobros pendientes y se revierte la salida de inventario."),
            cancelled,
            reason,
        ]
        if paid:
            fields.extend([confirmation, refunded])

        def save() -> None:
            self.sales.cancel_sale(
                key,
                sale.id,
                read_date(cancelled),
                reason.value or "",
                read_date(refunded) if confirmation.value else None,
                expected_refund_minor=paid,
            )

        self.screen.form("Cancelar venta", fields, save, lambda: self.show(sale.id))

    def refund_form(self, sale: SaleDetail) -> None:
        if sale.cancellation is None:
            return
        key = str(uuid4())
        refunded = date_field("Fecha del reembolso", self.sales.today())

        def save() -> None:
            self.sales.refund_sale(key, sale.id, read_date(refunded))

        self.screen.form(
            "Registrar reembolso",
            [ft.Text(f"Importe devuelto {money(sale.cancellation.refund_due_minor)}"), refunded],
            save,
            lambda: self.show(sale.id),
        )

    def payment_form(self, sale: SaleDetail) -> None:
        key = str(uuid4())
        amount = amount_field("Importe recibido (MXN)")
        received = date_field("Fecha en que recibiste el pago", self.sales.today())
        target = NextCollectionFields()
        outstanding = sale.balance.outstanding_minor
        next_collection = ft.Column(
            [ft.Text("Si queda saldo después del pago, indica la nueva fecha de cobro."), *target.controls]
        )

        async def update_amount(_event: ft.Event) -> None:
            try:
                next_collection.visible = parse_amount(amount.value or "") != outstanding
            except ValueError:
                next_collection.visible = True
            self.screen.page.update()

        def save() -> None:
            paid = parse_amount(amount.value or "")
            following = target.read_if_entered() if paid != outstanding else None
            self.sales.add_payment(key, sale.id, paid, read_date(received), following)

        amount.on_change = update_amount
        self.screen.form(
            "Registrar pago",
            [ft.Text(f"Saldo pendiente {money(outstanding)}"), amount, received, next_collection],
            save,
            lambda: self.show(sale.id),
        )

    def correction_form(self, sale: SaleDetail, payment: PaymentHistory) -> None:
        key = str(uuid4())
        amount = amount_field("Importe recibido (MXN)", payment.effective.amount_minor)
        received = date_field("Fecha en que recibiste el pago", payment.effective.received_on)
        target = NextCollectionFields()

        def save() -> None:
            self.sales.correct_payment(
                key,
                sale.id,
                payment.id,
                parse_amount(amount.value or ""),
                read_date(received),
                target.read_if_entered(),
            )

        self.screen.form(
            "Corregir pago",
            [amount, received, *self.reopening_controls(sale, target)],
            save,
            lambda: self.show(sale.id),
        )

    def schedule_form(self, sale: SaleDetail) -> None:
        key = str(uuid4())
        target = NextCollectionFields(sale.next_collection)

        def save() -> None:
            self.sales.reschedule(key, sale.id, target.read())

        self.screen.form("Reprogramar cobro", target.controls, save, lambda: self.show(sale.id))

    def adjustment_form(self, sale: SaleDetail) -> None:
        key = str(uuid4())
        total = amount_field("Nuevo total acordado (MXN)", sale.balance.total_minor)
        reason = ft.TextField(label="Motivo del ajuste")
        convert = ft.Checkbox(label="Pasar a abonos por demora", visible=sale.mode == "cash", value=False)
        target = NextCollectionFields()

        def save() -> None:
            self.sales.adjust_total(
                key,
                sale.id,
                parse_amount(total.value or ""),
                reason.value or "",
                convert_to_installments=bool(convert.value),
                target=target.read_if_entered(),
            )

        self.screen.form(
            "Ajustar total",
            [
                ft.Text(f"Cobrado {money(sale.balance.paid_minor)}"),
                total,
                reason,
                convert,
                *self.reopening_controls(sale, target),
            ],
            save,
            lambda: self.show(sale.id),
        )

    @staticmethod
    def reopening_controls(sale: SaleDetail, target: NextCollectionFields) -> list[ft.Control]:
        if not sale.balance.is_settled:
            return []
        return [ft.Text("Si la venta vuelve a tener saldo, indica la nueva fecha de cobro."), *target.controls]

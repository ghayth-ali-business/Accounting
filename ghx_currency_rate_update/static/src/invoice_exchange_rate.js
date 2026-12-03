import {
    AccountCurrencyExchangeRate,
    accountCurrencyExchangeRate,
} from "@account/components/account_pick_currency_rate/account_pick_currency_rate";
import { registry } from "@web/core/registry";

class InvoiceExchangeRate extends AccountCurrencyExchangeRate {
    async onRateInput(event) {
        const rate = parseFloat(event.target.value.replace(",", "."));
        if (!Number.isFinite(rate) || rate <= 0) {
            event.target.value = this.displayRate;
            return;
        }
        await this.props.record.update({
            [this.props.rateField]: this.state.swapped ? 1 / rate : rate,
            ghx_manual_invoice_rate: true,
        });
    }
}

registry.category("view_widgets").add("ghx_invoice_exchange_rate", {
    ...accountCurrencyExchangeRate,
    component: InvoiceExchangeRate,
});

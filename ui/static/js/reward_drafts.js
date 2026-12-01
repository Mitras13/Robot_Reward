const form = document.getElementById('campaign');
const config = {
  coefficient: ['حد نصاب ضریب (تومان بر تماس)', 'وصولی کارتابلی تقسیم بر تعداد تماس‌های پاسخ‌داده‌شده'],
  total: ['حداقل وصولی کل (تومان)', 'جمع مبلغ فاکتورهای معتبر و وصول‌شده طبق نوع ثبت انتخابی'],
  cartable: ['حداقل وصولی کارتابلی (تومان)', 'جمع مبلغ فاکتورهای معتبر کارتابلی وصول‌شده'],
  product: ['حداقل تعداد واحد محصول', 'جمع تعداد واحد محصولاتی که کدشان را وارد کرده‌ای'],
  invoice: ['حداقل تعداد فاکتور', 'تعداد فاکتورهای معتبر و وصول‌شده']
};

function refresh() {
  const fields = form.elements;
  const reportDelivery = fields.send_mode.value !== 'personal';
  const personalDelivery = fields.send_mode.value !== 'report';
  document.getElementById('report-delivery-fields').hidden = !reportDelivery;
  document.getElementById('personal-delivery').hidden = !personalDelivery;
  for (const recipient of form.querySelectorAll('[name=report_recipients]')) recipient.disabled = !reportDelivery;
  for (const format of form.querySelectorAll('[name=report_formats]')) format.disabled = !reportDelivery;
  const customAudience = personalDelivery && fields.audience.value === 'custom';
  document.getElementById('message-people').hidden = !customAudience;
  fields.message_people.required = customAudience;
  const metric = fields.metric.value;
  const [threshold, hint] = config[metric];
  const hamkadeh = fields.company.value === 'HK';
  const product = metric === 'product';
  document.getElementById('threshold').hidden = metric === 'coefficient';
  fields.minimum.disabled = metric === 'coefficient';
  document.getElementById('product-label').textContent = hamkadeh ? 'موضوع بسته (بخشی از نام)' : 'کد محصولات مشمول';
  document.getElementById('product-help').textContent = hamkadeh
    ? 'مثلاً «طرحواره». هر موضوع را در یک خط وارد کن. اگر یک بسته با دو موضوع منطبق باشد، تعداد آن یک‌بار حساب می‌شود.'
    : 'هر کد در یک خط. می‌توانی کد را همراه با تعداد از فاکتور کپی کنی، مثل 9370998(2).';
  fields.codes.dir = hamkadeh ? 'rtl' : 'ltr';
  fields.codes.placeholder = hamkadeh ? 'طرحواره' : '9370001';
  const itemRatesAvailable = metric === 'product' && fields.product_count.value === 'quantity';
  const itemRates = fields.payout.querySelector('[value=item_rates]');
  if (!itemRatesAvailable && itemRates.selected) fields.payout.value = 'fixed';
  itemRates.disabled = !itemRatesAvailable;
  const payout = fields.payout.value;
  const hasRates = payout === 'item_rates';
  const useRows = hasRates && !hamkadeh && fields.rates_entry.value === 'rows';
  const usePaste = hasRates && !useRows;
  document.getElementById('threshold-label').textContent = hasRates
    ? 'حداقل تعداد بستهٔ کامل'
    : product && fields.product_count.value === 'invoices' ? 'حداقل تعداد فاکتور مشمول'
    : product && hamkadeh ? 'حداقل تعداد بسته با موضوع منتخب' : threshold;
  const ranked = payout === 'commission' || payout === 'cash_rank';
  const fixed = payout === 'fixed' || payout === 'per_unit';
  document.getElementById('fixed-reward').hidden = !fixed;
  document.getElementById('rate-label').textContent = payout === 'per_unit'
    ? 'پاداش هر فاکتور مشمول (تومان)' : 'مبلغ پاداش هر مشمول (تومان)';
  fields.rate.disabled = !fixed;
  fields.rate.required = fixed;
  document.getElementById('commission').hidden = !ranked;
  for (const input of form.querySelectorAll('[name=tier_rank]')) input.disabled = !ranked;
  for (const label of form.querySelectorAll('[data-tier-label]')) {
    label.textContent = payout === 'cash_rank' ? 'مبلغ جایزه (تومان)' : 'درصد افزایش نسبت به پایه';
    const input = label.nextElementSibling;
    input.disabled = !ranked;
    input.min = payout === 'cash_rank' ? '1' : '0.01';
    input.step = payout === 'cash_rank' ? '1' : 'any';
  }
  document.getElementById('commission-help').textContent = payout === 'cash_rank'
    ? 'برای هر بازهٔ رتبه مبلغ ثابت تعیین کن. رتبه‌های بعد از آخرین پلکان جایزه ندارند.'
    : hamkadeh ? 'پایهٔ همکده ۲۰٪ است. افزایش ۱۰٪، پورسانت را به ۲۲٪ می‌رساند.'
    : 'پایهٔ ۵۰۴۰ ۱۵٪ است. افزایش ۱۰٪، پورسانت را به ۱۶٫۵٪ می‌رساند.';
  document.getElementById('product-count').hidden = metric !== 'product';
  document.getElementById('item-rates').hidden = !hasRates;
  document.getElementById('rate-entry').hidden = hamkadeh;
  document.getElementById('pack-example').hidden = hamkadeh;
  document.getElementById('rate-grid').hidden = !useRows;
  for (const input of document.querySelectorAll('#rate-rows input')) input.disabled = !useRows;
  fields.rates_entry.disabled = !hasRates || hamkadeh;
  document.getElementById('rate-paste').hidden = !usePaste;
  fields.item_rules.required = usePaste;
  document.getElementById('metric-help').textContent =
    hasRates ? 'محاسبه براساس بسته‌های کامل هر محصول در هر فاکتور'
    : product && hamkadeh ? 'جمع تعداد بسته‌هایی که نامشان شامل موضوع انتخابی است' : hint;
  const cartableOnly = metric === 'cartable' || metric === 'coefficient';
  fields.kind.disabled = cartableOnly;
  if (cartableOnly) fields.kind.value = 'cartable';
  fields.product_count.disabled = metric !== 'product';
  fields.item_rules.disabled = !usePaste;
  const showCodes = product && (hamkadeh || !hasRates);
  document.getElementById('products').hidden = !showCodes;
  fields.codes.required = showCodes;
  fields.codes.disabled = !showCodes;
  const example = {name:'کارشناس نمونه', count:'۳', amount:'۲۵۰٬۰۰۰'};
  document.getElementById('message-preview').textContent =
    fields.message.value.replace(/\{(name|count|amount)\}/g, (_, key) => example[key]);
}

form.addEventListener('input', refresh);
form.addEventListener('click', event => {
  const button = event.target.closest('button[type=button]');
  if (!button) return;
  if (button.id === 'add-tier') {
    const tiers = document.getElementById('tier-rows');
    const row = tiers.firstElementChild.cloneNode(true);
    for (const input of row.querySelectorAll('input')) input.value = '';
    tiers.append(row);
    row.querySelector('input').focus();
  }
  if (button.id === 'add-rate') {
    const rates = document.getElementById('rate-rows');
    const row = rates.firstElementChild.cloneNode(true);
    for (const input of row.querySelectorAll('input')) input.value = '';
    rates.append(row);
    row.querySelector('input').focus();
  }
  if (button.hasAttribute('data-remove-rate')) {
    const row = button.closest('.rate-row');
    if (row.parentElement.children.length > 1) row.remove();
    else for (const input of row.querySelectorAll('input')) input.value = '';
  }
  if (button.id === 'add-report-recipient') {
    const recipients = document.getElementById('report-recipient-rows');
    const row = recipients.firstElementChild.cloneNode(true);
    row.querySelector('input').value = '';
    recipients.append(row);
    row.querySelector('input').focus();
  }
  if (button.hasAttribute('data-remove-report-recipient')) {
    const row = button.closest('.report-recipient-row');
    if (row.parentElement.children.length > 1) row.remove();
    else row.querySelector('input').value = '';
  }
  if (button.dataset.token) {
    const message = form.elements.message;
    message.setRangeText('{' + button.dataset.token + '}', message.selectionStart, message.selectionEnd, 'end');
    message.focus();
  }
  refresh();
});
refresh();
const formError = document.querySelector('.form-error');
if (formError) formError.focus();

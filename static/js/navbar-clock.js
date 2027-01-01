(function () {
    function updateClock() {
        let clock = document.querySelector('[data-local-clock]');
        if (!clock) {
            const container = document.querySelector('.navbar .container');
            if (!container) return;
            clock = document.createElement('span');
            clock.dataset.localClock = '';
            clock.className = 'navbar-text small text-nowrap';
            container.insertBefore(clock, container.lastElementChild);
        }
        const locale = document.documentElement.lang || navigator.language || 'en-US';
        const timeZone = window.erpTenantTimeZone || undefined;
        clock.textContent = new Intl.DateTimeFormat(locale, {
            dateStyle: 'medium',
            timeStyle: 'medium',
            timeZone,
        }).format(new Date());
    }
    updateClock();
    window.setInterval(updateClock, 1000);

    const container = document.querySelector('.navbar .container');
    if (container && !container.querySelector('[data-currency-picker]')) {
        const wrapper = document.createElement('span');
        wrapper.className = 'd-flex align-items-center gap-1';
        wrapper.dataset.currencyPicker = '';
        const select = document.createElement('select');
        select.className = 'form-select form-select-sm';
        select.setAttribute('aria-label', 'Target currency');
        ['EUR', 'USD', 'GBP', 'CHF', 'CAD', 'JPY', 'CNY', 'TRY'].forEach(code => {
            const option = document.createElement('option');
            option.value = code;
            option.textContent = code;
            select.appendChild(option);
        });
        select.value = localStorage.getItem('erp-target-currency') || 'EUR';
        const output = document.createElement('small');
        output.className = 'navbar-text text-nowrap';
        wrapper.append(select, output);
        container.insertBefore(wrapper, container.lastElementChild);
        async function refresh() {
            localStorage.setItem('erp-target-currency', select.value);
            try {
                const response = await fetch('/currency-rate/?quote=' + encodeURIComponent(select.value));
                const data = await response.json();
                if (data.timezone && data.timezone !== window.erpTenantTimeZone) {
                    window.erpTenantTimeZone = data.timezone;
                    updateClock();
                }
                output.textContent = data.error ? '—' : `1 ${data.base} = ${data.rate} ${data.quote}`;
                output.title = data.date ? `Reference rate: ${data.date}` : '';
            } catch (_) { output.textContent = '—'; }
        }
        select.addEventListener('change', refresh);
        refresh();
    }
})();

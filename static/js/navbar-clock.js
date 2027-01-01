(function () {
    function updateClock() {
        let clock = document.querySelector('[data-local-clock]');
        if (!clock) {
            const container = document.querySelector('.navbar .container');
            if (!container) return;
            clock = document.createElement('span');
            clock.dataset.localClock = '';
            clock.className = 'navbar-text small text-nowrap';
            container.appendChild(clock);
        }
        const locale = document.documentElement.lang || navigator.language || 'en-US';
        clock.textContent = new Intl.DateTimeFormat(locale, {
            dateStyle: 'medium',
            timeStyle: 'medium',
        }).format(new Date());
    }
    updateClock();
    window.setInterval(updateClock, 1000);
})();

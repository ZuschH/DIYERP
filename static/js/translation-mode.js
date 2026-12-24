document.addEventListener("click", (event) => {
    if (!document.body.classList.contains("translation-mode")) return;
    if (event.target.closest(".status-frame") && !event.target.closest("[data-i18n-source]")) {
        event.stopImmediatePropagation();
    }
}, true);

document.addEventListener("click", (event) => {
    if (!document.body.classList.contains("translation-mode")) return;
    if (event.target.closest(".status-frame") && !event.target.closest("[data-i18n-source]")) {
        event.stopImmediatePropagation();
    }
}, true);

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("table tbody tr").forEach((row) => {
        const status = row.cells[5]?.textContent.trim().toLowerCase();
        if (status === "pending") row.classList.add("translation-status-pending");
    });
    const cards = [...document.querySelectorAll(".status-frame")];
    if (!cards.length) return;
    const heading = document.querySelector('[data-i18n-source="Modules"], [data-i18n-source="Master data"]');
    if (!heading) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-outline-secondary btn-sm float-end";
    button.textContent = "Compact view";
    button.setAttribute("aria-pressed", localStorage.getItem("erp-dashboard-compact") === "1" ? "true" : "false");
    heading.parentElement.insertBefore(button, heading);
    const apply = (compact) => {
        document.body.classList.toggle("dashboard-compact", compact);
        button.setAttribute("aria-pressed", compact ? "true" : "false");
        button.textContent = compact ? "Detailed view" : "Compact view";
    };
    cards.forEach((card) => {
        const title = card.querySelector("h3")?.textContent.trim() || "";
        const details = [...card.querySelectorAll("p")].map((item) => item.textContent.trim()).filter(Boolean);
        card.setAttribute("title", [title, ...details].join(" — "));
    });
    apply(localStorage.getItem("erp-dashboard-compact") === "1");
    button.addEventListener("click", () => {
        const compact = !document.body.classList.contains("dashboard-compact");
        localStorage.setItem("erp-dashboard-compact", compact ? "1" : "0");
        apply(compact);
    });
});

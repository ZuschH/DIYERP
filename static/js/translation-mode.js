const translationSlug = (text) => {
    const canonical = {
        "artikel": "articles",
        "produkt": "product",
        "produkte": "products",
        "stammdaten": "master-data",
        "übersicht": "dashboard",
        "benutzer": "users",
        "speichern": "save",
        "bearbeiten": "edit",
        "löschen": "delete"
    };
    const normalized = text.trim().toLowerCase();
    return (canonical[normalized] || normalized)
        .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 80);
};

document.addEventListener("click", (event) => {
    if (!document.body.classList.contains("translation-mode")) return;
    if (event.target.closest("input[type='file']")) {
        event.preventDefault();
        event.stopImmediatePropagation();
        const modal = document.getElementById("translationContextModal");
        if (modal) {
            const text = event.target.closest("input[type='file']").getAttribute("data-translation-label") || "Choose File";
            const key = "ui.input.choose-file";
            document.getElementById("translationKey").textContent = key;
            document.getElementById("translationTarget").textContent = document.documentElement.lang || "en-us";
            document.getElementById("translationText").textContent = text;
            const link = document.getElementById("translationSuggestLink");
            link.href = link.href.split("?")[0] + "?key=" + encodeURIComponent(key) + "&text=" + encodeURIComponent(text) + "&source=en-us&target=" + encodeURIComponent(document.documentElement.lang || "en-us");
            bootstrap.Modal.getOrCreateInstance(modal).show();
        }
        return;
    }
    const documentAction = event.target.closest("a[href*='/article-documents/'][href*='/edit/'], a[href*='/article-documents/'][href*='/delete/']");
    if (documentAction) {
        event.preventDefault();
        event.stopImmediatePropagation();
        const text = documentAction.textContent.trim();
        const modal = document.getElementById("translationContextModal");
        if (modal) {
            const key = "ui.a." + translationSlug(text);
            document.getElementById("translationKey").textContent = key;
            document.getElementById("translationTarget").textContent = document.documentElement.lang || "en-us";
            document.getElementById("translationText").textContent = text;
            const link = document.getElementById("translationSuggestLink");
            link.href = link.href.split("?")[0] + "?key=" + encodeURIComponent(key) + "&text=" + encodeURIComponent(text) + "&source=en-us&target=" + encodeURIComponent(document.documentElement.lang || "en-us");
            bootstrap.Modal.getOrCreateInstance(modal).show();
        }
        return;
    }
    if (event.target.closest("[data-no-translate], a[href*='/contacts/'], a[href*='/media/'], tr td a:not(.btn):not([href*='/article-documents/'][href*='/edit/']):not([href*='/article-documents/'][href*='/delete/']), .entity-header, .navbar-brand, .navbar .text-white, input:not([type='submit']), textarea")) {
        event.stopImmediatePropagation();
        return;
    }
    const selectElement = event.target.closest("select");
    if (selectElement && selectElement.dataset.translationHandled !== "1") {
        event.preventDefault();
        event.stopImmediatePropagation();
        return;
    }
    if (selectElement?.dataset.translationHandled === "1") {
        delete selectElement.dataset.translationHandled;
        return;
    }
    if (selectElement?.selectedOptions?.[0]) selectElement.dataset.i18nSource = selectElement.selectedOptions[0].textContent.trim();
    const clickedText = event.target.closest(".alert")?.textContent.toLowerCase() || "";
    if (clickedText.includes("contact(s) missing phone or email") || clickedText.includes("companies issues found")) {
        const notice = document.createElement("div");
        notice.className = "translation-notice";
        notice.textContent = document.documentElement.lang === "de" ? "Sammelmeldungen können nicht als einzelner Text übersetzt werden." : "Summary messages cannot be translated as a single text.";
        document.body.appendChild(notice);
        setTimeout(() => notice.remove(), 2600);
        event.preventDefault();
        event.stopImmediatePropagation();
        return;
    }
    if (event.target.closest(".alert[data-status-summary]")) {
        const notice = document.createElement("div");
        notice.className = "translation-notice";
        notice.textContent = document.documentElement.lang === "de" ? "Sammelmeldungen können nicht als einzelner Text übersetzt werden." : "Summary messages cannot be translated as a single text.";
        document.body.appendChild(notice);
        setTimeout(() => notice.remove(), 2600);
        event.preventDefault();
        event.stopImmediatePropagation();
        return;
    }
    const sourceElement = event.target.closest("h1,h2,h3,h4,h5,h6,p,dt,label,th,button,a,select,option,.alert,.badge");
    if (sourceElement?.dataset.i18nSource && !sourceElement.dataset.i18nKey) {
        const slug = translationSlug(sourceElement.dataset.i18nSource);
        sourceElement.dataset.i18nKey = `ui.${sourceElement.tagName.toLowerCase()}.${slug}`;
    }
    const source = event.target.closest("[data-i18n-source]");
    if ((event.target.closest(".status-frame") || event.target.closest(".alert")) && !sourceElement && !source?.dataset.i18nSource) {
        const notice = document.createElement("div");
        notice.className = "translation-notice";
        notice.textContent = document.documentElement.lang === "de" ? "Sammelmeldungen können nicht als einzelner Text übersetzt werden." : "Summary messages cannot be translated as a single text.";
        document.body.appendChild(notice);
        setTimeout(() => notice.remove(), 2600);
        event.preventDefault();
        event.stopImmediatePropagation();
    }
}, true);

document.addEventListener("DOMContentLoaded", () => {
    // Breadcrumb labels are rendered after locale translation. Keep their
    // technical source text explicit so keys never inherit German labels.
    document.querySelectorAll(".erp-breadcrumb .breadcrumb-item").forEach((item) => {
        const text = item.textContent.trim();
        if (text === "Artikel" || text === "Articles") item.dataset.i18nSource = "Articles";
    });
    document.querySelectorAll("h1,h2,h3,h4,h5,h6").forEach((heading) => {
        if (!heading.dataset.i18nSource && heading.textContent.trim() === "Artikel") heading.dataset.i18nSource = "Articles";
    });
    document.querySelectorAll("select").forEach((select) => {
        select.addEventListener("mousedown", (event) => {
            if (!document.body.classList.contains("translation-mode")) return;
            if (select.matches("[data-no-translate]")) return;
            event.preventDefault();
            let menu = select.nextElementSibling;
            if (!menu?.classList.contains("translation-option-menu")) {
                menu = document.createElement("div");
                menu.className = "translation-option-menu dropdown-menu show";
                menu.style.position = "absolute";
                menu.style.zIndex = "4000";
                select.parentElement.style.position = "relative";
                select.parentElement.appendChild(menu);
            }
            menu.innerHTML = "";
            [...select.options].forEach((option) => {
                const item = document.createElement("button");
                item.type = "button";
                item.className = "dropdown-item";
                item.textContent = option.textContent;
                item.addEventListener("click", () => {
                    select.value = option.value;
                    menu.classList.remove("show");
                    select.dataset.customTranslationSelection = "1";
                    select.dispatchEvent(new Event("change", { bubbles: true }));
                });
                menu.appendChild(item);
            });
            menu.classList.add("show");
            menu.style.display = "block";
        });
        select.addEventListener("change", () => {
            if (!document.body.classList.contains("translation-mode")) return;
            if (select.dataset.customTranslationSelection !== "1") return;
            delete select.dataset.customTranslationSelection;
            const text = select.selectedOptions[0]?.textContent.trim() || "";
            select.dataset.i18nSource = text;
            select.dataset.translationHandled = "1";
            setTimeout(() => delete select.dataset.translationHandled, 250);
            const modal = document.getElementById("translationContextModal");
            if (!modal || !text) return;
            const key = "ui.option." + translationSlug(text);
            document.getElementById("translationKey").textContent = key;
            document.getElementById("translationTarget").textContent = document.documentElement.lang || "en-us";
            document.getElementById("translationText").textContent = text;
            const suggestionBase = document.getElementById("translationSuggestLink").href.split("?")[0];
            document.getElementById("translationSuggestLink").href = suggestionBase + "?key=" + encodeURIComponent(key) + "&text=" + encodeURIComponent(text) + "&source=en-us&target=" + encodeURIComponent(document.documentElement.lang || "en-us");
            bootstrap.Modal.getOrCreateInstance(modal).show();
        });
    });
    const translationModal = document.getElementById("translationContextModal");
    if (translationModal) translationModal.addEventListener("shown.bs.modal", () => {
        const text = document.getElementById("translationText")?.textContent.toLowerCase() || "";
        const edit = document.getElementById("translationSuggestLink");
        if (!edit) return;
        edit.classList.remove("disabled");
        edit.removeAttribute("aria-disabled");
        edit.title = "";
        edit.textContent = document.documentElement.lang === "de" ? "Vorschlag bearbeiten" : "Edit suggestion";
        if (text.includes("contact(s) missing phone or email") || text.includes("companies issues found")) {
            edit.classList.add("disabled");
            edit.setAttribute("aria-disabled", "true");
            edit.removeAttribute("href");
            edit.title = "Summary messages cannot be translated as a single text.";
            edit.textContent = document.documentElement.lang === "de" ? "Sammelmeldung nicht übersetzbar" : "Summary cannot be translated";
        }
    });
    document.querySelectorAll(".alert[data-i18n-source]").forEach((alert) => {
        if (alert.querySelector("strong")) alert.dataset.statusSummary = "true";
    });
    const uiLanguage = document.documentElement.lang;
    const uiText = uiLanguage === "de" ? { search: "Suchen", noResults: "Keine Ergebnisse gefunden.", compact: "Kompaktansicht", detailed: "Detailansicht", move: "Kachel verschieben" } : { search: "Search", noResults: "No results found.", compact: "Compact view", detailed: "Detailed view", move: "Move tile" };
    const nav = document.querySelector("nav.navbar .container > .d-flex");
    if (nav && !document.getElementById("global-search-input")) {
        const wrapper = document.createElement("div");
        wrapper.className = "global-search position-relative";
        wrapper.innerHTML = `<input id="global-search-input" class="form-control form-control-sm" type="search" placeholder="${uiText.search}" aria-label="${uiText.search}"> <div id="global-search-results" class="global-search-results dropdown-menu"></div>`;
        nav.appendChild(wrapper);
        const input = wrapper.querySelector("input");
        input.autocomplete = "off";
        input.name = "framework-search";
        const results = wrapper.querySelector(".global-search-results");
        let timer;
        input.addEventListener("input", () => {
            clearTimeout(timer);
            const query = input.value.trim();
            if (query.length < 2) { results.innerHTML = ""; results.classList.remove("show"); return; }
            timer = setTimeout(async () => {
                const lang = document.documentElement.lang;
                const endpoint = lang && lang !== "en-us" ? `/${lang}/search/` : "/search/";
                let response = await fetch(`${endpoint}?q=${encodeURIComponent(query)}`, { credentials: "same-origin", headers: { "Accept": "application/json" } });
                if ((!response.ok || !response.headers.get("content-type")?.includes("application/json")) && endpoint !== "/search/") response = await fetch(`/search/?q=${encodeURIComponent(query)}`, { credentials: "same-origin", headers: { "Accept": "application/json" } });
                if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) throw new Error(`Search request failed: ${response.status}`);
                const data = await response.json();
                results.innerHTML = "";
                if (!data.results.length) {
                    const empty = document.createElement("span"); empty.className = "dropdown-item-text text-muted"; empty.textContent = uiText.noResults; results.appendChild(empty);
                } else data.results.forEach((item) => {
                    const link = document.createElement("a"); link.className = "dropdown-item"; link.href = item.url;
                    const title = document.createElement("strong"); title.textContent = item.title; link.appendChild(title);
                    if (item.module) { const module = document.createElement("small"); module.className = "d-block text-info search-result-module"; module.textContent = item.module; link.appendChild(module); }
                    if (item.subtitle) { const subtitle = document.createElement("small"); subtitle.className = "d-block text-muted"; subtitle.textContent = item.subtitle; link.appendChild(subtitle); }
                    results.appendChild(link);
                });
                results.classList.add("show");
            }, 250);
        });
        input.addEventListener("search", () => { if (!input.value) results.classList.remove("show"); });
        document.addEventListener("click", (event) => { if (!wrapper.contains(event.target)) results.classList.remove("show"); });
        document.addEventListener("keydown", (event) => {
            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); input.focus(); input.select(); }
            if (event.key === "Escape") { results.classList.remove("show"); input.blur(); }
        });
    }
    document.querySelectorAll("table tbody tr").forEach((row) => {
        const status = row.cells[5]?.textContent.trim().toLowerCase();
        if (status === "pending") row.classList.add("translation-status-pending");
    });
    const cards = [...document.querySelectorAll(".status-frame")];
    if (!document.querySelector('[data-i18n-source="Modules"], [data-i18n-source="Master data"], h1 + p.lead')) return;
    if (!cards.length) return;
    const pageKey = document.querySelector('[data-i18n-source="Master data"]') ? "master-data" : "dashboard";
    const cardEntries = cards.map((card, index) => {
        const wrapper = card.closest('[class*="col-"]') || card.parentElement;
        const title = card.querySelector("h3,h2")?.textContent.trim() || `card-${index}`;
        wrapper.dataset.dashboardCard = title;
        const handle = document.createElement("button");
        handle.type = "button";
        handle.className = "dashboard-card-handle";
        handle.draggable = true;
        handle.title = uiText.move;
        handle.setAttribute("aria-label", uiText.move);
        handle.textContent = "⋮⋮";
        card.appendChild(handle);
        return { card, wrapper, title, handle };
    });
    const savedOrder = JSON.parse(localStorage.getItem(`erp-${pageKey}-order`) || "[]");
    if (savedOrder.length) {
        const parent = cardEntries[0].wrapper.parentElement;
        [...savedOrder].reverse().forEach((title) => { const entry = cardEntries.find((item) => item.title === title); if (entry) parent.prepend(entry.wrapper); });
    }
    let dragged;
    cardEntries.forEach(({ wrapper, handle }) => {
        handle.addEventListener("dragstart", (event) => { dragged = wrapper; event.dataTransfer.effectAllowed = "move"; wrapper.classList.add("dashboard-card-dragging"); });
        handle.addEventListener("dragend", () => { wrapper.classList.remove("dashboard-card-dragging"); dragged = null; });
        wrapper.addEventListener("dragover", (event) => { event.preventDefault(); if (dragged !== wrapper) wrapper.classList.add("dashboard-card-drop-target"); });
        wrapper.addEventListener("dragleave", () => wrapper.classList.remove("dashboard-card-drop-target"));
        wrapper.addEventListener("drop", (event) => { event.preventDefault(); wrapper.classList.remove("dashboard-card-drop-target"); if (!dragged || dragged === wrapper) return; wrapper.parentElement.insertBefore(dragged, wrapper); localStorage.setItem(`erp-${pageKey}-order`, JSON.stringify([...wrapper.parentElement.querySelectorAll("[data-dashboard-card]")].map((item) => item.dataset.dashboardCard))); });
    });
    const heading = document.querySelector('[data-i18n-source="Modules"], [data-i18n-source="Master data"]');
    if (!heading) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-outline-secondary btn-sm float-end";
        button.textContent = uiText.compact;
    button.setAttribute("aria-pressed", localStorage.getItem("erp-dashboard-compact") === "1" ? "true" : "false");
    heading.parentElement.insertBefore(button, heading);
    const apply = (compact) => {
        document.body.classList.toggle("dashboard-compact", compact);
        button.setAttribute("aria-pressed", compact ? "true" : "false");
        button.textContent = compact ? uiText.detailed : uiText.compact;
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

document.addEventListener("DOMContentLoaded", () => {
    const selects = [...document.querySelectorAll("select")];
    if (!selects.length) return;
    const openOptionTranslation = (text) => {
        const modal = document.getElementById("translationContextModal");
        if (!modal || !text) return;
        const key = "ui.option." + text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        document.getElementById("translationKey").textContent = key;
        document.getElementById("translationTarget").textContent = document.documentElement.lang || "en-us";
        document.getElementById("translationText").textContent = text;
        const suggestionBase = document.getElementById("translationSuggestLink").href.split("?")[0];
        document.getElementById("translationSuggestLink").href = suggestionBase + "?key=" + encodeURIComponent(key) + "&text=" + encodeURIComponent(text) + "&source=en-us&target=" + encodeURIComponent(document.documentElement.lang || "en-us");
        bootstrap.Modal.getOrCreateInstance(modal).show();
    };
    const wrappers = selects.map((select) => {
        const wrapper = document.createElement("div");
        wrapper.className = "translation-select-wrapper position-relative";
        select.parentNode.insertBefore(wrapper, select);
        wrapper.appendChild(select);
        const button = document.createElement("button");
        button.type = "button";
        button.className = "form-select text-start translation-select-button";
        const menu = document.createElement("div");
        menu.className = "dropdown-menu translation-select-menu w-100";
        const render = () => {
            button.textContent = select.selectedOptions[0]?.textContent || "";
            menu.innerHTML = "";
            [...select.options].forEach((option) => {
                const item = document.createElement("button"); item.type = "button"; item.className = "dropdown-item"; item.textContent = option.textContent;
                item.addEventListener("click", (event) => { event.stopPropagation(); select.value = option.value; button.textContent = option.textContent; menu.classList.remove("show"); openOptionTranslation(option.textContent.trim()); });
                menu.appendChild(item);
            });
        };
        button.addEventListener("click", (event) => { event.stopPropagation(); render(); menu.classList.toggle("show"); });
        wrapper.append(button, menu);
        return { select, wrapper, button, menu };
    });
    const sync = () => { const active = document.body.classList.contains("translation-mode"); wrappers.forEach(({select,wrapper,button}) => { select.style.display = active ? "none" : ""; button.style.display = active ? "block" : "none"; if (active) button.textContent = select.selectedOptions[0]?.textContent || ""; }); };
    new MutationObserver(sync).observe(document.body, { attributes: true, attributeFilter: ["class"] });
    sync();
});

// Company detail: mirror Contacts' live filtering and sorting controls.
document.addEventListener("DOMContentLoaded", () => {
    if (!location.pathname.match(/^\/companies\/\d+\/$/)) return;
    const forms = [...document.querySelectorAll("form.row")];
    const tables = [...document.querySelectorAll("table")];
    const enhance = (form, table, options) => {
        if (!form || !table) return;
        const input = form.querySelector("input[type=text]"), old = form.querySelector("select"), apply = form.querySelector("button"), reset = form.querySelector("a");
        if (!input || !old) return;
        const sort = document.createElement("select"); sort.className = "form-select"; sort.innerHTML = options; old.replaceWith(sort);
        const direction = document.createElement("select"); direction.className = "form-select"; direction.innerHTML = '<option value="asc">Ascending</option><option value="desc">Descending</option>'; sort.parentElement.appendChild(direction);
        const run = () => { const q = input.value.toLowerCase(), rows = [...table.querySelectorAll("tbody tr")]; rows.forEach(row => row.hidden = !!q && !row.textContent.toLowerCase().includes(q)); const key = row => { const cells = [...row.cells].map(cell => cell.textContent.trim().toLowerCase()); if (sort.value === "relation") return cells[1] || ""; if (sort.value === "locality") return cells[2] || ""; if (sort.value === "scope") return cells[2] || ""; if (sort.value === "last_first") return cells[0]?.split(/\s+/).reverse().join(" ") || ""; return cells[0] || ""; }; rows.sort((a,b) => key(a).localeCompare(key(b)) * (direction.value === "desc" ? -1 : 1)).forEach(row => table.querySelector("tbody").appendChild(row)); input.focus(); };
        let timer; input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 300); }); apply?.addEventListener("click", e => { e.preventDefault(); run(); }); sort.addEventListener("change", run); direction.addEventListener("change", run); reset?.addEventListener("click", () => setTimeout(() => input.focus(), 0));
    };
    enhance(forms[0], tables[tables.length - 1], '<option value="name">Location</option><option value="relation">Relation type</option><option value="locality">Locality</option>');
    enhance(forms[1], tables[0], '<option value="first_last">First Last</option><option value="last_first">Last, First</option><option value="scope">Assignment</option>');
});

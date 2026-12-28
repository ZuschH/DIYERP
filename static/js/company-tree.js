document.addEventListener("DOMContentLoaded", () => {
  const rows = [...document.querySelectorAll("[data-tree-key]")];
  const toggles = [...document.querySelectorAll(".tree-toggle")];
  const stateKey = "erp-company-tree-state";
  const descendants = (row) => rows.filter((child) => {
    let parent = child.dataset.treeParent;
    while (parent) {
      if (parent === row.dataset.treeKey) return true;
      const ancestor = rows.find((item) => item.dataset.treeKey === parent);
      parent = ancestor ? ancestor.dataset.treeParent : "";
    }
    return false;
  });
  toggles.forEach((button) => button.addEventListener("click", () => {
    const row = button.closest("tr");
    const collapsed = button.getAttribute("aria-expanded") === "true";
    button.setAttribute("aria-expanded", String(!collapsed));
    button.textContent = collapsed ? "▸" : "▾";
    descendants(row).forEach((child) => { child.hidden = collapsed; });
    localStorage.setItem(stateKey, "custom");
  }));
  const form = document.querySelector("main form.mb-3");
  const input = form?.querySelector("input[name=q]");
  const searchButton = form?.querySelector("button");
  const reset = form?.querySelector("a");
  if (form && input) {
    const sort = document.createElement("select");
    sort.className = "form-select";
    sort.innerHTML = '<option value="name">Organization</option><option value="locality">Locality</option><option value="status">Status</option>';
    const direction = document.createElement("select");
    direction.className = "form-select";
    direction.innerHTML = '<option value="asc">Ascending</option><option value="desc">Descending</option>';
    form.querySelector(".input-group")?.append(sort, direction);
    const run = () => {
      const query = input.value.toLowerCase();
      rows.forEach((row) => { row.hidden = !!query && !row.textContent.toLowerCase().includes(query); });
      const key = (row) => row.cells[sort.value === "locality" ? 2 : 0]?.textContent.trim().toLowerCase() || "";
      const body = rows[0]?.parentElement;
      [...rows].sort((a,b) => key(a).localeCompare(key(b)) * (direction.value === "desc" ? -1 : 1)).forEach((row) => body?.appendChild(row));
      input.focus();
    };
    let timer;
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 300); });
    searchButton?.addEventListener("click", (event) => { event.preventDefault(); run(); });
    sort.addEventListener("change", run); direction.addEventListener("change", run);
    reset?.addEventListener("click", () => setTimeout(() => input.focus(), 0));
  }
});

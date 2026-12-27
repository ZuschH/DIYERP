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
});

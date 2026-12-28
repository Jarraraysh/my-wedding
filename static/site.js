for (const button of document.querySelectorAll("[data-copy]")) {
  button.addEventListener("click", async () => {
    const source = document.getElementById(button.dataset.copy);
    const label = button.textContent;
    try {
      await navigator.clipboard.writeText(source.textContent.replace(/\s/g, ""));
      button.textContent = "Copiato";
      setTimeout(() => { button.textContent = label; }, 2000);
    } catch {
      getSelection().selectAllChildren(source); // senza permesso: testo già selezionato da copiare a mano
    }
  });
}

const menu = document.querySelector(".bar details");
document.addEventListener("click", (event) => {
  if (menu.open && (event.target.closest(".bar nav a") || !menu.contains(event.target))) menu.open = false;
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu.open) {
    menu.open = false;
    menu.querySelector("summary").focus();
  }
});

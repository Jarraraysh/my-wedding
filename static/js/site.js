"use strict";

// Pulsante "Copia IBAN".
function setUpCopyButtons() {
  for (const button of document.querySelectorAll("[data-copy]")) {
    const label = button.textContent;
    button.addEventListener("click", async () => {
      const source = document.getElementById(button.dataset.copy);
      try {
        await navigator.clipboard.writeText(source.textContent.replace(/\s/g, ""));
        button.textContent = "Copiato";
        setTimeout(() => { button.textContent = label; }, 2000);
      } catch {
        getSelection().selectAllChildren(source); // senza permesso: testo già selezionato da copiare a mano
      }
    });
  }
}

// Il menu del telefono si chiude scegliendo una voce, toccando fuori o con Esc.
function setUpMenu() {
  const menu = document.querySelector(".bar details");
  document.addEventListener("click", (event) => {
    const chosen = event.target.closest(".bar nav a");
    if (menu.open && (chosen || !menu.contains(event.target))) menu.open = false;
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
}

setUpCopyButtons();
setUpMenu();

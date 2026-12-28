for (const form of document.querySelectorAll("form[data-confirm]")) {
  form.addEventListener("submit", (event) => {
    if (!confirm(form.dataset.confirm)) event.preventDefault();
  });
}

for (const button of document.querySelectorAll("[data-link]")) {
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(button.dataset.link);
      button.textContent = "Copiato";
      setTimeout(() => { button.textContent = "Copia link"; }, 2000);
    } catch {
      prompt("Copia il link:", button.dataset.link);
    }
  });
}

// Ridisegnare la foto la alleggerisce ed elimina i metadati, posizione GPS compresa.
async function shrink(file) {
  const image = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scale = Math.min(1, 2000 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
}

for (const input of document.querySelectorAll("[data-slot]")) {
  input.addEventListener("change", async () => {
    const status = input.parentElement.querySelector("[role=status]");
    const file = input.files[0];
    if (!file) return;
    status.textContent = "Caricamento…";
    let photo;
    try {
      photo = await shrink(file);
    } catch {
      status.textContent = "Il browser non riesce a leggere questa foto. Prova con un JPG.";
      return;
    }
    try {
      const response = await fetch(`/admin/foto/${input.dataset.slot}`, { method: "POST", body: photo });
      if (!response.ok) throw new Error(response.status);
      const image = new Image();
      image.src = `/foto/${input.dataset.slot}?v=${Date.now()}`;
      image.alt = "";
      input.parentElement.querySelector(".thumb").replaceChildren(image);
      status.textContent = "Foto salvata";
    } catch {
      status.textContent = "Caricamento non riuscito. Riprova.";
    }
  });
}

// Modulo "Nuovo invito": il tipo scelto decide quante persone compilare.
const form = document.getElementById("nuovo");
const people = form.querySelector(".people");
const more = form.querySelector("[data-more]");
const plus = form.querySelector(".check");
const template = people.firstElementChild.cloneNode(true);

function arrange() {
  const kind = form.elements.tipo.value;
  const rows = people.children;
  const wanted = { singola: 1, coppia: 2 }[kind];
  while (wanted && rows.length > wanted) people.lastElementChild.remove();
  while (rows.length < (wanted || 2)) people.append(template.cloneNode(true));
  [...rows].forEach((row, i) => {
    for (const field of ["nome", "cognome"]) {
      const input = row.querySelector(`[name^="${field}_"]`);
      input.name = `${field}_${i}`;
      input.id = `${field}-nuovo-${i}`;
      input.previousElementSibling.htmlFor = input.id;
    }
    const child = row.querySelector(".kid");
    child.querySelector("input").name = `bambino_${i}`;
    child.hidden = kind !== "famiglia";
    if (child.hidden) child.querySelector("input").checked = false;
    row.querySelector("[data-remove]").hidden = Boolean(wanted) || rows.length <= 2;
  });
  more.hidden = Boolean(wanted) || rows.length >= 20;
  plus.hidden = kind !== "singola";
  if (plus.hidden) plus.querySelector("input").checked = false;
}

form.addEventListener("change", (event) => {
  if (event.target.name !== "tipo") return;
  if (event.target.value === "famiglia") {
    while (people.children.length < 3) people.append(template.cloneNode(true));
  }
  arrange();
});
more.addEventListener("click", () => {
  people.append(template.cloneNode(true));
  arrange();
  people.lastElementChild.querySelector("input").focus();
});
people.addEventListener("click", (event) => {
  if (!event.target.matches("[data-remove]")) return;
  event.target.closest(".person").remove();
  arrange();
});
arrange();

"use strict";

const MAX_PHOTO_SIDE = 2000; // pixel
const PHOTO_QUALITY = 0.85;

// Chiede conferma prima delle azioni che non si possono annullare.
function setUpConfirmations() {
  for (const form of document.querySelectorAll("form[data-confirm]")) {
    form.addEventListener("submit", (event) => {
      if (!confirm(form.dataset.confirm)) event.preventDefault();
    });
  }
}

function setUpLinkButtons() {
  for (const button of document.querySelectorAll("[data-link]")) {
    const label = button.textContent;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.link);
        button.textContent = "Copiato";
        setTimeout(() => { button.textContent = label; }, 2000);
      } catch {
        prompt("Copia il link:", button.dataset.link);
      }
    });
  }
}

// --- foto ---

// Ridisegnare la foto la alleggerisce ed elimina i metadati, posizione GPS compresa.
async function shrink(file) {
  const image = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scale = Math.min(1, MAX_PHOTO_SIDE / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", PHOTO_QUALITY));
}

async function uploadPhoto(input) {
  const [file] = input.files;
  if (!file) return;
  const { slot } = input.dataset;
  const box = input.parentElement;
  const status = box.querySelector("[role=status]");
  status.textContent = "Caricamento…";

  let photo;
  try {
    photo = await shrink(file);
  } catch {
    status.textContent = "Il browser non riesce a leggere questa foto. Prova con un JPG.";
    return;
  }

  try {
    const response = await fetch(`/admin/foto/${slot}`, { method: "POST", body: photo });
    if (!response.ok) throw new Error(`Risposta ${response.status}`);
    const image = new Image();
    image.src = `/foto/${slot}?v=${Date.now()}`;
    image.alt = "";
    box.querySelector(".thumb").replaceChildren(image);
    status.textContent = "Foto salvata";
  } catch {
    status.textContent = "Caricamento non riuscito. Riprova.";
  }
}

function setUpPhotos() {
  for (const input of document.querySelectorAll("[data-slot]")) {
    input.addEventListener("change", () => uploadPhoto(input));
  }
}

// --- modulo "Nuovo invito" ---

// Il tipo scelto decide quante persone compilare: una, due, oppure da due in su per la famiglia.
function setUpNewHousehold() {
  const FIXED_ROWS = { singola: 1, coppia: 2 };
  const MIN_FAMILY_ROWS = 2;
  const STARTING_FAMILY_ROWS = 3;

  const form = document.getElementById("nuovo");
  const people = form.querySelector(".people");
  const more = form.querySelector("[data-more]");
  const plusOne = form.querySelector(".check");
  const maxRows = Number(people.dataset.max);
  const emptyRow = people.firstElementChild.cloneNode(true);

  const addRow = () => people.append(emptyRow.cloneNode(true));

  // Una casella nascosta non deve restare spuntata, altrimenti verrebbe inviata.
  function toggleCheckbox(label, visible) {
    label.hidden = !visible;
    if (!visible) label.querySelector("input").checked = false;
  }

  // Le righe vanno numerate da zero senza salti: il server le legge così.
  function numberRow(row, index) {
    for (const field of ["nome", "cognome"]) {
      const input = row.querySelector(`[name^="${field}_"]`);
      input.name = `${field}_${index}`;
      input.id = `${field}-nuovo-${index}`;
      input.previousElementSibling.htmlFor = input.id;
    }
    row.querySelector(".kid input").name = `bambino_${index}`;
  }

  function arrange() {
    const kind = form.elements.tipo.value;
    const family = kind === "famiglia";
    const rows = people.children;
    const fixed = FIXED_ROWS[kind];
    while (fixed && rows.length > fixed) people.lastElementChild.remove();
    while (rows.length < (fixed ?? MIN_FAMILY_ROWS)) addRow();

    [...rows].forEach((row, index) => {
      numberRow(row, index);
      toggleCheckbox(row.querySelector(".kid"), family);
      row.querySelector("[data-remove]").hidden = !family || rows.length <= MIN_FAMILY_ROWS;
    });
    more.hidden = !family || rows.length >= maxRows;
    toggleCheckbox(plusOne, kind === "singola");
  }

  form.addEventListener("change", (event) => {
    if (event.target.name !== "tipo") return;
    if (event.target.value === "famiglia") {
      while (people.children.length < STARTING_FAMILY_ROWS) addRow();
    }
    arrange();
  });
  more.addEventListener("click", () => {
    addRow();
    arrange();
    people.lastElementChild.querySelector("input").focus();
  });
  people.addEventListener("click", (event) => {
    if (!event.target.matches("[data-remove]")) return;
    event.target.closest(".person").remove();
    arrange();
  });
  arrange();
}

setUpConfirmations();
setUpLinkButtons();
setUpPhotos();
setUpNewHousehold();

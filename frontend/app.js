const manufacturerNames = {
  A: "American Home",
  G: "General Mills",
  K: "Kellogg's",
  N: "Nabisco",
  P: "Post",
  Q: "Quaker Oats",
  R: "Ralston Purina",
};
const integerFields = new Set([
  "calories",
  "protein",
  "fat",
  "sodium",
  "sugars",
  "potass",
  "vitamins",
  "shelf",
]);
const nullableFields = new Set(["fiber", "carbo", "sugars", "potass"]);
const numericFilterFields = new Set([
  ...integerFields,
  "fiber",
  "carbo",
  "weight",
  "cups",
  "rating",
]);
const filterFieldLabels = {
  name: "Name",
  mfr: "Manufacturer",
  type: "Type",
  calories: "Calories",
  protein: "Protein",
  fat: "Fat",
  sodium: "Sodium",
  fiber: "Fiber",
  carbo: "Carbohydrates",
  sugars: "Sugars",
  potass: "Potassium",
  vitamins: "Vitamins",
  shelf: "Shelf",
  weight: "Weight",
  cups: "Cups",
  rating: "Rating",
};
const filterOperators = [
  ["eq", "Equal to"],
  ["ne", "Not equal to"],
  ["gt", "Greater than"],
  ["gte", "Greater than or equal"],
  ["lt", "Less than"],
  ["lte", "Less than or equal"],
  ["contains", "Contains"]
];

const connectionStatus = document.querySelector("#connection-status");
const statusLabel = document.querySelector("#status-label");
const filterForm = document.querySelector("#filter-form");
const cerealIdSearch = document.querySelector("#cereal-id-search");
const nameSearchInput = document.querySelector("#name-search");
const filterConditions = document.querySelector("#filter-conditions");
const cerealRows = document.querySelector("#cereal-rows");
const recordCount = document.querySelector("#record-count");
const notice = document.querySelector("#notice");
const dialog = document.querySelector("#cereal-dialog");
const cerealForm = document.querySelector("#cereal-form");
const dialogTitle = document.querySelector("#dialog-title");
const saveButton = document.querySelector("#save-cereal");
let cereals = [];
let loading = false;

const fieldNames = [
  "name",
  "mfr",
  "cereal_type",
  "calories",
  "protein",
  "fat",
  "sodium",
  "fiber",
  "carbo",
  "sugars",
  "potass",
  "vitamins",
  "shelf",
  "weight",
  "cups",
  "rating",
];

function baseUrl() {
  return window.location.origin;
}

function setConnectionStatus(connected) {
  connectionStatus.classList.toggle("is-connected", connected);
  statusLabel.textContent = connected ? "Connected" : "Not connected";
}

function showNotice(message, isError = false) {
  notice.textContent = message;
  notice.hidden = false;
  notice.classList.toggle("is-error", isError);
}

function clearNotice() {
  notice.hidden = true;
  notice.textContent = "";
  notice.classList.remove("is-error");
}

function addOption(select, value, label) {
  const option = document.createElement("option");
  option.value = value;
  option.textContent = label;
  select.append(option);
}

function createFilterValue(field) {
  let control;
  if (field === "mfr" || field === "type") {
    control = document.createElement("select");
    addOption(control, "", field === "mfr" ? "Choose manufacturer" : "Choose type");
    if (field === "mfr") {
      for (const [code, label] of Object.entries(manufacturerNames)) {
        addOption(control, code, `${label} (${code})`);
      }
    } else {
      addOption(control, "C", "Cold");
      addOption(control, "H", "Hot");
    }
  } else {
    control = document.createElement("input");
    control.type = numericFilterFields.has(field) ? "number" : "text";
    if (integerFields.has(field)) control.step = "1";
    if (numericFilterFields.has(field) && !integerFields.has(field)) control.step = "any";
    control.placeholder = field === "name" ? "Enter a cereal name" : "Enter a value";
  }
  control.className = "filter-value";
  control.setAttribute("aria-label", `Value for ${filterFieldLabels[field]}`);
  return control;
}

function updateFilterValue(row) {
  const field = row.querySelector(".filter-field-select").value;
  row.querySelector(".filter-value").replaceWith(createFilterValue(field));
}

function updateFilterOperators(row) {
  const field = row.querySelector(".filter-field-select").value;
  const operatorSelect = row.querySelector(".filter-operator-select");
  operatorSelect.replaceChildren();
  const availableOperators = numericFilterFields.has(field)
    ? filterOperators.filter(([op]) => op !== "contains")
    : field === "name"
      ? filterOperators.filter(([op]) => ["eq", "ne", "contains"].includes(op))
      : filterOperators.slice(0, 2);
  for (const [value, label] of availableOperators) {
    addOption(operatorSelect, value, label);
  }
}

function addFilterRow() {
  const row = document.createElement("div");
  row.className = "filter-row";

  const fieldSelect = document.createElement("select");
  fieldSelect.className = "filter-field-select";
  fieldSelect.setAttribute("aria-label", "Filter field");
  for (const [value, label] of Object.entries(filterFieldLabels)) {
    addOption(fieldSelect, value, label);
  }

  const operatorSelect = document.createElement("select");
  operatorSelect.className = "filter-operator-select";
  operatorSelect.setAttribute("aria-label", "Filter operator");

  const removeButton = document.createElement("button");
  removeButton.type = "button";
  removeButton.className = "remove-filter";
  removeButton.textContent = "×";
  removeButton.setAttribute("aria-label", "Remove filter");
  removeButton.addEventListener("click", () => {
    row.remove();
    if (filterConditions.children.length === 0) addFilterRow();
  });

  fieldSelect.addEventListener("change", () => {
    updateFilterOperators(row);
    updateFilterValue(row);
  });

  row.append(fieldSelect, operatorSelect, createFilterValue(fieldSelect.value), removeButton);
  filterConditions.append(row);
  updateFilterOperators(row);
}

function buildListParams() {
  const params = new URLSearchParams();
  const usedKeys = new Set();
  const sortOptions = new FormData(filterForm);
  const manufacturer = String(sortOptions.get("manufacturer_filter") || "");
  if (manufacturer) {
    params.set("mfr", manufacturer);
    usedKeys.add("mfr");
  }

  const searchValue = nameSearchInput.value.trim();
  if (searchValue) {
    params.set("name__contains", searchValue);
    usedKeys.add("name__contains");
  }

  for (const row of filterConditions.querySelectorAll(".filter-row")) {
    const field = row.querySelector(".filter-field-select").value;
    const operator = row.querySelector(".filter-operator-select").value;
    const value = row.querySelector(".filter-value").value.trim();
    if (!value) continue;

    const key = operator === "eq" ? field : `${field}__${operator}`;
    if (usedKeys.has(key)) {
      showNotice(
        `Only one ${filterFieldLabels[field]} “${operator}” condition is allowed. Change or remove the duplicate.`,
        true,
      );
      return null;
    }
    usedKeys.add(key);
    params.set(key, value);
  }

  params.set("sort_by", String(sortOptions.get("sort_by") || "name"));
  params.set("sort_direction", String(sortOptions.get("sort_direction") || "asc"));
  return params;
}

function formatValue(value, digits = 1) {
  if (value === null || value === undefined) return "—";
  return typeof value === "number"
    ? value.toLocaleString(undefined, { maximumFractionDigits: digits })
    : String(value);
}

function addCell(row, value, className = "") {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = value;
  row.append(cell);
  return cell;
}

function renderCereals() {
  cerealRows.replaceChildren();
  recordCount.textContent = String(cereals.length);

  if (cereals.length === 0) {
    const row = document.createElement("tr");
    const cell = addCell(row, "No cereal records to display.", "table-message");
    cell.colSpan = 18;
    cerealRows.append(row);
    return;
  }

  for (const cereal of cereals) {
    const row = document.createElement("tr");
    addCell(row, String(cereal.id));
    addCell(row, cereal.name, "cereal-name");
    addCell(row, `${manufacturerNames[cereal.mfr] || cereal.mfr} (${cereal.mfr})`);

    const typeCell = document.createElement("td");
    const typePill = document.createElement("span");
    typePill.className = `type-pill${cereal.type === "H" ? " is-hot" : ""}`;
    typePill.textContent = cereal.type === "H" ? "Hot (H)" : "Cold (C)";
    typeCell.append(typePill);
    row.append(typeCell);

    addCell(row, formatValue(cereal.calories, 0), "numeric");
    addCell(row, formatValue(cereal.protein, 0), "numeric");
    addCell(row, formatValue(cereal.fat, 0), "numeric");
    addCell(row, formatValue(cereal.sodium, 0), "numeric");
    addCell(row, formatValue(cereal.fiber), "numeric");
    addCell(row, formatValue(cereal.carbo), "numeric");
    addCell(row, formatValue(cereal.sugars, 0), "numeric");
    addCell(row, formatValue(cereal.potass, 0), "numeric");
    addCell(row, formatValue(cereal.vitamins, 0), "numeric");
    addCell(row, formatValue(cereal.shelf, 0), "numeric");
    addCell(row, formatValue(cereal.weight, 3), "numeric");
    addCell(row, formatValue(cereal.cups, 3), "numeric");
    addCell(row, formatValue(cereal.rating, 3), "numeric");

    const actions = document.createElement("td");
    const actionGroup = document.createElement("div");
    actionGroup.className = "row-actions";
    const editButton = document.createElement("button");
    editButton.type = "button";
    editButton.className = "row-action";
    editButton.textContent = "Edit";
    editButton.addEventListener("click", () => openEditor(cereal));
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "row-action delete";
    deleteButton.textContent = "Delete";
    deleteButton.addEventListener("click", () => deleteCereal(cereal));
    actionGroup.append(editButton, deleteButton);
    actions.append(actionGroup);
    row.append(actions);
    cerealRows.append(row);
  }
}

async function request(path, options = {}) {
  if (baseUrl() === "null") {
    throw new Error("Open this page through the FastAPI app, not directly as a local file.");
  }

  let response;
  try {
    response = await fetch(`${baseUrl()}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        `Could not reach the API at ${baseUrl()}. Make sure the FastAPI server is running and open this frontend from that server.`,
      );
    }
    throw error;
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (body.detail) {
        message = JSON.stringify(body.detail);
      }
    } catch {
      // Keep the HTTP status message when the response is not JSON.
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  if (response.status === 204) return null;
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error(
      "The response was not JSON. Open the frontend through the FastAPI app so API requests use the same origin.",
    );
  }
  return response.json();
}

async function loadCereals() {
  if (loading) return;
  const params = buildListParams();
  if (!params) return;

  loading = true;
  clearNotice();
  setConnectionStatus(false);
  document.querySelector("#refresh-cereals").disabled = true;

  try {
    const result = await request(`/cereals?${params.toString()}`);
    if (!Array.isArray(result)) throw new Error("The API returned an unexpected response.");
    cereals = result;
    renderCereals();
    setConnectionStatus(true);
  } catch (error) {
    setConnectionStatus(false);
    showNotice(error.message || "Unable to connect to the API.", true);
    cereals = [];
    renderCereals();
  } finally {
    loading = false;
    document.querySelector("#refresh-cereals").disabled = false;
  }
}

async function loadCerealById() {
  if (!cerealIdSearch.reportValidity()) return;
  const cerealId = Number(cerealIdSearch.value);
  if (!Number.isSafeInteger(cerealId) || cerealId < 1) {
    showNotice("Enter a valid positive cereal ID.", true);
    return;
  }

  const button = document.querySelector("#get-cereal-by-id");
  button.disabled = true;
  clearNotice();
  showNotice(`Looking up cereal ID ${cerealId}…`);
  cereals = [];
  renderCereals();

  try {
    const cereal = await request(`/cereals/${encodeURIComponent(cerealId)}`);
    if (!cereal || cereal.id !== cerealId) {
      throw new Error("The API returned an unexpected cereal record.");
    }
    cereals = [cereal];
    renderCereals();
    setConnectionStatus(true);
    showNotice(`Showing ${cereal.name} (ID ${cereal.id}).`);
  } catch (error) {
    setConnectionStatus(error.status !== undefined);
    showNotice(error.message || `Unable to load cereal ID ${cerealId}.`, true);
  } finally {
    button.disabled = false;
  }
}

function openEditor(cereal = null) {
  cerealForm.reset();
  cerealForm.elements.id?.remove();
  dialogTitle.textContent = cereal ? "Edit cereal" : "Add a cereal";
  saveButton.textContent = cereal ? "Save changes" : "Save cereal";

  if (cereal) {
    const idInput = document.createElement("input");
    idInput.type = "hidden";
    idInput.name = "id";
    idInput.value = String(cereal.id);
    cerealForm.append(idInput);

    for (const name of fieldNames) {
      const value = name === "cereal_type" ? cereal.type : cereal[name];
      cerealForm.elements[name].value = value ?? "";
    }
  } else {
    cerealForm.elements.mfr.value = "K";
    cerealForm.elements.cereal_type.value = "C";
  }

  dialog.showModal();
  cerealForm.elements.name.focus();
}

function formPayload(formData) {
  const payload = {};
  const id = formData.get("id");
  if (id) payload.id = Number(id);

  for (const name of fieldNames) {
    const rawValue = String(formData.get(name) ?? "").trim();
    if (nullableFields.has(name) && rawValue === "") {
      payload[name] = null;
    } else if (integerFields.has(name)) {
      payload[name] = Number.parseInt(rawValue, 10);
    } else if (["weight", "cups", "rating", "fiber", "carbo"].includes(name)) {
      payload[name] = rawValue === "" ? null : Number.parseFloat(rawValue);
    } else {
      payload[name] = rawValue;
    }
  }
  return payload;
}

async function deleteCereal(cereal) {
  if (!window.confirm(`Delete "${cereal.name}" (ID ${cereal.id})? This cannot be undone.`)) return;
  clearNotice();
  try {
    await request(`/cereals/${encodeURIComponent(cereal.id)}`, { method: "DELETE" });
    showNotice(`${cereal.name} was deleted.`);
    await loadCereals();
  } catch (error) {
    showNotice(error.message || "Unable to delete this cereal.", true);
  }
}

filterForm.addEventListener("submit", (event) => {
  event.preventDefault();
  loadCereals();
});

document.querySelector("#add-filter").addEventListener("click", addFilterRow);
document.querySelector("#search-name").addEventListener("click", loadCereals);
document.querySelector("#get-cereal-by-id").addEventListener("click", loadCerealById);
cerealIdSearch.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    loadCerealById();
  }
});
document.querySelector("#clear-filters").addEventListener("click", () => {
  filterForm.reset();
  nameSearchInput.value = "";
  filterConditions.replaceChildren();
  addFilterRow();
  loadCereals();
});

document.querySelector("#refresh-cereals").addEventListener("click", loadCereals);
document.querySelector("#add-cereal").addEventListener("click", () => openEditor());
document.querySelector("#close-dialog").addEventListener("click", () => dialog.close());
document.querySelector("#cancel-dialog").addEventListener("click", () => dialog.close());

cerealForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!cerealForm.reportValidity()) return;

  saveButton.disabled = true;
  clearNotice();
  try {
    const payload = formPayload(new FormData(cerealForm));
    await request("/cereals", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    dialog.close();
    showNotice(payload.id ? "Cereal changes were saved." : "Cereal was created.");
    await loadCereals();
  } catch (error) {
    showNotice(error.message || "Unable to save this cereal.", true);
  } finally {
    saveButton.disabled = false;
  }
});

dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});

addFilterRow();
loadCereals();

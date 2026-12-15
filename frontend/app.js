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
const pictureDialog = document.querySelector("#picture-dialog");
const pictureTitle = document.querySelector("#picture-title");
const pictureStatus = document.querySelector("#picture-status");
const picturePreview = document.querySelector("#picture-preview");
const nutritionDetails = document.querySelector("#nutrition-details");
const servingDetails = document.querySelector("#serving-details");
const editorNotice = document.querySelector("#editor-notice");
const editorNoticeMessage = document.querySelector("#editor-notice-message");
const editorLogin = document.querySelector("#editor-login");
const authDialog = document.querySelector("#auth-dialog");
const authForm = document.querySelector("#auth-form");
const authNotice = document.querySelector("#auth-notice");
const authUsername = document.querySelector("#auth-username");
const authPassword = document.querySelector("#auth-password");
const authSubmit = document.querySelector("#submit-auth");
const authUser = document.querySelector("#auth-user");
const loginButton = document.querySelector("#login-button");
const registerButton = document.querySelector("#register-button");
const logoutButton = document.querySelector("#logout-button");
const addCerealButton = document.querySelector("#add-cereal");
const authStorageKey = "cereal-workbench-username";
let cereals = [];
let loading = false;
let username = null;
let authMode = "login";
let authLoading = false;
let returnToEditor = false;

try {
  username = localStorage.getItem(authStorageKey);
} catch (error) {
  console.warn("Unable to restore the account display state.", error);
}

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

function updateAuthControls() {
  const signedIn = Boolean(username);
  authUser.hidden = !signedIn;
  authUser.textContent = signedIn ? `Signed in as ${username}` : "";
  loginButton.hidden = signedIn;
  registerButton.hidden = signedIn;
  logoutButton.hidden = !signedIn;
  addCerealButton.hidden = !signedIn;
}

function setAuthUser(value) {
  username = value;
  try {
    if (username) {
      localStorage.setItem(authStorageKey, username);
    } else {
      localStorage.removeItem(authStorageKey);
    }
  } catch (error) {
    console.warn("Unable to persist the account display state.", error);
  }
  updateAuthControls();
  renderCereals();
}

function setAuthMode(mode, accountName = "", message = "") {
  authMode = mode;
  authForm.reset();
  authUsername.value = accountName;
  authPassword.autocomplete = mode === "register" ? "new-password" : "current-password";
  if (mode === "register") {
    authPassword.minLength = 16;
    authPassword.maxLength = 64;
  } else {
    authPassword.removeAttribute("minlength");
    authPassword.removeAttribute("maxlength");
  }
  document.querySelector("#auth-title").textContent = mode === "register" ? "Register" : "Log in";
  document.querySelector("#auth-intro").textContent = mode === "register"
    ? "Choose a username of 2–50 characters and a password of 16–64 characters."
    : "Log in to create, edit, and delete cereals.";
  authSubmit.textContent = mode === "register" ? "Register" : "Log in";
  authNotice.hidden = !message;
  authNotice.textContent = message;
  authNotice.classList.remove("is-error");
}

function openAuth(mode, reopenEditor = false) {
  returnToEditor = reopenEditor;
  setAuthMode(mode);
  authDialog.showModal();
  authUsername.focus();
}

function showAuthError(message) {
  authNotice.textContent = message;
  authNotice.classList.add("is-error");
  authNotice.hidden = false;
}

function showEditorError(message, needsLogin = false) {
  editorNoticeMessage.textContent = message;
  editorLogin.hidden = !needsLogin;
  editorNotice.classList.add("is-error");
  editorNotice.hidden = false;
}

function handleWriteError(error, fallback) {
  if (error.status === 401) {
    setAuthUser(null);
    return "Your session has expired or is no longer valid. Log in and try again.";
  }
  return error.message || fallback;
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

function renderDetails(list, cereal, fields) {
  list.replaceChildren();
  for (const [label, field] of fields) {
    const term = document.createElement("dt");
    const value = document.createElement("dd");
    term.textContent = label;
    value.textContent = formatValue(cereal[field], 6);
    list.append(term, value);
  }
}

function openPicture(cereal) {
  pictureTitle.textContent = cereal.name;
  pictureStatus.textContent = "Loading picture…";
  pictureStatus.hidden = false;
  renderDetails(nutritionDetails, cereal, [
    ["Calories", "calories"],
    ["Protein (g)", "protein"],
    ["Fat (g)", "fat"],
    ["Sodium (mg)", "sodium"],
    ["Fiber (g)", "fiber"],
    ["Carbohydrates (g)", "carbo"],
    ["Sugars (g)", "sugars"],
    ["Potassium (mg)", "potass"],
    ["Vitamins (%)", "vitamins"],
  ]);
  renderDetails(servingDetails, cereal, [
    ["Shelf", "shelf"],
    ["Weight (oz)", "weight"],
    ["Cups per serving", "cups"],
    ["Rating", "rating"],
  ]);

  const image = document.createElement("img");
  image.alt = `Picture of ${cereal.name}`;
  image.hidden = true;
  image.addEventListener("load", () => {
    if (!image.isConnected || !pictureDialog.open) return;
    image.hidden = false;
    pictureStatus.hidden = true;
  });
  image.addEventListener("error", () => {
    if (!image.isConnected || !pictureDialog.open) return;
    pictureStatus.textContent = "Picture unavailable. It may be missing or could not be loaded.";
  });
  picturePreview.replaceChildren(image);
  pictureDialog.showModal();
  image.src = `/cereals/${encodeURIComponent(cereal.id)}/picture`;
}

function renderCereals() {
  cerealRows.replaceChildren();
  recordCount.textContent = String(cereals.length);

  if (cereals.length === 0) {
    const row = document.createElement("tr");
    const cell = addCell(row, "No cereal records to display.", "table-message");
    cell.colSpan = 12;
    cerealRows.append(row);
    return;
  }

  for (const cereal of cereals) {
    const row = document.createElement("tr");
    addCell(row, String(cereal.id));
    const nameCell = addCell(row, "", "cereal-name");
    const nameButton = document.createElement("button");
    nameButton.type = "button";
    nameButton.className = "cereal-link";
    nameButton.textContent = cereal.name;
    nameButton.setAttribute("aria-label", `View details of ${cereal.name}`);
    nameButton.addEventListener("click", () => openPicture(cereal));
    nameCell.append(nameButton);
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
    const actions = document.createElement("td");
    if (username) {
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
    }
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
      credentials: "same-origin",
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
      } else if (Array.isArray(body.detail)) {
        message = body.detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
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
  editorNotice.hidden = true;
  editorLogin.hidden = true;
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
    showNotice(handleWriteError(error, "Unable to delete this cereal."), true);
  }
}

loginButton.addEventListener("click", () => openAuth("login"));
registerButton.addEventListener("click", () => openAuth("register"));
document.querySelector("#close-auth").addEventListener("click", () => {
  if (!authLoading) authDialog.close();
});
document.querySelector("#cancel-auth").addEventListener("click", () => {
  if (!authLoading) authDialog.close();
});
authDialog.addEventListener("cancel", (event) => {
  if (authLoading) event.preventDefault();
});
authDialog.addEventListener("close", () => {
  authPassword.value = "";
  if (returnToEditor) {
    returnToEditor = false;
    dialog.showModal();
  }
});
editorLogin.addEventListener("click", () => {
  dialog.close();
  openAuth("login", true);
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (authLoading || !authForm.reportValidity()) return;
  if (authMode === "login" && !window.isSecureContext) {
    showAuthError("Log in requires HTTPS or a trusted local address so the session cookie can be used.");
    return;
  }

  const accountName = authUsername.value;
  const password = authPassword.value;
  authLoading = true;
  authSubmit.disabled = true;
  authNotice.hidden = true;
  try {
    const user = await request(`/auth/${authMode}`, {
      method: "POST",
      body: JSON.stringify({ username: accountName, password }),
    });
    if (!user || typeof user.username !== "string" || !user.username) {
      throw new Error("The API returned an unexpected account response.");
    }
    if (authMode === "register") {
      setAuthMode("login", user.username, "Account created. Log in to continue.");
      authPassword.focus();
    } else {
      setAuthUser(user.username);
      editorNotice.hidden = true;
      authDialog.close();
      showNotice(`Logged in as ${user.username}.`);
    }
  } catch (error) {
    showAuthError(error.message || "Unable to complete the account request.");
  } finally {
    authPassword.value = "";
    authLoading = false;
    authSubmit.disabled = false;
  }
});

logoutButton.addEventListener("click", async () => {
  logoutButton.disabled = true;
  try {
    await request("/auth/logout", { method: "POST" });
    setAuthUser(null);
    showNotice("You have logged out.");
  } catch (error) {
    showNotice(error.message || "Unable to log out.", true);
  } finally {
    logoutButton.disabled = false;
  }
});

window.addEventListener("storage", (event) => {
  if (event.key === authStorageKey || event.key === null) {
    username = event.key === null ? null : event.newValue;
    updateAuthControls();
    renderCereals();
  }
});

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
document.querySelector("#close-picture").addEventListener("click", () => pictureDialog.close());
pictureDialog.addEventListener("click", (event) => {
  if (event.target === pictureDialog) pictureDialog.close();
});
pictureDialog.addEventListener("close", () => {
  if (!pictureDialog.open) picturePreview.replaceChildren();
});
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
    showEditorError(
      handleWriteError(error, "Unable to save this cereal."),
      error.status === 401,
    );
  } finally {
    saveButton.disabled = false;
  }
});

dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});

updateAuthControls();
addFilterRow();
loadCereals();

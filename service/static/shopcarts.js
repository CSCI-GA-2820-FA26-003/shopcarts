"use strict";

const form = document.getElementById("create-shopcart-form");
const customerInput = document.getElementById("customer-id");
const createButton = document.getElementById("create-shopcart-btn");
const message = document.getElementById("creation-message");

const resultPanel = document.getElementById("created-shopcart");
const resultShopcartId = document.getElementById("result-shopcart-id");
const resultCustomerId = document.getElementById("result-customer-id");
const resultItemCount = document.getElementById("result-item-count");

const deleteForm = document.getElementById("delete-shopcart-form");
const deleteInput = document.getElementById("delete-shopcart-id");
const deleteButton = document.getElementById("delete-shopcart-btn");
const deletionMessage = document.getElementById("deletion-message");

function showMessage(text, state) {
  message.textContent = text;
  message.dataset.state = state;
}

function showDeletionMessage(text, state) {
  deletionMessage.textContent = text;
  deletionMessage.dataset.state = state;
}

function clearResult() {
  resultPanel.hidden = true;
  resultShopcartId.textContent = "";
  resultCustomerId.textContent = "";
  resultItemCount.textContent = "";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (createButton.disabled || !form.reportValidity()) {
    return;
  }

  const customerId = Number(customerInput.value);

  clearResult();
  createButton.disabled = true;
  showMessage("Creating shopcart...", "pending");

  try {
    const response = await fetch(form.dataset.endpoint, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        customer_id: customerId,
        items: []
      })
    });

    if (response.status === 400 || response.status === 409) {
      showMessage(
        "Unable to create shopcart. Check the customer ID; " +
        "the customer may already have a shopcart.",
        "error"
      );
      return;
    }

    if (response.status !== 201) {
      showMessage(
        "The service could not create the shopcart. Please try again.",
        "error"
      );
      return;
    }

    const shopcart = await response.json();

    if (
      !Number.isInteger(shopcart.id) ||
      shopcart.id <= 0 ||
      shopcart.customer_id !== customerId ||
      !Array.isArray(shopcart.items)
    ) {
      showMessage(
        "The service returned an unexpected response. " +
        "Check whether the shopcart was created before trying again.",
        "error"
      );
      return;
    }

    resultShopcartId.textContent = String(shopcart.id);
    resultCustomerId.textContent = String(shopcart.customer_id);
    resultItemCount.textContent = String(shopcart.items.length);
    resultPanel.hidden = false;

    showMessage("Shopcart created successfully.", "success");
  } catch {
    showMessage(
      "Unable to confirm creation. Check your connection and " +
      "whether the shopcart was created before trying again.",
      "error"
    );
  } finally {
    createButton.disabled = false;
  }
});

deleteForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (deleteButton.disabled || readButton.disabled || !deleteForm.reportValidity()) {
    return;
  }

  const shopcartId = Number(deleteInput.value);

  deleteButton.disabled = true;
  showDeletionMessage("Deleting shopcart...", "pending");

  try {
    const response = await fetch(
      `${deleteForm.dataset.endpoint}/${shopcartId}`,
      {
        method: "DELETE"
      }
    );

    if (response.status !== 204) {
      showDeletionMessage(
        "The service could not delete the shopcart. Please try again.",
        "error"
      );
      return;
    }

    if (resultShopcartId.textContent === String(shopcartId)) {
      clearResult();
    }

    if (readResultId.textContent === String(shopcartId)) {
      clearReadResult();
    }

    deleteInput.value = "";
    showDeletionMessage("Shopcart deleted successfully.", "success");
  } catch {
    showDeletionMessage(
      "Unable to delete the shopcart. Check your connection and try again.",
      "error"
    );
  } finally {
    deleteButton.disabled = false;
  }
});

// Enable buttons after their submit handlers have been installed.
createButton.disabled = false;
deleteButton.disabled = false;

const readForm = document.getElementById("read-shopcart-form");
const readInput = document.getElementById("read-shopcart-id");
const readButton = document.getElementById("read-shopcart-btn");
const readMessage = document.getElementById("read-message");

const readPanel = document.getElementById("retrieved-shopcart");
const readResultId = document.getElementById("read-result-shopcart-id");
const readResultCustomer = document.getElementById("read-result-customer-id");
const readResultCount = document.getElementById("read-result-item-count");
const readResultItems = document.getElementById("read-result-items");
const readResultStatus = document.getElementById("read-result-status");

const STATUS_CHECKED_OUT = "checked_out";

function isDisplayedShopcartCheckedOut() {
  return readResultStatus.textContent === STATUS_CHECKED_OUT;
}

function showReadMessage(text, state) {
  readMessage.textContent = text;
  readMessage.dataset.state = state;
}

function clearReadResult() {
  readPanel.hidden = true;
  readResultId.textContent = "";
  readResultCustomer.textContent = "";
  readResultCount.textContent = "";
  readResultItems.textContent = "";
  itemRows.replaceChildren();
  itemTable.hidden = true;
  replaceItemsForm.reset();
  replaceItemsPanel.open = false;
  resetItemEdit();
  showItemMessage("", "idle");
  readResultStatus.textContent = "";
  updateInput.value = "";
  addItemButton.disabled = true;
  updateButton.disabled = true;
  checkoutButton.disabled = true;
  showAddItemMessage("", "idle");
  showUpdateMessage("", "idle");
  showCheckoutMessage("", "idle");
}

readForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (readButton.disabled || !readForm.reportValidity()) {
    return;
  }

  const shopcartId = Number(readInput.value);
  const endpoint = readForm.dataset.endpointTemplate.replace(
    /\/0$/,
    `/${shopcartId}`
  );

  clearReadResult();
  readButton.disabled = true;
  showReadMessage("Retrieving shopcart...", "pending");

  try {
    const response = await fetch(endpoint, {
      headers: {
        "Accept": "application/json"
      }
    });

    if (response.status === 404) {
      showReadMessage("Shopcart not found.", "error");
      return;
    }

    if (response.status !== 200) {
      showReadMessage(
        "The service could not retrieve the shopcart. Please try again.",
        "error"
      );
      return;
    }

    const shopcart = await response.json();

    if (
      shopcart.id !== shopcartId ||
      !Number.isInteger(shopcart.customer_id) ||
      !Array.isArray(shopcart.items) ||
      typeof shopcart.status !== "string"
    ) {
      showReadMessage(
        "The service returned an unexpected response. Please try again.",
        "error"
      );
      return;
    }

    readResultId.textContent = String(shopcart.id);
    readResultCustomer.textContent = String(shopcart.customer_id);
    readResultCount.textContent = String(shopcart.items.length);
    readResultStatus.textContent = shopcart.status;
    displayItems(shopcart.items);
    readPanel.hidden = false;
    updateInput.value = String(shopcart.customer_id);
    addItemButton.disabled = isDisplayedShopcartCheckedOut();
    updateButton.disabled = isDisplayedShopcartCheckedOut();
    checkoutButton.disabled = false;

    showReadMessage("Shopcart retrieved successfully.", "success");
  } catch {
    showReadMessage(
      "Unable to retrieve the shopcart. Check your connection and try again.",
      "error"
    );
  } finally {
    readButton.disabled = false;
  }
});

readButton.disabled = false;

const queryForm = document.getElementById("query-shopcart-form");
const queryInput = document.getElementById("query-customer-id");
const queryButton = document.getElementById("query-shopcart-btn");
const listButton = document.getElementById("list-shopcarts-btn");
const queryMessage = document.getElementById("query-message");
const queryResults = document.getElementById("query-results");
const queryResultsBody = document.getElementById("query-results-body");

function showQueryMessage(text, state) {
  queryMessage.textContent = text;
  queryMessage.dataset.state = state;
}

function clearQueryResults() {
  queryResults.hidden = true;
  queryResultsBody.replaceChildren();
}

function displayQueryResults(shopcarts) {
  queryResultsBody.replaceChildren();

  for (const shopcart of shopcarts) {
    const row = document.createElement("tr");

    const shopcartId = document.createElement("td");
    shopcartId.textContent = String(shopcart.id);

    const customerId = document.createElement("td");
    customerId.textContent = String(shopcart.customer_id);

    const itemCount = document.createElement("td");
    itemCount.textContent = String(shopcart.items.length);

    row.append(shopcartId, customerId, itemCount);
    queryResultsBody.appendChild(row);
  }

  queryResults.hidden = false;
}

queryForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (queryButton.disabled || !queryForm.reportValidity()) {
    return;
  }

  const customerId = Number(queryInput.value);
  const endpoint = new URL(queryForm.dataset.endpoint, window.location.origin);
  endpoint.searchParams.set("customer_id", String(customerId));
  await loadShopcarts(endpoint, customerId);
});

listButton.addEventListener("click", () => {
  const endpoint = new URL(queryForm.dataset.endpoint, window.location.origin);
  return loadShopcarts(endpoint);
});

async function loadShopcarts(endpoint, customerId) {

  clearQueryResults();
  queryButton.disabled = true;
  listButton.disabled = true;
  showQueryMessage("Searching for shopcarts...", "pending");

  try {
    const response = await fetch(endpoint, {
      headers: {
        "Accept": "application/json"
      }
    });

    if (response.status !== 200) {
      showQueryMessage(
        "The service could not search for shopcarts. Please try again.",
        "error"
      );
      return;
    }

    const shopcarts = await response.json();

    if (
      !Array.isArray(shopcarts) ||
      shopcarts.some(
        (shopcart) =>
          !Number.isInteger(shopcart.id) ||
          !Number.isInteger(shopcart.customer_id) ||
          (customerId !== undefined && shopcart.customer_id !== customerId) ||
          !Array.isArray(shopcart.items)
      )
    ) {
      showQueryMessage(
        "The service returned an unexpected response. Please try again.",
        "error"
      );
      return;
    }

    if (shopcarts.length === 0) {
      showQueryMessage("No shopcarts found.", "success");
      return;
    }

    displayQueryResults(shopcarts);
    showQueryMessage("Shopcarts found successfully.", "success");
  } catch {
    showQueryMessage(
      "Unable to search for shopcarts. Check your connection and try again.",
      "error"
    );
  } finally {
    queryButton.disabled = false;
    listButton.disabled = false;
  }
}

queryButton.disabled = false;
listButton.disabled = false;

const updateForm = document.getElementById("update-shopcart-form");
const updateInput = document.getElementById("update-customer-id");
const updateButton = document.getElementById("update-shopcart-btn");
const updateMessage = document.getElementById("update-message");

function showUpdateMessage(text, state) {
  updateMessage.textContent = text;
  updateMessage.dataset.state = state;
}

updateForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (
    updateButton.disabled ||
    readPanel.hidden ||
    isDisplayedShopcartCheckedOut() ||
    !updateForm.reportValidity()
  ) {
    return;
  }

  const shopcartId = Number(readResultId.textContent);
  const customerId = Number(updateInput.value);
  const endpoint = updateForm.dataset.endpointTemplate.replace(
    /\/0$/,
    `/${shopcartId}`
  );

  updateButton.disabled = true;
  addItemButton.disabled = true;
  readButton.disabled = true;
  updateInput.disabled = true;
  showUpdateMessage("Updating shopcart...", "pending");

  try {
    const response = await fetch(endpoint, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json"
      },
      body: JSON.stringify({
        customer_id: customerId
      })
    });

    if (response.status === 404) {
      clearReadResult();
      showUpdateMessage(
        "Shopcart not found. Retrieve an existing shopcart before updating.",
        "error"
      );
      return;
    }

    if (response.status === 409) {
      readResultStatus.textContent = STATUS_CHECKED_OUT;
      updateItemControls();
      showUpdateMessage(
        "This shopcart has been checked out and cannot be modified.",
        "error"
      );
      return;
    }

    if (response.status === 400) {
      showUpdateMessage(
        "Unable to update shopcart. Check the customer ID; " +
        "the customer may already have a shopcart.",
        "error"
      );
      return;
    }

    if (response.status !== 200) {
      showUpdateMessage(
        "The service could not update the shopcart. Retrieve it again to check its current details.",
        "error"
      );
      return;
    }

    const shopcart = await response.json();

    if (
      shopcart.id !== shopcartId ||
      shopcart.customer_id !== customerId ||
      !Array.isArray(shopcart.items)
    ) {
      showUpdateMessage(
        "Unable to confirm the update. Retrieve the shopcart again to check its current details.",
        "error"
      );
      return;
    }

    readResultCustomer.textContent = String(shopcart.customer_id);
    readResultCount.textContent = String(shopcart.items.length);
    displayItems(shopcart.items);
    updateInput.value = String(shopcart.customer_id);

    showUpdateMessage("Shopcart updated successfully.", "success");
  } catch {
    showUpdateMessage(
      "Unable to confirm the update. Check your connection and retrieve the shopcart again.",
      "error"
    );
  } finally {
    updateInput.disabled = false;
    readButton.disabled = false;
    addItemButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
    updateButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
  }
});

const checkoutForm = document.getElementById("checkout-shopcart-form");
const checkoutButton = document.getElementById("checkout-shopcart-btn");
const checkoutMessage = document.getElementById("checkout-message");

function showCheckoutMessage(text, state) {
  checkoutMessage.textContent = text;
  checkoutMessage.dataset.state = state;
}

checkoutForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (checkoutButton.disabled || readPanel.hidden) {
    return;
  }

  const shopcartId = Number(readResultId.textContent);
  const endpoint = checkoutForm.dataset.endpointTemplate.replace(
    /\/0\/checkout$/,
    `/${shopcartId}/checkout`
  );

  checkoutButton.disabled = true;
  addItemButton.disabled = true;
  updateButton.disabled = true;
  readButton.disabled = true;
  showCheckoutMessage("Checking out shopcart...", "pending");

  try {
    const response = await fetch(endpoint, {
      method: "PUT",
      headers: {
        "Accept": "application/json"
      }
    });

    if (response.status === 404) {
      clearReadResult();
      showCheckoutMessage(
        "Shopcart not found. Retrieve an existing shopcart before checking out.",
        "error"
      );
      return;
    }

    if (response.status === 409) {
      showCheckoutMessage(
        "Unable to checkout. The shopcart must contain at least one item.",
        "error"
      );
      return;
    }

    if (response.status !== 200) {
      showCheckoutMessage(
        "The service could not checkout the shopcart. Retrieve it again to check its current status.",
        "error"
      );
      return;
    }

    const shopcart = await response.json();

    if (
      shopcart.id !== shopcartId ||
      shopcart.status !== STATUS_CHECKED_OUT ||
      !Array.isArray(shopcart.items)
    ) {
      showCheckoutMessage(
        "Unable to confirm the checkout. Retrieve the shopcart again to check its current status.",
        "error"
      );
      return;
    }

    readResultCount.textContent = String(shopcart.items.length);
    readResultStatus.textContent = shopcart.status;
    displayItems(shopcart.items);

    showCheckoutMessage("Shopcart checked out successfully.", "success");
  } catch {
    showCheckoutMessage(
      "Unable to confirm the checkout. Check your connection and retrieve the shopcart again.",
      "error"
    );
  } finally {
    readButton.disabled = false;
    checkoutButton.disabled = readPanel.hidden;
    addItemButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
    updateButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
  }
});

const addItemForm = document.getElementById("add-item-form");
const addItemProductId = document.getElementById("item-product-id");
const addItemName = document.getElementById("item-name");
const addItemDescription = document.getElementById("item-description");
const addItemPrice = document.getElementById("item-price");
const addItemQuantity = document.getElementById("item-quantity");
const addItemButton = document.getElementById("add-item-btn");
const addItemMessage = document.getElementById("add-item-message");

function showAddItemMessage(text, state) {
  addItemMessage.textContent = text;
  addItemMessage.dataset.state = state;
}

function clearAddItemFields() {
  addItemProductId.value = "";
  addItemName.value = "";
  addItemDescription.value = "";
  addItemPrice.value = "";
  addItemQuantity.value = "";
}

addItemForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (
    addItemButton.disabled ||
    readPanel.hidden ||
    isDisplayedShopcartCheckedOut() ||
    !addItemForm.reportValidity()
  ) {
    return;
  }

  const shopcartId = Number(readResultId.textContent);
  const editing = editedItemId !== null;
  const endpoint = itemEndpoint(editedItemId);
  const readEndpoint = readForm.dataset.endpointTemplate.replace(
    /\/0$/,
    `/${shopcartId}`
  );

  const item = {
    product_id: Number(addItemProductId.value),
    name: addItemName.value.trim(),
    price: Number(addItemPrice.value),
    quantity: Number(addItemQuantity.value)
  };
  const description = addItemDescription.value.trim();
  if (description !== "") {
    item.description = description;
  }

  addItemButton.disabled = true;
  updateButton.disabled = true;
  checkoutButton.disabled = true;
  readButton.disabled = true;
  showAddItemMessage(editing ? "Saving item..." : "Adding item...", "pending");

  try {
    const response = await fetch(endpoint, {
      method: editing ? "PUT" : "POST",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json"
      },
      body: JSON.stringify(item)
    });

    if (response.status === 404 && editing) {
      showAddItemMessage("Item no longer found. Refresh the items and try again.", "error");
      return;
    }

    if (response.status === 404) {
      clearReadResult();
      showAddItemMessage(
        "Shopcart not found. Retrieve an existing shopcart before adding items.",
        "error"
      );
      return;
    }

    if (response.status === 409) {
      readResultStatus.textContent = STATUS_CHECKED_OUT;
      updateItemControls();
      showAddItemMessage(
        "This shopcart has been checked out and cannot be modified.",
        "error"
      );
      return;
    }

    if (response.status === 400) {
      showAddItemMessage(
        "Unable to save item. Check the item details and try again.",
        "error"
      );
      return;
    }

    if (response.status !== (editing ? 200 : 201)) {
      showAddItemMessage(
        "The service could not save the item. Retrieve the shopcart again to check its current items.",
        "error"
      );
      return;
    }

    // The item was created; refresh the displayed shopcart from the service.
    let shopcart;
    try {
      const refresh = await fetch(readEndpoint, {
        headers: {
          "Accept": "application/json"
        }
      });

      if (refresh.status !== 200) {
        throw new Error(`Unexpected status ${refresh.status}`);
      }

      shopcart = await refresh.json();
    } catch {
      showAddItemMessage(
        "Item saved, but the shopcart could not be refreshed. Retrieve it again to see its current items.",
        "error"
      );
      return;
    }

    if (
      shopcart.id !== shopcartId ||
      !Array.isArray(shopcart.items) ||
      typeof shopcart.status !== "string"
    ) {
      showAddItemMessage(
        "Item saved, but the shopcart could not be refreshed. Retrieve it again to see its current items.",
        "error"
      );
      return;
    }

    readResultCustomer.textContent = String(shopcart.customer_id);
    readResultCount.textContent = String(shopcart.items.length);
    readResultStatus.textContent = shopcart.status;
    displayItems(shopcart.items);
    updateInput.value = String(shopcart.customer_id);

    resetItemEdit();
    showAddItemMessage(editing ? "Item updated successfully." : "Item added successfully.", "success");
  } catch {
    showAddItemMessage(
      "Unable to save the item. Check your connection and retrieve the shopcart again.",
      "error"
    );
  } finally {
    readButton.disabled = false;
    checkoutButton.disabled = readPanel.hidden;
    addItemButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
    updateButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
  }
});

const itemTable = document.getElementById("shopcart-items-table");
const itemRows = document.getElementById("shopcart-items-body");
const itemMessage = document.getElementById("item-message");
const itemHeading = document.getElementById("item-form-heading");
const cancelItemEdit = document.getElementById("cancel-item-edit-btn");
const replaceItemsPanel = document.getElementById("replace-items-panel");
const replaceItemsForm = document.getElementById("replace-items-form");
const replaceItemsInput = document.getElementById("replacement-items");
const replaceItemsButton = document.getElementById("replace-items-btn");
const clearItemsButton = document.getElementById("clear-items-btn");
const checkTotalButton = document.getElementById("check-total-btn");
const priceFormat = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2
});
let editedItemId = null;

function showItemMessage(text, state) {
  itemMessage.textContent = text;
  itemMessage.dataset.state = state;
}

function resetItemEdit() {
  editedItemId = null;
  clearAddItemFields();
  itemHeading.textContent = "Add Item";
  addItemButton.textContent = "Add Item";
  cancelItemEdit.hidden = true;
}

function itemEndpoint(itemId = null) {
  const endpoint = addItemForm.dataset.endpointTemplate.replace(
    /\/0\/items$/,
    `/${readResultId.textContent}/items`
  );
  return itemId === null ? endpoint : `${endpoint}/${itemId}`;
}

function updateItemControls() {
  const locked = isDisplayedShopcartCheckedOut();
  clearItemsButton.disabled = locked || itemRows.children.length === 0;
  replaceItemsButton.disabled = locked;
  for (const button of itemRows.querySelectorAll("button[data-mutates]")) {
    button.disabled = locked;
  }
}

function displayItems(items) {
  readResultItems.textContent = JSON.stringify(items, null, 2);
  readResultItems.hidden = items.length !== 0;
  readResultCount.textContent = String(items.length);
  itemRows.replaceChildren();
  itemTable.hidden = items.length === 0;

  for (const item of items) {
    const row = itemRows.insertRow();
    const values = [item.id, item.product_id, item.name, priceFormat.format(item.price), item.quantity];
    for (const value of values) {
      row.insertCell().textContent = String(value);
    }

    const actions = row.insertCell();
    for (const action of ["View", "Edit", "Remove"]) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = action;
      button.setAttribute("aria-label", `${action} item ${item.id}`);
      if (action !== "View") {
        button.dataset.mutates = "";
      }
      if (action === "Remove") {
        button.classList.add("danger-button");
      }
      button.addEventListener("click", () => handleItemAction(action, item.id));
      actions.append(button);
    }
  }

  updateItemControls();
}

async function itemRequest(endpoint, method = "GET", body) {
  const options = { method, headers: { Accept: "application/json" } };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(endpoint, options);
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.message || `Request failed (HTTP ${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}

async function runItemAction(action) {
  if (readButton.disabled || readPanel.hidden) {
    return;
  }
  readButton.disabled = true;
  addItemButton.disabled = true;
  updateButton.disabled = true;
  checkoutButton.disabled = true;
  showItemMessage("Working…", "pending");

  try {
    showItemMessage(await action(), "success");
  } catch (error) {
    showItemMessage(error.message || "The request failed. Try retrieving the shopcart again.", "error");
  } finally {
    readButton.disabled = false;
    checkoutButton.disabled = readPanel.hidden;
    addItemButton.disabled = readPanel.hidden || isDisplayedShopcartCheckedOut();
    updateButton.disabled = addItemButton.disabled;
    updateItemControls();
  }
}

async function refreshItems() {
  displayItems(await itemRequest(itemEndpoint()));
}

function handleItemAction(action, itemId) {
  if (readButton.disabled || (action !== "View" && isDisplayedShopcartCheckedOut())) {
    return;
  }

  if (action === "Remove") {
    if (window.confirm(`Remove item ${itemId} from this shopcart?`)) {
      return runItemAction(async () => {
        await itemRequest(itemEndpoint(itemId), "DELETE");
        resetItemEdit();
        await refreshItems();
        return `Item ${itemId} removed.`;
      });
    }
    return;
  }

  return runItemAction(async () => {
    const item = await itemRequest(itemEndpoint(itemId));
    if (action === "View") {
      return `Item ${item.id}: ${item.name} · ${item.description || "No description"} · ${priceFormat.format(item.price)} × ${item.quantity}`;
    }

    editedItemId = item.id;
    itemHeading.textContent = `Edit Item ${item.id}`;
    addItemButton.textContent = "Save Item";
    cancelItemEdit.hidden = false;
    addItemProductId.value = item.product_id;
    addItemName.value = item.name;
    addItemDescription.value = item.description ?? "";
    addItemPrice.value = item.price;
    addItemQuantity.value = item.quantity;
    addItemName.focus();
    return `Editing item ${item.id}.`;
  });
}

cancelItemEdit.addEventListener("click", resetItemEdit);
document.getElementById("refresh-items-btn").addEventListener("click", () =>
  runItemAction(async () => {
    await refreshItems();
    return "Items refreshed.";
  })
);
clearItemsButton.addEventListener("click", () => {
  if (!readButton.disabled && !clearItemsButton.disabled &&
    window.confirm("Remove all items from this shopcart?")) {
    return runItemAction(async () => {
      await itemRequest(itemEndpoint(), "DELETE");
      resetItemEdit();
      await refreshItems();
      return "All items removed.";
    });
  }
});
checkTotalButton.addEventListener("click", () =>
  runItemAction(async () => {
    const endpoint = checkTotalButton.dataset.endpointTemplate.replace(
      /\/0\/total$/,
      `/${readResultId.textContent}/total`
    );
    const result = await itemRequest(endpoint);
    return `Shopcart total: ${priceFormat.format(result.total)}`;
  })
);

replaceItemsForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (readButton.disabled || replaceItemsButton.disabled || !replaceItemsForm.reportValidity()) {
    return;
  }

  let items;
  try {
    items = JSON.parse(replaceItemsInput.value);
  } catch {
    showItemMessage("Enter a valid JSON array of items.", "error");
    return;
  }

  if (!Array.isArray(items) || items.some((item) =>
    !item || typeof item !== "object" || Array.isArray(item) ||
    !Number.isInteger(item.product_id) || item.product_id < 1 || item.product_id > 2147483647 ||
    typeof item.name !== "string" || !item.name.trim() || item.name.length > 64 ||
    typeof item.price !== "number" || !Number.isFinite(item.price) || item.price < 0 ||
    !Number.isInteger(item.quantity) || item.quantity < 1 || item.quantity > 2147483647 ||
    (item.description != null && (typeof item.description !== "string" || item.description.length > 256))
  )) {
    showItemMessage("Each item needs a product ID, name, price, and positive quantity.", "error");
    return;
  }

  if (window.confirm("Replace all existing items with this list?")) {
    return runItemAction(async () => {
      const endpoint = readForm.dataset.endpointTemplate.replace(/\/0$/, `/${readResultId.textContent}`);
      const replacement = items.map(({ product_id, name, description, price, quantity }) =>
        ({ product_id, name, description, price, quantity })
      );
      const shopcart = await itemRequest(endpoint, "PUT", { items: replacement });
      resetItemEdit();
      displayItems(shopcart.items);
      replaceItemsForm.reset();
      replaceItemsPanel.open = false;
      return "Item list replaced.";
    });
  }
});

(() => {
  const nav = document.querySelector(".page-header nav");
  if (!nav) return;

  const sections = new Map(
    [...document.querySelectorAll("main > section[aria-labelledby]")].map(
      (section) => [section.getAttribute("aria-labelledby"), section]
    )
  );

  const groups = [
    ["read-heading", ["read-heading"]],
    ["delete-heading", ["delete-heading"]],
    ["create-heading", ["create-heading", "query-heading"]]
  ];

  const createSection = sections.get("create-heading");
  const querySection = sections.get("query-heading");

  if (createSection && querySection) {
    createSection.after(querySection);
  }

  const controls = [];
  const panels = new Set();

  for (const [heading, panelHeadings] of groups) {
    const link = nav.querySelector(`a[href="#${heading}"]`);
    const groupPanels = panelHeadings.map((id) => sections.get(id));

    if (!link || groupPanels.some((panel) => !panel)) continue;

    for (const panel of groupPanels) {
      panel.id ||= `${panel.getAttribute("aria-labelledby")}-panel`;
      panel.hidden = true;
      panels.add(panel);
    }

    const button = document.createElement("button");
    button.type = "button";
    button.textContent = link.textContent.trim();
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-controls", groupPanels.map((panel) => panel.id).join(" "));
    link.replaceWith(button);
    controls.push({ button, groupPanels });
  }

  for (const control of controls) {
    control.button.addEventListener("click", () => {
      const shouldOpen = control.button.getAttribute("aria-expanded") === "false";

      for (const { button } of controls) {
        button.setAttribute("aria-expanded", String(shouldOpen && button === control.button));
      }

      for (const panel of panels) {
        panel.hidden = !shouldOpen || !control.groupPanels.includes(panel);
      }
    });
  }
})();

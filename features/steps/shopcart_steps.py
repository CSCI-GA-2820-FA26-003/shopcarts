"""Browser steps for the Shopcart administration page."""

from secrets import randbelow

from behave import given, then, when
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as conditions

FIELD_IDS = {
    "Customer ID": "customer-id",
    "Shopcart ID": "delete-shopcart-id",
    "Read Shopcart ID": "read-shopcart-id",
}

BUTTON_IDS = {
    "Create Shopcart": "create-shopcart-btn",
    "Retrieve": "read-shopcart-btn",
    "Delete Shopcart": "delete-shopcart-btn",
    "List All Shopcarts": "list-shopcarts-btn",
    "Search Shopcarts": "query-shopcart-btn",
    "Update": "update-shopcart-btn",
    "Checkout": "checkout-shopcart-btn",
    "Add Item": "add-item-btn",
}

ADD_ITEM_FIELD_IDS = {
    "product_id": "item-product-id",
    "name": "item-name",
    "description": "item-description",
    "price": "item-price",
    "quantity": "item-quantity",
}

# Valid test item entered through the Add Item form
TEST_ITEM = {
    "product_id": "1001",
    "name": "widget",
    "description": "BDD checkout item",
    "price": "9.99",
    "quantity": "2",
}


def open_operation(context, heading, field_id):
    """Open a collapsed operation before interacting with its form."""
    field = context.browser.find_element(By.ID, field_id)
    if field.is_displayed():
        return

    context.wait.until(
        conditions.element_to_be_clickable(
            (
                By.CSS_SELECTOR,
                f'.page-header nav button[aria-controls~="{heading}-panel"]',
            )
        )
    ).click()
    context.wait.until(conditions.visibility_of_element_located((By.ID, field_id)))


def open_field_operation(context, field_id):
    """Open the operation that contains the named input."""
    heading = {
        "customer-id": "create-heading",
        "query-customer-id": "create-heading",
        "read-shopcart-id": "read-heading",
        "delete-shopcart-id": "delete-heading",
    }[field_id]
    open_operation(context, heading, field_id)


def wait_for_creation(context, expected_state):
    """Wait for a completed request and check its displayed result."""

    def request_finished(browser):
        message = browser.find_element(By.ID, "creation-message")
        button = browser.find_element(By.ID, "create-shopcart-btn")
        state = message.get_attribute("data-state")

        if state in ("success", "error") and button.is_enabled():
            return message

        return False

    message = context.wait.until(request_finished)
    actual_state = message.get_attribute("data-state")

    assert (
        actual_state == expected_state
    ), f"Expected {expected_state}, got {actual_state}: {message.text}"
    return message


@given("I am on the administration page")
def visit_administration_page(context):
    """Open the administration page."""
    context.browser.get(f"{context.base_url}/")
    context.wait.until(conditions.visibility_of_element_located((By.TAG_NAME, "h1")))


@then('I should see the heading "{heading}"')
def check_heading(context, heading):
    """Check the visible page heading."""
    element = context.wait.until(
        conditions.visibility_of_element_located((By.TAG_NAME, "h1"))
    )
    assert element.text == heading, element.text


@then('I should see the "{field}" field')
def check_field(context, field):
    """Check that a named input is visible."""
    open_field_operation(context, FIELD_IDS[field])
    context.wait.until(
        conditions.visibility_of_element_located((By.ID, FIELD_IDS[field]))
    )


@then('I should see the "{button}" button')
def check_button(context, button):
    """Check that a named button is visible."""
    element = context.wait.until(
        conditions.visibility_of_element_located((By.ID, BUTTON_IDS[button]))
    )
    assert element.text == button, element.text


@when("I enter a new test customer ID")
def enter_new_customer_id(context):
    """Enter a generated customer ID through the form."""
    previous_id = getattr(context, "customer_id", None)

    customer_id = 1_000_000_000 + randbelow(1_000_000_000)
    while customer_id == previous_id:
        customer_id = 1_000_000_000 + randbelow(1_000_000_000)

    context.customer_id = customer_id

    open_field_operation(context, FIELD_IDS["Customer ID"])
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, FIELD_IDS["Customer ID"]))
    )
    element.clear()
    element.send_keys(str(customer_id))


@when('I press "{button}"')
def press_button(context, button):
    """Click a named button."""
    if button == "List All Shopcarts":
        open_field_operation(context, "query-customer-id")
    elif button == "Retrieve":
        open_field_operation(context, "read-shopcart-id")
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, BUTTON_IDS[button]))
    )
    element.click()


@then("I should see a successful creation")
def check_successful_creation(context):
    """Check the success message and returned shopcart ID."""
    message = wait_for_creation(context, "success")
    assert message.text == "Shopcart created successfully.", message.text

    context.wait.until(
        conditions.visibility_of_element_located((By.ID, "created-shopcart"))
    )

    shopcart_id = context.browser.find_element(By.ID, "result-shopcart-id").text

    assert shopcart_id.isdigit(), f"Expected a numeric shopcart ID, got {shopcart_id!r}"
    assert int(shopcart_id) > 0, shopcart_id
    context.created_shopcart_id = shopcart_id


@then("the created shopcart should belong to the entered customer")
def check_created_customer(context):
    """Check the returned customer ID shown on the page."""
    customer_id = context.browser.find_element(By.ID, "result-customer-id").text

    assert customer_id == str(
        context.customer_id
    ), f"Expected customer {context.customer_id}, got {customer_id}"


@then("the created shopcart should contain {count:d} items")
def check_created_item_count(context, count):
    """Check the displayed item count."""
    item_count = context.browser.find_element(By.ID, "result-item-count").text

    assert item_count == str(count), f"Expected {count} items, got {item_count}"


@then("I should see a customer validation error")
def check_customer_validation_error(context):
    """Check a rejected creation and ensure old results are hidden."""
    message = wait_for_creation(context, "error")

    expected = (
        "Unable to create shopcart. Check the customer ID; "
        "the customer may already have a shopcart."
    )
    assert message.text == expected, message.text

    assert not context.browser.find_element(
        By.ID, "created-shopcart"
    ).is_displayed(), "A failed request must not display an old result."


@then('the "{button}" button should be enabled')
def check_button_enabled(context, button):
    """Check that the user can retry."""
    context.wait.until(conditions.element_to_be_clickable((By.ID, BUTTON_IDS[button])))


@when("I enter the created shopcart ID for deletion")
def enter_created_shopcart_id_for_deletion(context):
    """Enter the created shopcart ID in the delete form."""
    shopcart_id = context.created_shopcart_id

    context.shopcart_id = int(shopcart_id)

    open_field_operation(context, FIELD_IDS["Shopcart ID"])
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, FIELD_IDS["Shopcart ID"]))
    )
    element.clear()
    element.send_keys(shopcart_id)


@then("I should see a successful deletion")
def check_successful_deletion(context):
    """Check that the delete request completed successfully."""

    def deletion_finished(browser):
        message = browser.find_element(By.ID, "deletion-message")
        button = browser.find_element(By.ID, "delete-shopcart-btn")
        state = message.get_attribute("data-state")

        if state in ("success", "error") and button.is_enabled():
            return message

        return False

    message = context.wait.until(deletion_finished)

    assert message.get_attribute("data-state") == "success", message.text
    assert message.text == "Shopcart deleted successfully.", message.text


@then("the created shopcart should no longer be displayed")
def check_deleted_shopcart_not_displayed(context):
    """Check that the deleted shopcart result is hidden."""
    context.wait.until(
        conditions.invisibility_of_element_located((By.ID, "created-shopcart"))
    )


def wait_for_retrieval(context, expected_state):
    """Wait for retrieval to finish and check its displayed state."""

    def request_finished(browser):
        message = browser.find_element(By.ID, "read-message")
        button = browser.find_element(By.ID, "read-shopcart-btn")
        state = message.get_attribute("data-state")

        if state in ("success", "error") and button.is_enabled():
            return message

        return False

    message = context.wait.until(request_finished)
    actual_state = message.get_attribute("data-state")

    assert (
        actual_state == expected_state
    ), f"Expected {expected_state}, got {actual_state}: {message.text}"
    return message


@when("I enter the created shopcart ID for retrieval")
def enter_created_shopcart_id(context):
    """Copy the ID displayed by the creation form into the retrieval form."""
    shopcart_id = context.created_shopcart_id
    context.read_shopcart_id = shopcart_id

    open_field_operation(context, "read-shopcart-id")
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, "read-shopcart-id"))
    )
    element.clear()
    element.send_keys(shopcart_id)


@then("I should see a successful retrieval")
def check_successful_retrieval(context):
    """Check the retrieval success message and visible result."""
    message = wait_for_retrieval(context, "success")
    assert message.text == "Shopcart retrieved successfully.", message.text

    context.wait.until(
        conditions.visibility_of_element_located((By.ID, "retrieved-shopcart"))
    )


@then("the retrieved shopcart should match the created shopcart")
def check_retrieved_shopcart(context):
    """Verify that the retrieved cart has the expected ID and customer."""
    shopcart_id = context.browser.find_element(By.ID, "read-result-shopcart-id").text
    customer_id = context.browser.find_element(By.ID, "read-result-customer-id").text

    assert (
        shopcart_id == context.read_shopcart_id
    ), f"Expected shopcart {context.read_shopcart_id}, got {shopcart_id}"
    assert customer_id == str(
        context.customer_id
    ), f"Expected customer {context.customer_id}, got {customer_id}"


@then("the retrieved shopcart should contain {count:d} items")
def check_retrieved_item_count(context, count):
    """Check the retrieved cart's displayed item count."""
    item_count = context.browser.find_element(By.ID, "read-result-item-count").text

    assert item_count == str(count), f"Expected {count} items, got {item_count}"

    if count == 0:
        items = context.browser.find_element(By.ID, "read-result-items").text
        assert items == "[]", f"Expected an empty item list, got {items}"


@when("I enter a nonexistent shopcart ID for retrieval")
def enter_nonexistent_shopcart_id(context):
    """Enter an unused ID in the local test database."""
    open_field_operation(context, "read-shopcart-id")
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, "read-shopcart-id"))
    )
    element.clear()
    element.send_keys("2147483647")


@then("I should see a shopcart not found message")
def check_shopcart_not_found(context):
    """Check the message for a missing shopcart."""
    message = wait_for_retrieval(context, "error")
    assert message.text == "Shopcart not found.", message.text


@then("the retrieved shopcart details should be hidden")
def check_retrieved_details_hidden(context):
    """Check that a failed retrieval clears previous results."""
    panel = context.browser.find_element(By.ID, "retrieved-shopcart")
    assert not panel.is_displayed(), "Previous shopcart details are still visible."

    for field_id in (
        "read-result-shopcart-id",
        "read-result-customer-id",
        "read-result-item-count",
        "read-result-items",
    ):
        element = context.browser.find_element(By.ID, field_id)
        assert (
            element.get_attribute("textContent") == ""
        ), f"Previous content remains in {field_id}."


def wait_for_query(context, expected_state):
    """Wait for the query request to finish."""

    def request_finished(browser):
        message = browser.find_element(By.ID, "query-message")
        button = browser.find_element(By.ID, "query-shopcart-btn")
        state = message.get_attribute("data-state")

        if state in ("success", "error") and button.is_enabled():
            return message

        return False

    message = context.wait.until(request_finished)
    actual_state = message.get_attribute("data-state")

    assert (
        actual_state == expected_state
    ), f"Expected {expected_state}, got {actual_state}: {message.text}"
    return message


@when("I enter the created customer ID for query")
def enter_created_customer_id_for_query(context):
    """Enter the customer ID used to create the shopcart."""
    open_field_operation(context, "query-customer-id")
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, "query-customer-id"))
    )
    element.clear()
    element.send_keys(str(context.customer_id))


@then("I should see a successful query")
def check_successful_query(context):
    """Check that the query completed successfully."""
    message = wait_for_query(context, "success")
    assert message.text == "Shopcarts found successfully.", message.text

    context.wait.until(
        conditions.visibility_of_element_located((By.ID, "query-results"))
    )


@then("the query result should match the created shopcart")
def check_query_result(context):
    """Check that only the created shopcart is displayed."""
    rows = context.browser.find_elements(By.CSS_SELECTOR, "#query-results-body tr")

    assert len(rows) == 1, f"Expected 1 result, got {len(rows)}"

    cells = rows[0].find_elements(By.TAG_NAME, "td")
    expected_shopcart_id = context.created_shopcart_id

    assert len(cells) == 3, f"Expected 3 result fields, got {len(cells)}"
    assert cells[0].text == expected_shopcart_id
    assert cells[1].text == str(context.customer_id)
    assert cells[2].text == "0"


@when("I enter a nonexistent customer ID for query")
def enter_nonexistent_customer_id_for_query(context):
    """Enter a customer ID that is not created by the BDD scenarios."""
    context.query_customer_id = 2147483647

    open_field_operation(context, "query-customer-id")
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, "query-customer-id"))
    )
    element.clear()
    element.send_keys(str(context.query_customer_id))


@then("I should see a no shopcarts found message")
def check_no_shopcarts_found(context):
    """Check the empty query result message."""
    message = wait_for_query(context, "success")
    assert message.text == "No shopcarts found.", message.text


@then("the query results should be hidden")
def check_query_results_hidden(context):
    """Check that no stale query results are displayed."""
    panel = context.browser.find_element(By.ID, "query-results")
    rows = context.browser.find_elements(By.CSS_SELECTOR, "#query-results-body tr")

    assert not panel.is_displayed(), "The query results panel is visible."
    assert len(rows) == 0, f"Expected no result rows, got {len(rows)}"


def wait_for_update(context, expected_state):
    """Wait for an update request to finish."""

    def request_finished(browser):
        message = browser.find_element(By.ID, "update-message")
        button = browser.find_element(By.ID, "update-shopcart-btn")
        state = message.get_attribute("data-state")

        if state == "error":
            return message

        if state == "success" and button.is_enabled():
            return message

        return False

    message = context.wait.until(request_finished)
    actual_state = message.get_attribute("data-state")

    assert (
        actual_state == expected_state
    ), f"Expected {expected_state}, got {actual_state}: {message.text}"
    return message


@then("the update form should show the current customer ID")
def check_update_customer_input(context):
    """Check that retrieval fills the editable customer ID."""
    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, "update-customer-id"))
    )
    assert element.get_attribute("value") == str(context.customer_id)


@when("I enter a new customer ID for update")
def enter_new_customer_id_for_update(context):
    """Enter a different customer ID through the update form."""
    customer_id = 1_000_000_000 + randbelow(1_000_000_000)

    while customer_id == context.customer_id:
        customer_id = 1_000_000_000 + randbelow(1_000_000_000)

    context.updated_customer_id = customer_id

    element = context.wait.until(
        conditions.element_to_be_clickable((By.ID, "update-customer-id"))
    )
    element.clear()
    element.send_keys(str(customer_id))


@then("I should see a successful update")
def check_successful_update(context):
    """Check the update confirmation."""
    message = wait_for_update(context, "success")
    assert message.text == "Shopcart updated successfully.", message.text


@then("the displayed shopcart should have the updated customer ID")
def check_updated_customer_id(context):
    """Check that the same cart displays the updated customer ID."""
    context.wait.until(
        conditions.visibility_of_element_located((By.ID, "retrieved-shopcart"))
    )

    shopcart_id = context.browser.find_element(By.ID, "read-result-shopcart-id").text
    customer_id = context.browser.find_element(By.ID, "read-result-customer-id").text
    update_input = context.browser.find_element(By.ID, "update-customer-id")

    assert (
        shopcart_id == context.read_shopcart_id
    ), f"Expected shopcart {context.read_shopcart_id}, got {shopcart_id}"
    assert customer_id == str(
        context.updated_customer_id
    ), f"Expected customer {context.updated_customer_id}, got {customer_id}"
    assert update_input.get_attribute("value") == str(context.updated_customer_id)


@then("I should see an update shopcart not found message")
def check_update_shopcart_not_found(context):
    """Check the rejection when a retrieved cart has been deleted."""
    message = wait_for_update(context, "error")
    expected = "Shopcart not found. Retrieve an existing shopcart before updating."
    assert message.text == expected, message.text


######################################################################
# CHECKOUT
######################################################################


def wait_for_checkout(context, expected_state):
    """Wait for a checkout request to finish."""

    def request_finished(browser):
        message = browser.find_element(By.ID, "checkout-message")
        state = message.get_attribute("data-state")

        if (
            state in ("success", "error")
            and browser.find_element(By.ID, "read-shopcart-btn").is_enabled()
        ):
            return message

        return False

    message = context.wait.until(request_finished)
    actual_state = message.get_attribute("data-state")

    assert (
        actual_state == expected_state
    ), f"Expected {expected_state}, got {actual_state}: {message.text}"
    return message


def wait_for_add_item(context, expected_state):
    """Wait for an add-item request to finish."""

    def request_finished(browser):
        message = browser.find_element(By.ID, "add-item-message")
        button = browser.find_element(By.ID, "add-item-btn")
        state = message.get_attribute("data-state")

        if state == "error":
            return message

        if state == "success" and button.is_enabled():
            return message

        return False

    message = context.wait.until(request_finished)
    actual_state = message.get_attribute("data-state")

    assert (
        actual_state == expected_state
    ), f"Expected {expected_state}, got {actual_state}: {message.text}"
    return message


@when("I add an item through the administration page")
def add_item_through_page(context):
    """Fill in the Add Item form for the retrieved shopcart and submit it."""
    for field, value in TEST_ITEM.items():
        element = context.wait.until(
            conditions.element_to_be_clickable((By.ID, ADD_ITEM_FIELD_IDS[field]))
        )
        element.clear()
        element.send_keys(value)

    button = context.wait.until(
        conditions.element_to_be_clickable((By.ID, BUTTON_IDS["Add Item"]))
    )
    button.click()


@then("I should see a successful item addition")
def check_successful_item_addition(context):
    """Check the add-item confirmation and that the form was cleared."""
    message = wait_for_add_item(context, "success")
    assert message.text == "Item added successfully.", message.text

    for field_id in ADD_ITEM_FIELD_IDS.values():
        value = context.browser.find_element(By.ID, field_id).get_attribute("value")
        assert value == "", f"Expected {field_id} to be cleared, got {value!r}"


@then('the retrieved shopcart should have status "{expected}"')
def check_retrieved_status(context, expected):
    """Check the status shown for the retrieved shopcart."""
    actual = context.browser.find_element(By.ID, "read-result-status").text
    assert actual == expected, f"Expected status {expected}, got {actual}"


@then('the "{button}" button should be disabled')
def check_button_disabled(context, button):
    """Check that a named button cannot be used."""
    element = context.browser.find_element(By.ID, BUTTON_IDS[button])
    assert not element.is_enabled(), f'The "{button}" button is enabled.'


@then("I should see a successful checkout")
def check_successful_checkout(context):
    """Check the checkout confirmation."""
    message = wait_for_checkout(context, "success")
    assert message.text == "Shopcart checked out successfully.", message.text


@then("I should see an empty shopcart checkout error")
def check_empty_checkout_error(context):
    """Check the rejection when the shopcart has no items."""
    message = wait_for_checkout(context, "error")
    expected = "Unable to checkout. The shopcart must contain at least one item."
    assert message.text == expected, message.text


@then("I should see a checkout shopcart not found message")
def check_checkout_not_found(context):
    """Check the rejection when the retrieved shopcart has been deleted."""
    message = wait_for_checkout(context, "error")
    expected = "Shopcart not found. Retrieve an existing shopcart before checking out."
    assert message.text == expected, message.text


@given("shopcarts exist for two different customers")
def create_two_shopcarts(context):
    """Create two shopcarts using the administration page."""
    context.listed_shopcarts = []
    for _ in range(2):
        enter_new_customer_id(context)
        press_button(context, "Create Shopcart")
        check_successful_creation(context)
        shopcart_id = context.created_shopcart_id
        context.listed_shopcarts.append((shopcart_id, str(context.customer_id), "0"))


@then("I should see both customers' shopcarts with their item counts")
def check_listed_shopcarts(context):
    """Verify the results include both shopcarts created in this scenario."""
    check_successful_query(context)
    rows = context.browser.find_elements(By.CSS_SELECTOR, "#query-results-body tr")
    results = {
        tuple(cell.text for cell in row.find_elements(By.TAG_NAME, "td"))
        for row in rows
    }
    for shopcart in context.listed_shopcarts:
        assert shopcart in results, f"Missing shopcart row {shopcart}"

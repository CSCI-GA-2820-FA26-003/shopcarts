######################################################################
# Copyright 2016, 2024 John J. Rofrano. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
######################################################################
# cspell: ignore= backref
"""
Shopcart Model
"""

import logging
from decimal import Decimal
from .persistent_base import db, PersistentBase, DataValidationError
from .item import Item

logger = logging.getLogger("flask.app")

STATUS_ACTIVE = "active"
STATUS_CHECKED_OUT = "checked_out"
# Largest value a PostgreSQL INTEGER column can hold
MAX_CUSTOMER_ID = 2**31 - 1


######################################################################
#  S H O P C A R T   M O D E L
######################################################################
class Shopcart(db.Model, PersistentBase):
    """
    Class that represents a Shopcart
    """

    # Table Schema
    id = db.Column(db.Integer, primary_key=True)
    # unique=True: the database refuses a second shopcart for the same customer
    customer_id = db.Column(db.Integer, nullable=False, unique=True)
    # Only the checkout action changes this; clients cannot set it directly
    status = db.Column(
        db.String(16),
        nullable=False,
        default=STATUS_ACTIVE,
        server_default=STATUS_ACTIVE,
    )
    # cascade: delete loaded items with the shopcart instead of nulling their FK;
    # passive_deletes: let the database cascade handle items that are not loaded
    items = db.relationship(
        "Item",
        backref="shopcart",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self):
        return f"<Shopcart customer=[{self.customer_id}] id=[{self.id}]>"

    @property
    def is_checked_out(self) -> bool:
        """Returns True when the Shopcart can no longer be modified"""
        return self.status == STATUS_CHECKED_OUT

    def checkout(self) -> bool:
        """
        Checks out the Shopcart so it can no longer be modified

        Returns:
            bool: True if the status changed, False if it was already checked out

        Raises:
            DataValidationError: if the Shopcart has no items
        """
        if self.is_checked_out:
            return False
        if not self.items:
            raise DataValidationError("Cannot checkout a shopcart with no items")
        self.status = STATUS_CHECKED_OUT
        self.update()
        return True

    def calculate_total(self):
        """Calculates the total price of all items in the Shopcart"""
        total = Decimal("0.00")
        for item in self.items:
            total += item.price * item.quantity
        return total

    def serialize(self) -> dict:
        """Converts a Shopcart into a dictionary"""
        shopcart = {
            "id": self.id,
            "customer_id": self.customer_id,
            "status": self.status or STATUS_ACTIVE,
            "items": [],
        }
        for item in self.items:
            shopcart["items"].append(item.serialize())
        return shopcart

    def deserialize(self, data: dict):
        """
        Populates a Shopcart from a dictionary

        Args:
            data (dict): A dictionary containing the resource data
        """
        try:
            customer_id = data["customer_id"]
            if isinstance(customer_id, bool) or not isinstance(customer_id, int):
                raise DataValidationError(
                    "Invalid Shopcart: customer_id must be an integer"
                )
            if not 0 <= customer_id <= MAX_CUSTOMER_ID:
                raise DataValidationError(
                    f"Invalid Shopcart: customer_id must be between 0 and {MAX_CUSTOMER_ID}"
                )
            self.customer_id = customer_id
            # handle inner list of items (optional; a new cart can be empty)
            item_list = data.get("items", [])
            if not isinstance(item_list, list):
                raise DataValidationError("items must be a list")

            for json_item in item_list:
                item = Item()
                item.deserialize(json_item)
                self.items.append(item)
        except AttributeError as error:
            raise DataValidationError("Invalid attribute: " + error.args[0]) from error
        except KeyError as error:
            raise DataValidationError(
                "Invalid Shopcart: missing " + error.args[0]
            ) from error
        except TypeError as error:
            raise DataValidationError(
                "Invalid Shopcart: body of request contained bad or no data "
                + str(error)
            ) from error
        return self

    @classmethod
    def find_by_customer_id(cls, customer_id: int):
        """Returns the Shopcart for the given customer, or None

        Args:
            customer_id (int): the id of the customer who owns the shopcart
        """
        logger.info("Processing customer_id query for %s ...", customer_id)
        return cls.query.filter(cls.customer_id == customer_id).first()

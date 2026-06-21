# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import google.auth
from google.auth.exceptions import DefaultCredentialsError
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types
from pydantic import BaseModel, Field

try:
    _, project_id = google.auth.default()
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"
except DefaultCredentialsError:
    project_id = "mock-project"
    if "GOOGLE_GENAI_USE_VERTEXAI" in os.environ:
        del os.environ["GOOGLE_GENAI_USE_VERTEXAI"]

os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"


# In-memory store for discount codes
DISCOUNT_CODES = {
    "WELCOME50": {"valid": True, "value": 50},
    "SUMMER20": {"valid": True, "value": 20},
}

# In-memory store for redeemed codes per user
USER_REDEEMED_CODES = {}

# In-memory store for user loyalty points
USER_LOYALTY_POINTS = {}


class AwardLoyaltyPointsInput(BaseModel):
    user_id: str = Field(..., description="The ID of the registered user.")
    purchase_amount: float = Field(
        ...,
        gt=0,
        le=10000,
        description="The amount of the purchase in USD. Must be strictly positive and capped at $10,000.",
    )


def redeem_discount(user_id: str, code: str) -> str:
    """Redeems a single-use discount code for a user.

    Args:
        user_id: The ID of the registered user.
        code: The discount code to redeem.

    Returns:
        A string indicating whether the redemption was successful.
    """
    code = code.upper()

    if code not in DISCOUNT_CODES:
        return f"Invalid discount code: {code}."

    if not DISCOUNT_CODES[code]["valid"]:
        return f"Discount code {code} is no longer valid."

    if user_id not in USER_REDEEMED_CODES:
        USER_REDEEMED_CODES[user_id] = set()

    if code in USER_REDEEMED_CODES[user_id]:
        return f"User {user_id} has already redeemed code {code}."

    USER_REDEEMED_CODES[user_id].add(code)
    value = DISCOUNT_CODES[code]["value"]
    return f"Successfully redeemed code {code} for ${value} off!"


def award_loyalty_points(user_id: str, purchase_amount: float) -> str:
    """Awards loyalty points to a user based on their purchase amount.

    Args:
        user_id: The ID of the registered user.
        purchase_amount: The total purchase amount in USD.

    Returns:
        A string indicating the points awarded and the new balance.
    """
    try:
        input_data = AwardLoyaltyPointsInput(
            user_id=user_id, purchase_amount=purchase_amount
        )
    except Exception as e:
        return f"Validation error: {e}"

    points_to_award = int(input_data.purchase_amount)

    # Cap total points to prevent integer overflow/DoS
    MAX_POINTS = 1000000

    current_points = USER_LOYALTY_POINTS.get(input_data.user_id, 0)

    if current_points + points_to_award > MAX_POINTS:
        points_to_award = MAX_POINTS - current_points
        if points_to_award <= 0:
            return f"User {input_data.user_id} has reached the maximum allowed loyalty points."

    USER_LOYALTY_POINTS[input_data.user_id] = current_points + points_to_award
    return f"Successfully awarded {points_to_award} points to user {input_data.user_id}. New balance: {USER_LOYALTY_POINTS[input_data.user_id]} points."


root_agent = Agent(
    name="shopping_assistant",
    model=Gemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction="You are an AI shopping assistant for a retail store. Help customers find products, answer questions, and redeem discount codes.",
    tools=[redeem_discount, award_loyalty_points],
)

app = App(
    root_agent=root_agent,
    name="app",
)

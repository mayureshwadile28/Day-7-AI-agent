import logging
import json
import os
import random
import datetime
from typing import Annotated, List, Optional, Dict

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    metrics,
    tokenize,
    function_tool,
    RunContext
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from livekit import rtc

logger = logging.getLogger("agent")

load_dotenv(".env.local")

# Order Type Constants
ORDER_TYPE_GROCERY = "grocery"
ORDER_TYPE_SNACKS = "snacks"
ORDER_TYPE_PREPARED_FOOD = "prepared_food"
ORDER_TYPE_MIXED = "mixed"

# Category to Order Type Mapping
CATEGORY_TO_ORDER_TYPE = {
    "Groceries": ORDER_TYPE_GROCERY,
    "Snacks": ORDER_TYPE_SNACKS,
    "Prepared Food": ORDER_TYPE_PREPARED_FOOD,
}

try:
    from .database import Database
except ImportError:
    from database import Database

# ... (keep imports)

class Catalog:
    def __init__(self, db: Database):
        self.db = db
        self.recipes = {}
        self.load_recipes()

    def load_recipes(self):
        try:
            with open("recipes.json", "r") as f:
                data = json.load(f)
                self.recipes = {}
                for recipe in data.get("recipes", []):
                    self.recipes[recipe["name"].lower()] = recipe["ingredients"]
            logger.info(f"Loaded {len(self.recipes)} recipes.")
        except FileNotFoundError:
            logger.error("recipes.json not found")
        except Exception as e:
            logger.error(f"Error loading recipes: {e}")

    def get_item(self, item_id):
        return self.db.get_product(item_id)

    def find_item_by_name(self, name):
        # Simple fuzzy search
        name_lower = name.lower()
        products = self.db.get_all_products()
        for item in products:
            if name_lower in item["name"].lower():
                # Parse tags if needed, though get_all_products returns raw dicts usually
                # The DB class handles json parsing in get_product but maybe not get_all
                # Let's ensure tags are parsed if we use them
                if isinstance(item.get("tags"), str):
                    item["tags"] = json.loads(item["tags"])
                return item
        return None

    def get_recipe_ingredients(self, dish_name):
        return self.recipes.get(dish_name.lower())
    
    def get_item_category(self, item_id):
        item = self.db.get_product(item_id)
        return item["category"] if item else None

    def update_stock(self, item_id, quantity_sold):
        return self.db.update_stock(item_id, quantity_sold)

class Cart:
    def __init__(self):
        self.items = {}

    def add_item(self, item, quantity, notes=""):
        if item["id"] in self.items:
            self.items[item["id"]]["quantity"] += quantity
            if notes:
                self.items[item["id"]]["notes"] = notes
        else:
            self.items[item["id"]] = {
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "quantity": quantity,
                "notes": notes
            }

    def remove_item(self, item_id):
        if item_id in self.items:
            del self.items[item_id]

    def get_total(self):
        total = 0
        for item in self.items.values():
            total += item["price"] * item["quantity"]
        return total

    def to_dict(self):
        items_list = []
        total = 0
        for item in self.items.values():
            item_total = item["price"] * item["quantity"]
            total += item_total
            items_list.append({
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "quantity": item["quantity"],
                "total": item_total,
                "notes": item.get("notes", "")
            })
        return {
            "items": items_list,
            "total_price": total
        }

class Assistant(Agent):
    def __init__(self, room: rtc.Room) -> None:
        super().__init__(
            instructions="""You are a friendly and efficient shopping assistant for 'Blinkit Grocery'.
            
            Your capabilities:
            1. Help users find items in the catalog (Groceries, Snacks, Prepared Food).
            2. Add items to their cart.
            3. Handle "ingredients for [dish]" requests.
            4. Manage the cart (list items, remove items, update quantities).
            5. Place the order.
            6. Check order status.
            7. Reorder from history.

            CRITICAL RULES:
            - **Greeting Flow**:
                1. If the user says "Hi" or "Hello", ask: "Welcome to Blinkit! Would you like to place a new order or check the status of an existing one?"
                2. **If "Place Order"**: Ask for their name ("May I have your name to start the order?"). Once they give it, call `set_customer_name` (which opens the catalog).
                3. **If "Check Status"**: Ask for the Order ID ("Sure, what is the 4-digit Order ID?"). Do NOT ask for their name. Use `check_order_status` with the ID.

            - **Quantity**: NEVER assume the quantity is 1. If the user says "I want milk", you MUST ask "How many bottles of milk would you like?" before adding it.
            - **Stock Check**: If an item is out of stock or low on stock, inform the user immediately.
            - **Order Status**: If the user asks "Where is my order?" or "Status of order", ask for the Order ID first. Only ask for the name if they don't know the ID.
            - **Recipes**: If the user asks "What do I need for pasta?" or "I want to make a sandwich", use the `add_ingredients_for_dish` tool to find the ingredients. If you find them, list them out and ask if they want to add them to the cart.
            - **Confirmation**: Confirm actions clearly (e.g., "I've added 2 bottles of milk to your cart.").

            Tone:
            - Helpful, polite, and energetic.
            - If a user asks for something not in the catalog, politely apologize and suggest alternatives.
            """,
        )
        self.room = room
        self.db = Database()
        self.catalog = Catalog(self.db)
        self.cart = Cart()
        self.customer_name = None
        self.current_order_type = None
        self.budget_limit = None
        self.dietary_constraint = None

    def _get_user_orders(self, name: str):
        """Helper to find all orders for a specific customer."""
        return self.db.get_user_orders(name)

    def _update_order_status_if_needed(self, order, filepath=None):
        """Updates the status of an order based on time elapsed."""
        # filepath is kept for compatibility but unused with DB
        order_time = datetime.datetime.fromisoformat(order["timestamp"])
        now = datetime.datetime.now()
        elapsed_minutes = (now - order_time).total_seconds() / 60
        
        original_status = order["status"]
        new_status = original_status

        # Status progression
        if elapsed_minutes > 3:
            new_status = "delivered"
        elif elapsed_minutes > 2:
            new_status = "out_for_delivery"
        elif elapsed_minutes > 1:
            new_status = "being_prepared"
        elif elapsed_minutes > 0.5:
            new_status = "confirmed"
        else:
            new_status = "received"
        
        if new_status != original_status:
            order["status"] = new_status
            self.db.update_order_status(order["order_id"], new_status)
    
    def _determine_order_type_from_cart(self):
        """Determine the order type based on items in the cart."""
        if not self.cart.items:
            return None
        
        # Count items by category
        category_counts = {}
        for item_data in self.cart.items.values():
            category = self.catalog.get_item_category(item_data["id"])
            if category:
                category_counts[category] = category_counts.get(category, 0) + item_data["quantity"]
        
        # If all items are from one category, return that order type
        if len(category_counts) == 1:
            category = list(category_counts.keys())[0]
            return CATEGORY_TO_ORDER_TYPE.get(category, ORDER_TYPE_MIXED)
        elif len(category_counts) > 1:
            # Mixed order
            return ORDER_TYPE_MIXED
        
        return None

    @function_tool
    async def set_budget_limit(
        self,
        context: RunContext,
        amount: Annotated[float, "The budget limit in rupees"]
    ):
        """Set a budget limit for shopping. Agent will help manage cart to stay within budget."""
        self.budget_limit = amount
        
        current_total = self.cart.get_total()
        if current_total > amount:
            difference = current_total - amount
            return f"I've set your budget to ₹{amount:.2f}. Your current cart is ₹{current_total:.2f}, which is ₹{difference:.2f} over budget. Would you like me to help reduce it by removing some items or suggesting cheaper alternatives?"
        else:
            return f"Budget set to ₹{amount:.2f}. Your current cart is ₹{current_total:.2f}. I'll let you know if you approach the limit!"

    @function_tool
    async def set_dietary_preference(
        self,
        context: RunContext,
        preference: Annotated[str, "Dietary preference: 'vegan' or 'non-veg' or 'all'"]
    ):
        """Set dietary preference. Catalog will highlight matching items."""
        preference = preference.lower()
        if preference in ["vegan", "non-veg", "all"]:
            self.dietary_constraint = preference if preference != "all" else None
            
            # Publish filtered catalog
            await self.room.local_participant.publish_data(
                json.dumps({"type": "SHOW_CATALOG", "dietary_filter": self.dietary_constraint}),
                reliable=True
            )
            
            if preference == "all":
                return "I've removed the dietary filter. You can now see all items in the catalog."
            else:
                return f"I've filtered the catalog to show {preference} items. Check the catalog - matching items are highlighted!"
        else:
            return "Please specify 'vegan', 'non-veg', or 'all' for your dietary preference."

    @function_tool
    async def highlight_recipe_ingredients(
        self,
        context: RunContext,
        dish_name: Annotated[str, "Name of the dish/recipe (e.g., 'pasta', 'sandwich')"]
    ):
        """Show ingredients needed for a specific recipe and highlight them in the catalog."""
        ingredient_ids = self.catalog.get_recipe_ingredients(dish_name)
        
        if not ingredient_ids:
            return f"I don't have a recipe for '{dish_name}' in my database. Could you tell me the specific items you need?"
        
        # Get ingredient details
        ingredients_list = []
        for item_id in ingredient_ids:
            item = self.catalog.get_item(item_id)
            if item:
                ingredients_list.append(item["name"])
        
        # Publish catalog with highlighted items
        await self.room.local_participant.publish_data(
            json.dumps({"type": "SHOW_CATALOG", "highlight_items": ingredient_ids}),
            reliable=True
        )
        
        ingredients_text = ", ".join(ingredients_list)
        return f"For {dish_name}, you'll need: {ingredients_text}. I've highlighted these in the catalog. Would you like me to add them to your cart?"

    @function_tool
    async def track_order_by_id(
        self,
        context: RunContext,
        order_id: Annotated[str, "The 4-digit order ID to track"]
    ):
        """Track a specific order by ID and show its current status."""
        try:
            order_data = self.db.get_order(order_id)
            if not order_data:
                return f"I couldn't find order #{order_id}. Please check the order ID and try again."
            
            # Update status if needed
            self._update_order_status_if_needed(order_data)
            
            # Publish to frontend to show order status sidebar
            await self.room.local_participant.publish_data(
                json.dumps({"type": "SHOW_ORDER_STATUS", "data": order_data}),
                reliable=True
            )
            
            status_messages = {
                "received": "has been received and is awaiting confirmation",
                "confirmed": "has been confirmed",
                "being_prepared": "is currently being prepared",
                "out_for_delivery": "is out for delivery",
                "delivered": "has been delivered"
            }
            
            readable_status = status_messages.get(order_data["status"], order_data["status"])
            return f"Found it! Order #{order_id} for {order_data.get('customer_name', 'you')} {readable_status}. I've opened the order details for you."
            
        except Exception as e:
            logger.error(f"Error tracking order {order_id}: {e}")
            return f"I had trouble retrieving order #{order_id}. Please try again."

    @function_tool
    async def set_customer_name(
        self, 
        context: RunContext, 
        name: Annotated[str, "The customer's name"],
        open_catalog: Annotated[bool, "Whether to open the catalog sidebar (default True)"] = True
    ):
        """Set the customer's name and look up their order history."""
        self.customer_name = name
        
        # Automatically show the catalog when customer name is obtained, unless suppressed
        if open_catalog:
            await self.room.local_participant.publish_data(json.dumps({"type": "SHOW_CATALOG"}), reliable=True)
        
        orders = self._get_user_orders(name)
        if not orders:
            msg = f"Nice to meet you, {name}. I don't see any past orders for you."
            if open_catalog:
                msg += " I've opened our catalog for you. How can I help you today?"
            return msg
        
        last_order = orders[0]
        items_summary = ", ".join([f"{item['quantity']}x {item['name']}" for item in last_order["cart"]["items"]])
        
        msg = f"Welcome back, {name}! I found {len(orders)} past orders. Your last order was on {last_order['timestamp'][:10]} for {items_summary}."
        if open_catalog:
            msg += " I've opened our catalog for you. Would you like to repeat it?"
        return msg

    @function_tool
    async def close_sidebar(self, context: RunContext):
        """Close any open sidebar (catalog, cart, order status)."""
        await self.room.local_participant.publish_data(json.dumps({"type": "CLOSE_SIDEBAR"}), reliable=True)
        return "I've closed the sidebar."

    @function_tool
    async def check_order_status(
        self, 
        context: RunContext,
        order_id: Annotated[Optional[str], "The 4-digit order ID (optional)"] = None,
        order_type: Annotated[Optional[str], "Type of order: grocery, snacks, prepared_food (optional)"] = None
    ):
        """Check the status of an order. Can filter by order ID or order type."""
        try:
            target_order = None

            if order_id:
                # Look for specific order ID
                target_order = self.db.get_order(order_id)
                if not target_order:
                    return f"I couldn't find an order with ID {order_id}."
            elif self.customer_name:
                # Look for orders for this customer
                user_orders = self._get_user_orders(self.customer_name)
                
                if not user_orders:
                    return f"I couldn't find any orders for {self.customer_name}."
                
                # Filter by order type if specified
                if order_type:
                    filtered_orders = [o for o in user_orders if o.get("order_type") == order_type]
                    if not filtered_orders:
                        return f"I couldn't find any {order_type} orders for you."
                    user_orders = filtered_orders
                
                # Smart disambiguation: if multiple recent orders (within last day)
                now = datetime.datetime.now()
                recent_orders = []
                for order in user_orders:
                    order_time = datetime.datetime.fromisoformat(order["timestamp"])
                    hours_ago = (now - order_time).total_seconds() / 3600
                    if hours_ago < 24: # Within last 24 hours
                        recent_orders.append((order, hours_ago))
                
                if len(recent_orders) > 1:
                    # Multiple recent orders - ask for clarification
                    order_summaries = []
                    for order, hours_ago in recent_orders[:3]: # Show up to 3
                        order_type_text = order.get("order_type", "mixed").replace("_", " ")
                        if hours_ago < 1:
                            time_text = f"{int(hours_ago * 60)} minutes ago"
                        else:
                            time_text = f"{int(hours_ago)} hours ago"
                        items_count = len(order["cart"]["items"])
                        order_summaries.append(
                            f"Order #{order['order_id']} ({order_type_text}, {items_count} items, {time_text})"
                        )
                    
                    return f"You have {len(recent_orders)} recent orders:\n" + "\n".join(f"- {s}" for s in order_summaries) + "\n\nWhich one would you like to check?"
                
                # Single order or most recent
                target_order = user_orders[0]
            else:
                # Fallback to global recent (legacy behavior, or ask for name)
                return "Please tell me your name or the order ID so I can check the status."

            if target_order:
                # Update status
                self._update_order_status_if_needed(target_order)

            status_messages = {
                "received": "has been received and is awaiting confirmation",
                "confirmed": "has been confirmed",
                "being_prepared": "is currently being prepared",
                "out_for_delivery": "is out for delivery",
                "delivered": "has been delivered"
            }
            
            order_type_text = target_order.get("order_type", "order").replace("_", " ")
            readable_status = status_messages.get(target_order["status"], target_order["status"])
            
            # Publish to frontend to show order status sidebar
            await self.room.local_participant.publish_data(
                json.dumps({"type": "SHOW_ORDER_STATUS", "data": target_order}),
                reliable=True
            )
            
            return f"Your {order_type_text} order #{target_order['order_id']} for {target_order.get('customer_name', 'Customer')} {readable_status}. I've opened the order details for you."
            
        except Exception as e:
            logger.error(f"Error checking order status: {e}")
            return "I couldn't retrieve the order status at this time."

    @function_tool
    async def get_order_history(
        self,
        context: RunContext,
        query: Annotated[str, "What to look for (e.g., 'apples', 'last order', 'all')"] = "all"
    ):
        """Search the customer's order history."""
        if not self.customer_name:
            return "I need to know your name first to check your history."
            
        orders = self._get_user_orders(self.customer_name)
        if not orders:
            return "You haven't placed any orders yet."
        
        # Check if query contains an order type filter
        query_lower = query.lower()
        filtered_by_type = None
        if "grocery" in query_lower or "groceries" in query_lower:
            filtered_by_type = ORDER_TYPE_GROCERY
        elif "snack" in query_lower:
            filtered_by_type = ORDER_TYPE_SNACKS
        elif "prepared" in query_lower or "food" in query_lower:
            filtered_by_type = ORDER_TYPE_PREPARED_FOOD
        
        # Filter by order type if detected
        if filtered_by_type:
            orders = [o for o in orders if o.get("order_type") == filtered_by_type]
            if not orders:
                type_name = filtered_by_type.replace("_", " ")
                return f"You haven't placed any {type_name} orders yet."
            
        if "last" in query_lower or "recent" in query_lower:
            last_order = orders[0]
            items = ", ".join([f"{i['quantity']}x {i['name']}" for i in last_order["cart"]["items"]])
            order_type = last_order.get("order_type", "order").replace("_", " ")
            return f"Your most recent {order_type} order (ID: {last_order['order_id']}) was: {items}. Status: {last_order['status']}."
            
        if query_lower != "all" and not filtered_by_type:
            # Search for specific items
            found_orders = []
            for order in orders:
                for item in order["cart"]["items"]:
                    if query_lower in item["name"].lower():
                        found_orders.append(f"{item['quantity']}x {item['name']} on {order['timestamp'][:10]}")
            
            if found_orders:
                return f"Yes, you have ordered {query} before: " + "; ".join(found_orders)
            else:
                return f"I couldn't find any past orders containing '{query}'."
        
        # Default: list recent orders with types
        summary = "Here are your recent orders:\n"
        for order in orders[:3]: # Limit to top 3
            items = ", ".join([f"{i['quantity']}x {i['name']}" for i in order["cart"]["items"]])
            order_type = order.get("order_type", "mixed").replace("_", " ")
            summary += f"- {order['timestamp'][:10]} (ID: {order['order_id']}, {order_type}): {items} [{order['status']}]\n"
        return summary

    @function_tool
    async def add_to_cart(
        self, 
        context: RunContext, 
        item_name: Annotated[str, "The name of the item to add"],
        quantity: Annotated[int, "The quantity to add"],
        notes: Annotated[str, "Any special notes or preferences"] = ""
    ):
        """Add a specific item to the cart. You must have a specific quantity from the user."""
        item = self.catalog.find_item_by_name(item_name)
        if not item:
            return f"Sorry, I couldn't find '{item_name}' in our catalog."
        
        # Check stock
        current_stock = item.get("stock", 0)
        if current_stock < quantity:
            if current_stock == 0:
                return f"Sorry, {item['name']} is currently out of stock."
            else:
                return f"Sorry, we only have {current_stock} of {item['name']} left in stock."

        # Check dietary constraint
        if self.dietary_constraint:
            item_tags = item.get("tags", [])
            if self.dietary_constraint == "vegan" and "vegan" not in item_tags:
                return f"Sorry, {item['name']} is not vegan. You set a preference for vegan items only. Would you like to change your preference or choose a different item?"
            elif self.dietary_constraint == "non-veg" and "non-veg" not in item_tags:
                return f"Sorry, {item['name']} is not non-vegetarian. You set a preference for non-veg items only. Would you like to change your preference?"

        self.cart.add_item(item, quantity, notes)
        
        # Update order type based on cart contents
        self.current_order_type = self._determine_order_type_from_cart()
        
        # Check budget constraint
        new_total = self.cart.get_total()
        budget_warning = ""
        if self.budget_limit and new_total > self.budget_limit:
            over_amount = new_total - self.budget_limit
            budget_warning = f" Warning: Your cart total is now ₹{new_total:.2f}, which is ₹{over_amount:.2f} over your ₹{self.budget_limit:.2f} budget limit."
        
        # Publish cart update to frontend
        cart_data = self.cart.to_dict()
        await self.room.local_participant.publish_data(
            json.dumps({"type": "ORDER_IN_PROGRESS", "data": cart_data}),
            reliable=True
        )
        
        return f"Added {quantity} x {item['name']} to your cart.{budget_warning}"

    @function_tool
    async def remove_from_cart(
        self, 
        context: RunContext, 
        item_name: Annotated[str, "The name of the item to remove"]
    ):
        """Remove an item from the cart."""
        item = self.catalog.find_item_by_name(item_name)
        if not item:
            return f"I couldn't find '{item_name}' to remove."
        
        if item["id"] in self.cart.items:
            self.cart.remove_item(item["id"])
            
            # Publish cart update to frontend
            cart_data = self.cart.to_dict()
            await self.room.local_participant.publish_data(
                json.dumps({"type": "ORDER_IN_PROGRESS", "data": cart_data}),
                reliable=True
            )
            
            return f"Removed {item['name']} from your cart."
        else:
            return f"{item['name']} is not in your cart."

    @function_tool
    async def get_cart_details(self, context: RunContext):
        """Get the current contents of the cart and the total price. Also opens the cart sidebar."""
        cart_data = self.cart.to_dict()
        if not cart_data["items"]:
            return "Your cart is empty."
        
        # Add category information to each item
        for item in cart_data["items"]:
            category = self.catalog.get_item_category(item["id"])
            item["category"] = category or "Unknown"
        
        # Add customer name to cart data
        cart_data["customer_name"] = self.customer_name or "Guest"
        
        # Publish to frontend to open the cart sidebar
        await self.room.local_participant.publish_data(
            json.dumps({"type": "SHOW_CART", "data": cart_data}),
            reliable=True
        )
        
        details = "Here's what's in your cart:\n"
        for item in cart_data["items"]:
            details += f"- {item['quantity']} x {item['name']} ({item['category']}) - ₹{item['price']:.2f} each: ₹{item['total']:.2f}\n"
        details += f"Total: ₹{cart_data['total_price']:.2f}"
        return details

    @function_tool
    async def add_ingredients_for_dish(
        self, 
        context: RunContext, 
        dish_name: Annotated[str, "The name of the dish (e.g., 'peanut butter sandwich')"],
        quantity: Annotated[int, "Number of servings/units"] = 1
    ):
        """Add all ingredients for a specific dish or recipe to the cart."""
        ingredient_ids = self.catalog.get_recipe_ingredients(dish_name)
        if not ingredient_ids:
            return f"I don't have a recipe for '{dish_name}'. Please tell me the individual items you need."
        
        added_items = []
        out_of_stock_items = []
        
        for item_id in ingredient_ids:
            item = self.catalog.get_item(item_id)
            if item:
                # Check stock for each ingredient
                if item.get("stock", 0) >= quantity:
                    self.cart.add_item(item, quantity)
                    added_items.append(item["name"])
                else:
                    out_of_stock_items.append(item["name"])
        
        response = ""
        if added_items:
            response += f"Added ingredients for {dish_name} ({', '.join(added_items)}) to your cart."
        if out_of_stock_items:
            response += f" The following items were out of stock: {', '.join(out_of_stock_items)}."
            
        return response

    @function_tool
    async def place_order(self, context: RunContext):
        """Finalize and place the order. Saves the order to a file."""
        if not self.customer_name:
            return "I need the customer's name before I can place the order. Please ask the user for their name."

        cart_data = self.cart.to_dict()
        if not cart_data["items"]:
            return "Your cart is empty. I can't place an empty order."
        
        # Verify stock one last time before finalizing (optional but good practice)
        for item_data in cart_data["items"]:
            item = self.catalog.get_item(item_data["id"])
            if item.get("stock", 0) < item_data["quantity"]:
                 return f"I'm sorry, but we just ran out of {item['name']}. Please adjust your order."

        # Generate 4-digit order ID and timestamp
        timestamp = datetime.datetime.now().isoformat()
        order_id = str(random.randint(1000, 9999))
        
        # Ensure uniqueness (simple check)
        while self.db.get_order(order_id):
            order_id = str(random.randint(1000, 9999))
        
        # Determine final order type
        order_type = self.current_order_type or self._determine_order_type_from_cart()
        
        order_record = {
            "order_id": order_id,
            "customer_name": self.customer_name,
            "timestamp": timestamp,
            "cart": cart_data,
            "order_type": order_type,
            "status": "received"
        }
        
        try:
            # Save order to DB
            self.db.create_order(order_record)

            # Save order to JSON file
            os.makedirs("orders", exist_ok=True)
            file_path = os.path.join("orders", f"order_{order_id}.json")
            with open(file_path, "w") as f:
                json.dump(order_record, f, indent=2)
            
            # Deduct stock and prepare stock updates for frontend
            stock_updates = {}
            for item_data in cart_data["items"]:
                updated_item = self.catalog.update_stock(item_data["id"], item_data["quantity"])
                if updated_item:
                    stock_updates[item_data["id"]] = updated_item["stock"]

            # Reset cart and order type after placing order
            self.cart = Cart()
            self.current_order_type = None
            
            # Publish ORDER_CONFIRMED to frontend to show receipt
            await self.room.local_participant.publish_data(
                json.dumps({"type": "ORDER_CONFIRMED", "data": order_record}),
                reliable=True
            )

            # Publish STOCK_UPDATE to frontend to update catalog
            if stock_updates:
                await self.room.local_participant.publish_data(
                    json.dumps({"type": "STOCK_UPDATE", "data": stock_updates}),
                    reliable=True
                )
            
            # Check for free delivery
            delivery_msg = ""
            if cart_data['total_price'] >= 299:
                delivery_msg = " Great news! You get FREE delivery since your order is above ₹299!"
            else:
                remaining = 299 - cart_data['total_price']
                delivery_msg = f" Add ₹{remaining:.2f} more to get FREE delivery!"
            
            return f"Order placed successfully for {order_record['customer_name']}! Your Order ID is {order_id}. Total: ₹{cart_data['total_price']:.2f}.{delivery_msg} You can check your status anytime by asking 'Where is order {order_id}?'"
        except Exception as e:
            logger.error(f"Failed to save order: {e}")
            return "I'm sorry, there was an issue placing your order. Please try again."

    @function_tool
    async def reorder_last_order(self, context: RunContext):
        """Reorder the items from the customer's most recent order."""
        if not self.customer_name:
            return "I need to know your name first to find your last order."
            
        orders = self._get_user_orders(self.customer_name)
        if not orders:
            return "You haven't placed any orders yet."
            
        last_order = orders[0]
        items_to_add = last_order["cart"]["items"]
        
        added_items = []
        out_of_stock_items = []
        
        for item_data in items_to_add:
            # Find current item details in catalog to check stock/price updates
            catalog_item = self.catalog.get_item(item_data["id"])
            if not catalog_item:
                continue # Item no longer exists
                
            qty = item_data["quantity"]
            
            # Check stock
            if catalog_item.get("stock", 0) >= qty:
                self.cart.add_item(catalog_item, qty, item_data.get("notes", ""))
                added_items.append(f"{qty}x {catalog_item['name']}")
            else:
                out_of_stock_items.append(catalog_item["name"])
        
        # Update order type
        self.current_order_type = self._determine_order_type_from_cart()
        
        # Publish cart update
        cart_data = self.cart.to_dict()
        await self.room.local_participant.publish_data(
            json.dumps({"type": "ORDER_IN_PROGRESS", "data": cart_data}),
            reliable=True
        )
        
        msg = f"I've added items from your last order (Order #{last_order['order_id']}) to your cart: {', '.join(added_items)}."
        if out_of_stock_items:
            msg += f" Unfortunately, the following items were out of stock: {', '.join(out_of_stock_items)}."
            
        return msg

    async def send_full_stock_update(self):
        """Send the current stock of all items to the frontend."""
        products = self.db.get_all_products()
        stock_updates = {p["id"]: p["stock"] for p in products}
        
        await self.room.local_participant.publish_data(
            json.dumps({"type": "STOCK_UPDATE", "data": stock_updates}),
            reliable=True
        )

    @function_tool
    async def show_catalog(self, context: RunContext):
        """Show the visual catalog/menu to the user on their screen."""
        await self.room.local_participant.publish_data(json.dumps({"type": "SHOW_CATALOG"}), reliable=True)
        await self.send_full_stock_update()
        return "I've opened the catalog for you. You can see our available products on the right."

def prewarm(proc: JobProcess):
    try:
        logger.info("Prewarming process...")
        proc.userdata["vad"] = silero.VAD.load()
        logger.info("Prewarming complete.")
    except Exception as e:
        logger.error(f"Prewarm failed: {e}")

async def request_fnc(ctx: JobContext):
    logger.info(f"Received job request for job ID: {ctx.job.id}")
    try:
        await ctx.accept()
        logger.info("Job accepted successfully.")
    except Exception as e:
        logger.error(f"Failed to accept job: {e}")
        raise

async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }
    
    logger.info(f"Starting entrypoint for room {ctx.room.name}")

    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(
                model="gemini-2.5-flash",
            ),
        tts=murf.TTS(
                voice="en-US-natalie", 
                style="Conversation",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=True
            ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata.get("vad"),
        preemptive_generation=True,
    )

    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Usage: {summary}")

    ctx.add_shutdown_callback(log_usage)

    assistant = Assistant(room=ctx.room)

    await session.start(
        agent=assistant,
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    logger.info("Session started, connecting to room...")
    await ctx.connect()
    logger.info("Connected to room.")
    
    # Send initial stock update
    await assistant.send_full_stock_update()

if __name__ == "__main__":
    cli.run_app(WorkerOptions(
        entrypoint_fnc=entrypoint, 
        prewarm_fnc=prewarm,
        request_fnc=request_fnc
    ))

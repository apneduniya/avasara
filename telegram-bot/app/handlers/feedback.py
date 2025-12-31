"""
Feedback handler for opportunity notifications.

Handles inline keyboard button clicks for feedback (thumbs up/down, save).
"""

from aiogram import types
from aiogram.filters import callback_data

from app.bot_controller.router import Router
from app.services.server.user import UserService
from app.services.core.api import APIService
from app.services.server.routes import UserAPIRoutes, OpportunityAPIRoutes
from app.core.logging import logger
from app.core.config import config
from app.core.bot_auth import sign_request_data
from app.types.base import BackendAPIResponse

feedback_router = Router(name=__name__)
user_service = UserService()


# Register callback query handler - Router extends aiogram.Router so callback_query is available
def feedback_filter(callback: types.CallbackQuery) -> bool:
    """Filter callback queries to only handle feedback callbacks."""
    return callback.data is not None and callback.data.startswith("feedback:")


@feedback_router.callback_query(feedback_filter)
async def handle_feedback_callback(callback: types.CallbackQuery):
    """Handle feedback callback from inline keyboard buttons."""
    try:
        # Only handle feedback callbacks
        if not callback.data or not callback.data.startswith("feedback:"):
            return
        
        # Parse callback data: feedback:opportunity_id:action
        parts = callback.data.split(":")
        if len(parts) != 3:
            await callback.answer("Invalid feedback data", show_alert=False)
            return
        
        _, opportunity_id_str, action = parts
        
        try:
            opportunity_id = int(opportunity_id_str)
        except ValueError:
            await callback.answer("Invalid opportunity ID", show_alert=False)
            return
        
        username = callback.from_user.username
        
        if not username:
            await callback.answer("Please set a Telegram username to provide feedback", show_alert=True)
            return
        
        # Map action to feedback type
        feedback_mapping = {
            "helpful": {"rating": 5, "reason": "helpful"},
            "not_relevant": {"rating": 1, "reason": "not_relevant"},
            "save": {"rating": None, "reason": "saved"},
        }
        
        if action not in feedback_mapping:
            await callback.answer("Unknown feedback action", show_alert=False)
            return
        
        feedback_data = feedback_mapping[action]
        
        # Call backend API to submit feedback
        success = await submit_feedback_to_backend(
            username=username,
            opportunity_id=opportunity_id,
            rating=feedback_data["rating"],
            reason=feedback_data["reason"]
        )
        
        if success:
            # Provide user feedback
            if action == "helpful":
                await callback.answer("✅ Thanks! We'll show you more like this.", show_alert=False)
            elif action == "not_relevant":
                await callback.answer("👎 Got it. We'll improve your matches.", show_alert=False)
            elif action == "save":
                await callback.answer("💾 Saved! Check your saved opportunities.", show_alert=False)
        else:
            await callback.answer("❌ Failed to submit feedback. Please try again.", show_alert=False)
            
    except Exception as e:
        logger.error(f"Error handling feedback callback: {e}", exc_info=True)
        await callback.answer("An error occurred. Please try again.", show_alert=False)


async def submit_feedback_to_backend(
    username: str,
    opportunity_id: int,
    rating: int | None,
    reason: str
) -> bool:
    """
    Submit feedback to backend API.
    
    Args:
        username: Telegram username
        opportunity_id: Opportunity ID
        rating: Rating (1-5) or None for save action
        reason: Feedback reason
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Prepare feedback data
        feedback_data = {
            "rating": rating,
            "reason": reason,
            "telegram_username": username,
        }
        
        # Sign the request data
        signed_data, signature = sign_request_data(feedback_data)
        
        # Add signature to headers
        headers = {}
        if signature:
            headers["X-Bot-Signature"] = signature
        
        # Call feedback API endpoint
        opportunity_api = APIService[OpportunityAPIRoutes](
            service_name="Opportunity API",
            base_url=OpportunityAPIRoutes.BASE.value
        )
        
        # Format the route with opportunity_id
        route_template = OpportunityAPIRoutes.SUBMIT_FEEDBACK.value
        route = route_template.replace("{opportunity_id}", str(opportunity_id))
        
        # Use query params instead of body for GET-like semantics
        response: BackendAPIResponse = opportunity_api.post(
            route,
            data=signed_data,
            headers=headers if headers else None,
            params={"rating": rating, "reason": reason, "telegram_username": username}
        )
        
        return response.get("success", False)
    except Exception as e:
        logger.error(f"Error submitting feedback to backend: {e}", exc_info=True)
        return False


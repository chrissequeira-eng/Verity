import copy
import logging

from verity.Graph.Nodes._common import history, run_structured
from verity.Prompts import ROUTER_PROMPT
from verity.schemas import RouteDecision
from verity.state import TURN_DEFAULTS, GraphState

logger = logging.getLogger(__name__)


def route_question(state: GraphState) -> dict:
    """First node of every turn: reset per-turn state, then decide docs / web / direct."""
    try:
        decision = run_structured(
            ROUTER_PROMPT,
            RouteDecision,
            {"question": state["question"], "history": history(state)},
        )
        route = decision.route
    except Exception:
        logger.warning("route_question failed; defaulting to docs", exc_info=True)
        route = "docs"
    return {**copy.deepcopy(TURN_DEFAULTS), "route": route}

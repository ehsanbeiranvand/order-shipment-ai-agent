
import json
import urllib.request
import urllib.error
import sys
import logging
from pathlib import Path

from memory import (
    create_conversation,
    get_latest_conversation,
    save_message,
    load_messages
)

# ==================================================
# Step 1: Project Configuration
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.order_tools import GET_ORDER_SCHEMA, get_order
from tools.shipment_tools import TRACK_SHIPMENT_SCHEMA, track_shipment

MODEL_NAME = "qwen2.5:3b"
OLLAMA_URL = "http://localhost:11434/api/chat"
MAX_ITERATIONS = 5

LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "agent.log"


# ==================================================
# Step 2: Logging
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ],
    force=True
)

logger = logging.getLogger("Agent")


# ==================================================
# Step 3: Error Classification
# ==================================================

class AgentError(Exception):

    def __init__(self, category, message):
        super().__init__(message)
        self.category = category


def log_agent_error(error):
    logger.error(
        "ERROR CATEGORY: %s | %s",
        error.category,
        error
    )


# ==================================================
# Step 4: Connect to Ollama
# ==================================================

def ask_ollama(messages, tools=None):

    if not isinstance(messages, list) or not messages:
        raise AgentError(
            "State/Data Error",
            "Conversation history must be a non-empty list."
        )

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False
    }

    if tools:
        payload["tools"] = tools

    try:
        request = urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        with urllib.request.urlopen(request, timeout=300) as response:
            raw_result = response.read().decode("utf-8")

        result = json.loads(raw_result)

    except TimeoutError as error:
        raise AgentError(
            "LLM/API Error",
            f"Ollama request timed out: {error}"
        ) from error

    except urllib.error.HTTPError as error:
        raise AgentError(
            "LLM/API Error",
            f"Ollama HTTP error: {error.code} - {error.reason}"
        ) from error

    except urllib.error.URLError as error:
        raise AgentError(
            "LLM/API Error",
            f"Cannot connect to Ollama: {error.reason}"
        ) from error

    except json.JSONDecodeError as error:
        raise AgentError(
            "LLM/API Error",
            f"Ollama returned invalid JSON: {error}"
        ) from error

    except Exception as error:
        raise AgentError(
            "LLM/API Error",
            f"Unexpected Ollama communication error: {error}"
        ) from error

    if not isinstance(result, dict):
        raise AgentError(
            "LLM/API Error",
            "Ollama response must be a JSON object."
        )

    message = result.get("message")

    if not isinstance(message, dict):
        raise AgentError(
            "LLM/API Error",
            "Ollama response does not contain a valid message."
        )

    return message


# ==================================================
# Step 5: Main Program
# ==================================================

if __name__ == "__main__":

    logger.info("Agent started")

    # --------------------------------------------------
    # User Input
    # --------------------------------------------------

    user_input = input(
        "What would you like to know?\n> "
    ).strip()

    if not user_input:
        error = AgentError(
            "State/Data Error",
            "User input cannot be empty."
        )

        log_agent_error(error)
        print("\nAgent stopped: Empty user input.")
        sys.exit(1)

    # --------------------------------------------------
    # Load or Create Conversation
    # --------------------------------------------------

    latest_id = get_latest_conversation()

    if latest_id:
        choice = input(
            "\nContinue the previous conversation? (y/n): "
        ).strip().lower()
    else:
        choice = "n"

    if choice == "y" and latest_id:

        conversation_id = latest_id
        messages = load_messages(conversation_id)

        print("\nPrevious conversation loaded.")

        if not messages:
            raise AgentError(
                "State/Data Error",
                "Previous conversation is empty."
            )

    else:

        conversation_id = create_conversation()

        system_message = {
            "role": "system",
            "content": (
                "You are a customer support agent. "
                "Use the available tools whenever the user's request "
                "requires information from them. "
                "If one tool provides information needed by another tool, "
                "first call the required tool, then use its result to decide "
                "the next tool call. "
                "Never claim that you performed an action unless the "
                "corresponding tool was actually executed."
            )
        }

        messages = [system_message]

        save_message(conversation_id, system_message)

        print("\nNew conversation created.")

    # --------------------------------------------------
    # Save User Message
    # --------------------------------------------------

    user_message = {
        "role": "user",
        "content": user_input
    }

    messages.append(user_message)
    save_message(conversation_id, user_message)

    logger.info("User request: %s", user_input)

    # ==================================================
    # Step 6: Available Tool Schemas
    # ==================================================

    available_schemas = [
        GET_ORDER_SCHEMA,
        TRACK_SHIPMENT_SCHEMA
    ]

    # ==================================================
    # Step 7: Tool Registry
    # ==================================================

    available_tools = {
        "get_order": get_order,
        "track_shipment": track_shipment
    }

    # ==================================================
    # Step 8: Agent Loop
    # ==================================================

    try:

        for iteration in range(1, MAX_ITERATIONS + 1):

            print(f"\n--- Agent iteration {iteration} ---")

            logger.info("Iteration %s started", iteration)

            response = ask_ollama(
                messages,
                available_schemas
            )

            tool_calls = response.get("tool_calls", [])

            if not isinstance(tool_calls, list):
                raise AgentError(
                    "Orchestrator Error",
                    "Tool calls must be a list."
                )

            requested_tools = []

            for call in tool_calls:

                if not isinstance(call, dict):
                    raise AgentError(
                        "Orchestrator Error",
                        "Invalid tool call structure."
                    )

                function_data = call.get("function")

                if not isinstance(function_data, dict):
                    raise AgentError(
                        "Orchestrator Error",
                        "Invalid function data."
                    )

                tool_name = function_data.get("name")

                if not isinstance(tool_name, str) or not tool_name:
                    raise AgentError(
                        "Orchestrator Error",
                        "Invalid tool name."
                    )

                requested_tools.append(tool_name)

            print("Number of tool calls:", len(tool_calls))
            print("Requested tools:", requested_tools)

            logger.info(
                "Model requested %s tool call(s): %s",
                len(tool_calls),
                requested_tools
            )

            # --------------------------------------------------
            # Path A: No Tool Call
            # --------------------------------------------------

            if not tool_calls:

                final_answer = response.get("content", "")

                if not isinstance(final_answer, str):
                    raise AgentError(
                        "State/Data Error",
                        "Final answer must be a string."
                    )

                final_message = {
                    "role": "assistant",
                    "content": final_answer
                }

                messages.append(final_message)
                save_message(conversation_id, final_message)

                print("\nNo tool selected.")
                print("\nFinal answer:")
                print(final_answer)

                logger.info("Final answer generated")
                logger.info("Agent completed")

                break

            # --------------------------------------------------
            # Path B: Execute First Tool Call
            # --------------------------------------------------

            selected_tool_call = tool_calls[0]

            assistant_message = dict(response)
            assistant_message["tool_calls"] = [selected_tool_call]

            messages.append(assistant_message)
            save_message(conversation_id, assistant_message)

            # --------------------------------------------------
            # Extract Tool Information
            # --------------------------------------------------

            tool_name = selected_tool_call["function"]["name"]
            tool_args = selected_tool_call["function"].get("arguments")

            print("Tool arguments:", tool_args)
            print("\nSelected tool:", tool_name)

            logger.info("Selected tool: %s", tool_name)
            logger.info("Tool arguments: %s", tool_args)

            # --------------------------------------------------
            # Parse Tool Arguments
            # --------------------------------------------------

            try:

                if isinstance(tool_args, str):
                    tool_args = json.loads(tool_args)

                if not isinstance(tool_args, dict):
                    raise ValueError(
                        "Tool arguments must be a dictionary."
                    )

            except (json.JSONDecodeError, TypeError, ValueError) as error:

                classified_error = AgentError(
                    "Orchestrator Error",
                    f"Invalid tool arguments: {error}"
                )

                log_agent_error(classified_error)

                tool_result = {
                    "error": str(classified_error),
                    "category": classified_error.category
                }

            else:

                tool_function = available_tools.get(tool_name)

                # --------------------------------------------------
                # Unknown Tool
                # --------------------------------------------------

                if tool_function is None:

                    classified_error = AgentError(
                        "Orchestrator Error",
                        f"Unknown tool requested: {tool_name}"
                    )

                    log_agent_error(classified_error)

                    tool_result = {
                        "error": str(classified_error),
                        "category": classified_error.category
                    }

                # --------------------------------------------------
                # Execute Tool
                # --------------------------------------------------

                else:

                    try:

                        tool_result = tool_function(**tool_args)

                        if not isinstance(tool_result, dict):
                            raise TypeError(
                                "Tool result must be a dictionary."
                            )

                    except Exception as error:

                        classified_error = AgentError(
                            "Tool Execution Error",
                            f"{tool_name} failed: {error}"
                        )

                        logger.exception(
                            "ERROR CATEGORY: %s | %s",
                            classified_error.category,
                            classified_error
                        )

                        raise classified_error from error

                    else:

                        # Business Error Detection

                        if "error" in tool_result:

                            classified_error = AgentError(
                                "Business Error",
                                f"{tool_name}: {tool_result['error']}"
                            )

                            log_agent_error(classified_error)

                            tool_result["category"] = (
                                classified_error.category
                            )

                        else:

                            logger.info(
                                "Tool execution successful: %s",
                                tool_name
                            )

            # --------------------------------------------------
            # Serialize Tool Result
            # --------------------------------------------------

            try:

                serialized_result = json.dumps(
                    tool_result,
                    ensure_ascii=False
                )

            except (TypeError, ValueError) as error:

                raise AgentError(
                    "State/Data Error",
                    f"Tool result cannot be serialized: {error}"
                ) from error

            print("Tool result:")
            print(
                json.dumps(
                    tool_result,
                    indent=2,
                    ensure_ascii=False
                )
            )

            logger.info("Tool result: %s", serialized_result)

            # --------------------------------------------------
            # Save Tool Result to Conversation
            # --------------------------------------------------

            tool_message = {
                "role": "tool",
                "content": serialized_result
            }

            messages.append(tool_message)
            save_message(conversation_id, tool_message)

            logger.info("Iteration %s completed", iteration)

        else:

            raise AgentError(
                "Orchestrator Error",
                f"Maximum agent iterations reached: {MAX_ITERATIONS}"
            )

    except AgentError as error:

        log_agent_error(error)

        print("\nAgent stopped due to an error.")
        print("Category:", error.category)
        print("Details:", error)

    except Exception as error:

        classified_error = AgentError(
            "Orchestrator Error",
            f"Unexpected Agent error: {error}"
        )

        logger.exception(
            "ERROR CATEGORY: %s | %s",
            classified_error.category,
            classified_error
        )

        print("\nAgent stopped due to an unexpected error.")
        print("Category:", classified_error.category)
        print("Details:", classified_error)

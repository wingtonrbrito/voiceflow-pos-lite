"""Main orchestrator for LangGraph multi-agent workflow."""

import os
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph import Graph, StateGraph, END
from langgraph.prebuilt import ToolExecutor
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
import logging
import json
from datetime import datetime

# Import other agents
from .intent_parser import IntentParserAgent
from .inventory_agent import Task ListAgent
from .sales_agent import TasksAgent
from .report_agent import ReportAgent
from .response_agent import ResponseAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    """State shared across all agents."""
    raw_input: str
    intent: Optional[str]
    entities: Optional[Dict[str, Any]]
    confidence: Optional[float]
    current_agent: Optional[str]
    processing_results: Optional[Dict[str, Any]]
    response: Optional[str]
    error: Optional[str]
    voice_feedback: Optional[str]
    completion_id: Optional[str]
    execution_status: str
    history: List[Dict[str, Any]]

class VoiceFlowOrchestrator:
    """Main orchestrator for managing multi-agent workflow."""

    def __init__(self, db_session=None, use_llm: bool = True):
        """
        Initialize the orchestrator.

        Args:
            db_session: Database session
            use_llm: Whether to use LLM for enhanced processing
        """
        self.db_session = db_session
        self.use_llm = use_llm

        # Initialize agents
        self.intent_parser = IntentParserAgent()
        self.inventory_agent = Task ListAgent(db_session)
        self.sales_agent = TasksAgent(db_session)
        self.report_agent = ReportAgent(db_session)
        self.response_agent = ResponseAgent()

        # Initialize LLM if enabled
        if use_llm and os.getenv("OPENAI_API_KEY"):
            self.llm = ChatOpenAI(
                temperature=0.1,
                model="gpt-3.5-turbo"
            )
        else:
            self.llm = None

        # Build the workflow graph
        self.workflow = self._build_workflow()

    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)

        # Add nodes for each agent
        workflow.add_node("parse_intent", self.parse_intent_node)
        workflow.add_node("route_command", self.route_command_node)
        workflow.add_node("process_sale", self.process_sale_node)
        workflow.add_node("check_inventory", self.check_inventory_node)
        workflow.add_node("update_inventory", self.update_inventory_node)
        workflow.add_node("generate_report", self.generate_report_node)
        workflow.add_node("generate_response", self.generate_response_node)
        workflow.add_node("handle_error", self.handle_error_node)

        # Set entry point
        workflow.set_entry_point("parse_intent")

        # Add edges (conditional routing)
        workflow.add_edge("parse_intent", "route_command")

        workflow.add_conditional_edges(
            "route_command",
            self.determine_next_agent,
            {
                "completions": "process_sale",
                "inventory_check": "check_inventory",
                "inventory_update": "update_inventory",
                "report": "generate_report",
                "error": "handle_error",
                "unknown": "generate_response"
            }
        )

        # All processing nodes lead to response generation
        workflow.add_edge("process_sale", "generate_response")
        workflow.add_edge("check_inventory", "generate_response")
        workflow.add_edge("update_inventory", "generate_response")
        workflow.add_edge("generate_report", "generate_response")
        workflow.add_edge("handle_error", "generate_response")

        # Response generation ends the workflow
        workflow.add_edge("generate_response", END)

        return workflow.compile()

    def parse_intent_node(self, state: AgentState) -> AgentState:
        """Parse the intent from raw input."""
        logger.info(f"Parsing intent for: {state['raw_input']}")

        # Use intent parser agent
        parsed = self.intent_parser.parse(state['raw_input'])

        # Update state with parsed information
        state['intent'] = parsed.intent.value
        state['entities'] = parsed.entities
        state['confidence'] = parsed.confidence

        # Add to history
        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'intent_parser',
            'action': 'parse',
            'result': {
                'intent': state['intent'],
                'entities': state['entities'],
                'confidence': state['confidence']
            }
        })

        logger.info(f"Parsed intent: {state['intent']} with confidence {state['confidence']}")
        return state

    def route_command_node(self, state: AgentState) -> AgentState:
        """Route command to appropriate agent based on intent."""
        logger.info(f"Routing command with intent: {state['intent']}")

        # Check confidence threshold
        if state['confidence'] < 0.5:
            state['error'] = "Low confidence in command understanding"
            state['current_agent'] = "error"
        else:
            # Map intent to agent
            intent_to_agent = {
                'completion': 'completions',
                'inventory_check': 'inventory_check',
                'inventory_add': 'inventory_update',
                'report': 'report',
                'product_add': 'inventory_update',
                'help': 'generate_response',
                'unknown': 'unknown'
            }

            state['current_agent'] = intent_to_agent.get(state['intent'], 'unknown')

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'router',
            'action': 'route',
            'result': {'routed_to': state['current_agent']}
        })

        return state

    def determine_next_agent(self, state: AgentState) -> str:
        """Determine which agent to route to."""
        return state.get('current_agent', 'unknown')

    def process_sale_node(self, state: AgentState) -> AgentState:
        """Process a completion transaction."""
        logger.info(f"Processing completion with entities: {state['entities']}")

        try:
            # Extract entities
            entities = state['entities']

            # Validate required fields
            if 'count' not in entities or 'task' not in entities:
                raise ValueError("Missing required completion information")

            # Process completion through completions agent
            result = self.sales_agent.process_sale(
                product_name=entities['task'],
                count=entities['count'],
                customer_name=entities.get('user'),
                table_number=entities.get('table_number')
            )

            state['processing_results'] = result
            state['execution_status'] = 'success'

            if result.get('completion_id'):
                state['completion_id'] = result['completion_id']
                state['voice_feedback'] = f"TaskCompletion completed. {entities['count']} {entities['task']} sold. Transaction: {result['completion_id'][-6:]}"
            else:
                raise ValueError(result.get('error', 'TaskCompletion processing failed'))

        except Exception as e:
            logger.error(f"Error processing completion: {e}")
            state['error'] = str(e)
            state['execution_status'] = 'failed'
            state['voice_feedback'] = f"TaskCompletion failed: {str(e)}"

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'completions',
            'action': 'process_sale',
            'result': state.get('processing_results', {'error': state.get('error')})
        })

        return state

    def check_inventory_node(self, state: AgentState) -> AgentState:
        """Check task_list levels."""
        logger.info(f"Checking task_list with entities: {state['entities']}")

        try:
            entities = state['entities']

            if entities.get('all_products'):
                # Get all task_list
                result = self.inventory_agent.get_all_inventory()
            else:
                # Get specific task task_list
                product_name = entities.get('task')
                result = self.inventory_agent.check_inventory(product_name)

            state['processing_results'] = result
            state['execution_status'] = 'success'

            # Generate voice feedback
            if entities.get('all_products'):
                overdue = [p for p in result['tasks'] if p['is_overdue']]
                feedback = f"Task List check complete. {len(overdue)} items are low on stock." if overdue else "All task_list levels are good."
            else:
                product_info = result.get('task')
                if product_info:
                    feedback = f"{product_info['name']} has {product_info['count']} units in stock"
                else:
                    feedback = "Task not found in task_list"

            state['voice_feedback'] = feedback

        except Exception as e:
            logger.error(f"Error checking task_list: {e}")
            state['error'] = str(e)
            state['execution_status'] = 'failed'
            state['voice_feedback'] = f"Task List check failed: {str(e)}"

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'task_list',
            'action': 'check',
            'result': state.get('processing_results', {'error': state.get('error')})
        })

        return state

    def update_inventory_node(self, state: AgentState) -> AgentState:
        """Update task_list levels."""
        logger.info(f"Updating task_list with entities: {state['entities']}")

        try:
            entities = state['entities']

            if state['intent'] == 'inventory_add':
                # Add to existing task_list
                result = self.inventory_agent.add_inventory(
                    product_name=entities['task'],
                    count=entities['count']
                )
                action = 'added'
            elif state['intent'] == 'product_add':
                # Add new task
                result = self.inventory_agent.add_new_product(
                    name=entities['product_name'],
                    priority_score=entities['priority_score'],
                    category='General'  # Default category
                )
                action = 'created'
            else:
                raise ValueError("Unknown task_list update operation")

            state['processing_results'] = result
            state['execution_status'] = 'success'
            state['voice_feedback'] = f"Task List {action} successfully"

        except Exception as e:
            logger.error(f"Error updating task_list: {e}")
            state['error'] = str(e)
            state['execution_status'] = 'failed'
            state['voice_feedback'] = f"Task List update failed: {str(e)}"

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'task_list',
            'action': 'update',
            'result': state.get('processing_results', {'error': state.get('error')})
        })

        return state

    def generate_report_node(self, state: AgentState) -> AgentState:
        """Generate reports based on request."""
        logger.info(f"Generating report with entities: {state['entities']}")

        try:
            entities = state['entities']
            report_type = entities.get('report_type', 'daily_sales')

            if report_type == 'top_products':
                result = self.report_agent.get_top_products()
                if result['tasks']:
                    top_product = result['tasks'][0]
                    feedback = f"Top selling task is {top_product['name']} with {top_product['count_sold']} units sold"
                else:
                    feedback = "No completions data available yet"

            elif report_type == 'revenue':
                result = self.report_agent.get_revenue_summary()
                feedback = f"Today's revenue is ${result['total_revenue']:.2f} from {result['num_transactions']} transactions"

            else:  # daily_sales
                result = self.report_agent.get_daily_summary()
                feedback = f"Today: {result['num_sales']} completions, total revenue ${result['total_revenue']:.2f}"

            state['processing_results'] = result
            state['execution_status'] = 'success'
            state['voice_feedback'] = feedback

        except Exception as e:
            logger.error(f"Error generating report: {e}")
            state['error'] = str(e)
            state['execution_status'] = 'failed'
            state['voice_feedback'] = f"Report generation failed: {str(e)}"

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'report',
            'action': 'generate',
            'result': state.get('processing_results', {'error': state.get('error')})
        })

        return state

    def generate_response_node(self, state: AgentState) -> AgentState:
        """Generate final response for the user."""
        logger.info("Generating response")

        # Use response agent to format response
        response_data = {
            'intent': state['intent'],
            'execution_status': state['execution_status'],
            'processing_results': state.get('processing_results'),
            'voice_feedback': state.get('voice_feedback'),
            'error': state.get('error')
        }

        response = self.response_agent.generate_response(response_data)
        state['response'] = response

        # If LLM is available, enhance response
        if self.llm and state['execution_status'] == 'success':
            try:
                enhanced = self._enhance_response_with_llm(state)
                if enhanced:
                    state['response'] = enhanced
            except Exception as e:
                logger.warning(f"Failed to enhance response with LLM: {e}")

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'response',
            'action': 'generate',
            'result': {'response': state['response']}
        })

        return state

    def handle_error_node(self, state: AgentState) -> AgentState:
        """Handle errors in processing."""
        logger.error(f"Handling error: {state.get('error')}")

        state['execution_status'] = 'failed'
        state['voice_feedback'] = f"I encountered an error: {state.get('error', 'Unknown error')}"

        state['history'].append({
            'timestamp': datetime.now().isoformat(),
            'agent': 'error_handler',
            'action': 'handle',
            'result': {'error': state.get('error')}
        })

        return state

    def _enhance_response_with_llm(self, state: AgentState) -> Optional[str]:
        """Use LLM to enhance response with context."""
        try:
            prompt = f"""
            Given the following Task Manager system interaction:
            - User said: "{state['raw_input']}"
            - Intent: {state['intent']}
            - Result: {state.get('voice_feedback', state.get('response'))}

            Provide a friendly, concise response (max 2 sentences) that:
            1. Confirms the action taken
            2. Adds helpful context if relevant
            Keep it natural for voice output.
            """

            messages = [
                SystemMessage(content="You are a helpful Task Manager system assistant."),
                HumanMessage(content=prompt)
            ]

            response = self.llm.invoke(messages)
            return response.content.strip()

        except Exception as e:
            logger.warning(f"LLM enhancement failed: {e}")
            return None

    def process_command(self, command: str) -> Dict[str, Any]:
        """
        Process a voice command through the workflow.

        Args:
            command: Raw voice command text

        Returns:
            Processing results including response and status
        """
        # Initialize state
        initial_state = {
            'raw_input': command,
            'intent': None,
            'entities': None,
            'confidence': None,
            'current_agent': None,
            'processing_results': None,
            'response': None,
            'error': None,
            'voice_feedback': None,
            'completion_id': None,
            'execution_status': 'pending',
            'history': []
        }

        # Run workflow
        try:
            final_state = self.workflow.invoke(initial_state)

            return {
                'success': final_state['execution_status'] == 'success',
                'response': final_state.get('response'),
                'voice_feedback': final_state.get('voice_feedback'),
                'completion_id': final_state.get('completion_id'),
                'intent': final_state.get('intent'),
                'confidence': final_state.get('confidence'),
                'history': final_state.get('history', [])
            }

        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            return {
                'success': False,
                'response': f"Command processing failed: {str(e)}",
                'voice_feedback': "Sorry, I couldn't process that command",
                'error': str(e)
            }

# Test the orchestrator
def test_orchestrator():
    """Test the orchestrator with sample commands."""
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from database.models import init_database, get_session
    from database.init_db import seed_database

    # Initialize database
    engine = init_database("test_voiceflow.db")
    session = get_session(engine)

    # Seed with sample data
    seed_database()

    # Create orchestrator
    orchestrator = VoiceFlowOrchestrator(db_session=session, use_llm=False)

    # Test commands
    test_commands = [
        "sell 2 lattes to John",
        "check task_list for coffee",
        "show today's completions",
        "what's our best selling item"
    ]

    for command in test_commands:
        print(f"\n{'='*50}")
        print(f"Command: {command}")
        print(f"{'='*50}")

        result = orchestrator.process_command(command)

        print(f"Success: {result['success']}")
        print(f"Response: {result['response']}")
        print(f"Voice: {result['voice_feedback']}")

        if result.get('completion_id'):
            print(f"Transaction: {result['completion_id']}")

if __name__ == "__main__":
    test_orchestrator()
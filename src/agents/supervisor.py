from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Literal
from src.agents.router import router
from src.agents.nlp_to_sql import NLPToSQLAgent
from src.agents.rag import rag_agent
from src.utils.logging import logger

class SupervisorState(TypedDict):
    question: str
    route: str
    confidence: float
    reasoning: str
    nlp_to_sql_result: dict
    rag_result: dict
    final_answer: str

class Supervisor:
    def __init__(self):
        self.nlp_agent = NLPToSQLAgent()
        self.rag_agent = rag_agent
        self.graph = self._build_graph()
    
    def _build_graph(self):
        """Build LangGraph state machine."""
        graph = StateGraph(SupervisorState)
        
        # Add nodes
        graph.add_node("route", self.node_route)
        graph.add_node("nlp_to_sql", self.node_nlp_to_sql)
        graph.add_node("rag", self.node_rag)
        graph.add_node("hybrid", self.node_hybrid)
        graph.add_node("synthesize", self.node_synthesize)
        
        # Add START edge
        graph.add_edge(START, "route")
        
        # Conditional routing
        graph.add_conditional_edges(
            "route",
            self.route_decision,
            {
                "nlp_to_sql": "nlp_to_sql",
                "rag": "rag",
                "hybrid": "hybrid",
            }
        )
        
        # To synthesize
        graph.add_edge("nlp_to_sql", "synthesize")
        graph.add_edge("rag", "synthesize")
        graph.add_edge("hybrid", "synthesize")
        
        # End
        graph.add_edge("synthesize", END)
        
        return graph.compile()
    
    def route_decision(self, state: SupervisorState) -> Literal["nlp_to_sql", "rag", "hybrid"]:
        """Conditional edge based on route."""
        return state["route"]
    
    def node_route(self, state: SupervisorState) -> SupervisorState:
        """Route based on question."""
        routing = router.route(state["question"])
        state["route"] = routing["route"]
        state["confidence"] = routing["confidence"]
        state["reasoning"] = routing["reasoning"]
        
        logger.info("supervisor_route", route=routing["route"], confidence=routing["confidence"])
        return state
    
    def node_nlp_to_sql(self, state: SupervisorState) -> SupervisorState:
        """Execute NLP-to-SQL agent."""
        result = self.nlp_agent.query(state["question"])
        state["nlp_to_sql_result"] = result
        logger.info("supervisor_nlp_executed", success=result["success"])
        return state
    
    def node_rag(self, state: SupervisorState) -> SupervisorState:
        """Execute RAG agent."""
        result = self.rag_agent.query(state["question"])
        state["rag_result"] = result
        logger.info("supervisor_rag_executed", success=result["success"])
        return state
    
    def node_hybrid(self, state: SupervisorState) -> SupervisorState:
        """Execute both agents."""
        nlp_result = self.nlp_agent.query(state["question"])
        rag_result = self.rag_agent.query(state["question"])
        state["nlp_to_sql_result"] = nlp_result
        state["rag_result"] = rag_result
        logger.info("supervisor_hybrid_executed", nlp_success=nlp_result["success"], rag_success=rag_result["success"])
        return state
    
    def node_synthesize(self, state: SupervisorState) -> SupervisorState:
        """Combine results into final answer."""
        route = state["route"]
        
        if route == "nlp_to_sql":
            result = state["nlp_to_sql_result"]
            answer = f"Data Answer: {result.get('result', {}).get('data')}"
        elif route == "rag":
            result = state["rag_result"]
            answer = result.get("answer", "No answer found")
        else:  # hybrid
            nlp_result = state["nlp_to_sql_result"]
            rag_result = state["rag_result"]
            answer = f"Data: {nlp_result.get('result', {}).get('data')}\n\nContext: {rag_result.get('answer', 'N/A')}"
        
        state["final_answer"] = answer
        logger.info("supervisor_synthesize", route=route)
        return state
    
    def execute(self, question: str) -> dict:
        """Run full pipeline."""
        initial_state = SupervisorState(
            question=question,
            route="",
            confidence=0.0,
            reasoning="",
            nlp_to_sql_result={},
            rag_result={},
            final_answer=""
        )
        
        final_state = self.graph.invoke(initial_state)
        
        return {
            "question": final_state["question"],
            "route": final_state["route"],
            "confidence": final_state["confidence"],
            "final_answer": final_state["final_answer"],
        }

supervisor = Supervisor()

import json
from typing import List, Dict
from src.agents.nlp_to_sql import NLPToSQLAgent
from src.utils.eval_metrics import EvalMetrics
from src.utils.logging import logger

class Evaluator:
    def __init__(self, golden_qa_path: str = "data/golden_qa.json"):
        self.agent = NLPToSQLAgent()
        self.metrics = EvalMetrics()
        
        with open(golden_qa_path) as f:
            self.golden_qa = json.load(f)
    
    def evaluate_single(self, qa_pair: dict) -> dict:
        """Evaluate one Q&A pair."""
        question = qa_pair["question"]
        expected_sql = qa_pair["expected_sql"]
        qa_id = qa_pair["id"]
        
        # Step 1: Generate SQL via agent
        response = self.agent.query(question)
        
        if not response["success"]:
            return {
                "qa_id": qa_id,
                "question": question,
                "status": "failed",
                "error": response["error"],
                "metrics": {},
            }
        
        generated_sql = response["generated_sql"]
        
        # Step 2: Compute metrics
        exact_match = self.metrics.exact_sql_match(generated_sql, expected_sql)
        semantic_match = self.metrics.semantic_sql_match(generated_sql, expected_sql)
        execution_result = self.metrics.execution_match(generated_sql, expected_sql)
        hallucination = self.metrics.hallucination_score(generated_sql, expected_sql, execution_result)
        
        return {
            "qa_id": qa_id,
            "question": question,
            "status": "passed" if execution_result["match"] else "failed",
            "generated_sql": generated_sql,
            "expected_sql": expected_sql,
            "metrics": {
                "exact_match": exact_match,
                "semantic_match": semantic_match,
                "execution_match": execution_result["match"],
                "hallucination": hallucination,
            },
            "execution_result": execution_result,
        }
    
    def evaluate_all(self) -> dict:
        """Evaluate all golden QA pairs."""
        results = []
        for qa_pair in self.golden_qa:
            result = self.evaluate_single(qa_pair)
            results.append(result)
            logger.info("qa_evaluated", qa_id=qa_pair["id"], status=result["status"])
        
        # Aggregate metrics
        passed = sum(1 for r in results if r["status"] == "passed")
        exact_matches = sum(1 for r in results if r["metrics"].get("exact_match", False))
        semantic_matches = sum(1 for r in results if r["metrics"].get("semantic_match", False))
        hallucinations = sum(1 for r in results if r["metrics"].get("hallucination", {}).get("is_hallucination", False))
        
        return {
            "total": len(results),
            "passed": passed,
            "failed": len(results) - passed,
            "accuracy": passed / len(results) if results else 0,
            "exact_match_rate": exact_matches / len(results) if results else 0,
            "semantic_match_rate": semantic_matches / len(results) if results else 0,
            "hallucination_rate": hallucinations / len(results) if results else 0,
            "results": results,
        }
    
    def save_report(self, filepath: str = "data/eval_report.json"):
        """Run eval and save report."""
        report = self.evaluate_all()
        with open(filepath, "w") as f:
            json.dump(report, f, indent=2)
        return report

if __name__ == "__main__":
    evaluator = Evaluator()
    report = evaluator.save_report()
    
    print(f"Accuracy: {report['accuracy']:.2%}")
    print(f"Exact Match: {report['exact_match_rate']:.2%}")
    print(f"Semantic Match: {report['semantic_match_rate']:.2%}")
    print(f"Hallucinations: {report['hallucination_rate']:.2%}")
    print(f"\n✓ Report saved to data/eval_report.json")
